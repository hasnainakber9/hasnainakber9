"""Exploratory checks, not in the plan. Does the main result depend on how things are measured? Run after analyse.py and official.py."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from analyse import OUT, boot, found, load, prepare, rho
from scipy.stats import spearmanr


def table(d, ok, score, rate="rate", low=30):
    rows = []
    for e, x in d.groupby("event"):
        x = x[x[score].notna() & x[rate].notna()]
        if e in ok and len(x) >= low and x.homes.sum() > 0:
            rows.append(dict(event=e, storm=x.storm.iloc[0], v=rho(x[score], x[rate])))
    t = pd.DataFrame(rows)
    b = boot(t, ["v"]).iloc[0]
    return dict(floods=len(t), mean=b["mean"], low=b.low, high=b.high)


def main():
    ev, d = load()
    e = pd.read_csv(OUT / "events.csv")
    ok = set(e[e.seen].event)
    g = pd.concat([pd.read_csv(f, dtype={"area": str}).assign(event=f.stem) for f in sorted(Path("data/gfm").glob("*.csv"))])
    d = d[d.seen].merge(g[["event", "area", "gfm_share", "blind_share", "gfm_seen"]], on=["event", "area"], how="left")
    d["share_homes"] = d.homes / d.census_homes.where(d.census_homes >= 50)
    d["easy"] = (d.groupby("event").before_rate.rank(pct=True) + d.groupby("event").rain.rank(pct=True)) / 2
    d["any"] = (d.homes > 0).astype(int)
    wet = d.groupby("event").flood.sum() / d.groupby("event").land.sum()
    out = {
        "radar: as planned": table(d, ok, "flood_share"),
        "radar: share of homes instead of per 1,000 people (US)": table(d[d.country == "USA"], ok, "flood_share", "share_homes"),
        "radar: only areas with a damaged home": table(d[d.homes > 0], ok, "flood_share", low=20),
        "radar: only areas with 1,000 people or more": table(d[d["pop"] >= 1000], ok, "flood_share"),
        "radar: only rural areas (under 300 people per km2)": table(d[d.density < 300], ok, "flood_share"),
        "radar: only floods with more than 5% of land under new water": table(d, ok & set(wet[wet > 0.05].index), "flood_share"),
        "official map: as planned": table(d, ok, "gfm_share"),
        "official map: only floods with more than 5% of land under new water": table(d, ok & set(wet[wet > 0.05].index), "gfm_share"),
        "official map: only floods where the mask leaves out less than half": table(d, ok & set(e.event[e.event.isin(pd.read_csv(OUT / "official_events.csv").query("blind < 0.5").event)]), "gfm_share"),
        "simple mix: average rank of earlier damage and rain": table(d, ok, "easy"),
        "earlier damage": table(d, ok, "before_rate"),
        "rain": table(d, ok, "rain"),
        "people per km2": table(d, ok, "density"),
    }
    t = pd.DataFrame(out).T
    t.rename_axis("check").to_csv(OUT / "checks.csv")
    print(t.round(3).to_string())
    # does more water in a place mean more damage there, once towns and countryside are kept apart?
    q = d[d.event.isin(ok)].copy()
    q["r_d"], q["r_f"], q["r_den"] = (q.groupby("event")[c].rank(pct=True) for c in ("rate", "flood_share", "density"))
    q["band"] = pd.cut(q.r_den, [0, 1 / 3, 2 / 3, 1], labels=["least dense third", "middle", "densest third"])
    print(q.groupby("band", observed=True).apply(lambda x: pd.Series(dict(areas=len(x), agreement=spearmanr(x.r_f, x.r_d).statistic, homes_share=x.homes.sum() / q.homes.sum(), blind=np.nanmean(x.blind_share)))).round(3).to_string())
    # how much is hidden from radar, against how well the official map points to damage; Pakistan and Sudan added in the second pair of columns
    f = pd.read_csv(OUT / "official_events.csv")[["event", "blind", "rho official map"]].dropna()
    page = json.load(open("page/data.json"))["floods"] if Path("page/data.json").exists() else []
    more = pd.DataFrame([{"event": x["id"], "blind": x["blind"], "rho official map": x["rho"]["official"]} for x in page if x.get("early")])
    h = {}
    for k, x in (("us_brazil", f), ("with_pakistan_sudan", pd.concat([f, more]))):
        h[k] = x.groupby(pd.cut(x.blind, [0, 0.25, 0.5, 0.75, 1], labels=["under 25%", "25% to 50%", "50% to 75%", "over 75%"]), observed=False)["rho official map"].agg(["size", "mean"])
    h = pd.concat(h, axis=1)
    h.columns = ["_".join(c) for c in h.columns]
    h.rename_axis("hidden").to_csv(OUT / "hidden_bands.csv")
    print(h.round(2).to_string())
    i = pd.read_csv("data/iom_areas.csv", dtype={"area": str})
    o = prepare(i.merge(pd.read_csv("data/iom_sig.csv", dtype={"area": str}), on=["event", "area"])).merge(g, on=["event", "area"], how="left")
    o = o[o.seen]
    print(o.groupby("event").apply(lambda x: pd.Series(dict(areas=len(x), radar=rho(x.flood_share, x.rate), official=rho(x.gfm_share, x.rate), blind=np.average(x.blind_share[x.blind_share.notna()], weights=x["pop"][x.blind_share.notna()]), masked=x.blind_share.notna().mean(), new_water=x.flood.sum() / x.land.sum(), found_official=found(x.assign(n=x.gfm_share.fillna(0) * x["pop"]), "n"), found_radar=found(x, "n_radar"), found_people=found(x, "pop")))).round(3).to_string())


def ties():
    """The official map × people, with the areas without water ordered by population instead of sharing the bottom of the list. -> out/ties.csv"""
    ev, d = load()
    ok = set(pd.read_csv("out/events.csv").query("seen").event)
    g = pd.concat([pd.read_csv(f, dtype={"area": str}).assign(event=f.stem) for f in sorted(Path("data/gfm").glob("*.csv"))])
    d = d[d.event.isin(ok) & d.seen].merge(g[["event", "area", "gfm_share"]].dropna(), on=["event", "area"])
    d["shared"], d["by_people"] = d.gfm_share * d["pop"], (d.gfm_share + 1e-9) * d["pop"]
    t = pd.DataFrame([dict(event=k, storm=x.storm.iloc[0], shared=found(x, "shared"), by_people=found(x, "by_people"), people=found(x, "pop")) for k, x in d.groupby("event") if len(x) >= 30])
    t["less_than_people"] = t.people - t.by_people
    b = boot(t, ["shared", "by_people", "people", "less_than_people"]).assign(floods=len(t))
    b.rename_axis("list").to_csv("out/ties.csv")
    print(b.round(3).to_string())


if __name__ == "__main__":
    main()
    ties()
