"""Step 9. Write results.md from the files in out/, so that every number on the page of results comes from a script.
Run: python3 scripts/09_write_results.py
"""
import json, os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c

S = json.load(open(os.path.join(c.OUT, "summary.json"))); O = json.load(open(os.path.join(c.OUT, "outlook_2027_summary.json")))
X = pd.read_csv(os.path.join(c.OUT, "crosscheck_sources.csv")); A = pd.read_csv(os.path.join(c.OUT, "aggregate_check.csv"))
PV = pd.read_csv(os.path.join(c.OUT, "outlook_2027_provinces.csv")).set_index("area"); U = pd.read_csv(os.path.join(c.DATA, "units.csv"))
D, M = c.MAIN["December"], c.MAIN["March"]
p = lambda x, d=1: f"{100 * x:.{d}f}%"
def sk(setname, group, model, long=False):
    s = S[f"skill_long::{group}::{model}"] if long else S[f"skill::{setname}::{group}::{model}"]
    return s, f"{p(s['skill'])} ({p(s['lo95'])} to {p(s['hi95'])})"
def row(setname, group, model, label=None):
    s, txt = sk(setname, group, model)
    return f"| {label or setname} | {group} | {int(s['n'])} | {s['rmse_baseline']:.1f} | {s['rmse_model']:.1f} | {txt} | **{s['verdict_rule']}** |"
for setname in ("Pakistan (4 provinces)", "Punjab"):                    # the text below is written for this outcome; stop if it changes
    for g in ("rain-fed", "irrigated", "all"):
        for m in (D, M): assert S[f"skill::{setname}::{g}::{m}"]["verdict_rule"] == "not useful", "verdict changed: rewrite the text in 09_write_results.py"
sp, sa, sl = S["sample::Punjab"], S["sample::Pakistan (4 provinces)"], S["sample::long"]
def aq(m):
    a = S[f"skill_aqua::rain-fed::{m}"]
    if m == "A1 Aqua NDVI": assert a["lo95"] > 0 and a["skill"] >= 0.10 and a["years"] == 23
    return f"{p(a['skill'])} ({p(a['lo95'])} to {p(a['hi95'])})"
def comp(setname, group, e): return S[f"composite::{setname}::{group}::{e}"]
def comp_row(setname, group):
    out = f"| {setname} | {group} |"
    for e in ("El Nino", "neutral", "La Nina"):
        k = comp(setname, group, e); out += f" {round(k['mean'], 1) + 0.0:+.1f}% ({k['lo95']:+.1f} to {k['hi95']:+.1f}), {k['years']} years |"
    return out
def reg(sample, spec, term):
    r = S[f"reg::{sample}::{spec}::{term}"]; return f"{r['coef']:+.1f} (SE {r['se']:.1f}, " + ("p < 0.001)" if r["p"] < 0.001 else f"p = {r['p']:.3f})")
def strong(setname, group):
    out = []
    for k, v in S["strong_el_nino_years"].items():
        a, b, y = k.split("::")
        if a == setname and b == group: out.append(f"{y} (ONI {v['oni_djf']:+.1f}): {v['anom']:+.0f}%")
    return ", ".join(out)
def agg(setname, area, model):                                        # written as an increase in error, so the sign is plain
    r = S[f"aggregate::{setname}::{area}::{model}"]; assert r["skill"] < 0
    return f"{p(-r['skill'])} (95% interval {p(-r['hi95'])} to {p(-r['lo95'])})"
