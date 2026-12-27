# Moving from CHIRPS version 2 to version 3 in Pakistan

CHIRPS is the rainfall record behind many drought triggers and crop insurance contracts. Version 2 gets its last data
for December 2026. After that only version 3 is updated. This project asks what changes for Pakistan's 126 districts
when you switch.

## Answer

1. **Use version 3 only from 1999 on.** Before July 1998 it shows storms over Pakistan that did not happen.
2. **Set every trigger again on version 3's own history.** An old threshold fed with version 3 rain fires too often:
   7 times in 27 monsoons when it should fire 5 times, and nearly 9 times in winter.
3. **Never mix the two versions in one series.**
4. From 1999 on, version 3 is a fair choice for the monsoon. It sits closer to an independent weather model
   (ERA5-Land) than version 2 in 85 of 126 districts. In winter the two are about equal (44 of 126).

![Maps of December 1987 and false rain by year](figures/false_storms.png)

## The false storms

I counted land where version 3 has a wet month and neither version 2 nor ERA5-Land does (`false_storms.py`).

| | Jan 1981 to Jun 1998 | Jul 1998 to Dec 2025 |
|---|---|---|
| Months with 5,000 km² or more of such rain | 35 of 210 | 3 of 330 |
| Total area over all months | 1,380,000 km² | 97,500 km² |

The largest one, December 1991, covers 279,000 km², about a third of the country.

**Rain gauges agree that these storms are false.** I compared the ten worst months before July 1998 with the station
files that the makers of CHIRPS publish (`gauge_check.py`, 329 gauge-months).

| | Gauges | Version 3 | Version 2 |
|---|---|---|---|
| Mean rain in the ten months, mm | 26.6 | 47.0 | 24.6 |
| December 1987, 36 gauges, mm | 2.8 | 44.7 | 11.2 |
| December 1991, 32 gauges, mm | 8.3 | 57.8 | 16.8 |

Single places are worse. Quetta airport measured 82 mm in December 1992. Version 3 says 476 mm.

Two later months look the same in the maps but are different. In June 2013 and June 2017 the gauges side with
version 3. So its extra rain since 1998 is mostly real.

**Likely cause.** Until July 1998 the global archives held almost no satellite images taken from above the Indian Ocean.
India had a satellite there, but its images entered the archives for one year only. So Pakistan lay at the edge of view
of satellites placed over Africa and the Pacific, and at the edge they see too much cloud
([NASA](https://science.larc.nasa.gov/gewex-srb/known-data-irregularities)). In June 1982 and February 1992 the false
rain sits in a sharp band where the Japanese satellite's view ends (`seam_scan.py`). This fits the pattern. It is not
proof.

**What was already known.** The makers mention
[a long coverage gap over part of Central Asia through 1997](https://www.nature.com/articles/s41597-026-07096-4).
NCAR's guide warns of
["a distinct data artifact"](https://climatedataguide.ucar.edu/climate-data/chirps-climate-hazards-infrared-precipitation-station-data-version-3)
in the gap years. UN OCHA found
[a seam near 72°E](https://ocha-dap.github.io/ds-precip-intercomparison/report) in the trends and calls its cause "not
established". I found nobody who names the storms over Pakistan, counts them, or checks them against gauges. That
search was short.

## What changes for a drought trigger

The trigger fires in the driest fifth of seasons. Clean years only, 1999 to 2025: 27 seasons, so 5 should fire.

| | Monsoon (Jun to Sep) | Winter (Nov to Mar) |
|---|---|---|
| Version 3 rain compared with version 2, median district | +8% | +2% |
| Dry seasons on which both versions agree | 76% | 76% |
| Times an old version 2 threshold fires with version 3 rain | 7.0 | 8.7 |
| Districts where it fires at least 50% more often | 37 of 126 | 66 of 126 |
| Districts where version 3 is closer to ERA5-Land | 85 of 126 | 44 of 126 |

The version matters for 2026 too. The last monsoon counts as dry in 9 districts with version 2 and in 17 with version
3. Only 6 are on both lists.

**I picked the clean years after I saw the false storms.** My first plan, written in `extract.py` before any result,
used 1981 to 2025. With those years the old threshold fires 11.3 times in the monsoon and 14.8 times in winter instead of
9, and the winter trend changes sign in 62 of 126 districts. Those numbers are worse because the false storms are in
them.

## Where the money is

- **A service.** Anyone in South Asia with a drought trigger or a crop insurance contract on version 2 has to set it again
  in January 2027. That is a paid job and fits next to the [risk screen](../risk-brief/). I have not spoken to a buyer.
- **An abstract, ready to send:** [EO4Agri](../../applications/eo4agri-2027/abstract-rainfall-triggers.md), 15 January, no
  fee. IUGG 2027 (16 February) offers USD 500 for travel to authors from countries like Pakistan.
- **A note to the makers of CHIRPS** is in [NOTE_TO_CHC.md](NOTE_TO_CHC.md). Nobody has sent it.

## Limits

- ERA5-Land is a weather model, not the truth. It is weak on monsoon rain.
- The gauge check uses stations that also feed CHIRPS. That should favour both versions, and version 3 still misses.
- Gauges are few in the mountains. For Gilgit-Baltistan and Chitral I cannot say which version is better.
- On rain-fed wheat yields neither version wins (25 districts, 1982 to 2025: median correlation 0.30 for version 2
  and 0.26 for version 3, and the difference could be zero).
- The count of false rain depends on my cut-offs, which are in the code. Other cut-offs give other areas. The drop in
  1998 stays, because it is 14-fold.
- This page covers Pakistan only. **The same test for 71 countries is in [trigger-switch](../trigger-switch/)** (27 December).
  In most of them the error goes the other way: old levels fire too rarely. Ten other countries have false storms before
  July 1998 too.

## What it changed in this repository

- **Risk screen:** its rain record started in 1981. It now starts in 1999. Four of 12 sample sites changed a rating.
- **Wheat outlook:** 20 districts had false rain in the 1992 harvest year. None is rain-fed, so the result stands.
- **Flood payout triggers and the atlas:** not affected (later years, or version 2).

## Run it

```bash
python3 extract.py && python3 extract_era5.py     # Earth Engine, under a minute
python3 analyse.py && python3 judge.py && python3 yield_check.py
python3 false_storms.py && python3 seam_scan.py && python3 gauge_check.py
python3 clean_years.py && python3 figure.py
```

A short version for any country is in `../../starter/2026-12-25_chirps_switch.py`.

Data: CHIRPS v2 and v3 (Climate Hazards Center, UC Santa Barbara), ERA5-Land (Copernicus), geoBoundaries districts.
