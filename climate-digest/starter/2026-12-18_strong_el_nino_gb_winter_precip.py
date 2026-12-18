# Do strong El Niño winters bring more precipitation to Gilgit-Baltistan and Chitral? 76 winters of ERA5-Land, 1950-51 to 2025-26.
# Pulls monthly ERA5-Land precipitation and snowfall over the Mountain Watch units from Earth Engine, sums Nov-Mar,
# and compares with the CPC Oceanic Nino Index (Nov-Jan). Anomalies only: ERA5-Land's absolute amounts over the Karakoram are biased.
# Run from climate-digest/:  python3 starter/2026-12-18_strong_el_nino_gb_winter_precip.py   (needs Earth Engine; ~2 min)
import io, json, sys, numpy as np, pandas as pd, requests
sys.path.insert(0, "tools"); import ee_auth; ee = ee_auth.init()
units = ee.FeatureCollection(json.load(open("projects/mountain-watch/data/units.geojson"))) \
          .filter(ee.Filter.inList("unit", ["Gilgit-Baltistan", "Chitral"]))
ic = ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR").filterDate("1950-11-01", "2026-04-01") \
       .filter(ee.Filter.calendarRange(11, 3, "month")).select(["total_precipitation_sum", "snowfall_sum"])
fc = ic.map(lambda img: img.reduceRegions(units, ee.Reducer.mean(), 11132)
            .map(lambda f: ee.Feature(None, {"unit": f.get("unit"), "date": img.date().format("YYYY-MM"),
                                            "p": f.get("total_precipitation_sum"), "sf": f.get("snowfall_sum")}))).flatten()
m = pd.DataFrame([f["properties"] for f in fc.getInfo()["features"]])
m["date"] = pd.to_datetime(m.date); m["wy"] = m.date.dt.year + (m.date.dt.month >= 11)      # winter Nov 1950-Mar 1951 -> 1951
w = m.groupby(["unit", "wy"])[["p", "sf"]].sum().mul(1000).reset_index()                    # m -> mm
w = w[w.groupby(["unit", "wy"]).p.transform("size") > 0]
oni = pd.read_csv(io.StringIO(requests.get("https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt", timeout=60).text), sep=r"\s+")
ndj = oni[oni.SEAS == "NDJ"].assign(wy=lambda d: d.YR + 1)[["wy", "ANOM"]].rename(columns={"ANOM": "oni_ndj"})
w = w.merge(ndj, on="wy").query("wy <= 2026")
for u, g in w.groupby("unit"):
    g = g.copy(); g["p_pct"] = 100 * (g.p / g.p.mean() - 1); g["sf_pct"] = 100 * (g.sf / g.sf.mean() - 1)
    strong = g[g.oni_ndj >= 1.5]; slope = np.polyfit(g.oni_ndj, g.p_pct, 1)[0]
    print(f"\n{u}: {len(g)} winters {g.wy.min()-1}-{g.wy.max()}; r(ONI, Nov-Mar precip) = {g.oni_ndj.corr(g.p):.2f}"
          f" (1979+: {g[g.wy >= 1980].oni_ndj.corr(g[g.wy >= 1980].p):.2f}); slope {slope:+.1f}% per °C")
    print(f"  strong El Niño winters (NDJ ONI >= 1.5): {len(strong)}, wetter than the median in "
          f"{(strong.p > g.p.median()).sum()}; mean precip {strong.p_pct.mean():+.0f}%, snowfall {strong.sf_pct.mean():+.0f}%")
    print(strong[["wy", "oni_ndj", "p_pct", "sf_pct"]].round(1).to_string(index=False))
