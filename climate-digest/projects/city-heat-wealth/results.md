# Results (run 23 Dec 2026)

Every number below is printed by `analysis.py` into `out/results.json` or the `out/t_*.csv` tables.
Intervals are 95% spatial-block-bootstrap intervals. "Gap" always means **poorest fifth minus richest fifth** of a city's
residents, averaged over the nine cities with population weights. Temperatures are land-surface temperatures for
April–June 2021–2025.

## 1. The poorest fifth live in cooler places, not hotter ones

| Outcome | Gap, poorest minus richest | 95% interval |
|---|---|---|
| Night surface temperature (MODIS, about 01:30) | **−1.47 °C** | −1.70 to −1.20 |
| Day surface temperature (MODIS, about 13:30) | −0.70 °C | −1.12 to −0.22 |
| Day surface temperature (Landsat, about 10:30) | −0.22 °C | −0.65 to +0.26 |
| Night, May–September | −0.86 °C | −1.00 to −0.71 |
| Greenness (NDVI) | +0.079 | +0.061 to +0.096 |
| Built-up share of the cell | −48 points | −54 to −41 |
| Residents per km² | −15,700 | −18,700 to −11,300 |

Share of each group living in the hottest fifth of their city at night: poorest fifth 8% (3–15%), richest fifth 33% (24–43%).
By day: 21% (15–27%) and 28% (20–38%).

## 2. Why: at 2.4 km the wealth map mostly measures how built-up a place is

- Inside cities, the wealth index and the built-up share have a correlation of **0.74**.
- The poorest fifth's cells are 32% built-up with 7,200 residents per km²; the richest fifth's are 80% built-up with 22,600.
  In Gujranwala, Lahore, Peshawar and Faisalabad the poorest fifth's cells are 43–74% cropland.
- Land cover, density, elevation and distance to water explain **65%** of the night-time variation inside cities and 40%
  of the daytime variation. Adding wealth raises these to 65.1% and 39.9%: it adds nothing.
- One standard deviation of wealth goes with +0.54 °C at night (0.47 to 0.61). With density, greenness and built-up share
  held fixed the figure is +0.07 °C (0.02 to 0.11).

## 3. Inside the built-up core the gap shrinks but does not reverse

Cells at least half built-up (433 cells, 27.1 million people): night gap −0.38 °C (−0.56 to −0.20), day gap −0.49 °C
(−0.86 to −0.02). Greenness and tree cover do not differ between the poorest and richest fifth here (NDVI gap +0.008,
−0.008 to +0.027). With controls, the night slope is +0.04 °C per standard deviation (−0.01 to +0.08): no relationship.

## 4. The sign depends on what surrounds the city

| City | Night gap (°C) | Day gap (°C) |
|---|---|---|
| Karachi | −0.24 (−0.43 to −0.04) | **+0.92** (−0.05 to +2.39) |
| Lahore | −2.54 (−2.97 to −2.00) | −1.40 (−1.97 to −0.91) |
| Faisalabad | −2.36 (−2.99 to −1.37) | −1.66 (−2.19 to −0.84) |
| Rawalpindi-Islamabad | −1.47 (−1.96 to −0.87) | −0.57 (−1.47 to +0.33) |
| Multan | −1.75 (−2.33 to −1.17) | −2.35 (−3.32 to −1.65) |
| Peshawar | −2.09 (−2.76 to −1.46) | −2.73 (−3.95 to −1.72) |
| Gujranwala | −2.76 (−3.63 to −2.02) | −2.81 (−3.47 to −1.91) |
| Hyderabad | −0.98 (−1.59 to −0.35) | −1.19 (−2.32 to −0.55) |
| Quetta | −1.25 (−1.63 to −0.82) | **+1.19** (+0.41 to +2.05) |

In the irrigated plains the poorest cells are farmland at the city's edge, which is cooler than the core by day and by
night. In arid Quetta, and less clearly in Karachi, the poorest cells have much more bare ground (40% and 27% of the
cell) and are hotter by day. This reading of the pattern is an interpretation, not a tested mechanism.

## 5. Checks
- Density threshold 500, 2,500 or 5,000 residents per km² instead of 1,000: night gap −1.62, −1.07 and −0.74 °C, all with
  intervals below zero. The gap shrinks as the edge of the city is removed.
- Wealth averaged over 3 × 3 blocks, to reduce noise in the index: night gap −1.68 °C.
- Unweighted regression: +0.59 °C at night per standard deviation of wealth (weighted: +0.54).

## Limits (read before quoting)
- **Surface temperature is not what people feel.** It is not air temperature, humidity or indoor heat. A poorer household
  in a slightly cooler place may still suffer more heat, with a tin roof, no fan during power cuts and outdoor work.
- **The wealth map is coarse and noisy.** Cells are about 2.4 km and the index's own error (mean 0.51) is as large as its
  spread inside a city (0.34). It cannot see informal settlements inside a wealthy cell. Noise pulls estimates towards
  zero, but it cannot create the strong built-up pattern found here.
- **The index is partly built from imagery and connectivity data**, so some link with built-up land is by construction.
- **City boxes are rectangles**, and WorldPop 2020 undercounts Karachi compared with the 2023 census.
- Satellite passes see clear skies only. One hot season window (April–June); the May–September result is similar.
- Associations, not causes.

## What this means for a heat action plan
Targeting by surface-temperature maps alone would send shade, trees and cooling centres to dense central districts
that the open wealth map ranks as better off. Targeting by the open wealth map alone would send them to the cooler
peri-urban edge. Neither finds the poor household in a hot place. A plan needs settlement-level deprivation data and
some measure of capacity to cope, not only a heat map.
