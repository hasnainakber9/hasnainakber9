# Mountain Watch: Gilgit-Baltistan and Chitral

Live dashboard: https://claude.ai/artifact/QfsA2Enstp1NuCEXN6kXXt

Satellite indicators for Pakistan's northern mountains:
- **This winter so far.** MODIS snow-covered share since 1 Oct, compared with the same dates in 2001–2025, for each district.
- **Snow → summer greenness.** This tests the likely mechanism behind the EGU result that summer NDVI in Gilgit-Baltistan follows spring El Niño.
- **High-altitude lakes.** Share of the lake footprint above 3,500 m under water each year, 1993–2021 (JRC Global Surface Water).
- **Who lives through these winters.** Women aged 15–49 and girls aged 10–14 by district (WorldPop), with the January night temperature and freezing nights where they live (MODIS Aqua). Script: `extract_exposure.py`.
- **What flood-affected villages in Chitral report about women.** From IOM's village assessments; see `../flood-villages-women/`.

## Run
```bash
python3 extract_ee.py units ndvi snow todate lakes   # Earth Engine (EE_PROJECT / EE_SERVICE_ACCOUNT_KEY)
python3 analyze.py                                   # -> out/*.csv (the dashboard's data files)
```
Weekly refresh of the current season: `python3 extract_ee.py todate_aqua && python3 analyze.py`. Then
re-upload `out/season_now.csv` and `out/season_to_date_history.csv` to the dashboard and point the
`season_now` and `snow_history` datasets at the new files.

## Update, 4 Dec 2026
- **Terra stopped collecting data on 1 Dec 2026.** The snow record (MOD10A2) ends with the composite of 17 Nov (at most one more).
  The NDVI record (MOD13A3) also stops. To continue, build 8-day composites from Aqua's daily `MODIS/061/MYD10A1`,
  calibrate them against Terra over the overlap years, and plan a VIIRS bridge. Exposure uses Aqua's MYD11A2 and is unaffected for now.
- Snow cover 1 Oct – late Nov: Gilgit-Baltistan +11.9 points above the 2001–2025 normal, still the highest of 26 winters;
  records in Diamer, Kharmang, Ghanche, Nagar and Hunza.
- **ERA5-Land check** (`era5land_pull.py`, `era5land_check.py`, data in `data/era5land_monthly.csv`): October 2026 snowfall was
  ordinary (38 mm, 16th of 27). Oct–Nov snowfall does not predict Mar–Apr cover (r = −0.02), but Oct–Feb snowfall does (r = 0.53;
  leave-one-winter-out RMSE 12% below climatology). ERA5-Land snow is unreliable over Karakoram glaciers (April SWE includes
  metres of permanent "snow"), so use anomalies only.

## Findings as of 27 Nov 2026
- Snow cover from 1 Oct to the composite starting 9 Nov 2026 (data to about 16 Nov) is **+12.6 percentage points** above
  normal across Gilgit-Baltistan (81.9% against a 69.3% mean), **the highest of 26 winters** (it was 2nd on 12 Nov).
- Six of the ten districts are at a record high for these dates: Diamer (+26.3), Kharmang (+19.7), Gilgit (+15.6),
  Ghanche (+14.7), Nagar (+7.6) and Hunza (+6.6). Astore and Shigar are 2nd, Skardu 3rd, and Chitral 2nd (+11.3).
  Ghizer is the exception (+6.7, 8th highest). This comes during a strong El Niño (ONI +2.46 for Aug–Oct).
- **An early start does not predict spring.** Across 2001–2026, snow cover from 1 Oct to mid-November is uncorrelated
  with Mar–Apr snow cover (r = 0.01 for the region; −0.07 to 0.19 by district), and in leave-one-winter-out tests it
  predicts Mar–Apr cover worse than the plain average in every area. Only February cover carries into spring
  (r = 0.47 for the region). Mar–Apr cover varies little (SD 2.2 points), so snow depth or water equivalent would be a
  better spring target. Script: `climate-digest/starter/2026-11-27_early_snow_predicts_spring.py`.
