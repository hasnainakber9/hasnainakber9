"""Fill template.html with data.json. python3 page/build.py -> page/index.html"""
import json
import re

import pandas as pd

d = json.load(open("page/data.json"))
S = pd.DataFrame(d["summary"])
g = lambda where, m, c="mean": float(S[(S["where"] == where) & (S.measure == m)][c].iloc[0])  # noqa: E731
ST = {"AL": "Alabama", "AR": "Arkansas", "CA": "California", "CT": "Connecticut", "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "IA": "Iowa", "IL": "Illinois", "IN": "Indiana", "KY": "Kentucky", "LA": "Louisiana", "MA": "Massachusetts", "ME": "Maine", "MI": "Michigan", "MN": "Minnesota", "MO": "Missouri", "MS": "Mississippi", "MT": "Montana", "NC": "North Carolina", "NJ": "New Jersey", "NY": "New York", "OH": "Ohio", "OK": "Oklahoma", "PA": "Pennsylvania", "PR": "Puerto Rico", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "VA": "Virginia", "VT": "Vermont", "WA": "Washington", "WI": "Wisconsin", "WV": "West Virginia"}
BR = {"AL": "Alagoas", "BA": "Bahia", "ES": "Espírito Santo", "MG": "Minas Gerais", "PE": "Pernambuco", "RS": "Rio Grande do Sul", "SC": "Santa Catarina"}
for f in d["floods"]:
    when = pd.Timestamp(f["begin"]).strftime("%b %Y")
    storm = re.search(r"(Hurricane|Tropical Storm) \w+", f["title"])
    if f.get("early"):
        f["label"] = f"{f['title']}, {when[-4:]}"
    else:
        f["label"] = f"{(ST if f['country'] == 'USA' else BR)[f['state']]}, {when}" + (f" ({storm.group()})" if storm else "")
seen = pd.Series([f["label"] for f in d["floods"]])
for i, f in enumerate(d["floods"]):  # two floods in one state in one month: add the day
    if (seen == f["label"]).sum() > 1:
        f["label"] = f["label"].replace(pd.Timestamp(f["begin"]).strftime("%b %Y"), pd.Timestamp(f["begin"]).strftime("%-d %b %Y"))
main = [f for f in d["floods"] if not f.get("early")]
pk = next(f for f in d["floods"] if f["id"] == "PK2025")
chk = pd.read_csv("out/checks.csv", index_col=0)
iom = json.load(open("page/early.json"))
sd = pd.read_csv("out/sindh.csv", index_col=0).loc["official map"]
pe = pd.read_csv("out/punjab_official.csv", index_col=0)
clear = chk.loc["official map: only floods where the mask leaves out less than half"]
NUM = {4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}
pct = lambda v: f"{100 * v:.0f}%"  # noqa: E731
two = lambda v: f"{v:.2f}"  # noqa: E731
OFFICIAL, MODEL = "all", "storms not seen"
strip = [("The official Copernicus flood map", "official", "all", "rho official map"), ("Our radar rule", "radar", "all", "rho radar"), ("Flood-hazard map", "hazard", "all", "rho hazard map"), ("Rain", "rain", "all", "rho rain"), ("Homes damaged earlier", "before", "all", "rho damaged before"), ("A model using all of these", "model", MODEL, "rho model")]
found = [("Copernicus map × people", g("all", "found official map"), "r"), ("Our radar rule × people", g("all", "found radar"), "r"), ("Flood-hazard map", g("all", "found hazard map"), ""), ("Where people live", g("all", "found population"), ""), ("Rain × people", g("all", "found rain"), ""), ("Homes damaged earlier", g("all", "found damaged before"), ""), ("The model", g(MODEL, "found model"), ""), ("Best possible list", g("all", "found best possible"), "best")]
page = dict(floods=[{k: v for k, v in f.items() if k not in ("title", "state", "type", "begin", "days")} for f in d["floods"]],
            strip=[dict(name=n, key=k, mean=g(w, m), low=g(w, m, "low"), high=g(w, m, "high")) for n, k, w, m in strip], found=[dict(name=n, v=round(v, 3), cls=c) for n, v, c in found])
fill = dict(n_floods=len(main), n_homes=f"{sum(f['homes'] for f in main) / 1e6:.1f} million", n_areas=f"{sum(len(f['areas']) for f in main):,}", n_seen=sum(f["seen"] for f in main), n_missed=sum(not f["seen"] for f in main),
            blind=pct(g("all", "blind")), homes_blind=pct(iom["homes_blind"]), n_clear=NUM[int(clear.floods)], rho_clear=two(clear["mean"]), pk_rho=two(pk["rho"]["official"]), pk_found=pct(iom["pk_found"]), pk_blind=pct(iom["pk_blind"]), pk_wet=pct(iom["pk_wet"]), pk_early=two(pe.loc["PK2025_until_0906"].agreement), sd_rho=two(sd.agreement), sd_low=two(sd.low), sd_high=two(sd.high), sd_n=len(pd.read_csv("out/sindh_districts.csv")),
            model=two(g(MODEL, "rho model")), before=two(g("all", "rho damaged before")), model_br_us=two(g("trained on BRA, tested on USA", "rho model")))
html = open("page/template.html").read()
for k, v in fill.items():
    html = html.replace("{{" + k + "}}", str(v))
html = html.replace("{{DATA}}", json.dumps(page, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/"))
assert "{{" not in html.split('<script id="data"')[0], "a gap was not filled"
open("page/index.html", "w").write(html)
print(fill, f"{len(html) / 1e6:.1f} MB")
