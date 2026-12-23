"""Step 10. Build page/index.html: one self-contained file (inline data, inline SVG map, no outside scripts, fonts or requests).
Every number on the page is read from out/. Run: python3 scripts/10_build_page.py
"""
import json, math, os, sys
import pandas as pd
from shapely.geometry import shape
from shapely.ops import unary_union
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c

S = json.load(open(os.path.join(c.OUT, "summary.json"))); O = json.load(open(os.path.join(c.OUT, "outlook_2027_summary.json")))
T = pd.read_csv(os.path.join(c.OUT, "outlook_2027.csv")); XW = pd.read_csv(os.path.join(c.OUT, "crosswalk.csv"))
PV = pd.read_csv(os.path.join(c.OUT, "outlook_2027_provinces.csv")).set_index("area")
D, M = c.MAIN["December"], c.MAIN["March"]
assert O["status"] == "no reliable signal yet", "status changed: rewrite the page text in 10_build_page.py"

# ---- shapes: districts -> units, projected to flat SVG coordinates ------------------------------------------------------
feats = json.load(open(os.path.join(c.DATA, "districts_page.geojson")))["features"]
unit_of = dict(zip(XW.portal_id, XW.unit_id)); name_of = XW[XW.portal_id == XW.unit_id].set_index("unit_id").unit.to_dict(); prov_of = XW.set_index("unit_id").province.to_dict()
groups = {}
for f in feats: groups.setdefault(unit_of.get(f["properties"]["portal_id"], f["properties"]["portal_id"]), []).append(shape(f["geometry"]).buffer(0))
LON0, LON1, LAT0, LAT1 = 60.8, 77.9, 23.6, 37.2; K = 34.0; CX = math.cos(math.radians(30.5))
W, H = round((LON1 - LON0) * CX * K), round((LAT1 - LAT0) * K)
def path(g):
    out = []
    for poly in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
        if poly.area < 0.004: continue                                   # drop specks
        pts = [f"{(x - LON0) * CX * K:.1f},{(LAT1 - y) * K:.1f}" for x, y in poly.exterior.coords]
        out.append("M" + "L".join(pts) + "Z")
    return "".join(out)
tab = T.set_index("unit_id"); units = []
for u, gs in groups.items():
    g = unary_union(gs).simplify(0.02); r = tab.loc[u] if u in tab.index else None
    d = {"id": int(u), "n": name_of.get(u, str(u)).replace("Islamabad", "Islamabad"), "p": prov_of.get(u, ""), "d": path(g)}
    if r is not None:
        d.update({"rf": int(r.rainfed), "sh": round(float(r.rainfed_share), 2), "ty": round(float(r.trend_yield_2027_t_ha), 2), "ly": round(float(r.last_yield_t_ha), 2),
                  "lo": round(float(r.past_anomaly_p10_pct), 0), "hi": round(float(r.past_anomaly_p90_pct), 0), "ar": round(float(r.area_mean_2021_2025_000ha), 0),
                  "r3": round(float(r.rain_oct_nov_pct_of_normal_chirps3), 0), "r2": round(float(r.rain_oct_nov_pct_of_normal_chirps2), 0),
                  "mm": round(float(r.rain_oct_nov_2026_mm_chirps3), 0), "nm": round(float(r.rain_oct_nov_normal_mm_chirps3), 0)})
        d = {k: (None if isinstance(v, float) and math.isnan(v) else v) for k, v in d.items()}
    units.append(d)
units.sort(key=lambda x: (x["p"], x["n"]))

def sk(setname, group, model):
    s = S[f"skill::{setname}::{group}::{model}"]; f = lambda x: f"{round(100 * x) + 0:.0f}%".replace("-0%", "0%")
    return f(s["skill"]), f"{f(s['lo95'])} to {f(s['hi95'])}"
rf, ir, oni, roni = O["rainfed_punjab"], O["irrigated_punjab"], O["oni_son"], O["roni_son"]
rows = ""
for lab, setname in (("Punjab", "Punjab"), ("Four provinces", "Pakistan (4 provinces)")):
    for g in ("rain-fed", "irrigated"):
        a, ai = sk(setname, g, D); b, bi = sk(setname, g, M)
        rows += f"<tr><td>{lab}</td><td>{g}</td><td class=num>{a} <span class=mut>({ai})</span></td><td class=num>{b} <span class=mut>({bi})</span></td><td>not useful</td></tr>"