rf, ir = O["rainfed_punjab"], O["irrigated_punjab"]; oni, roni = O["oni_son"], O["roni_son"]
drop = U[U.years_2001_on < 15].unit.str.replace(r" \(with.*", "", regex=True).tolist()
R = {r["set"] + "::" + r["group"]: r for r in O["range_now_vs_march"]}
s_m1, t_m1 = sk("Punjab", "rain-fed", "M1 NDVI"); s_d2, t_d2 = sk("Punjab", "rain-fed", "D2 Oct-Dec rain")
x3 = sk("Punjab", "irrigated", "X3 after the season: Nov-Mar rain + March heat")[1]; x4 = sk("Punjab", "irrigated", "X4 after the season: Nov-Mar rain + later NDVI + March heat + hot days")[1]
x1 = sk("Punjab", "rain-fed", "X1 mid-March: NDVI of 18 Feb to 5 Mar")[1]
CY = pd.read_csv(os.path.join(c.OUT, "composite_years.csv"))
y2010 = CY[(CY.set == "Punjab 2001-2025") & (CY.group == "rain-fed") & (CY.harvest_year == 2010)].iloc[0]
st = [v["anom"] for k, v in S["strong_el_nino_years"].items() if k.startswith("Punjab 1983-2025 (1982 borders)::rain-fed")]
assert all(a > 0 for a in st); n_strong = {5: "five"}.get(len(st), str(len(st)))
both = U[U.unirrigated_share_official.notna() & U.rainfed_share_gfsad.notna()]
agree = float(((both.unirrigated_share_official >= .5) == (both.rainfed_share_gfsad >= .5)).mean())
n_el = S["composite::Punjab 2001-2025::rain-fed::El Nino"]["years"]

