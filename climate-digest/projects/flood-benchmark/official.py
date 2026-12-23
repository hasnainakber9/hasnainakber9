"""Amendment 1: the official Copernicus flood map against the damage records. Run after analyse.py."""
from pathlib import Path

import numpy as np
import pandas as pd
from analyse import OUT, boot, found, load, rho
from scipy.stats import spearmanr


def main():
    ev, d = load()
    ok = pd.read_csv(OUT / "events.csv").query("seen").set_index("event")
    g = pd.concat([pd.read_csv(f, dtype={"area": str}).assign(event=f.stem) for f in sorted(Path("data/gfm").glob("*.csv"))])
    d = d[d.event.isin(ok.index) & d.seen].merge(g, on=["event", "area"], how="inner")
    d["gfm_share"] = d.gfm_share.where(d.gfm_seen > 0)
    d["n_gfm"] = d.gfm_share.fillna(0) * d["pop"]
    rows = []
    for e, x in d.groupby("event"):
        s = x[x.gfm_share.notna()]
        k = x[x.blind_share.notna()]
        r = dict(event=e, storm=x.storm.iloc[0], country=x.country.iloc[0], areas=len(x), observed=len(s), masked=len(k), homes=x.homes.sum())
        r["blind"] = np.average(k.blind_share, weights=k["pop"]) if len(k) >= 0.7 * len(x) else np.nan  # where the average person lives
        r["blind ground"] = np.average(k.blind_share, weights=k["all"]) if len(k) >= 0.7 * len(x) else np.nan
        r["homes in blind areas"] = k[k.blind_share > 0.5].homes.sum() / k.homes.sum() if len(k) >= 0.7 * len(x) and k.homes.sum() else np.nan
        if len(s) >= 30 and len(s) >= 0.7 * len(x):
            r |= {"rho official map": rho(s.gfm_share, s.rate), "rho my rule": rho(s.flood_share, s.rate), "rho both maps": rho(s.gfm_share, s.flood_share), "found official map": found(s, "n_gfm"), "found my rule": found(s, "n_radar"), "found population": found(s, "pop")}
            r["gain official map"] = r["found official map"] - r["found population"]
            o = s[s.blind_share < 0.5]
            if len(o) >= 20 and o.homes.sum() > 0:
                r |= {"open areas": len(o), "rho official map, open areas": rho(o.gfm_share, o.rate), "rho my rule, open areas": rho(o.flood_share, o.rate)}
        rows.append(r)
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "official_events.csv", index=False)
    u = t[t["rho official map"].notna()]
    parts = []
    for name, x in [("all", u), *u.groupby("country")]:
        b = boot(x, [c for c in u if c.startswith(("rho", "found", "gain", "homes in", "blind"))]).assign(where=name, floods=len(x))
        parts.append(b)
        print("\n", name, len(x), "floods\n", b[["mean", "low", "high"]].round(3).to_string())
    pd.concat(parts).rename_axis("measure").to_csv(OUT / "official.csv")
    print("\nwhat the radar cannot see, where people live, against agreement:", {c: round(spearmanr(u.blind, u[c], nan_policy="omit").statistic, 2) for c in ("rho official map", "rho my rule")})
    all_ = d[d.blind_share.notna()]
    print("damaged homes in areas where the mask leaves out more than half:", round(all_[all_.blind_share > 0.5].homes.sum() / all_.homes.sum(), 3), "of", int(all_.homes.sum()))
    if "rho official map, open areas" in u:
        print("open areas: floods", u["rho official map, open areas"].notna().sum(), "official", round(u["rho official map, open areas"].mean(), 3), "mine", round(u["rho my rule, open areas"].mean(), 3))


if __name__ == "__main__":
    main()
