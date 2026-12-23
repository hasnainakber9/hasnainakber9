# Terra stopped on 1 Dec 2026. Can Aqua (MYD10A1, daily) carry Mountain Watch's 26-winter snow record?
# Compares each winter's 1 Oct - 1 Dec snow-cover share from Aqua daily data with the Terra MOD10A2 record
# (projects/mountain-watch/data/snow_to_date_terra_final.csv), then ranks this winter within Aqua's own record to the latest day.
# Run from climate-digest/:  python3 starter/2026-12-11_aqua_bridge_snow_record.py   (needs Earth Engine; ~5 min)
import json, sys, numpy as np, pandas as pd
sys.path.insert(0, "tools"); import ee_auth; ee = ee_auth.init()
units = ee.FeatureCollection(json.load(open("projects/mountain-watch/data/units.geojson")))
aqua = ee.ImageCollection("MODIS/061/MYD10A1").select("NDSI_Snow_Cover")
last = ee.Date(aqua.aggregate_max("system:time_start")).format("MM-dd").getInfo()   # latest Aqua day this season
def season(wy, end_md):                       # share of clear land views that saw snow (NDSI_Snow_Cover >= 10 = NDSI >= 0.1)
    m = aqua.filterDate(f"{wy-1}-10-01", ee.Date(f"{wy-1}-{end_md}").advance(1, "day"))
    snow = m.map(lambda i: i.gte(10).And(i.lte(100))).sum(); ok = m.map(lambda i: i.lte(100)).sum()
    return snow.divide(ok).multiply(100).updateMask(ok.gt(0)).rename(f"wy{wy}")
def pull(end_md, years):
    fc = ee.Image.cat([season(y, end_md) for y in years]).reduceRegions(units, ee.Reducer.mean(), scale=1000, tileScale=8).getInfo()
    return pd.DataFrame([{"unit": f["properties"]["unit"], "water_year": y, "aqua": f["properties"].get(f"wy{y}")} for f in fc["features"] for y in years])
a = pull("12-01", range(2003, 2028))                                                  # same window Terra covered
t = pd.read_csv("projects/mountain-watch/data/snow_to_date_terra_final.csv")[["unit", "water_year", "scf_to_date"]]
d = a.merge(t, on=["unit", "water_year"]).dropna()
rows = []
for u, g in d.groupby("unit"):
    past = g[g.water_year < 2027]; b = np.polyfit(past.aqua, past.scf_to_date, 1)
    rank = lambda s: int((g[s] <= g.loc[g.water_year == 2027, s].values[0]).sum())  # 1 = lowest of 25 winters
    rows.append({"unit": u, "r": past.aqua.corr(past.scf_to_date), "fit_rmse_pp": np.sqrt(np.mean((np.polyval(b, past.aqua) - past.scf_to_date) ** 2)),
                 "rank_terra": rank("scf_to_date"), "rank_aqua": rank("aqua"), "n": len(g)})
print(pd.DataFrame(rows).round(2).to_string(index=False))
now = pull(last, range(2003, 2028)).dropna(); now["z"] = now.groupby("unit").aqua.transform(lambda s: (s - s[:-1].mean()) / s[:-1].std())
print(f"\nAqua only, 1 Oct - {last}:"); print(now[now.water_year == 2027].assign(rank=now.groupby("unit").aqua.rank().loc[now.water_year == 2027]).round(2).to_string(index=False))
