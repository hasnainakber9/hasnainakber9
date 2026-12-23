"""Choose floods and count damaged homes per area, from the damage records only (no satellite data).

python3 events.py RAW   # RAW holds fema/*.csv, us/*, br/atlas.pkl, decl.csv  -> data/events.csv, data/areas.csv
"""
import sys
from pathlib import Path

import pandas as pd

RAW = Path(sys.argv[1])
FIRST, LAST = pd.Timestamp("2016-10-01"), pd.Timestamp("2026-09-30")
STATES = set(range(1, 57)) - {2, 3, 7, 14, 43, 52} | {72}  # no Alaska; Hawaii stays; Puerto Rico is 72
EV, AR = [], []


def us():
    dec = pd.read_csv(RAW / "decl.csv", dtype=str)
    dec["b"], dec["e"] = pd.to_datetime(dec.incidentBeginDate).dt.tz_localize(None), pd.to_datetime(dec.incidentEndDate).dt.tz_localize(None)
    dec = dec[(dec.ihProgramDeclared.eq("1") | dec.iaProgramDeclared.eq("1")) & dec.fipsStateCode.astype(int).isin(STATES) & dec.b.between(FIRST, LAST)]
    rel = pd.read_csv(RAW / "us/zcta_county_rel_10.txt", dtype={"ZCTA5": str, "GEOID": str}).sort_values("POPPT").groupby("ZCTA5").tail(1)
    own = pd.read_csv(RAW / "us/HousingAssistanceOwners.csv", dtype={"zipCode": str})
    own["n"] = own.totalInspected
    ren = pd.read_csv(RAW / "us/HousingAssistanceRenters.csv", dtype={"zipCode": str})
    ren["n"] = ren[["totalWithModerateDamage", "totalWithMajorDamage", "totalWithSubstantialDamage"]].sum(axis=1)
    past = pd.concat([own[own.totalDamage > 0], ren])[["disasterNumber", "zipCode", "n"]]
    start = pd.read_csv(RAW / "decl_all.csv").groupby("disasterNumber").incidentBeginDate.min()
    past["b"] = pd.to_datetime(past.disasterNumber.map(start)).dt.tz_localize(None)
    for n, g in dec.groupby("disasterNumber"):
        f = RAW / f"fema/{n}.csv"
        d = pd.read_csv(f, dtype=str) if f.exists() else None
        if d is None:
            print("no file", n)
            continue
        b, e = g.b.min(), g.e.max()
        homes = d.damagedZipCode.str[:5].value_counts()
        a = rel[rel.GEOID.isin(g.fipsStateCode.str.zfill(2) + g.fipsCountyCode.str.zfill(3))][["ZCTA5", "GEOID", "ZPOP", "ZHU"]].rename(columns={"ZCTA5": "area", "GEOID": "parent", "ZPOP": "census_people", "ZHU": "census_homes"})
        a["name"] = "ZIP " + a.area
        a["homes"] = a.area.map(homes).fillna(0).astype(int)
        a["before"] = a.area.map(past[past.b < b].groupby("zipCode").n.sum()).fillna(0)
        ev = f"US{n}"
        EV.append(dict(event=ev, country="USA", state=g.state.iloc[0], type=g.incidentType.iloc[0], title=g.declarationTitle.iloc[0].title(), begin=b, end=e, homes_all=len(d), homes=int(a.homes.sum()), areas=len(a), hit=int((a.homes > 0).sum())))
        AR.append(a.assign(event=ev))


def br():
    d = pd.read_pickle(RAW / "br/atlas.pkl")
    d["date"] = pd.to_datetime(d.Data_Evento, format="%d/%m/%Y", errors="coerce")
    d["homes"] = sum(pd.to_numeric(d[c], errors="coerce").fillna(0) for c in ("DM_Uni Habita Danificadas", "DM_Uni Habita Destruidas"))
    d["area"], d["code"] = d.Cod_IBGE_Mun.astype(str).str[:7], d.Cod_Cobrade.astype(str)
    d = d[d.code.isin(["12100", "12200", "12300", "13214"])]
    w = d[d.date.between(FIRST, LAST)].sort_values(["Sigla_UF", "date"]).copy()
    w["chain"] = (w.groupby("Sigla_UF").date.diff().dt.days.fillna(999) > 3).cumsum()
    for _, g in w.groupby("chain"):
        if g.area.nunique() < 30:
            continue
        best = max(g.date.unique(), key=lambda s: g[g.date.between(s, s + pd.Timedelta(days=20))].homes.sum())
        g = g[g.date.between(best, best + pd.Timedelta(days=20))]
        a = g.groupby("area").agg(homes=("homes", "sum"), parent=("Sigla_UF", "first"), name=("Nome_Municipio", "first")).reset_index()
        a["before"] = a.area.map(d[d.date < g.date.min()].groupby("area").homes.sum()).fillna(0)
        uf, ev = g.Sigla_UF.iloc[0], f"BR{g.Sigla_UF.iloc[0]}{g.date.min():%Y%m%d}"
        EV.append(dict(event=ev, country="BRA", state=uf, type={"12100": "Flood", "12200": "Flash flood", "12300": "Urban flood", "13214": "Heavy rain"}[g.groupby("code").homes.sum().idxmax()], title=f"{uf} {g.date.min():%b %Y}", begin=g.date.min(), end=g.date.max(), homes_all=int(g.homes.sum()), homes=int(a.homes.sum()), areas=len(a), hit=int((a.homes > 0).sum())))
        AR.append(a.assign(event=ev))


if "BR" not in sys.argv:
    us()
br()
ev, ar = pd.DataFrame(EV), pd.concat(AR)
ev["days"] = (ev.end - ev.begin).dt.days + 1
ev["keep"] = (ev.homes >= 300) & (ev.areas >= 30) & (ev.hit >= 20) & (ev.days <= 80)
# storms: named storms share a name; other floods in one country that begin within three days of each other are resampled together
ev = ev.sort_values(["country", "begin"]).reset_index(drop=True)
ev["storm"] = ev.country + (ev.groupby("country").begin.diff().dt.days.fillna(99) > 3).groupby(ev.country).cumsum().astype(str)
name = ev.title.str.extract(r"(?:Hurricane|Tropical Storm|Tropical Depression) (\w+)", expand=False) + " " + ev.begin.dt.year.astype(str)
ev["storm"] = name.fillna(ev.storm)
Path("data").mkdir(exist_ok=True)
ev.to_csv("data/events.csv", index=False)
ar[ar.event.isin(ev[ev.keep].event)].to_csv("data/areas.csv", index=False)
k = ev[ev.keep]
print(ev.groupby("country").keep.agg(["size", "sum"]), "\nstorms", k.storm.nunique(), "areas", int(k.areas.sum()), "homes", int(k.homes.sum()), f"of {int(k.homes_all.sum())}")
