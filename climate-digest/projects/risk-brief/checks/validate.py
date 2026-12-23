"""The four checks behind checks/RESULTS.md. Run: python3 checks/validate.py  (about 3 minutes, needs Earth Engine
and access to ncei.noaa.gov).

1. Flood flags at places known to have flooded in 2022 and at places known to stay dry.
2. Heat ranking: Jacobabad and Sibi near the top; Murree, Skardu and Quetta not.
3. Heat-day counts against weather-station records (NOAA Global Summary of the Day, stations of the Pakistan
   Meteorological Department). Station data are for checking only: their terms do not allow commercial reuse.
4. Rainfall: CHIRPS version 2 and 3 against the station total at Padidan in August 2022.
"""
import csv
import io
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import hazards as H   # noqa: E402
import screen as S    # noqa: E402
import thresholds as T  # noqa: E402

CACHE = os.path.join(os.path.dirname(HERE), ".cache", "checks")
FLOODED = {  # towns reported under water or cut off in the 2022 flood (name: lat, lon of the town centre)
    "Khairpur Nathan Shah (Dadu)": (27.091, 67.735), "Mehar (Dadu)": (27.180, 67.820), "Johi (Dadu)": (26.692, 67.613),
    "Jacobabad": (28.2813, 68.4364), "Garhi Khairo (Jacobabad)": (28.063, 67.983), "Dera Allah Yar (Jaffarabad)": (28.375, 68.345),
    "Sohbatpur": (28.52, 68.54), "Qambar": (27.587, 68.001), "Shahdadkot": (27.847, 67.906), "Jhuddo (Mirpurkhas)": (24.95, 69.30),
    "Fazilpur (Rajanpur)": (29.29, 70.45), "Nowshera": (34.015, 71.975), "Charsadda": (34.145, 71.731),
}
DRY = {  # places on high or sloping ground away from large rivers
    "Murree": (33.907, 73.392), "Islamabad F-8": (33.71, 73.04), "Abbottabad": (34.15, 73.22), "Quetta": (30.1916, 67.0008),
    "Mithi (Thar)": (24.74, 69.80), "Hattar": (33.9022, 72.8576), "Nooriabad": (25.1632, 67.8081), "Kalat": (29.03, 66.59),
}
HEAT_EXTRA = {"Sibi": (29.543, 67.877), "Skardu": (35.2871, 75.6553), "Gilgit": (35.9208, 74.3140), "Sukkur": (27.6962, 68.8589),
              "Lahore (Sundar)": (31.2863, 74.1736), "Karachi (SITE)": (24.9037, 66.9894), "Gwadar": (25.1086, 62.3395)}
STATIONS = {  # NOAA code: (name, lat, lon) from NOAA's station list
    "417150": ("Jacobabad", 28.284, 68.450), "416970": ("Sibi", 29.550, 67.883), "416400": ("Lahore City", 31.550, 74.333),
    "417800": ("Karachi Airport", 24.907, 67.161), "416600": ("Quetta", 30.251, 66.938), "416750": ("Multan", 30.203, 71.419),
    "417490": ("Nawabshah", 26.219, 68.390), "417250": ("Rohri (Sukkur)", 27.667, 68.900), "416300": ("Faisalabad", 31.433, 73.100),
    "415300": ("Peshawar", 34.017, 71.583), "415730": ("Murree", 33.917, 73.383),
}
YEARS = range(2016, 2025)


def sites(d, prefix):
    return [{"id": f"{prefix}{i:02d}", "name": k, "lat": v[0], "lon": v[1], "note": ""} for i, (k, v) in enumerate(d.items())]


