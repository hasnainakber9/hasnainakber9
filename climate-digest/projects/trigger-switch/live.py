"""Two drought programmes that run today, replayed on both rain versions, and a second kind of trigger tested everywhere.

1. Mauritania, UN plan for drought (OCHA and CERF, 17 April 2026, valid for 2026 and 2027, USD 2.5 million): pays when
   the country's average rain since 1 July is below a fixed number of millimetres on one of five dates.
   https://www.unocha.org/publications/report/mauritania/mauritania-anticipatory-action-framework-drought-2026
2. Malawi, scalable social cash transfer (Government of Malawi and World Bank, handbook of November 2024), full season
   index: pays in a district when any 30 days between 1 November and 10 April bring less than a set share of the average.
   https://www.financialprotectionforum.org/sites/default/files/2025-11/Social%20Support%20for%20Resilient%20Livelihoods_12Nov_FINAL.pdf
3. "Driest month" test for all districts: the Malawi kind of trigger with monthly rain. Rules set before the first look:
   main season, months with 30 mm or more in an average year, at least two such months, once in 5 seasons.

`python3 live.py get` reads the rain for 1 and 2 from Earth Engine into $TRIGGER_RAW (about 20 seconds).
`python3 live.py` writes data/live.json, data/live_*.csv and the small file for the page.
"""
import csv
import json
import os
import sys
import time

import numpy as np

import switch as sw

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ.get("TRIGGER_RAW", os.path.join(HERE, "raw"))
DATA = os.path.join(HERE, "data")
ASSET = {"v2": "UCSB-CHG/CHIRPS/PENTAD", "v3": "UCSB-CHC/CHIRPS/V3/PENTAD"}
MRT_DATES = ("20 July", "31 July", "10 August", "20 August", "31 August")
MRT_LIMITS = (6.6, 13.6, 22.6, 31.9, 41.7)
MRT_UN_YEARS = (2002, 2011, 2014, 2017, 2019)     # the UN's own table for 2001 to 2025
MWI_ENDS = ("30 Nov", "10 Dec", "20 Dec", "31 Dec", "10 Jan", "20 Jan", "31 Jan", "10 Feb", "20 Feb", "28 Feb", "10 Mar", "20 Mar", "31 Mar", "10 Apr")
MWI_LIMITS = {"Blantyre": 25, "Ntcheu": 10, "Thyolo": 25, "Chiradzulu": 25, "Nkhotakota": 35, "Karonga": 25, "Mwanza": 35, "Nsanje": 20}
MWI_AVERAGES = {     # Annex C of the handbook: average mm in the 30 days that end on each date
    "Blantyre": (77, 98, 128, 161, 202, 238, 255, 244, 212, 172, 153, 132, 123, 102), "Ntcheu": (65, 95, 138, 183, 233, 267, 301, 289, 267, 214, 193, 157, 136, 103),
    "Thyolo": (88, 115, 154, 202, 247, 281, 287, 276, 244, 204, 187, 171, 170, 160), "Chiradzulu": (78, 102, 134, 173, 215, 251, 267, 257, 230, 190, 170, 148, 141, 121),
    "Nkhotakota": (51, 86, 151, 212, 268, 296, 313, 316, 305, 273, 276, 259, 261, 239), "Karonga": (45, 75, 125, 179, 210, 224, 225, 225, 217, 191, 221, 238, 276, 305),
    "Mwanza": (83, 109, 147, 187, 226, 256, 276, 270, 249, 205, 184, 150, 134, 109), "Nsanje": (68, 95, 135, 178, 216, 243, 250, 240, 215, 177, 153, 119, 105, 88)}


# ---------------------------------------------------------------- the two rules, as pure functions
def cumulative(pentads):
    """12 five-day sums from 1 July to 31 August -> rain since 1 July on the five dates of the plan."""
    return np.cumsum(np.asarray(pentads, float), axis=-1)[..., [3, 5, 7, 9, 11]]


def mauritania_fires(pentads, limits=MRT_LIMITS):
    """True on each of the five dates where the rain so far is below the limit."""
    return cumulative(pentads) < np.asarray(limits)


def thirty_days(pentads):
    """32 five-day sums from 1 November to 10 April -> 14 sums of three ten-day periods in a row."""
    ten = np.asarray(pentads, float).reshape(*np.shape(pentads)[:-1], -1, 2).sum(-1)
    return ten[..., :-2] + ten[..., 1:-1] + ten[..., 2:]


def driest_share(windows, averages):
    """The driest 30 days as percent of the average for the same 30 days."""
    return 100 * (windows / np.asarray(averages, float)).min(axis=-1)


