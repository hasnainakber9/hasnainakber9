"""Pack the benchmark as a dataset. Run in the project folder: PYTHONPATH=. python3 dataset/build.py"""
from pathlib import Path

import numpy as np
import pandas as pd
from analyse import load
from trust import iom

OUT = Path("dataset")
NAMES = {
    "event": "flood", "country": "country", "area": "area", "name": "area_name", "homes": "homes_damaged", "rate": "damage_per_1000", "pop": "people", "all": "area_km2",
    "flood_share": "radar_flooded", "flood_people": "radar_people_near_water", "seen_share": "radar_seen", "passes": "radar_images", "first_pass": "radar_first_day",
    "gfm_share": "copernicus_flooded", "blind_share": "copernicus_hidden", "gfm_normal": "copernicus_same_days_before",
    "rain": "rain_3_days_mm", "hazard_share": "flood_zone", "hazard_people": "flood_zone_people", "hand_m": "height_above_river_m", "flat_share": "flat", "tree_share": "trees", "built_share": "built",
    "before": "homes_damaged_before"}


def gfm(d):
    g = pd.concat([pd.read_csv(f, dtype={"area": str}).assign(event=f.stem) for f in sorted(Path("data/gfm").glob("*.csv"))])[["event", "area", "gfm_share", "blind_share"]]
    b = pd.concat([pd.read_csv(f, dtype={"area": str}).assign(event=f.stem.rsplit("_", 1)[0]) for f in sorted(Path("data/gfm_before").glob("*_[12].csv"))])
    b = b[b.gfm_seen > 0].groupby(["event", "area"]).gfm_share.mean().rename("gfm_normal").reset_index()
    return d.assign(area=d.area.astype(str)).merge(g.drop_duplicates(["event", "area"]), on=["event", "area"], how="left").merge(b, on=["event", "area"], how="left")


def tidy(d):
    d = d[[c for c in NAMES if c in d]].rename(columns=NAMES)
    for c in d.select_dtypes("float"):
        d[c] = d[c].round(4 if d[c].abs().max() <= 1.001 else 2)
    for c in ("homes_damaged", "homes_damaged_before", "people"):
        if c in d:
            d[c] = d[c].round().astype("Int64")
    return d


ev, d = load()
seen = pd.read_csv("out/events.csv").set_index("event").seen
# five folds of whole storms, balanced by the number of floods, so that one storm is never on both sides
rng = np.random.default_rng(2027)
size = ev.groupby("storm").size()
size = size.iloc[rng.permutation(len(size))].sort_values(ascending=False, kind="stable")
fold, load_ = {}, np.zeros(5)
for s, n in size.items():
    k = int(load_.argmin())
    fold[s], load_[k] = k + 1, load_[k] + n
e = ev[["event", "title", "country", "state", "type", "begin", "end", "storm"]].rename(columns={"event": "flood", "begin": "first_day", "end": "last_day"})
e["fold"] = e.storm.map(fold)
e["scored"] = e.flood.map(seen).astype(int)
t = tidy(gfm(d))
e = e.merge(t.groupby("flood").agg(areas=("area", "size"), homes_damaged=("homes_damaged", "sum")).reset_index(), on="flood")
e.sort_values("flood").to_csv(OUT / "floods.csv", index=False)
t.sort_values(["flood", "area"]).to_csv(OUT / "areas.csv.gz", index=False)
o = iom()[1]
s = pd.read_csv("out/sindh_districts.csv").assign(event="SINDH2022", country="PAK").drop(columns=["gfm_share", "blind_share"])
x = tidy(gfm(pd.concat([o, s], ignore_index=True)))
x.sort_values(["flood", "area"]).to_csv(OUT / "areas_abroad.csv", index=False)
print(len(e), "floods,", len(t), "rows,", len(x), "rows abroad; folds", e.groupby("fold").agg(floods=("flood", "size"), scored=("scored", "sum"), homes=("homes_damaged", "sum")).to_string())
print(t.isna().mean().round(3).to_dict())
for f in ("floods.csv", "areas.csv.gz", "areas_abroad.csv"):
    print(f, (OUT / f).stat().st_size // 1000, "kB")
