"""Exploration AFTER the planned test (size_rule.py), so nothing here counts as proof. python3 explore_size.py  -> out/explore_size.json"""
import json, os, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); d = pd.read_csv(HERE + "/data/district_days.csv", parse_dates=["day"]); k = pd.read_csv(HERE + "/out/district_peaks.csv"); loss = pd.read_csv(HERE + "/../flood-triggers/out/panel_houses_damaged.csv").rename(columns={"province": "prov"})
d["year"], d["month"] = d.day.dt.year, d.day.dt.month; land = k.drop_duplicates("district").set_index("district").land; prov = k.drop_duplicates("district").set_index("district").province; FOUR = ["Punjab", "Sindh", "Balochistan", "Khyber Pakhtunkhwa"]; s = d[(d.clear_share >= .3) & d.district.isin(land.index)]
def score(t): t = t.reset_index().rename(columns={"province": "prov"}).merge(loss[["prov", "year", "loss"]]); return round(float(t.v.corr(t.loss, method="spearman")), 2), len(t)
def total(x): x = x[x.prov.isin(FOUR) & x.year.between(2021, 2025)]; return (x.groupby(["prov", "year"]).v.sum() / x.groupby(["prov", "year"]).land.sum()).rename("v")
out = {}
# 1. other versions of the size rule: area above the usual (median or largest of the other years), no cut at all
w = k.pivot(index="district", columns="year", values="peak"); past = [2021, 2022, 2023, 2024, 2025]
for name, f in (("area above the median of the other years", np.median), ("area above the largest of the other years", np.max)):
    x = k.copy(); x["v"] = [max(0, p - f([w.loc[a, z] for z in past if z != y])) for a, y, p in zip(x.district, x.year, x.peak)]; x["prov"] = x.province; out[name] = score(total(x))[0]
x = k.copy(); x["prov"] = x.province; x["v"] = x.masked; out["the mask (rule B)"] = score(total(x))[0]; x["v"] = x.peak; out["plain size (rule A)"] = score(total(x))[0]
b = k.pivot(index="district", columns="year", values="masked"); x["v"] = [max(0, p - np.median([b.loc[a, z] for z in past if z != y])) for a, y, p in zip(x.district, x.year, x.masked)]; out["mask, then area above the median of the other years"] = score(total(x))[0]
# 2. rice districts only, July only: does July 2026 stand out from five earlier Julys, with and without the mask?
rice = ["Sheikhpura", "Gujranwala", "Sialkot", "Narowal"]; j = s[(s.month == 7) & s.district.isin(rice)].groupby("year")[["marked_km2", "marked_rare_km2"]]; q = s[(s.month == 7) & s.district.isin(rice)].groupby(["year", "day"])[["marked_km2", "marked_rare_km2"]].sum().groupby("year").max(); out["four rice districts, largest July day, km2"] = {int(y): [round(float(a)), round(float(c))] for y, a, c in q.itertuples()}
q = s[s.district.isin(rice)].groupby(["year", "day"])[["marked_km2"]].sum().reset_index(); q["m"] = q.day.dt.month; out["the same by month"] = {int(m): {int(y): round(float(v)) for y, v in z.groupby("year").marked_km2.max().items()} for m, z in q.groupby("m")}
# 3. how uncertain is the ranking of the three rules? redraw provinces-years 2,000 times
t = {r: total(x.assign(v=k.masked if r == "B" else k.peak if r == "A" else k.peak * k.C)) for r in "ABC"}; m = pd.DataFrame(t).reset_index().merge(loss[["prov", "year", "loss"]]); g = np.random.default_rng(1); z = []
for _ in range(2000): h = m.iloc[g.integers(0, 20, 20)]; z.append([h[r].corr(h.loss, method="spearman") for r in "ABC"])
z = np.array(z); out["share of redraws in which B beats C"] = round(float(np.mean(z[:, 1] > z[:, 2])), 2); out["share of redraws in which B beats A"] = round(float(np.mean(z[:, 1] > z[:, 0])), 2); out["95% range"] = {r: np.round(np.nanpercentile(z[:, i], [2.5, 97.5]), 2).tolist() for i, r in enumerate("ABC")}
json.dump(out, open(HERE + "/out/explore_size.json", "w"), indent=1); print(json.dumps(out, indent=1))
