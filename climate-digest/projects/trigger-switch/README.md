# Trigger switch check: old drought triggers on the new rain data

CHIRPS is the satellite rain record behind many drought insurance contracts and early aid plans. Version 2 ends with the
data for December 2026. After that only version 3 is updated. This tool shows, for 5,329 districts in 71 countries, what
happens when a trigger level set on version 2 gets version 3 rain. It also gives the new level.

**Open the tool:** [private page](https://claude.ai/artifact/BP68XsWW2cXufdovvGTFhh) (share it from there), or run
`python3 -m http.server` in [`page/`](page/) and open `localhost:8000`.

![World map of districts: red fires too rarely, blue too often](page/world.png)

*Red: the old level fires at most two thirds as often as planned. Blue: at least one and a half times as often. Grey: close to
plan. Pale: not tested.*

## Answer

1. **In half of the districts (50%) the old level fires too rarely.** In 13% it fires too often. In 5% it would not have
   fired in any past season. People who are covered would wait for money that does not come.
2. **The direction depends on the country.** My first test covered Pakistan, where old levels fire too often. In most other
   countries it is the other way round. So nobody can use one correction factor for all.
3. **Ethiopia, Ghana and El Salvador change most.** In Ethiopia's main season the level fires twice in 45 years in the middle
   zone, instead of nine times. In 30% of zones it never fires.
4. **Afghanistan and Timor-Leste go the other way.** There, three out of four areas fire too often.
5. **The kind of trigger matters as much as the place.** A level for the whole season mostly fires less often. A level for
   the driest month mostly fires more often (table below). "Use percent of average" helps only for whole seasons.
6. **Even with a new level, about one in four dry seasons is a different year** (28%). In Nepal and Cambodia it is more than half.
7. **In 11 countries, start in 1999.** Before July 1998 version 3 shows storms there that neither version 2 nor ERA5-Land has:
   Afghanistan, Djibouti, Eritrea, India, Iran, Iraq, Myanmar, Pakistan, Somalia, Syria, Uzbekistan.

| Main season of each country | Districts | Too rarely | Too often | Same dry seasons |
|---|---|---|---|---|
| West and Central Africa | 695 | 48% | 8% | 78% |
| East Africa | 1,008 | 51% | 7% | 72% |
| Southern Africa and DR Congo | 1,112 | 63% | 4% | 77% |
| Asia | 1,582 | 36% | 27% | 66% |
| Latin America | 775 | 58% | 13% | 72% |
| Pacific | 157 | 52% | 10% | 76% |

| Kind of trigger, once in 5 seasons | Too rarely | Too often |
|---|---|---|
| Season total, in millimetres | 50% | 13% |
| Season total, in percent of each version's own average | 8% | 11% |
| Driest month, in percent of the old average | 17% | 31% |
| Driest month, in percent of each version's own average | 3% | 39% |

The driest-month test covers 5,054 districts that have at least two months with 30 mm or more in an average year.

All countries and both seasons: [`data/countries.csv`](data/countries.csv). Every district with its old and new level:
[`data/districts.csv`](data/districts.csv). Countries with false storms: [`data/false_storms.csv`](data/false_storms.csv).

## Two programmes that run today, replayed

Both publish their rules. Code: [`live.py`](live.py). Every year: [`data/live_mauritania.csv`](data/live_mauritania.csv) and
[`data/live_malawi.csv`](data/live_malawi.csv).

**Mauritania** ([UN plan of 17 April 2026](https://www.unocha.org/publications/report/mauritania/mauritania-anticipatory-action-framework-drought-2026),
USD 2.5 million, valid for 2026 and 2027). It pays when the country's average rain since 1 July is below 6.6, 13.6, 22.6, 31.9
or 41.7 mm on 20 July, 31 July, 10, 20 or 31 August.

- On version 2 my replay gives the same years as the UN's own table for 2001 to 2025: 2002, 2011, 2014, 2017, 2019.
- On version 3 the same limits also pay in 2007 and 2021: seven years instead of five.
- In 2026 version 3 falls below a limit on 20 July, one month before version 2. The money had already been released in spring,
  [because of the forecast](https://cerf.un.org/what-we-do/allocation/2026/summary/CERF-MRT-26-RR-1526).
- Version 2 ends before the 2027 season. With limits of the same rank on version 3 (5.2, 13.2, 23.4, 34.4, 39.7 mm) the plan
  would pay in six of the 25 years. The five original years plus 2021.

**Malawi** ([handbook of November 2024](https://www.financialprotectionforum.org/sites/default/files/2025-11/Social%20Support%20for%20Resilient%20Livelihoods_12Nov_FINAL.pdf),
cash for poor households in eight districts, insured since 2023/24). The full season index pays when any 30 days between
1 November and 10 April bring less than 10% to 35% of the average, depending on the district.

- The handbook does not name the CHIRPS version. The averages it prints fit version 2 for 1992 to 2021 (2.5% off on average).
  The best fit of version 3 is 7.5% off.
- Over 45 seasons the eight districts pay 54 times on version 2 and 66 times on version 3. In Nsanje 10 times instead of 5.
- In the drought of 2023/24 four districts stay one to five points above their limit on version 2. On version 3 they pay.
  So the new version is not simply worse. It is different, and the limits must fit it.
- My district averages are close to the official ones, not equal. A season within a point or two of the limit could go either
  way. The programme also has an early index on other rain data and an evidence review. It did pay in 2023/24.

## Does the answer depend on my choices?

| Setting | Too rarely | Too often | Never |
|---|---|---|---|
| **Once in 5 seasons (the main test)** | **50%** | **13%** | **5%** |
| Once in 3 seasons | 45% | 8% | 2% |
| Once in 10 seasons | 50% | 20% | 10% |
| Once in 5, all countries from 1999 | 48% | 17% | 8% |
| Once in 5, all countries from 1981 | 51% | 12% | 4% |

The cause is mostly simple: version 3 has more rain. It is wetter than version 2 in 75% of the districts, by 6% in the middle
district. A few percent is enough, because the driest fifth lies close to the average.

I set the rules before I saw any trigger result (top of [`analyse.py`](analyse.py) and [`live.py`](live.py)). One rule came later: which countries start
in 1999. I set it after I saw the storm counts, and before the trigger results.

## Is this new?

The makers of CHIRPS compare the two versions in [their paper](https://www.nature.com/articles/s41597-026-07096-4). UN OCHA
published [a global comparison](https://ocha-dap.github.io/ds-precip-intercomparison/report) of rain records and says that
version 3 is wetter. I found no list that says, district by district, what an old version 2 level does with version 3 rain. The
closest is an [early-warning project in Iraq](https://github.com/HusseinMishbak/iq-agews) (12 December 2026) that compares the two versions
for 18 governorates, each against its own past. My search covered public pages in English and French only.

## Who would use or pay for this

[`programmes.csv`](programmes.csv) lists programmes that name CHIRPS in a public trigger, with the sentence and the source. The
strongest cases are these:

| Who | Rule | CHIRPS version |
|---|---|---|
| UN OCHA and CERF, Mauritania | fixed millimetres, whole country | 2, through the data file it names |
| Government of Malawi, World Bank, African Risk Capacity | driest 30 days, eight districts | not named; the averages fit version 2 |
| WFP and African Risk Capacity, Burkina Faso, Mali, Niger | drought index of the rainy season | "CHIRPS2" for Burkina Faso, else not named |
| WFP and INAM, Mozambique | drought index by district | 2 |
| Welthungerhilfe, Zimbabwe | drought index in three districts | not named; the plan says the threshold will be assessed again |
| FAO SWALIM, Somalia | drought index by district | not named |

- **Nobody has been contacted, and nobody has said that they would pay.** The offer would be small and clear: replay one
  programme on version 3, give the new limits, and list the years that change. Two short letters are ready in
  [`LETTERS.md`](LETTERS.md).
- Only two public statements on moving to version 3 turned up: UN OCHA for flood triggers in Uganda (planned), and the crop
  water index of USGS and FEWS NET (done).
- **Prizes and calls:** the [EO4Agri 2027 abstract](../../applications/eo4agri-2027/abstract-rainfall-triggers.md) (15 January, no fee)
  uses these results. The IUGG 2027 assembly takes abstracts until 16 February (fee of about USD 500, so only with a grant).

## Limits

- This does not say which version is right in your district. Against the weather model ERA5-Land, version 3 has the closer
  ranking of seasons in 63% of districts. ERA5-Land is a model, not the truth.
- Areas are whole districts, or provinces in 15 countries with many districts. Real contracts often use small grid cells,
  ten-day windows or a crop model. The same code works on any set of areas. The "driest month" test uses calendar months.
- Seasons are my choice per country ([`countries.csv`](countries.csv)). In the tool you can pick any months.
- A new level is not exact. The tool shows how far it could move with other past seasons.
- The false storms were checked against rain gauges for Pakistan only ([how](../chirps-switch/)).
- Names and borders come from geoBoundaries and are not a statement on any border.

## Run it

```bash
python3 extract.py          # Earth Engine, about 6 minutes for all 71 countries
python3 false_storms.py     # about 1 minute
python3 analyse.py          # writes data/
python3 page_data.py        # writes page/data and the pictures
python3 live.py get         # rain for Mauritania and Malawi, about 20 seconds
python3 live.py             # writes data/live*.csv, data/live.json
python3 -m pytest -q tests  # 17 checks; one compares the page with Python for all 6,618 district seasons
```

`switch.py` holds the arithmetic and needs only numpy. To test your own areas, give `compare()` two tables of seasonal rain.

Data: CHIRPS v2 and v3 (Climate Hazards Center, UC Santa Barbara). ERA5-Land (contains modified Copernicus Climate Change
Service information 2026). geoBoundaries (CC BY 4.0).