# ---------------------------------------------------------------- rain from Earth Engine
def get():
    sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
    import ee_auth
    from concurrent.futures import ThreadPoolExecutor
    ee = ee_auth.init()
    geo = "WM/geoLab/geoBoundaries/600/"
    mrt = ee.FeatureCollection(geo + "ADM0").filter(ee.Filter.eq("shapeGroup", "MRT"))
    mwi = ee.FeatureCollection(geo + "ADM2").filter(ee.Filter.eq("shapeGroup", "MWI")).filter(ee.Filter.inList("shapeName", list(MWI_LIMITS)))

    def one(job):
        area, v, y = job
        a, b = (f"{y}-07-01", f"{y}-09-01") if area == "mrt" else (f"{y}-11-01", f"{y + 1}-04-11")
        col = ee.ImageCollection(ASSET[v]).filterDate(a, b).select("precipitation").sort("system:time_start")
        n = 12 if area == "mrt" else 32
        for k in range(5):
            try:
                if col.size().getInfo() != n:
                    raise ValueError(f"{job}: not {n} periods")
                r = col.toBands().rename([f"p{i:02d}" for i in range(n)]).reduceRegions(mrt if area == "mrt" else mwi, ee.Reducer.mean(), 5566).map(lambda f: f.setGeometry(None)).getInfo()["features"]
                return area, v, y, {f["properties"]["shapeName"]: [f["properties"][f"p{i:02d}"] for i in range(n)] for f in r}
            except ee.EEException:
                time.sleep(2 * (k + 1))
        raise RuntimeError(f"no answer for {job}")

    jobs = [("mrt", v, y) for v in ASSET for y in range(1981, 2027)] + [("mwi", v, y) for v in ASSET for y in range(1981, 2026)]
    with ThreadPoolExecutor(8) as ex:
        out = list(ex.map(one, jobs))
    os.makedirs(RAW, exist_ok=True)
    json.dump(out, open(os.path.join(RAW, "_live.json"), "w"))
    print(len(out), "seasons saved")


# ---------------------------------------------------------------- the replays
def load():
    out = {"mrt": {"v2": {}, "v3": {}}, "mwi": {"v2": {}, "v3": {}}}
    for area, v, y, x in json.load(open(os.path.join(RAW, "_live.json"))):
        for name, p in x.items():
            out[area][v].setdefault(name, {})[y] = p
    return out


def mauritania(rain):
    years = list(range(2001, 2027))
    p = {v: np.array([next(iter(rain[v].values()))[y] for y in years]) for v in ASSET}
    fires = {v: mauritania_fires(p[v]) for v in ASSET}
    base = np.array(years) <= 2025
    rank = fires["v2"][base].sum(axis=0)                       # how many of the 25 years were below each limit on version 2
    s = np.sort(cumulative(p["v3"])[base], axis=0)
    new = [round(float(s[k - 1, i] + s[k, i]) / 2, 1) for i, k in enumerate(rank)]
    hit = lambda f: [y for y, x in zip(years, f.any(axis=1)) if x]
    return dict(dates=MRT_DATES, limits=MRT_LIMITS, un_years=MRT_UN_YEARS, years_v2=hit(fires["v2"]), years_v3=hit(fires["v3"]), below_v2=[int(k) for k in rank], new_limits=new,
                years_v3_new_limits=hit(mauritania_fires(p["v3"], new)), first_date_2026={v: MRT_DATES[int(np.argmax(fires[v][-1]))] if fires[v][-1].any() else None for v in ASSET},
                totals={v: {y: [round(float(q), 1) for q in cumulative(p[v][i])] for i, y in enumerate(years)} for v in ASSET})


def malawi(rain):
    years = np.arange(1981, 2026)
    ref = (years >= 1992) & (years <= 2021)
    w = {v: {d: np.array([thirty_days(rain[v][d][y]) for y in years]) for d in MWI_LIMITS} for v in ASSET}
    gap = lambda v, t: float(np.mean([np.mean(np.abs(w[v][d][t].mean(0) / np.array(MWI_AVERAGES[d]) - 1)) for d in MWI_LIMITS]) * 100)
    spans = [(a, b) for a in range(1981, 2003) for b in range(a + 14, 2025)]
    best = {v: min((gap(v, (years >= a) & (years <= b)), a, b) for a, b in spans) for v in ASSET}
    out = []
    for d, lim in MWI_LIMITS.items():
        own = w["v3"][d][ref].mean(0)
        i2, i3, i3own = driest_share(w["v2"][d], MWI_AVERAGES[d]), driest_share(w["v3"][d], MWI_AVERAGES[d]), driest_share(w["v3"][d], own)
        k = int((i2 < lim).sum())
        s = np.sort(i3)
        out.append(dict(district=d, limit=lim, seasons=len(years), pays_v2=k, pays_v3=int((i3 < lim).sum()), pays_v3_own=int((i3own < lim).sum()), new_limit=round(float(s[k - 1] + s[k]) / 2, 1) if k else round(float(s[0]) - .1, 1),
                        years_v2=[int(y) for y in years[i2 < lim]], years_v3=[int(y) for y in years[i3 < lim]], index_v2={int(y): round(float(x), 1) for y, x in zip(years, i2)}, index_v3={int(y): round(float(x), 1) for y, x in zip(years, i3)}))
    return dict(districts=out, averages_match={v: dict(gap_pct=round(best[v][0], 1), from_year=best[v][1], to_year=best[v][2]) for v in ASSET},
                pays_v2=sum(r["pays_v2"] for r in out), pays_v3=sum(r["pays_v3"] for r in out), pays_v3_own=sum(r["pays_v3_own"] for r in out), district_seasons=len(years) * len(out))


