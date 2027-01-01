# Forecast register: say it before, and keep it

Our projects make forecasts. A forecast counts only if nobody can change it later. This register stores a copy of each forecast, its rule for winning and losing, and the time. A hash links every entry to the one before it, so a changed number, a changed rule or a removed failure can be seen at once.

<!-- table -->
| Forecast | What it says | Compared with | Score from | Result |
|---|---|---|---|---|
| **Paraguay flood: which districts are reported next**<br>sealed 2026-12-27 11:38 UTC, `f871533e7df5` | 172 districts in order, list C (satellite and people together) is the main bet | chance (0.5), and the lists A and B alone | 2027-01-11 | open |
| **Mountain roads 2027: first snow-free day**<br>sealed 2026-12-27 11:38 UTC, `98e0fd252acb` | Babusar 15 May to 23 June, Deosai 25 May to 22 June, Shandur 14 April to 14 May, Burzil 13 June to 17 July, Khunjerab 27 April to 18 June | 8 of 10 past years were inside | 2027-08-01 | open |
| **Mountain roads 2027: do El Niño winters delay the roads?**<br>sealed 2026-12-27 11:38 UTC, `c8bfbd4f565c` | No. The usual date will be nearer to the truth than the date of the five most similar winters (usual date + 14 days at Babusar and Deosai, + 21 Shandur, + 11 Burzil, − 7 Khunjerab) | the average of the five most similar winters | 2027-08-01 | open |
| **Wheat 2027: yield in 103 districts**<br>sealed 2026-12-27 11:38 UTC, `73e12e154073` | Trend yield of each district, with a range that should hold 8 of 10 districts. On average 2.70 t/ha | last known yield of the district | 2027-09-01 | open |
| **Wheat 2027: does the El Niño equation help?**<br>sealed 2026-12-27 11:38 UTC, `2bc0dcbfde00` | No. The plain trend will be nearer than the trend changed by the El Niño equation (about −3% in the middle district) | trend x (1 + not_reliable_d3b_oni_pct/100) | 2027-09-01 | open |
| **Flood maps, monsoon 2027: which rule agrees best with the damage?**<br>sealed 2027-01-01 04:05 UTC, `1ecbc9dfea55` | The wet area above the middle value of the earlier years agrees at least as well with damaged houses as the usual mask | the usual mask (rule B), and the plain size of the wet area (rule A) | 2027-12-01 | open |
<!-- end -->

The full rule of each forecast is in [`register.json`](register.json), the sealed files are in [`sealed/`](sealed).

## Check it yourself

```bash
python3 seal.py check
```

It needs Python and nothing else. 13 tests: `python3 -m pytest tests`.

## Add a forecast, add a result

```bash
python3 seal.py add entries/6-new.json
```

```bash
python3 seal.py score roads-2027-window result.json
```

- A forecast without a rule or a comparison is refused. So is one whose result is already due.
- A result can be added once, and only after its date. Failures stay in the table.
- A new run of a forecast gets a new entry. The old one stays.

## Honest limits

- The time comes from our own clock and from the git history, not from a notary. For an outside witness, upload `register.json` to Zenodo: it gives a DOI with a date. A model is [this sealed set of 19 El Niño predictions for the Zambezi](https://doi.org/10.5281/zenodo.25421937).
- Six entries say little about skill. After about 20 they begin to.
- Two of the six say "the simple guess will beat the El Niño rule". That is what our tests found, and it can still be wrong.

## What it is for

It wins no prize by itself. It is evidence for applications that ask for a forecasting record, such as the open part-time research job at the [Forecasting Research Institute](https://forecastingresearch.org/careers/research-assistant) (from US$25 an hour, own words only), and for clients of the climate risk reports who ask how often we were right.