- Links, detrended, 2001–2026, with 95% block-bootstrap intervals:
  - Gilgit-Baltistan: spring ONI → spring snow r = 0.40 [0.18, 0.62]; spring snow → Jul–Aug NDVI r = 0.48 [0.22, 0.70].
  - Chitral: the same two links are 0.34 [0.07, 0.62] and 0.59 [0.28, 0.85].
  - The winter (Nov–Jan) ONI → winter snow intervals include zero.
- High-altitude lakes: the share under water rose by **+3.0 ± 1.8 percentage points per decade** (1993–2021, 27 usable years).

## Women and girls: findings as of 13 Nov 2026
- About **479,000** women and girls aged 10–49 live in the two regions: Gilgit-Baltistan 319,000 and Chitral 161,000.
- **99.8%** live where January nights average below freezing; 72% below −5 °C; 51% below −10 °C.
- They face about **117 freezing nights** per winter (of 151 from November to March).
- Two data choices matter, and both are documented in `extract_exposure.py`:
  - ERA5-Land was 7–15 °C too cold for valley towns, so night temperature comes from MODIS at 1 km.
  - The unconstrained WorldPop grid spreads people over uninhabited mountains, so the building-constrained grid is used.

## Caveats
- The women-and-girls figures are exposure estimates, not measures of harm. WorldPop is a model, not a census.
- MODIS sees the land surface only on clear nights, which run colder than cloudy ones.
- MOD10A2 can misclassify cloud as snow, which inflates autumn values.
- Snow-covered share is a fraction of the land the satellite could see, not of total land.
- Correlations over 26 years are associations, not proof of cause.
- GSW ends in 2021. Year-to-year lake coverage varies, so years with less than 60% of the footprint observed are dropped.

## Update, 11 Dec 2026: final Terra composite and the Aqua bridge
- Terra's last MOD10A2 composite starts 25 Nov 2026; the season-to-date tables in `out/` now end there. Gilgit-Baltistan
  closes Terra's record at +11.6 points, the highest of 26 winters, with 7 of its 10 districts at their record.
- `climate-digest/starter/2026-12-11_aqua_bridge_snow_record.py` compares Aqua daily snow (`MODIS/061/MYD10A1`, share of
  clear views with NDSI snow cover ≥ 10) with the Terra record for 1 Oct–1 Dec, winters 2003–2026: r = 0.92–0.96 in
  every unit, linear-fit error 1.3–4.1 points, and the same ranking for 2026–27. Aqua to 7 Dec puts Gilgit-Baltistan 2nd
  of 25 winters.
- Next: move `extract_ee.py` to Aqua with this calibration; NDVI from MOD13 to MYD13. Suomi NPP VIIRS ended on 2 Nov 2026,
  so the longer-term bridge is NOAA-20 `VJ110A1` (via `earthaccess`, not in Earth Engine).
- `MOD10A1F` (gap-filled) keeps producing granules after 1 Dec by carrying old views forward; never use them.

## Update, 18 Dec 2026: season-to-date feed now on Aqua
- `extract_ee.py --mode todate_aqua` pulls Aqua daily snow (`MODIS/061/MYD10A1`, share of clear views with NDSI snow
  cover ≥ 10) for 1 Oct to the latest Aqua day, winters 2003 onward. The normal is now 2003–2025 (23 winters) and the
  current winter is ranked among 24. Terra's final table is kept in `data/snow_to_date_terra_final.csv`.
- To 15 Dec: Gilgit-Baltistan 76.2% of clear views snowy (+12.3 points, 2nd highest of 24); records in Diamer, Ghanche,
  Gilgit and Kharmang. The dashboard text now says "2003–2025" and "daily MODIS Aqua images".
- NOAA-20 `VJ110A1` arrived in Earth Engine on 15 Dec (`NASA/VIIRS/002/VJ110A1`), so the next bridge can be built there
  rather than with `earthaccess`. The monthly and whole-winter charts and the NDVI pull still use Terra; switch them next.
- ENSO link extended: `climate-digest/starter/2026-12-18_strong_el_nino_gb_winter_precip.py` finds r = 0.28 between the
  Nov–Jan ONI and Nov–Mar ERA5-Land precipitation over Gilgit-Baltistan across 76 winters (0.35 for Chitral).