def driest_month_everywhere():
    """The same kind of trigger with monthly rain in all test districts."""
    import analyse as an
    st, tot = an.storms(), {"old averages": [0, 0, 0, 0], "own averages": [0, 0, 0, 0]}
    for c in an.countries():
        z = an.load(c)
        first, length = sw.parse_season(c["season1"])
        months = [(first - 1 + j) % 12 + 1 for j in range(length)]
        start = an.CLEAN_FROM if an.flagged(st[c["iso3"]]) else 1981
        per = {}
        for v in ASSET:
            col = []
            for j in range(length):
                years, x = sw.season_totals(z[v], z["months"], months[j], 1)
                shift = 1 if first - 1 + j >= 12 else 0        # months after New Year belong to the season that began the year before
                want = np.arange(start, an.LAST + 1) + shift
                col.append(x[:, np.searchsorted(years, want)])
            per[v] = np.stack(col, 2)                           # area, season, month
        m2, m3 = per["v2"].mean(1, keepdims=True), per["v3"].mean(1, keepdims=True)
        use = (m2 >= 30)[:, 0]
        ok = (use.sum(1) >= 2) & np.isfinite(per["v2"]).all((1, 2)) & np.isfinite(per["v3"]).all((1, 2))
        share = lambda x, m: np.where(use[:, None], x / np.maximum(m, 1e-9), np.inf)[ok].min(2)
        if not ok.any():
            continue
        a = share(per["v2"], m2)
        for name, b in (("old averages", share(per["v3"], m2)), ("own averages", share(per["v3"], m3))):
            r = sw.compare(a, b, an.N)
            t = tot[name]
            for i, q in enumerate((len(a), int((r["ratio"] <= 2 / 3).sum()), int((r["ratio"] >= 1.5).sum()), int((r["fires"] == 0).sum()))):
                t[i] += q
    return {k: dict(areas=n, too_rarely=round(r / n, 4), too_often=round(o / n, 4), never=round(z / n, 4)) for k, (n, r, o, z) in tot.items()}


def main():
    rain = load()
    out = dict(mauritania=mauritania(rain["mrt"]), malawi=malawi(rain["mwi"]), driest_month=driest_month_everywhere())
    json.dump(out, open(os.path.join(DATA, "live.json"), "w"), indent=1, ensure_ascii=False)
    with open(os.path.join(DATA, "live_mauritania.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["year"] + [f"{v} mm by {d}" for v in ASSET for d in MRT_DATES] + ["fires_v2", "fires_v3"])
        m = out["mauritania"]
        for y in m["totals"]["v2"]:
            w.writerow([y] + m["totals"]["v2"][y] + m["totals"]["v3"][y] + [y in m["years_v2"], y in m["years_v3"]])
    with open(os.path.join(DATA, "live_malawi.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("district season_start limit_pct driest_30_days_pct_v2 driest_30_days_pct_v3 pays_v2 pays_v3".split())
        for r in out["malawi"]["districts"]:
            for y in r["index_v2"]:
                w.writerow([r["district"], y, r["limit"], r["index_v2"][y], r["index_v3"][y], y in r["years_v2"], y in r["years_v3"]])
    m, w = out["mauritania"], out["malawi"]
    page = dict(mauritania=dict(years=list(m["totals"]["v2"]), years_v2=m["years_v2"], years_v3=m["years_v3"]),
                malawi=[dict(n=r["district"], l=r["limit"], a=r["index_v2"][2023], b=r["index_v3"][2023]) for r in sorted(w["districts"], key=lambda r: r["index_v3"][2023] - r["limit"])])
    json.dump(page, open(os.path.join(HERE, "page", "data", "live.json"), "w"), separators=(",", ":"))
    print("Mauritania v2", m["years_v2"], "\n           v3", m["years_v3"], "\n   new limits", m["new_limits"], m["years_v3_new_limits"], m["first_date_2026"])
    print("Malawi", w["pays_v2"], w["pays_v3"], w["pays_v3_own"], "of", w["district_seasons"], w["averages_match"])
    for r in w["districts"]:
        print(f"  {r['district']:11} limit {r['limit']} | v2 {r['pays_v2']} v3 {r['pays_v3']} own {r['pays_v3_own']} | new limit {r['new_limit']} | 2023/24: {r['index_v2'][2023]} -> {r['index_v3'][2023]}")
    print("driest month everywhere", json.dumps(out["driest_month"], indent=1))


if __name__ == "__main__":
    get() if sys.argv[1:] == ["get"] else main()
