"""The lists and the model to beat. python3 baseline.py   (about a minute; needs scikit-learn)

Task 1  storms not seen: train on four folds, predict the fifth
Task 2  country not seen: train on one country, predict the other
Task 3  far away: train on both countries, predict four floods in Pakistan and Sudan
"""
import pandas as pd
from score import evaluate, scored
from sklearn.ensemble import HistGradientBoostingRegressor

SIGNALS = ["radar_flooded", "radar_people_near_water", "copernicus_flooded", "copernicus_hidden", "rain_3_days_mm", "flood_zone", "flood_zone_people", "height_above_river_m", "flat", "trees", "built", "density", "before"]
LISTS = {"Copernicus flood map": "copernicus_flooded", "simple radar rule": "radar_flooded", "flood zone": "flood_zone", "rain": "rain_3_days_mm", "homes damaged before": "before"}


def prepare(d):
    d = d.copy()
    d["density"] = d.people / d.area_km2
    if "homes_damaged_before" in d:
        d["before"] = d.homes_damaged_before / d.people
    return d


ranks = lambda d, c: d.groupby("flood")[c].rank(pct=True)  # noqa: E731  each flood on its own scale


def model(train, test, cols):
    m = HistGradientBoostingRegressor(random_state=0).fit(ranks(train, cols), train.groupby("flood").damage_per_1000.rank(pct=True))
    return test[["flood", "area"]].assign(score=m.predict(ranks(test, cols)))


if __name__ == "__main__":
    a, x = prepare(scored("storms")), prepare(scored("abroad"))
    rows = []

    def add(task, name, p, on):
        t = evaluate(p, on)[1]
        rows.append({"task": task, "list or model": name} | {f"{m} {k}": t.loc[m, k] for m in ("agreement", "found") for k in ("mean", "low", "high")})

    for on, t in (("storms", a), ("abroad", x)):
        for name, c in LISTS.items():
            if c in t:
                add("1 storms not seen" if on == "storms" else "3 Pakistan and Sudan", name, t[["flood", "area"]].assign(score=t[c].fillna(0)), on)
        add("1 storms not seen" if on == "storms" else "3 Pakistan and Sudan", "population only", t[["flood", "area"]].assign(score=1.0), on)
    add("1 storms not seen", "gradient boosting", pd.concat([model(a[a.fold != k], a[a.fold == k], SIGNALS) for k in sorted(a.fold.unique())]), "storms")
    for one, two in (("USA", "BRA"), ("BRA", "USA")):
        add(f"2 trained on {one}, tested on {two}", "gradient boosting", model(a[a.country == one], a[a.country == two], SIGNALS), two)
    add("3 Pakistan and Sudan", "gradient boosting", model(a, x, [c for c in SIGNALS if c != "before"]), "abroad")
    r = pd.DataFrame(rows).round(3).sort_values(["task", "agreement mean"])
    r.to_csv("baseline.csv", index=False)
    print(r.to_string(index=False))
