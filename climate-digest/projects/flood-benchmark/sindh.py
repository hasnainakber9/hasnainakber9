"""Second test in Pakistan: Sindh 2022, by district (Amendment 2 in PLAN.md).
python3 sindh.py "Tehsil_Boundary.shp" -> data/sindh_*.csv, data/gfm/SINDH2022.csv, out/sindh.csv"""
import sys
import types

import geopandas as gpd
import gfm
import numpy as np
import pandas as pd
from analyse import found, prepare, rho
from extract import rain_and_passes, tiles
from scipy.stats import spearmanr
from signals import init, run, shares

# PDMA Sindh, "Flood 2022 in Sindh", page 16: houses partly damaged, houses fully damaged, share of the crop area damaged (%).
PDMA = {"LARKANA": (30455, 102163, 45.92), "SHAHDAD KOT": (29478, 118132, 24.61), "KASHMORE": (32027, 44540, 35.06), "SHIKARPUR": (19047, 72212, 29.96), "JACOBABAD": (24073, 89784, 44.77), "HYDERABAD": (11119, 9069, 35.67), "JAMSHORO": (18460, 43290, 6.29), "DADU": (34714, 133295, 9.85), "TANDO ALLAH YAR": (9555, 20597, 33.93), "TANDO MUHAMMAD KHAN": (9628, 18801, 37.70), "BADIN": (49125, 62124, 17.65), "MATIARI": (20043, 26662, 44.08), "THATTA": (13084, 11684, 7.66), "SUJAWAL": (27168, 25531, 14.14), "SUKKUR": (32958, 51334, 32.06), "KHAIRPUR": (54820, 224346, 42.61), "GHOTKI": (32668, 52152, 47.03), "SHAHEED BENAZIRABAD": (41588, 72791, 33.52), "NAUSHAHRO FEROZE": (43688, 105110, 44.80), "SANGHAR": (39443, 66464, 27.79), "MIRPURKHAS": (36516, 49943, 27.98), "UMER KOT": (36811, 31797, 11.43), "THAR PARKAR": (3786, 5056, 0.19)}
# The Nation, 31 October 2024: houses found damaged by the later government survey.
SURVEY = {"BADIN": 110786, "DADU": 156210, "GHOTKI": 82746, "HYDERABAD": 19556, "JACOBABAD": 109700, "JAMSHORO": 55401, "KASHMORE": 73957, "KHAIRPUR": 243870, "LARKANA": 131806, "MATIARI": 45879, "MIRPURKHAS": 85673, "NAUSHAHRO FEROZE": 134960, "SHAHDAD KOT": 137126, "SANGHAR": 104830, "SHAHEED BENAZIRABAD": 113590, "SHIKARPUR": 89791, "SUJAWAL": 52097, "SUKKUR": 81035, "TANDO ALLAH YAR": 29971, "TANDO MUHAMMAD KHAN": 28456, "THAR PARKAR": 8515, "THATTA": 24565, "UMER KOT": 67252}
BASE, FLOOD = ("2022-04-05", "2022-06-20"), ("2022-07-01", "2022-10-01")
D = pd.Timedelta(days=1)

g = gpd.read_file(sys.argv[1]).to_crs(4326)
g = g[g.DISTRICT.isin(PDMA)].copy()
g["geometry"] = g.buffer(0)
g = g.dissolve("DISTRICT").reset_index()[["DISTRICT", "geometry"]].rename(columns={"DISTRICT": "area_id"})
assert len(g) == len(PDMA), set(PDMA) - set(g.area_id)
gpd.GeoDataFrame(g[["area_id"]], geometry=g.geometry.simplify(0.004).buffer(0), crs=4326).to_file("data/sindh_districts.geojson", driver="GeoJSON")
init()
try:
    s = pd.read_csv("data/sindh_sig.csv")
except FileNotFoundError:
    s = shares(run([(r.area_id, t.__geo_interface__) for r in g.itertuples() for t in tiles(r.geometry.simplify(0.002).buffer(0), 0.25)], BASE, FLOOD, "PAK", workers=24))
    s = s.merge(rain_and_passes(g, pd.Timestamp(FLOOD[0]), pd.Timestamp(FLOOD[1]) - 13 * D), on="uid").rename(columns={"uid": "area"})
    s.to_csv("data/sindh_sig.csv", index=False)
gfm.areas = pd.DataFrame({"event": "SINDH2022", "area": g.area_id})
gfm.one(types.SimpleNamespace(event="SINDH2022", title="SINDH2022", begin=FLOOD[0], end=str((pd.Timestamp(FLOOD[1]) - 13 * D).date())), g)
d = s.merge(pd.read_csv("data/gfm/SINDH2022.csv"), on="area")
d["event"], d["homes"], d["crops"], d["survey"] = "SINDH2022", d.area.map(lambda a: sum(PDMA[a][:2])), d.area.map(lambda a: PDMA[a][2]), d.area.map(SURVEY)
d = prepare(d)
d["survey_rate"], d["n_gfm"] = 1000 * d.survey / d["pop"], d.gfm_share * d["pop"]
rng = np.random.default_rng(2022)
rows = []
for name, c, n in (("official map", "gfm_share", "n_gfm"), ("radar rule", "flood_share", "n_radar"), ("rain", "rain", "n_rain"), ("hazard map", "hazard_share", "pop_hazard"), ("population", None, "pop")):
    r = dict(list=name, found_first_fifth=found(d, n), found_first_fifth_survey=found(d.assign(homes=d.survey), n))
    if c:
        i = rng.integers(0, len(d), (4000, len(d)))
        b = [spearmanr(d[c].to_numpy()[j], d.rate.to_numpy()[j]).statistic for j in i]
        r |= dict(agreement=rho(d[c], d.rate), low=np.nanpercentile(b, 2.5), high=np.nanpercentile(b, 97.5), agreement_survey=rho(d[c], d.survey_rate), crops=rho(d[c], d.crops))
    rows.append(r)
t = pd.DataFrame(rows)
t.to_csv("out/sindh.csv", index=False)
d.drop(columns=["event"]).round(4).to_csv("out/sindh_districts.csv", index=False)
print(len(d), "districts,", int(d.homes.sum()), "houses in the report,", int(d.survey.sum()), "in the survey; images", int(d.images.iloc[0]), "seen", round(d.seen_share.min(), 2))
print(t.round(2).to_string())
print("mask, where people live:", round(np.average(d.blind_share, weights=d["pop"]), 2), "| two damage counts agree:", round(rho(d.rate, d.survey_rate), 2), "| land under water:", round(d.gfm_flood.sum() / d.gfm_seen.sum(), 3))
print(d.sort_values("rate", ascending=False)[["area", "rate", "survey_rate", "gfm_share", "flood_share", "rain", "blind_share", "crops"]].round(2).to_string())
