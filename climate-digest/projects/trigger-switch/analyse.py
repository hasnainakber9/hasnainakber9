"""What happens to an old drought trigger, country by country and district by district. Reads raw/, writes data/.

Rules, set on 27 December 2026 before the first look at any threshold result:
- A trigger fires once in 5 seasons: the driest fifth of the seasons on record. "Planned" is how often that level
  fired on version 2 (one more when two seasons tie at the level).
- Seasons per country are in countries.csv. Districts with under 50 mm in an average season are left out.
- Monthly rain is rounded to whole millimetres, so that the web page gives exactly the same numbers.
- All seasons from 1981 on, except in countries where version 3 shows false storms before July 1998. There: from 1999 on.
- "False storms" flag: before July 1998 version 3 alone shows heavy rain on at least 0.05% of the land and months,
  and at least 3 times as often as since then (false_storms.py). This one rule was set after seeing the storm counts,
  but before any threshold result.
- "Fires too often" means at least 1.5 times as often as planned. "Too rarely" means two thirds as often or less.
"""
import csv
import json
import os

import numpy as np

import switch as sw

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ.get("TRIGGER_RAW", os.path.join(HERE, "raw"))
DATA = os.path.join(HERE, "data")
LAST, N, CLEAN_FROM = 2025, 5, 1999


def countries():
    return list(csv.DictReader(open(os.path.join(HERE, "countries.csv"), encoding="utf-8")))


def load(c):
    z = np.load(os.path.join(RAW, f"{c['iso3']}_{c['level']}.npz"))
    return dict(ids=z["ids"], names=z["names"], months=z["months"], v2=np.rint(z["v2"].astype(float)), v3=np.rint(z["v3"].astype(float)), e5=z["e5"].astype(float))


def storms():
    z = np.load(os.path.join(RAW, "_storms.npz"))
    shape = tuple(z["shape"])
    n = int(np.prod(shape))
    v3, v2 = (np.unpackbits(z[k])[:n].reshape(shape).astype(bool) for k in ("v3", "v2"))
    lat = 49.875 - .25 * np.arange(shape[1])
    km2 = np.broadcast_to(((111.32 * .25) ** 2 * np.cos(np.radians(lat)))[:, None], shape[1:])
    pre = np.arange(shape[0]) < 210                       # January 1981 to June 1998
    out = {}
    for i, c in enumerate(z["codes"], 1):
        m = z["land"] == i
        if m.any():
            a = km2[m]
            rate = lambda x, t: float(100 * (x[t][:, m] * a).sum() / a.sum() / t.sum())
            out[str(c)] = dict(points=int(m.sum()), v3_before=rate(v3, pre), v3_since=rate(v3, ~pre), v2_before=rate(v2, pre), v2_since=rate(v2, ~pre),
                               big_months_before=int(((v3[:, m] * a).sum(1)[pre] > .02 * a.sum()).sum()), big_months_since=int(((v3[:, m] * a).sum(1)[~pre] > .02 * a.sum()).sum()))
    return out


def flagged(s):
    return s["v3_before"] >= .05 and s["v3_before"] >= 3 * s["v3_since"]


def sensitivity(st):
    """The same test with other settings, main season of each country."""
    out = {}
    for name, n, start, own_mean in (("once in 3", 3, None, False), ("once in 5", 5, None, False), ("once in 10", 10, None, False), ("once in 5, from 1999 everywhere", 5, 1999, False),
                                     ("once in 5, from 1981 everywhere", 5, 1981, False), ("once in 5, level in percent of each version's own mean", 5, None, True)):
        rare = often = never = total = 0
        for c in countries():
            z = load(c)
            first, length = sw.parse_season(c["season1"])
            years, old = sw.season_totals(z["v2"], z["months"], first, length)
            _, new = sw.season_totals(z["v3"], z["months"], first, length)
            t = (years >= (start or (CLEAN_FROM if flagged(st[c["iso3"]]) else 1981))) & (years <= LAST)
            a, b = old[:, t], new[:, t]
            if own_mean:
                b = b * (a.mean(1) / np.maximum(b.mean(1), 1e-9))[:, None]
            r = sw.compare(a, b, n)
            u = r["usable"]
            total += int(u.sum())
            rare += int((r["ratio"][u] <= 2 / 3).sum())
            often += int((r["ratio"][u] >= 1.5).sum())
            never += int((r["fires"][u] == 0).sum())
        out[name] = dict(areas=total, too_rarely=round(rare / total, 4), too_often=round(often / total, 4), never=round(never / total, 4))
    return out


