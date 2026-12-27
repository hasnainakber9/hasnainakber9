"""The page (JavaScript) and the analysis (Python) must give the same numbers. Needs node; no network."""
import csv, json, os, shutil, subprocess
import pytest
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

JS = """
const C=require(process.argv[1]+'/page/calc.js'),fs=require('fs'),d=process.argv[1]+'/page/data/',I=JSON.parse(fs.readFileSync(d+'countries.json')),o=[];
for(const c of I.countries){const D=JSON.parse(fs.readFileSync(d+c.i+'.json'));for(const s of c.s){const[a,b]=s.split('-').map(Number);for(const x of D){const r=C.check(C.decode(x.a),C.decode(x.b),I.first,a,b,c.y,2025,5);if(r.usable)o.push([c.i,x.n,s,r.seasons,r.k,r.fires,r.old,r.neu].join('|'))}}}
console.log(JSON.stringify(o));
"""

@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_page_equals_python_for_every_district():
    js = json.loads(subprocess.run(["node", "-e", JS, HERE], capture_output=True, text=True, check=True).stdout)
    py = ["|".join([r["iso3"], r["district"], r["season"], r["seasons"], r["planned_fires"], r["fires_with_v3"], r["old_threshold_mm"], r["new_threshold_mm"]]) for r in csv.DictReader(open(os.path.join(HERE, "data", "districts.csv"), encoding="utf-8"))]
    a, b = sorted(js), sorted(py)
    assert len(a) == len(b) > 6500
    assert a == b

def test_page_text_matches_the_summary():
    s = json.load(open(os.path.join(HERE, "data", "summary.json")))["all"]
    page = open(os.path.join(HERE, "page", "index.html"), encoding="utf-8").read()
    pc = lambda x: f"{round(100 * x)}%"
    assert f'<span class="num">{pc(s["too_rarely"])}</span>' in page and f'<span class="num">{pc(s["too_often"])}</span>' in page and f'<span class="num">{pc(1 - s["too_rarely"] - s["too_often"])}</span>' in page
    assert f"{s['areas']:,} districts of {s['countries']} countries" in page
    o = s["other_settings"]
    assert f"{pc(o['once in 3']['too_rarely'])} and {pc(o['once in 10']['too_rarely'])} of districts fire too rarely" in page
    m = o["once in 5, level in percent of each version's own mean"]
    assert f"{pc(m['too_rarely'])} of districts fire too rarely and {pc(m['too_often'])} too often" in page
    for c in s["countries_with_false_storms"]:
        assert c in page
    assert round(4 * (1 - s["same"])) == 1        # "about one in four dry seasons is a different year"

def test_live_programmes_on_the_page():
    L = json.load(open(os.path.join(HERE, "data", "live.json")))
    page = open(os.path.join(HERE, "page", "index.html"), encoding="utf-8").read()
    small = json.load(open(os.path.join(HERE, "page", "data", "live.json")))
    m, w, k = L["mauritania"], L["malawi"], L["driest_month"]
    assert small["mauritania"]["years_v2"] == m["years_v2"] and small["mauritania"]["years_v3"] == m["years_v3"]
    before = lambda y: [x for x in y if x <= 2025]
    assert before(m["years_v2"]) == m["un_years"] and sorted(set(before(m["years_v3"])) - set(m["un_years"])) == [2007, 2021] and "also pay in 2007 and 2021. That is seven years in 25 instead of five" in page
    assert m["first_date_2026"] == {"v2": "20 August", "v3": "20 July"} and "20 August on version 2 and on 20 July on version 3" in page
    assert f"pays {w['pays_v2']} times on version 2 and {w['pays_v3']} times on version 3" in page
    n = next(d for d in w["districts"] if d["district"] == "Nsanje")
    assert (n["pays_v2"], n["pays_v3"]) == (5, 10) and "In Nsanje it pays ten times instead of five" in page
    near = [d for d in w["districts"] if d["limit"] <= d["index_v2"]["2023"] <= d["limit"] + 5 and d["index_v3"]["2023"] < d["limit"]]
    assert len(near) == 4 and "four districts stay one to five points above their limit" in page
    pc = lambda x: f"{round(100 * x)}%"
    s = json.load(open(os.path.join(HERE, "data", "summary.json")))["all"]; own = s["other_settings"]["once in 5, level in percent of each version's own mean"]
    for name, r in (("Season total, in millimetres", s), ("Season total, in percent of each version's own average", own), ("Driest month, in percent of the old average", k["old averages"]), ("Driest month, in percent of each version's own average", k["own averages"])):
        assert f"<tr><td>{name}</td><td>{pc(r['too_rarely'])}</td><td>{pc(r['too_often'])}</td></tr>" in page
    assert k["old averages"]["areas"] == k["own averages"]["areas"] == 5054 and "Driest month: 5,054 districts" in page
