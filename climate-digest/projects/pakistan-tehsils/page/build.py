"""python3 page/build.py WORK   (WORK holds t.topo.json and p.topo.json from mapshaper) -> page/index.html"""
import json
import sys
from pathlib import Path

import pandas as pd

HERE, WORK = Path(__file__).parent, Path(sys.argv[1])
t = pd.read_csv(HERE / "../data/tehsils.csv"); r = pd.read_csv(HERE / "../data/test.csv")
t = t[~t.adm1_name.isin(["Jammu and Kashmir", "Siachen Glacier"])].reset_index(drop=True)
Y = [int(c[-4:]) for c in t if c.startswith("water_2")]
A = ["use the map", "use the map with care", "send people", "no radar data"]
t["adm1_name"] = t.adm1_name.replace({"Gilgit Baltistan": "Gilgit-Baltistan"})
F = dict(code="adm4_pcode", name="adm4_name", district="adm3_name", province="adm1_name", people="people", prone="people_flood_prone", hidden="hidden_used", years="monsoons_with_water", **{f"w{y}": f"water_{y}" for y in Y})
rows = [[None if pd.isna(v) else v for v in x] + [A.index(a)] for x, a in zip(t[list(F.values())].astype(object).values.tolist(), t.advice)]
topo = json.load(open(WORK / "t.topo.json")); keep = set(t.adm4_pcode)
topo["objects"]["t"]["geometries"] = [g for g in topo["objects"]["t"]["geometries"] if g.get("properties", {}).get("n") in keep]
used = {(~a if a < 0 else a) for g in topo["objects"]["t"]["geometries"] for p in ([g["arcs"]] if g["type"] == "Polygon" else g["arcs"]) for ring in p for a in ring}
s, tr = topo["transform"]["scale"], topo["transform"]["translate"]; X, Yy = [], []
for i in used:
    x = y = 0
    for dx, dy in topo["arcs"][i]: x += dx; y += dy; X.append(x * s[0] + tr[0]); Yy.append(y * s[1] + tr[1])
topo["arcs"] = [a if i in used else [[0, 0]] for i, a in enumerate(topo["arcs"])]; topo.pop("bbox", None)
p = json.load(open(WORK / "p.topo.json")); lines = []
for a in p["arcs"]:
    x = y = 0; q = []
    for dx, dy in a: x += dx; y += dy; q.append([round(x * p["transform"]["scale"][0] + p["transform"]["translate"][0], 3), round(y * p["transform"]["scale"][1] + p["transform"]["translate"][1], 3)])
    lines.append(q)
n = [int((t.advice == a).sum()) for a in A[:3]]; pr = t.groupby("advice").people_flood_prone.sum(); pe = t.groupby("advice").people.sum()
m = lambda v: round(v / 1e6); see, allp, sendp = m(pr["use the map"]), m(t.people_flood_prone.sum()), m(pe["send people"]); often = int((t.monsoons_with_water >= 8).sum())
q = lambda k, l: r[(r.test.str.startswith(k)) & (r.list.str.startswith(l))].agreement.iloc[0]
S = dict(counts=n, often=often, share_see=round(100 * pr["use the map"] / t.people_flood_prone.sum()), n_punjab=int(r[r.test.str.startswith("Punjab")].areas.iloc[0]), n_sindh=int(r[r.test.str.startswith("Sindh")].areas.iloc[0]),
         title_en="Where to trust the flood map in Pakistan, and where to send people",
         lead_en=f"On the Indus plain the satellite can make the first list: {see} of the {allp} million people on flood-prone land live in tehsils where the radar sees most of the ground. In {n[2]} tehsils of the hills and big cities, home to {sendp} million people, it cannot. A blank map there means nothing.",
         title_ur="پاکستان میں سیلابی نقشے پر کہاں بھروسہ کریں، اور کہاں لوگ بھیجیں",
         lead_ur=f"دریائے سندھ کے میدان میں پہلی فہرست سیٹلائٹ بنا سکتا ہے۔ سیلابی زمین پر رہنے والے {allp} ملین لوگوں میں سے {see} ملین ایسی تحصیلوں میں ہیں جہاں ریڈار زیادہ تر زمین دیکھتا ہے۔ پہاڑوں اور بڑے شہروں کی {n[2]} تحصیلوں میں، جہاں {sendp} ملین لوگ رہتے ہیں، وہ نہیں دیکھ سکتا۔ وہاں خالی نقشہ کچھ نہیں بتاتا۔",
         test_title_en="Would a list made in May have found the damage?", test_title_ur="کیا مئی میں بنی فہرست نقصان والی جگہیں ڈھونڈ لیتی؟",
         test_en="We tried it on two floods, with the history cut off before each one. 1 is a perfect order, 0 is chance. The thin line is the 95% range.",
         test_ur="ہم نے اسے دو سیلابوں پر آزمایا، اور ہر سیلاب سے پہلے تک کا ریکارڈ استعمال کیا۔ 1 کا مطلب بالکل درست ترتیب، 0 کا مطلب اتفاق ہے۔ باریک لکیر 95 فیصد حد ہے۔",
         test2_en=f"Only a little. In Punjab the past gives {q('Punjab', 'past'):.2f}, and the map of the flood itself gives {q('Punjab', 'water in the season'):.2f}. So use this page to plan who looks at the map and who goes out. Do not use it to decide in May who will be hit. In {often} tehsils the map shows water in at least 8 of 10 monsoons, which can be rice fields, so compare with the usual year before calling it a flood.",
         test2_ur=f"بہت کم۔ پنجاب میں پرانا ریکارڈ {q('Punjab', 'past'):.2f} دیتا ہے اور اسی سیلاب کا نقشہ {q('Punjab', 'water in the season'):.2f}۔ اس لیے اس صفحے سے یہ طے کریں کہ نقشہ کون دیکھے گا اور باہر کون جائے گا۔ مئی میں یہ طے نہ کریں کہ سیلاب کہاں آئے گا۔ {often} تحصیلوں میں 10 میں سے کم از کم 8 مون سون میں نقشے پر پانی تھا، جو چاول کے کھیت بھی ہو سکتے ہیں، اس لیے اسے سیلاب کہنے سے پہلے عام سال سے موازنہ کریں۔")
start = int(t.index[(t.adm4_name == "Jalalpur Pirwala")][0])
D = dict(fields=[*F, "a"], tehsils=rows, topo=topo, lines=lines, box=[min(X), min(Yy), max(X), max(Yy)], years=Y, provinces=sorted(t.adm1_name.unique()), summary=S, start=start, test=json.loads(r.to_json(orient="records")))
h = (HERE / "template.html").read_text().replace("/*DATA*/", json.dumps(D, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))
(HERE / "index.html").write_text(h); print(len(h) // 1024, "KB", n, S["lead_en"], S["test2_en"], sep="\n")
