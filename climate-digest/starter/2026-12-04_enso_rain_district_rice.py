# Does ENSO tell you anything about district rice yields that monsoon rain doesn't? India template for Pakistan.
# Data: Zenodo 10.5281/zenodo.24688984 (v2, 30 Nov 2026; DES yields under GODL-India, climate CC-BY) + NOAA CPC ONI.
# Run from the repo root: python3 climate-digest/starter/2026-12-04_enso_rain_district_rice.py   (downloads ~21 MB once)
import io, os, requests, numpy as np, pandas as pd
Z = "https://zenodo.org/api/records/24688984/files/{}/content"; C = os.path.expanduser("~/.cache/india_panel/"); os.makedirs(C, exist_ok=True)
def get(f):
    p = C + f
    if not os.path.exists(p): open(p, "wb").write(requests.get(Z.format(f), timeout=300).content)
    return p
y = pd.read_csv(get("crop_rice_season_year_wide_harmonized.csv"))[["State", "District", "Year", "Kharif_Area", "Kharif_Yield"]].dropna()
y = y[(y.Kharif_Area > 1000) & (y.Kharif_Yield > 0)]                       # drop tiny or empty district-years
cl = pd.read_csv(get("district_climate_data_1997_2022.csv"), usecols=lambda c: c in ("NAME_1", "NAME_2") or c.endswith("Precip_Sum"))
cl = cl.melt(["NAME_1", "NAME_2"], var_name="k", value_name="p"); m = cl.k.str.split("_").str[0].astype(int)
cl["Year"], cl["mon"] = 1997 + m // 12, m % 12 + 1
rain = cl[cl.mon.between(6, 9)].groupby(["NAME_1", "NAME_2", "Year"]).p.sum().rename("jjas").reset_index()
oni = pd.read_csv(io.StringIO(requests.get("https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt", timeout=60).text), sep=r"\s+")
oni = oni[oni.SEAS == "JAS"].rename(columns={"YR": "Year", "ANOM": "oni"})[["Year", "oni"]]
d = y.merge(rain, left_on=["State", "District", "Year"], right_on=["NAME_1", "NAME_2", "Year"]).merge(oni, on="Year")
d = d[d.groupby(["State", "District"]).Year.transform("count") >= 15].copy()
def resid(g, col):                                                        # remove each district's own linear trend
    b = np.polyfit(g.Year, g[col], 1); return g[col] - np.polyval(b, g.Year)
d["ly"] = np.log(d.Kharif_Yield); d["yanom"] = d.groupby(["State", "District"], group_keys=False).apply(lambda g: resid(g, "ly"))
d["rz"] = d.groupby(["State", "District"]).jjas.transform(lambda s: (s - s.mean()) / s.std())
def ols(df, xs):                                                          # slope(s) with year-clustered SEs (26 clusters)
    X = np.c_[np.ones(len(df)), df[xs]]; b = np.linalg.lstsq(X, df.yanom, rcond=None)[0]; e = df.yanom - X @ b
    XtXi = np.linalg.inv(X.T @ X); S = sum(np.outer(X[i].T @ e.values[i], X[i].T @ e.values[i]) for i in [np.where(df.Year.values == t)[0] for t in df.Year.unique()])
    return b[1:], np.sqrt(np.diag(XtXi @ S @ XtXi))[1:]
for xs in (["oni"], ["rz"], ["rz", "oni"]):
    b, se = ols(d, xs); print("yield anomaly ~", " + ".join(xs), ":", ", ".join(f"{x} {100*bb:+.1f}% (se {100*s:.1f})" for x, bb, s in zip(xs, b, se)))
print("corr(JJAS rain z, JAS ONI) across district-years:", round(d[["rz", "oni"]].corr().iloc[0, 1], 2), "| n =", len(d), "districts =", d.groupby(["State", "District"]).ngroups)
st = d.groupby("State").apply(lambda g: pd.Series({"n": len(g), "oni_pct": 100 * np.polyfit(g.oni, g.yanom, 1)[0], "rain_pct": 100 * np.polyfit(g.rz, g.yanom, 1)[0]}))
print(st[st.n > 300].round(1).sort_values("oni_pct").to_string())