def main():
    st = storms()
    os.makedirs(DATA, exist_ok=True)
    rows, table = [], []
    for c in countries():
        z = load(c)
        start = CLEAN_FROM if flagged(st[c["iso3"]]) else 1981
        for season in filter(None, (c["season1"], c["season2"])):
            first, length = sw.parse_season(season)
            years, old = sw.season_totals(z["v2"], z["months"], first, length)
            _, new = sw.season_totals(z["v3"], z["months"], first, length)
            _, era = sw.season_totals(z["e5"], z["months"], first, length)
            t = (years >= start) & (years <= LAST)
            r = sw.compare(old[:, t], new[:, t], N)
            u = r["usable"]
            if u.sum() == 0:
                continue
            e = np.isfinite(era[:, t]).all(axis=1) & u
            closer = sw.rank_corr(new[e][:, t], era[e][:, t]) > sw.rank_corr(old[e][:, t], era[e][:, t])
            lo, hi = sw.threshold_range(new[:, t], r["planned"], 400)
            q = lambda x, p=50: float(np.percentile(x[u], p))
            rows.append(dict(iso3=c["iso3"], country=c["country"], region=c["region"], season=season, from_year=start, seasons=r["seasons"], planned=r["k"], areas=int(u.sum()), too_dry=int((~u).sum()),
                             fires_median=q(r["fires"]), fires_p10=q(r["fires"], 10), fires_p90=q(r["fires"], 90), too_often=float((r["ratio"][u] >= 1.5).mean()), too_rarely=float((r["ratio"][u] <= 2 / 3).mean()),
                             never=float((r["fires"][u] == 0).mean()), same=float(r["same"][u].mean()), wetter=q(100 * r["wetter"]), closer_to_era5=float(closer.mean()) if e.any() else None, false_storms=flagged(st[c["iso3"]])))
            for i in np.flatnonzero(u):
                table.append([c["iso3"], c["country"], str(z["names"][i]), season, start, r["seasons"], int(r["planned"][i]), int(r["fires"][i]), round(float(r["old_threshold"][i])), round(float(r["new_threshold"][i])),
                              round(float(lo[i])), round(float(hi[i])), round(100 * float(r["wetter"][i])), round(float(r["same"][i]), 2)])
    with open(os.path.join(DATA, "countries.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()} for r in rows)
    with open(os.path.join(DATA, "districts.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow("iso3 country district season from_year seasons planned_fires fires_with_v3 old_threshold_mm new_threshold_mm new_threshold_low new_threshold_high v3_wetter_pct same_dry_seasons".split())
        w.writerows(table)
    keep = {r["iso3"] for r in rows}
    with open(os.path.join(DATA, "false_storms.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("iso3 points v3_only_before_pct v3_only_since_pct v2_only_before_pct v2_only_since_pct months_over_2pct_before months_over_2pct_since flagged".split())
        for k, s in sorted(st.items(), key=lambda kv: -kv[1]["v3_before"]):
            if s["points"] >= 20:
                w.writerow([k, s["points"]] + [round(s[x], 3) for x in ("v3_before", "v3_since", "v2_before", "v2_since")] + [s["big_months_before"], s["big_months_since"], flagged(s)])
    first = [r for r in rows if r["season"] == next(c["season1"] for c in countries() if c["iso3"] == r["iso3"])]
    n = sum(r["areas"] for r in first)
    tot = dict(countries=len(first), areas=n, too_often=sum(r["too_often"] * r["areas"] for r in first) / n, too_rarely=sum(r["too_rarely"] * r["areas"] for r in first) / n, never=sum(r["never"] * r["areas"] for r in first) / n,
               same=sum(r["same"] * r["areas"] for r in first) / n, countries_with_false_storms=[r["country"] for r in first if r["false_storms"]])
    tot["other_settings"] = sensitivity(st)
    json.dump({"all": tot, "last_month": [int(x) for x in z["months"][-1]]}, open(os.path.join(DATA, "summary.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(tot, indent=1, ensure_ascii=False))
    print("country season from n k | fires p10 med p90 | too often, too rarely, never | same dry seasons | v3 wetter % | closer to ERA5")
    for r in sorted(rows, key=lambda r: -r["too_often"] - r["too_rarely"]):
        print(f"{r['country'][:22]:22} {r['season']:>5} {r['from_year']} {r['areas']:>3} {r['planned']:>2} | {r['fires_p10']:>4.0f} {r['fires_median']:>4.0f} {r['fires_p90']:>4.0f} | {100 * r['too_often']:>3.0f}% {100 * r['too_rarely']:>3.0f}% {100 * r['never']:>3.0f}% | {100 * r['same']:>3.0f}% | {r['wetter']:>+5.0f} | {100 * (r['closer_to_era5'] or 0):>3.0f}% {'FALSE STORMS' if r['false_storms'] else ''}")


if __name__ == "__main__":
    main()