ndvi = sk("Punjab", "rain-fed", "M1 NDVI")[0]; _n = S["skill::Punjab::rain-fed::M1 NDVI"]; ndvi_i = f"{100 * _n['lo95']:.1f}% to {100 * _n['hi95']:.1f}%"
el, la = S["composite::Punjab 1983-2025 (1982 borders)::rain-fed::El Nino"], S["composite::Punjab 1983-2025 (1982 borders)::rain-fed::La Nina"]
eli = S["composite::Punjab 1983-2025 (1982 borders)::irrigated::El Nino"]
FILL = {
    "__N_UNITS__": str(len(T)), "__LAST__": str(O["last_yield_year"]), "__ONI__": f"{oni['value']:+.2f}", "__ONI_PREV__": f"{oni['largest_before']:+.2f}", "__ONI_PREV_Y__": str(oni["largest_before_harvest_year"]),
    "__RONI__": f"{roni['value']:+.2f}", "__SINCE__": str(oni["record_start"]), "__RF_MM__": f"{rf['rain_oct_nov_2026_mm_chirps3']:.0f}", "__RF_NORM__": f"{rf['rain_oct_nov_normal_mm_chirps3']:.0f}",
    "__RF_MM2__": f"{rf['rain_oct_nov_2026_mm_chirps2']:.0f}", "__RF_NORM2__": f"{rf['rain_oct_nov_normal_mm_chirps2']:.0f}",
    "__RF_LO__": f"{rf['past_p10']:+.0f}", "__RF_HI__": f"{rf['past_p90']:+.0f}", "__IR_LO__": f"{ir['past_p10_median']:+.0f}", "__IR_HI__": f"{ir['past_p90_median']:+.0f}",
    "__PB_LO__": f"{PV.loc['Punjab'].past_anomaly_p10_pct:+.1f}", "__PB_HI__": f"{PV.loc['Punjab'].past_anomaly_p90_pct:+.1f}",
    "__PK_LO__": f"{PV.loc['Pakistan (4 provinces)'].past_anomaly_p10_pct:+.1f}", "__PK_HI__": f"{PV.loc['Pakistan (4 provinces)'].past_anomaly_p90_pct:+.1f}",
    "__ONEPCT__": f"{PV.loc['Pakistan (4 provinces)'].one_percent_of_trend_production_000t / 1000:.2f}", "__IRR_SHARE__": f"{100 * (1 - S['share_of_production_rainfed_units']):.0f}",
    "__ROWS__": rows, "__NDVI__": ndvi, "__NDVI_I__": ndvi_i, "__EL__": f"{el['mean']:+.0f}", "__EL_N__": str(el["years"]), "__EL_LO__": f"{el['lo95']:+.0f}", "__EL_HI__": f"{el['hi95']:+.0f}",
    "__LA__": f"{la['mean']:+.0f}", "__LA_N__": str(la["years"]), "__ELI__": f"{eli['mean']:+.1f}", "__W__": str(W), "__H__": str(H), "__DATA__": json.dumps(units, separators=(",", ":")),
    "__YEARS__": f"{S['sample::Punjab']['years'][0]} to {S['sample::Punjab']['years'][1]}",
    "__NYEARS__": str(S["sample::Punjab"]["years"][1] - S["sample::Punjab"]["years"][0] + 1), "__NEL__": str(S["composite::Punjab 2001-2025::rain-fed::El Nino"]["years"]),
}
html = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "page_template.html")).read()
for k, v in FILL.items(): html = html.replace(k, v)
assert "__" not in html.replace("__proto__", ""), [w for w in html.split() if "__" in w][:5]
os.makedirs(os.path.join(c.ROOT, "page"), exist_ok=True); open(os.path.join(c.ROOT, "page", "index.html"), "w").write(html)
print("page/index.html", len(html) // 1024, "KB,", len(units), "shapes,", sum("ty" in u for u in units), "with data")
