"""The second test, see PLAN_2.md. python3 size_rule.py <cache folder>  (days/ from fetch_nasa.py with July to September 2021 to 2026, grid.npz from usual_water.py)
Writes data/district_days.csv (one row per district and day) and out/size_rule.json, out/district_peaks.csv. About 2 minutes the first time."""
import concurrent.futures as cf, csv, datetime as dt, json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); W = sys.argv[1]; DAYS = HERE + "/data/district_days.csv"; YEARS = range(2021, 2027); PAST = range(2021, 2026)
g = dict(np.load(W + "/grid.npz")); dist = g["district"].ravel(); names = json.load(open(HERE + "/data/districts.json")); N = len(names) + 1
km2 = (np.repeat(((0.0025 * 111.32) ** 2 * np.cos(np.radians(34.0 - 0.0025 * (np.arange(4200) + 0.5))))[:, None], 3600, 1)).ravel().astype(np.float32); area = np.bincount(dist, km2, N)

def day(d):
    f = f"{W}/days/modis_{d}.npz"
    if not os.path.exists(f): return None
    c = np.load(f)["c"].ravel(); wet = (c == 3) | (c == 2); rare = (g[f"w{d.month}"].ravel() & 31) <= 3
    return [(d, i, round(float(a), 3), round(float(b), 2), round(float(e), 2)) for i, (a, b, e) in enumerate(zip(np.bincount(dist[c != 255], km2[c != 255], N) / np.maximum(area, 1), np.bincount(dist[wet], km2[wet], N), np.bincount(dist[wet & rare], km2[wet & rare], N))) if i]

def province():
    sys.path.insert(0, os.path.join(HERE, "../../tools")); import ee_auth; ee = ee_auth.init(); G = "WM/geoLab/geoBoundaries/600/"
    a1 = ee.FeatureCollection(G + "ADM1").filter(ee.Filter.eq("shapeGroup", "PAK")); fc = ee.FeatureCollection(G + "ADM2").filter(ee.Filter.eq("shapeGroup", "PAK")).sort("shapeID")
    r = fc.map(lambda f: ee.Feature(None, {"n": f.get("shapeName"), "p": a1.filterBounds(f.geometry().centroid(100)).first().get("shapeName")})).getInfo()["features"]; out = [x["properties"]["p"] for x in r]
    assert [x["properties"]["n"] for x in r] == names; return out

if __name__ == "__main__":
    if not os.path.exists(DAYS):
        ds = [dt.date(y, 7, 1) + dt.timedelta(n) for y in YEARS for n in range(92)]
        with cf.ProcessPoolExecutor(3) as ex, open(DAYS, "w", newline="") as f:
            o = csv.writer(f); o.writerow(["day", "district", "clear_share", "marked_km2", "marked_rare_km2"]); [o.writerows([(a, names[i - 1], *r) for a, i, *r in x]) for x in ex.map(day, ds, chunksize=8) if x]
    P = HERE + "/data/provinces.json"
    if not os.path.exists(P): json.dump(province(), open(P, "w"))
    d = pd.read_csv(DAYS, parse_dates=["day"]); d["year"] = d.day.dt.year; seen = d[d.clear_share >= .3]; idx = pd.MultiIndex.from_product([names, YEARS], names=["district", "year"])
    k = seen.groupby(["district", "year"]).agg(peak=("marked_km2", "max"), masked=("marked_rare_km2", "max"), days=("day", "size")).reindex(idx).fillna(0).reset_index()
    k["province"] = k.district.map(dict(zip(names, json.load(open(P))))); k["land"] = k.district.map(dict(zip(names, area[1:]))); k = k[k.land > 50]; w = k.pivot(index="district", columns="year", values="peak")
    k["before"] = [w.loc[a, [x for x in PAST if x != y]].max() for a, y in zip(k.district, k.year)]
    k["A"] = k.peak / k.land; k["B"] = k.masked / k.land; k["C"] = (k.peak >= 2 * k.before) & (k.A >= .005); k.round(4).to_csv(HERE + "/out/district_peaks.csv", index=False)
    loss = pd.read_csv(HERE + "/../flood-triggers/out/panel_houses_damaged.csv"); FOUR = ["Punjab", "Sindh", "Balochistan", "Khyber Pakhtunkhwa"]; print(sorted(set(k.province)))
    k["prov"] = k.province.replace({"KPK": "Khyber Pakhtunkhwa", "Khyber-Pakhtunkhwa": "Khyber Pakhtunkhwa", "Federally Administered Tribal Areas": "Khyber Pakhtunkhwa", "FATA": "Khyber Pakhtunkhwa"}); j = k[k.prov.isin(FOUR) & k.year.isin(PAST)].copy(); n = int(j.C.sum())
    for r in "AB": j["pass_" + r] = j[r] >= np.sort(j[r])[-n]
    j["pass_C"] = j.C; t = j.groupby(["prov", "year"]).apply(lambda q: pd.Series({"A": q.peak.sum() / q.land.sum(), "B": q.masked.sum() / q.land.sum(), "C": q.peak[q.C].sum() / q.land.sum(), **{f"n_{r}": int(q["pass_" + r].sum()) for r in "ABC"}}), include_groups=False).reset_index()
    t = t.merge(loss.rename(columns={"province": "prov"})[["prov", "year", "loss", "loss_rate"]]); assert len(t) == 20, len(t); calm = t.nsmallest(10, "loss")
    res = {"districts": int(k.district.nunique()), "district_years_that_pass": n, "rank_agreement": {r: round(float(t[r].corr(t.loss, method="spearman")), 2) for r in "ABC"}, "rank_agreement_with_damage_per_person": {r: round(float(t[r].corr(t.loss_rate, method="spearman")), 2) for r in "ABC"}, "needless_alarms_in_ten_calm_province_years": {r: int(calm["n_" + r].sum()) for r in "ABC"}, "share_of_alarms_in_the_ten_worst": {r: round(1 - int(calm["n_" + r].sum()) / max(1, int(t["n_" + r].sum())), 2) for r in "ABC"}, "july_2026_four_rice_districts": {a: bool(b) for a, b in k[(k.year == 2026) & k.district.isin(["Sheikhpura", "Gujranwala", "Sialkot", "Narowal"])][["district", "C"]].values}}
    json.dump(res, open(HERE + "/out/size_rule.json", "w"), indent=1); print(json.dumps(res, indent=1)); print(t.round(4).to_string()); print(k[k.C].sort_values(["year", "province"])[["year", "province", "district", "peak", "before", "A"]].round(3).to_string())
