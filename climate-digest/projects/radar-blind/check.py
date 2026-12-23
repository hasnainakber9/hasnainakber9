"""Does the atlas agree with the mask measured flood by flood in ../flood-benchmark? python3 check.py"""
import pandas as pd
b = pd.read_csv("../flood-benchmark/data/gfm/PK2025.csv")
print("Punjab councils, median hidden ground:", round(b.blind_share.median(), 3))
d = pd.read_csv("out/districts.csv")
p = d[(d.country == "PAK") & d.name.isin(["Muzaffargarh", "Jhang", "Khanewal", "Multan", "Rahim Yar Khan", "Bahawalpur", "Bahawalnagar", "Lodhran", "Vihari"])]
print(p[["name", "hidden_ground", "hidden_where_people_live", "hidden_in_flood_zone"]].to_string())
s = pd.read_csv("../flood-benchmark/data/gfm/SINDH2022.csv").set_index("area").blind_share
names = {"QAMBAR SHAHDADKOT": "SHAHDAD KOT", "NAUSHEHRO FEROZE": "NAUSHAHRO FEROZE", "NAWABSHAH": "SHAHEED BENAZIRABAD", "THARPARKAR": "THAR PARKAR", "UMERKOT": "UMER KOT", "MIRPUR KHAS": "MIRPURKHAS", "TANDO ALLAHYAR": "TANDO ALLAH YAR"}
q = d[d.country == "PAK"].assign(k=lambda x: x["name"].str.upper().replace(names)).merge(s.rename("flood_run"), left_on="k", right_index=True)
print(len(q), "Sindh districts in both; correlation of hidden ground", round(q.hidden_ground.corr(q.flood_run), 3), "mean difference", round((q.hidden_ground - q.flood_run).mean(), 3))
