"""Amendment 3 in PLAN.md: does it help to take away the water of a normal year? Run after gfm_normal.py. -> out/normal.csv, out/normal_events.csv"""
from pathlib import Path

import numpy as np
import pandas as pd
from analyse import OUT, boot, load, rho
from trust import iom

read = lambda p: pd.concat([pd.read_csv(f, dtype={"area": str}).assign(event=f.stem) for f in sorted(Path("data").glob(p))])  # noqa: E731


def extra(d, g, b, need=0.7):
    d = d.merge(g[["event", "area", "gfm_share"]], on=["event", "area"]).merge(b, on=["event", "area"], how="left")
    d = d[d.gfm_share.notna()]
    ok = d.groupby("event").normal.apply(lambda x: x.notna().mean()) >= need
    d = d[d.event.isin(ok[ok].index) & d.normal.notna()].copy()
    d["extra"] = d.gfm_share - d.normal
    return d


def events(d, low=30):
    rows = []
    for ev, x in d.groupby("event"):
        if len(x) >= low:
            rows.append(dict(event=ev, storm=x.storm.iloc[0], country=x.country.iloc[0], areas=len(x), plain=rho(x.gfm_share, x.rate), extra=rho(x.extra, x.rate), normal_alone=rho(x.normal, x.rate), median_normal_share=x.normal.median()))
    t = pd.DataFrame(rows)
    t["gain"] = t.extra - t.plain
    return t


def main():
    g = read("gfm/*.csv")
    b = read("gfm_before/*.csv")
    b[["event", "back"]] = b.event.str.rsplit("_", n=1, expand=True)
    b = b[b.gfm_seen > 0].groupby(["event", "area"]).gfm_share.mean().rename("normal").reset_index()
    ev, d = load()
    ok = set(pd.read_csv(OUT / "events.csv").query("seen").event)
    t = events(extra(d[d.event.isin(ok) & d.seen], g, b))
    r = [boot(x, ["plain", "extra", "gain", "normal_alone"]).assign(floods=len(x), group=n) for n, x in (("all", t), ("USA", t[t.country == "USA"]), ("BRA", t[t.country == "BRA"]))]
    pd.concat(r).rename_axis("measure").to_csv(OUT / "normal.csv")
    print(pd.concat(r).round(3).to_string())
    o = iom()[1].assign(storm=lambda x: x.event)
    s = pd.read_csv(OUT / "sindh_districts.csv").drop(columns=["gfm_share"]).assign(event="SINDH2022", storm="SINDH2022", country="PAK")
    o = pd.concat([o[o.seen], s], ignore_index=True).assign(area=lambda x: x.area.astype(str))
    t2 = events(extra(o, g, b), low=20)
    print(t2.round(3).to_string())
    pd.concat([t, t2]).to_csv(OUT / "normal_events.csv", index=False)
    print("largest changes\n", t.reindex(t.gain.abs().sort_values(ascending=False).index).head(8).round(2).to_string(), "\nshare of floods with a change under 0.02:", round((t.gain.abs() < 0.02).mean(), 2), "\nmedian of the normal share:", np.round(t.median_normal_share.median(), 5))


if __name__ == "__main__":
    main()