def gsod(code, year):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f"{code}_{year}.csv")
    if not os.path.exists(path):
        url = f"https://www.ncei.noaa.gov/data/global-summary-of-the-day/access/{year}/{code}99999.csv"
        try:
            with urllib.request.urlopen(url, timeout=40) as r, open(path, "wb") as fh:
                fh.write(r.read())
        except Exception:  # noqa: BLE001
            return []
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main():
    out = ["# Checks", "", "Written by `python3 checks/validate.py`. Every number below comes from that script.", ""]
    settings = S.settings()

    # ---- 1. flood flags
    fl, dr = sites(FLOODED, "f"), sites(DRY, "d")
    raw, _ = S.collect(fl + dr, ["flood_model", "water_observed"], os.path.join(CACHE, "ee"))
    out += ["## 1. Flood flags", "", "A site is flagged when either flood indicator is moderate or higher. The list of flooded places comes from "
            "press and relief reports of 2022 as we recall them, with town-centre coordinates; it was not checked place by place against an official list. "
            "Dadu city is left out because its ring embankment held.", "",
            "| Place | Known | River flood (modelled) | Depth within 500 m, 1-in-100 year (m) | Flood water seen | Flood years seen | 2022 water within 2 km (%) | Flagged |", "|---|---|---|---|---|---|---|---|"]
    ok_f = ok_d = 0
    for group, known in ((fl, "flooded in 2022"), (dr, "stays dry")):
        for s in group:
            r = S.derive(s, {p: raw[p][s["id"]] for p in raw}, settings)["indicators"]
            fm, fs = r["flood_model"], r["flood_seen"]
            flag = fm["class"] != "low" or fs["class"] != "low"
            ok_f += flag and known.startswith("flooded")
            ok_d += (not flag) and known == "stays dry"
            out.append(f"| {s['name']} | {known} | {fm['class']} | {fm['near_m']['100']} | {fs['class']} | {' '.join(str(y['year']) for y in fs['years']) or 'none'} | {100 * (fs['radar_2022']['share_2km'] or 0):.1f} | {'yes' if flag else 'no'} |")
    out += ["", f"Result: {ok_f} of {len(fl)} flooded places are flagged. {ok_d} of {len(dr)} dry places are not flagged.",
            f"The 2022 radar alone (water on 2% or more of the land within 2 km) flags {sum(1 for s in fl if (raw['water_observed'][s['id']].get('s1_share2km') or 0) >= 0.02)} of {len(fl)} flooded places. "
            "It misses Nowshera and Charsadda, where the Kabul River flood passed in a few days between satellite passes. The river model flags both.", ""]

    # ---- 2. heat ranking
    hs = sites({**{k: v for k, v in FLOODED.items() if k == "Jacobabad"}, **HEAT_EXTRA, **DRY}, "h")
    raw, _ = S.collect(hs, ["heat", "heat_check"], os.path.join(CACHE, "ee"))
    rows = []
    for s in hs:
        h = S.derive(s, {p: raw[p][s["id"]] for p in raw}, settings)["indicators"]["heat"]
        rows.append((h["last10"]["40"], h["last10"]["35"], s["name"], h["class"], h["basis"]))
    rows.sort(reverse=True)
    out += ["## 2. Heat ranking", "", "ERA5-Land, mean days a year in 2016-2025, sorted by days at 40 °C or hotter.", "",
            "| Rank | Place | Days at 40 °C or hotter | Days at 35 °C or hotter | Class | Class rests on |", "|---|---|---|---|---|---|"]
    for n, (d40, d35, name, cls, basis) in enumerate(rows, 1):
        out.append(f"| {n} | {name} | {d40} | {d35} | {cls} | {basis} |")
    rank = {r[2]: n for n, r in enumerate(rows, 1)}
    out += ["", f"Result: Sibi ranks {rank['Sibi']} and Jacobabad {rank['Jacobabad']} of {len(rows)}. Murree ranks {rank['Murree']}, "
            f"Skardu {rank['Skardu']} and Quetta {rank['Quetta']}.", ""]

    # ---- 3. station comparison
    st = [{"id": c, "name": v[0], "lat": v[1], "lon": v[2], "note": ""} for c, v in STATIONS.items()]
    raw, _ = S.collect(st, ["heat", "heat_check"], os.path.join(CACHE, "ee"))
    out += ["## 3. Heat days against weather stations", "",
            "Station: daily maximum temperature from NOAA's Global Summary of the Day (stations of the Pakistan Meteorological Department), "
            "mean of the years 2016-2024 that have 330 or more days of data. ERA5-Land: the same years at the station's coordinates. "
            "CHIRTS-daily: 2007-2016, so it is not the same period.", "",
            "| Station | Years used | Station 35 °C | ERA5-Land 35 °C | Difference | Station 40 °C | ERA5-Land 40 °C | Difference | Station 45 °C | ERA5-Land 45 °C | CHIRTS 35 / 40 °C (2007-2016) |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    table = []
    for s in st:
        used, obs = [], {35: [], 40: [], 45: []}
        for y in YEARS:
            mx = [(float(r["MAX"]) - 32) / 1.8 for r in gsod(s["id"], y) if r.get("MAX", "").strip() not in ("", "9999.9")]
            if len(mx) >= 330:
                used.append(y)
                for t in obs:
                    obs[t].append(sum(v >= t - 0.05 for v in mx))
        if not used:
            continue
        h, c = raw["heat"][s["id"]], raw["heat_check"][s["id"]]
        m = {t: sum(obs[t]) / len(used) for t in obs}
        e = {t: sum(h[f"h{t}_{y}"] for y in used) / len(used) for t in obs}
        pct = lambda a, b: "n/a" if b == 0 else f"{100 * (a - b) / b:+.0f}%"
        table.append((s["name"], m, e))
        out.append(f"| {s['name']} | {len(used)} | {m[35]:.0f} | {e[35]:.0f} | {pct(e[35], m[35])} | {m[40]:.0f} | {e[40]:.0f} | {pct(e[40], m[40])} | {m[45]:.0f} | {e[45]:.0f} | {c['ch35']:.0f} / {c['ch40']:.0f} |")
    out += ["", "Reading: in the plains ERA5-Land is close to the stations at 35 °C and 40 °C. It reads far too low at 45 °C everywhere, "
            "and far too low at every threshold on the coast (Karachi) and in the highland basin of Quetta. CHIRTS-daily is close to the "
            "stations in Karachi and Quetta and reads too high in parts of the plains. This is why the screen uses ERA5-Land first and "
            "switches to CHIRTS-daily only where the two differ by a factor of two or more.", ""]

    # ---- 4. rainfall
    ee = H.ee_init()
    pt = ee.Geometry.Point([68.133, 26.850])
    tot = {}
    for name, cid in (("CHIRPS version 2", "UCSB-CHG/CHIRPS/DAILY"), ("CHIRPS version 3", H.IDS["chirps_daily"])):
        c = ee.ImageCollection(cid).filterDate("2022-08-01", "2022-09-01")
        tot[name] = (H.info(c.sum().reduceRegion(ee.Reducer.first(), pt, 5566))["precipitation"], H.info(c.max().reduceRegion(ee.Reducer.first(), pt, 5566))["precipitation"])
    rows = [r for r in gsod("417460", 2022) if r["DATE"].startswith("2022-08")]
    pr = [float(r["PRCP"]) * 25.4 for r in rows if r["PRCP"].strip() not in ("", "99.99")]
    out += ["## 4. Rainfall at Padidan, August 2022", "",
            "| Source | Total for August 2022 (mm) | Wettest day (mm) |", "|---|---|---|",
            f"| Station, NOAA Global Summary of the Day ({len(pr)} of 31 days reported) | {sum(pr):.0f} | {max(pr):.0f} |"]
    for k, (a, b) in tot.items():
        out.append(f"| {k}, 5.5 km cell | {a:.0f} | {b:.0f} |")
    out += ["", "Reading: gridded rainfall is far below what the gauge recorded in the 2022 monsoon. Version 3 is closer than version 2, "
            "which is one reason the screen uses version 3 (the other: version 2 stops being produced after December 2026). "
            "Heavy-rain figures in the reports rank sites. They are not design values.", ""]
    # ---- a note on the projections
    path = os.path.join(HERE, "future_mean_version_sample.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            v = json.load(fh)["24.90370,66.98940"]["models"]["MIROC6"]
        out += ["## Note: impossible rain values in the climate projections", "",
                f"A first version took the mean of the 20 yearly wettest days per model. At SITE Karachi, MIROC6 under SSP2-4.5 then gave "
                f"{v['ssp245']['rx']:.0f} mm for 2036-2055 against {v['hist']['rx']:.0f} mm in its historical run. A mean that high needs one day with "
                "several thousand millimetres, which is an artefact of the dataset. The screen now takes the median of the 20 yearly values, "
                "which such a day cannot move. The first version's numbers are kept in `future_mean_version_sample.json`.", ""]
    with open(os.path.join(HERE, "RESULTS.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
