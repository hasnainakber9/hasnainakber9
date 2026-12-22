# AOGS2027 (Singapore, 25–30 Jul 2027): abstract and funding request

**Deadline: 15 Jan 2027, 23:59 Singapore time (20:59 in Pakistan).** Strict, no extension.
Pages checked 23 Dec 2026: [abstract](https://www.asiaoceania.org/AOGS2027/SubmitAbstract.aspx),
[key dates](https://www.asiaoceania.org/AOGS2027/AttendeesKeyDates.aspx),
[for conveners](https://www.asiaoceania.org/AOGS2027/MoreConveners.aspx).

## Decide first: is it worth the money?
- **Each abstract costs SGD 85** (SGD 55 for members), paid when you submit. It is not refunded if the abstract is rejected and is
  "not waived under almost any circumstances".
- Funding requests close the same day (15 Jan) and are decided 8–12 March. They need an accepted abstract.
- At least one author must attend in person in Singapore. The site does not mention online talks.
- The same result can go to IUGG 2027 (16 Feb) instead; compare its abstract fee first.

## Steps
1. Sign up in the MARS portal on the AOGS site and open "My Abstracts".
2. Pick a Hydrological Sciences or Interdisciplinary session on snow, the cryosphere or seasonal prediction.
3. Paste the title and abstract (text only, 300 words at most). Pay the fee.
4. In the same portal, open "Funding Application" and send the request before 15 Jan.

## Title
A record early snow cover in the Karakoram says nothing about spring: 24 winters of MODIS Aqua in Gilgit-Baltistan

## Abstract (275 words)
Between 1 October and 17 December 2026, snow covered 76% of Gilgit-Baltistan in clear satellite views, against a normal of 64%. It was the second-highest early-winter cover in 24 winters, and four of ten districts set records. Early snow like this is often read as the promise of a good water year. We test that reading.

We use daily snow maps from MODIS Aqua for the winters of 2003 to 2026, monthly MODIS Terra snow cover for spring, and ERA5-Land snowfall, for ten districts of Gilgit-Baltistan and neighbouring Chitral. Each forecast is made for a winter left out of the fit and compared with the plain long-term average.

Early-winter snow cover is unrelated to March–April snow cover (region r = −0.09, 95% interval −0.47 to 0.27). Forecasts built on it are 2 to 8% worse than the average in every area. October–November snowfall carries no signal either (r = −0.02). The information arrives later: February snow cover (r = 0.47) and October–February snowfall (r = 0.53, with errors 12% below the average) have modest skill. Spring snow cover also varies little from year to year (standard deviation 1.9 points), so it is a weak target for planning water use; snow mass would be better.

Terra stopped collecting data on 1 December 2026, which ends a record that many mountain studies depend on. We show that Aqua can carry it on: the two agree at r = 0.92 to 0.96 by district over their shared years.

Two lessons follow for places with few snow gauges. An early record should not be reported as a forecast. And long snow records now need a tested bridge between satellites.

## Where each number comes from
- This winter to 17 Dec, normals, ranks and records: `projects/mountain-watch/out/season_now.csv` (`extract_ee.py todate_aqua`, 23 Dec 2026).
- Early snow against March–April snow: 24 winters (2003–2026); region r = −0.09, 95% interval −0.47 to 0.27; leave-one-winter-out errors
  2 to 8% above the plain average in all 12 areas. Terra gave the same answer in November (r = 0.01).
- February cover (r = 0.47), October–February snowfall (r = 0.53, errors 12% below the plain average): `era5land_check.py` and the 27 Nov digest.
- Aqua against Terra: r = 0.92 to 0.96 by area (`starter/2026-12-11_aqua_bridge_snow_record.py`).
- Refresh once more before you submit: `python3 extract_ee.py todate_aqua && python3 analyze.py`.