txt = f"""# Results: can El Niño, winter rain and February greenness forecast district wheat yields in Pakistan?

Every number here is written by `scripts/09_write_results.py` from the files in `out/`. The plan, the models and the verdict rule
were fixed in [`PLAN.md`](PLAN.md) before any yield was compared with any climate value. Run date: 23 December 2026.

## Verdict by the pre-set rule

**Not useful, at both forecast dates and in every group.** The rule asked for a leave-one-year-out error at least 10% below
"the district is on its own trend", with a 95% interval above zero. No model met it.

| Districts | Group | District-years | Error of trend baseline (points) | Error of model (points) | Error cut, with 95% interval | Verdict |
|---|---|---|---|---|---|---|
{row("Punjab", "rain-fed", D, "Punjab, late December")}
{row("Punjab", "irrigated", D, "Punjab, late December")}
{row("Punjab", "all", D, "Punjab, late December")}
{row("Punjab", "rain-fed", M, "Punjab, 1 March")}
{row("Punjab", "irrigated", M, "Punjab, 1 March")}
{row("Punjab", "all", M, "Punjab, 1 March")}
{row("Pakistan (4 provinces)", "rain-fed", D, "Four provinces, late December")}
{row("Pakistan (4 provinces)", "irrigated", D, "Four provinces, late December")}
{row("Pakistan (4 provinces)", "all", D, "Four provinces, late December")}
{row("Pakistan (4 provinces)", "rain-fed", M, "Four provinces, 1 March")}
{row("Pakistan (4 provinces)", "irrigated", M, "Four provinces, 1 March")}
{row("Pakistan (4 provinces)", "all", M, "Four provinces, 1 March")}

"Error" is the root mean squared error of the yield anomaly (the gap between a district's yield and its own trend, in percent).
The December model is ONI + October to December rain. The March model adds November to February rain, mid-February NDVI
(satellite greenness) and February maximum temperature. Harvest years {sp['years'][0]} to {sp['years'][1]}. Full table: `out/skill.csv`.

**In plain words.**
- **Irrigated districts** grow about {p(1 - S['share_of_production_rainfed_units'], 0)} of the wheat in this panel. There, every model was
  slightly worse than assuming the trend. Knowing the whole season's weather afterwards did not help either
  (rain to March and March heat: {x3}).
- **Rain-fed Punjab** (Attock, Chakwal, Jhelum, Rawalpindi, Islamabad) is where a signal should be, and there is a hint of one. By
  1 March the main model cut the error by {sk("Punjab", "rain-fed", M)[1]}. Mid-February NDVI alone cut it by {t_m1}. Both intervals
  include zero, so by the rule this is not yet usable.
- **El Niño on its own says very little.** ONI alone cut the error in rain-fed Punjab by {sk("Punjab", "rain-fed", "D1 ONI")[1]}.
- **Province totals get worse, not better.** For Punjab's area-weighted yield, the December model raised the error by
  {agg("Punjab", "Punjab", D)} and the March model by {agg("Punjab", "Punjab", M)}.

## Data found

- **Source.** Pakistan Bureau of Statistics, agriculture statistics portal (https://na.data.gov.pk/crops/home): wheat area,
  production and yield for every district, 1981-82 to 2024-25 (harvest years 1982 to {O['last_yield_year']}). The 2025-26 harvest is
  not published there yet.
- **Gaps filled** from the PBS book *Crops Area and Production by Districts, 1981-82 to 2008-09* (Rawalpindi 1982 to 2009 and a
  few small districts). The portal returns nothing for those district-years.
- **Checks between sources.** Portal against the PBS book: {p(X.iloc[0].share_equal_within_rounding)} of {int(X.iloc[0].district_years)}
  district-years have the same area and {p(X.iloc[1].share_equal_within_rounding)} the same production. Portal against the AMIS Punjab
  pages (2008 to 2014): {p(X.iloc[2].share_equal_within_rounding)} and {p(X.iloc[3].share_equal_within_rounding)}. Portal against the Crop
  Reporting Service Punjab final estimate (2024 and 2025): {p(X.iloc[5].share_equal_within_rounding, 0)} for production.
- **Units.** {sa['units']} districts with constant borders and at least 15 harvest years: Punjab {sa['by_province']['Punjab']} (with
  Islamabad), Khyber Pakhtunkhwa {sa['by_province']['Khyber Pakhtunkhwa']}, Balochistan {sa['by_province']['Balochistan']}, Sindh
  {sa['by_province']['Sindh']}. They hold {p(S['panel_share_of_national_production'], 1)} of national wheat production in 2021 to 2025.
  Left out for too few years: {", ".join(drop)}. Crosswalk: `out/crosswalk.csv`.
- **Rain-fed flag.** Official un-irrigated share of wheat area, 2010-11 to 2013-14 (AMIS Punjab pages, all provinces). Rain-fed
  means half or more. {sa['rainfed_units']} districts are rain-fed, {sp['rainfed_units']} of them in Punjab. Rain-fed districts produce
  {p(S['share_of_production_rainfed_units'])} of the wheat. The satellite cropland map (GFSAD1000) agreed with the official flag in only
  {p(agree, 0)} of the districts, so it was not used.
- **Climate.** CHIRPS version 3 rain, ERA5-Land maximum temperature, MODIS Terra NDVI, all averaged over cropland, through Earth
  Engine. ONI and RONI from NOAA CPC. Every table and its address: `out/sources.csv`.

## Other models (shown, but they do not change the verdict)

Rain-fed Punjab, error cut with 95% interval: October to December rain alone {t_d2}; NDVI alone {t_m1}; rain + NDVI + February heat
{sk("Punjab", "rain-fed", "M2 rain + NDVI + Feb heat")[1]}; the same with CHIRPS version 2 rain {sk("Punjab", "rain-fed", "M2v2 rain (CHIRPS v2) + NDVI + Feb heat")[1]};
the main March model with RONI in place of ONI {sk("Punjab", "rain-fed", "M3r RONI + rain + NDVI + Feb heat")[1]}.
Adding ONI to rain made the December forecast worse ({sk("Punjab", "rain-fed", D)[1]} against {t_d2} for rain alone).

**Longer record** (in the plan: December models from the 1980s). Punjab with 1982 borders, harvests {sl['years'][0]} to {sl['years'][1]},
{sl['units']} units, 3 of them rain-fed. ONI + October to December rain: rain-fed {sk(0, "rain-fed", D, True)[1]}, irrigated
{sk(0, "irrigated", D, True)[1]}. ONI alone: rain-fed {sk(0, "rain-fed", "D1 ONI", True)[1]}. Forty-three years do not rescue it.

**Aqua check** (in the plan, because Terra stopped on 1 December 2026). Punjab, harvests 2003 to 2025, rain-fed districts: Aqua NDVI of
10 to 25 February alone {aq("A1 Aqua NDVI")}; Terra NDVI on the same years {aq("M1 NDVI")}; the main March model with Aqua NDVI
{aq("A3 ONI + rain + Aqua NDVI + Feb heat")}. Aqua NDVI alone clears both bars of the rule on these 23 years. It is one of
several side models and not the model named in the plan, so the verdict stands. It is the best lead for the March update, and
Aqua can replace Terra there.

## What happened in El Niño, neutral and La Niña winters (description, not a forecast)

Mean yield anomaly, weighted by expected production, with a 95% interval from resampling years. Winters are classed by the
December to February ONI (El Niño at +0.5 °C or more, La Niña at −0.5 °C or less).

| Districts | Group | El Niño | Neutral | La Niña |
|---|---|---|---|---|
{comp_row("Punjab 2001-2025", "rain-fed")}
{comp_row("Punjab 2001-2025", "irrigated")}
{comp_row("Punjab 2001-2025", "all")}
{comp_row("Punjab 1983-2025 (1982 borders)", "rain-fed")}
{comp_row("Punjab 1983-2025 (1982 borders)", "irrigated")}
{comp_row("Pakistan (4 provinces) 2001-2025", "rain-fed")}
{comp_row("Pakistan (4 provinces) 2001-2025", "all")}

- Rain-fed yields were higher on average in El Niño winters, which fits the wetter winters found in `../enso-indus-ndvi`. Every
  interval includes zero.
- Winters with an ONI of +1.5 °C or more, rain-fed Punjab (1982 borders): {strong("Punjab 1983-2025 (1982 borders)", "rain-fed")}.
  All {n_strong} were above trend. But the El Niño winter of 2010 (ONI {y2010.oni_djf:+.1f}) gave {y2010.anom_weighted:+.0f}% in
  rain-fed Punjab.
- The same winters for all of Punjab: {strong("Punjab 1983-2025 (1982 borders)", "all")}. Irrigated yields did not follow ENSO.

## One regression table (all years, standard errors clustered by year)

Yield anomaly in percent. "x rain-fed" is the extra effect in rain-fed districts. Rain and heat are in standard deviations.

| Term | Punjab 2001 to 2025 ({S['reg::Punjab 2001-2025::(1) ENSO only::oni_djf']['clusters']} years) | Punjab 1983 to 2025 ({S['reg::Punjab 1983-2025 (1982 borders)::(1) ENSO only::oni_djf']['clusters']} years) |
|---|---|---|
| ONI, per °C, ENSO only | {reg("Punjab 2001-2025", "(1) ENSO only", "oni_djf")} | {reg("Punjab 1983-2025 (1982 borders)", "(1) ENSO only", "oni_djf")} |
| ONI x rain-fed, ENSO only | {reg("Punjab 2001-2025", "(1) ENSO only", "oni_x_rf")} | {reg("Punjab 1983-2025 (1982 borders)", "(1) ENSO only", "oni_x_rf")} |
| ONI x rain-fed, with rain and heat in the model | {reg("Punjab 2001-2025", "(2) ENSO + rain + March heat", "oni_x_rf")} | {reg("Punjab 1983-2025 (1982 borders)", "(2) ENSO + rain + March heat", "oni_x_rf")} |
| November to March rain | {reg("Punjab 2001-2025", "(2) ENSO + rain + March heat", "rain_nm_z")} | {reg("Punjab 1983-2025 (1982 borders)", "(2) ENSO + rain + March heat", "rain_nm_z")} |
| Rain x rain-fed | {reg("Punjab 2001-2025", "(2) ENSO + rain + March heat", "rain_x_rf")} | {reg("Punjab 1983-2025 (1982 borders)", "(2) ENSO + rain + March heat", "rain_x_rf")} |
| March maximum temperature | {reg("Punjab 2001-2025", "(2) ENSO + rain + March heat", "tmax_mar_z")} | {reg("Punjab 1983-2025 (1982 borders)", "(2) ENSO + rain + March heat", "tmax_mar_z")} |

- Winter rain clearly moves rain-fed yields. ENSO adds nothing once rain is in the model. The digest of 4 December found the same pattern for India's rice.
- A hot March goes with lower yields in the long record. March heat is not known on 1 March.
- These are fits to all years. They explain the past better than they forecast a year that was left out.

## Outlook for the harvest of April to May 2027, as of 23 December 2026

**No reliable signal yet.** By the rule, no district gets an expected anomaly, and no tonnes are given for provinces or the country.

What is known today:
- **ENSO.** September to November ONI is {oni['value']:+.2f} °C, the highest in the record since {oni['record_start']} (the next highest
  was {oni['largest_before']:+.2f} before the {oni['largest_before_harvest_year']} harvest). RONI is {roni['value']:+.2f}, the second
  highest (after {roni['largest_before']:+.2f} before the {roni['largest_before_harvest_year']} harvest).
- **Rain so far.** October to November 2026 over rain-fed Punjab cropland: {rf['rain_oct_nov_2026_mm_chirps3']:.0f} mm in CHIRPS version 3
  (normal {rf['rain_oct_nov_normal_mm_chirps3']:.0f} mm) and {rf['rain_oct_nov_2026_mm_chirps2']:.0f} mm in version 2 (normal
  {rf['rain_oct_nov_normal_mm_chirps2']:.0f} mm). Weighted by wheat area, Punjab had {PV.loc['Punjab'].rain_oct_nov_pct_of_normal_chirps3_cropweighted:.0f}%
  of normal (version 3) or {PV.loc['Punjab'].rain_oct_nov_pct_of_normal_chirps2_cropweighted:.0f}% (version 2), and Sindh
  {PV.loc['Sindh'].rain_oct_nov_pct_of_normal_chirps3_cropweighted:.0f}% or {PV.loc['Sindh'].rain_oct_nov_pct_of_normal_chirps2_cropweighted:.0f}%.
  The two versions disagree on size, so treat "wet autumn in Punjab" as the finding, not the exact figure. December is not in the archive yet.
- **The honest range.** In 80% of past years, a rain-fed Punjab district ended between about {rf['past_p10']:+.0f}% and {rf['past_p90']:+.0f}%
  of its trend, and a typical irrigated Punjab district between {ir['past_p10_median']:+.0f}% and {ir['past_p90_median']:+.0f}%. Punjab as a
  whole ended between {PV.loc['Punjab'].past_anomaly_p10_pct:+.1f}% and {PV.loc['Punjab'].past_anomaly_p90_pct:+.1f}%, and the four provinces
  together between {PV.loc['Pakistan (4 provinces)'].past_anomaly_p10_pct:+.1f}% and {PV.loc['Pakistan (4 provinces)'].past_anomaly_p90_pct:+.1f}%.
  One percent of the panel's trend production is about {PV.loc['Pakistan (4 provinces)'].one_percent_of_trend_production_000t / 1000:.2f} million tonnes
  at the 2021 to 2025 mean area. This is a unit for reading the range, not a forecast.
- **What the failed December model would say**, for the record only: {rf['not_reliable_d3b_oni_pct']:+.0f}% for rain-fed Punjab with ONI
  ({rf['not_reliable_d3b_roni_pct']:+.0f}% with RONI) and {ir['not_reliable_d3b_oni_pct']:+.1f}% for irrigated Punjab. It is not used. It
  failed the test, and this winter's ONI lies beyond every value it was fitted on (highest in 2001 to 2025: {oni['largest_in_test_2001_2025']:+.2f}).

District table: `out/outlook_2027.csv` (trend yield, past 80% range, rain so far, and the unused model number marked `not_reliable`).

**What 1 March can add.** In the test, the 80% range of errors in rain-fed Punjab was {R['Punjab::rain-fed']['trend_only_p10']:+.0f} to
{R['Punjab::rain-fed']['trend_only_p90']:+.0f} points with the trend alone and {R['Punjab::rain-fed']['march_main_err_p10']:+.0f} to
{R['Punjab::rain-fed']['march_main_err_p90']:+.0f} with the March model. For irrigated Punjab it stayed at about
{R['Punjab::irrigated']['trend_only_p10']:+.0f} to {R['Punjab::irrigated']['trend_only_p90']:+.0f}. So the March update may narrow the picture
for the Potohar districts. It is not expected to say anything about the irrigated crop.

## Update calendar

| Date | What arrives | What to run |
|---|---|---|
| 5 to 10 January 2027 | NOAA CPC October to December ONI. CPC's ENSO discussion is on 14 January. | `05_get_enso.py` |
| 15 to 25 January 2027 | December rain in CHIRPS version 3 (on 23 December the Earth Engine archive ended on 30 November) | `YEARS=2027 python3 scripts/04_extract_climate.py`, then 06 to 10 |
| Late January 2027 | IGC call for proposals opens | see `FUNDING.md` |
| 8 to 12 March 2027 | Aqua NDVI composite of 10 to 25 February and February temperature, if the archive keeps its present delay | 04, then 06 to 10 (NDVI-only reading for rain-fed Punjab) |
| 20 to 25 March 2027 | February rain, so the full "1 March" model runs some weeks after its nominal date | 04, then 06 to 10 |
| 8 to 12 April 2027 | March temperature and hot days (description only) | 04, 06, 07 |
| Late 2027 | Official 2026-27 district yields | score this outlook against them and add the year to the test |

## Limits

- **Few years.** {sp['years'][1] - sp['years'][0] + 1} harvests and {n_el} El Niño winters since 2001. The intervals are wide for that reason.
- **Few rain-fed districts in Punjab** ({sp['rainfed_units']}), and they move together, so they count for much less than
  {S['skill::Punjab::rain-fed::' + D]['n']:.0f} independent observations.
- **Official yields.** They are estimates from crop-cutting samples, are revised, and some series repeat a value across years.
  Yields in Khyber Pakhtunkhwa and Balochistan are very noisy (baseline error of {S['skill::Pakistan (4 provinces)::rain-fed::' + D]['rmse_baseline']:.0f}
  points in rain-fed districts), which swamps the four-province test.
- **The newest harvest (2026) is missing**, so the 2027 trend is extended two years past the data.
- **Irrigated does not mean independent of weather.** Canal supply, groundwater, sowing dates after cotton and rice, fertiliser
  and prices all move yields and none are in the models.
- **Straight-line models, one slope per group.** A district-specific or non-linear response was not tested.
- **The "1 March" date is the date of the information.** With the archives used here it can be delivered around 22 March.
- **Rain products disagree.** CHIRPS versions 2 and 3 differ a lot for October 2026 in northern Punjab.
- The mid-March and after-season models (names starting with X) were added after the first run. They are exploratory.
  Later NDVI did not beat the earlier composite (rain-fed Punjab: {x1}).

## What failed or could not be done

- The PBS portal returns empty replies for some districts and for 2004-05 to 2008-09 by year. Both routes were merged and the PBS
  book filled the rest. Districts of Gilgit-Baltistan and Azad Jammu and Kashmir have no wheat series on the portal.
- The Crop Reporting Service Punjab website did not answer (HTTP 503), so district tables for 2025-26 were not found.
- Sindh and Khyber Pakhtunkhwa crop reporting sites were not searched, because the PBS portal already covers those provinces.
- The India outside check ("if time allows" in the plan) was not run.

## Figures

- `figures/fig1_anomaly_by_year.png`: rain-fed and irrigated Punjab yield anomalies by year, with El Niño and La Niña winters shaded.
- `figures/fig2_skill.png`: error cut of each model with its 95% interval.
- `figures/fig3_composite.png`: yield anomaly by type of winter, 1983 to 2025, one dot per year.
- `figures/fig4_forecast_vs_actual.png`: forecast against outcome in rain-fed Punjab.
"""
open(os.path.join(c.ROOT, "results.md"), "w").write(txt)
print("results.md written,", len(txt.split()), "words")
