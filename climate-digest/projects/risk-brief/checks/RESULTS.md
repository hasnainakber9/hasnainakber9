# Checks

Written by `python3 checks/validate.py`. Every number below comes from that script.

## 1. Flood flags

A site is flagged when either flood indicator is moderate or higher. The list of flooded places comes from press and relief reports of 2022 as we recall them, with town-centre coordinates; it was not checked place by place against an official list. Dadu city is left out because its ring embankment held.

| Place | Known | River flood (modelled) | Depth within 500 m, 1-in-100 year (m) | Flood water seen | Flood years seen | 2022 water within 2 km (%) | Flagged |
|---|---|---|---|---|---|---|---|
| Khairpur Nathan Shah (Dadu) | flooded in 2022 | very high | 4.41 | very high | 2007 2010 2011 2022 | 58.4 | yes |
| Mehar (Dadu) | flooded in 2022 | very high | 1.83 | high | 2022 | 31.7 | yes |
| Johi (Dadu) | flooded in 2022 | very high | 1.93 | very high | 2010 2011 2020 2022 | 27.8 | yes |
| Jacobabad | flooded in 2022 | moderate | 0.0 | moderate | 2022 | 9.1 | yes |
| Garhi Khairo (Jacobabad) | flooded in 2022 | very high | 2.15 | very high | 2007 2010 2011 2021 2022 | 59.8 | yes |
| Dera Allah Yar (Jaffarabad) | flooded in 2022 | very high | 1.78 | high | 2022 | 36.1 | yes |
| Sohbatpur | flooded in 2022 | very high | 2.53 | very high | 2010 2011 2012 2022 | 77.7 | yes |
| Qambar | flooded in 2022 | very high | 1.32 | high | 2022 | 30.6 | yes |
| Shahdadkot | flooded in 2022 | very high | 1.78 | moderate | 2022 | 17.4 | yes |
| Jhuddo (Mirpurkhas) | flooded in 2022 | very high | 1.6 | very high | 2011 2020 2022 | 30.7 | yes |
| Fazilpur (Rajanpur) | flooded in 2022 | very high | 1.93 | moderate | 2022 | 5.2 | yes |
| Nowshera | flooded in 2022 | high | 1.41 | low | none | 0.7 | yes |
| Charsadda | flooded in 2022 | moderate | 0.36 | low | none | 0.1 | yes |
| Murree | stays dry | low | 0.0 | low | none | 0.0 | no |
| Islamabad F-8 | stays dry | low | 0.0 | low | none | 0.0 | no |
| Abbottabad | stays dry | low | 0.0 | low | none | 0.0 | no |
| Quetta | stays dry | low | 0.0 | low | none | 0.0 | no |
| Mithi (Thar) | stays dry | low | 0.0 | low | none | 0.0 | no |
| Hattar | stays dry | low | 0.0 | low | none | 0.1 | no |
| Nooriabad | stays dry | low | 0.0 | low | none | 0.2 | no |
| Kalat | stays dry | low | 0.0 | low | none | 0.2 | no |

Result: 13 of 13 flooded places are flagged. 8 of 8 dry places are not flagged.
The 2022 radar alone (water on 2% or more of the land within 2 km) flags 11 of 13 flooded places. It misses Nowshera and Charsadda, where the Kabul River flood passed in a few days between satellite passes. The river model flags both.

## 2. Heat ranking

ERA5-Land, mean days a year in 2016-2025, sorted by days at 40 °C or hotter.

| Rank | Place | Days at 40 °C or hotter | Days at 35 °C or hotter | Class | Class rests on |
|---|---|---|---|---|---|
| 1 | Sibi | 104.7 | 182.7 | very high | ERA5-Land, 2016-2025 |
| 2 | Sukkur | 86.9 | 189.5 | very high | ERA5-Land, 2016-2025 |
| 3 | Jacobabad | 86.5 | 184.8 | very high | ERA5-Land, 2016-2025 |
| 4 | Mithi (Thar) | 50.7 | 165.6 | high | ERA5-Land, 2016-2025 |
| 5 | Lahore (Sundar) | 29.6 | 110.0 | high | ERA5-Land, 2016-2025 |
| 6 | Nooriabad | 16.8 | 130.1 | high | ERA5-Land, 2016-2025 |
| 7 | Islamabad F-8 | 3.6 | 38.5 | moderate | ERA5-Land, 2016-2025 |
| 8 | Hattar | 2.3 | 36.4 | high | CHIRTS-daily, 2007-2016 |
| 9 | Karachi (SITE) | 0.9 | 29.3 | moderate | CHIRTS-daily, 2007-2016 |
| 10 | Gwadar | 0.2 | 5.3 | moderate | CHIRTS-daily, 2007-2016 |
| 11 | Quetta | 0.0 | 9.8 | moderate | CHIRTS-daily, 2007-2016 |
| 12 | Kalat | 0.0 | 0.1 | low | ERA5-Land, 2016-2025 |
| 13 | Skardu | 0.0 | 0.0 | low | ERA5-Land, 2016-2025 |
| 14 | Murree | 0.0 | 0.0 | low | ERA5-Land, 2016-2025 |
| 15 | Gilgit | 0.0 | 0.0 | low | ERA5-Land, 2016-2025 |
| 16 | Abbottabad | 0.0 | 0.0 | low | ERA5-Land, 2016-2025 |

Result: Sibi ranks 1 and Jacobabad 3 of 16. Murree ranks 14, Skardu 13 and Quetta 11.

## 3. Heat days against weather stations

Station: daily maximum temperature from NOAA's Global Summary of the Day (stations of the Pakistan Meteorological Department), mean of the years 2016-2024 that have 330 or more days of data. ERA5-Land: the same years at the station's coordinates. CHIRTS-daily: 2007-2016, so it is not the same period.

| Station | Years used | Station 35 °C | ERA5-Land 35 °C | Difference | Station 40 °C | ERA5-Land 40 °C | Difference | Station 45 °C | ERA5-Land 45 °C | CHIRTS 35 / 40 °C (2007-2016) |
|---|---|---|---|---|---|---|---|---|---|---|
| Jacobabad | 9 | 185 | 186 | +0% | 88 | 83 | -5% | 27 | 7 | 215 / 138 |
| Sibi | 9 | 201 | 182 | -9% | 128 | 101 | -21% | 37 | 13 | 198 / 123 |
| Lahore City | 9 | 118 | 97 | -18% | 27 | 28 | +4% | 1 | 0 | 137 / 41 |
| Karachi Airport | 9 | 119 | 55 | -53% | 9 | 2 | -74% | 0 | 0 | 122 / 10 |
| Quetta | 8 | 56 | 32 | -43% | 1 | 0 | -100% | 0 | 0 | 76 / 1 |
| Multan | 9 | 164 | 167 | +2% | 46 | 56 | +22% | 5 | 3 | 188 / 88 |
| Nawabshah | 8 | 226 | 196 | -13% | 125 | 80 | -36% | 21 | 5 | 224 / 106 |
| Rohri (Sukkur) | 8 | 202 | 189 | -6% | 106 | 87 | -18% | 17 | 6 | 218 / 129 |
| Faisalabad | 9 | 146 | 135 | -8% | 35 | 33 | -6% | 3 | 0 | 158 / 51 |
| Peshawar | 8 | 128 | 108 | -16% | 28 | 31 | +9% | 1 | 1 | 134 / 47 |
| Murree | 9 | 0 | 0 | n/a | 0 | 0 | n/a | 0 | 0 | 8 / 0 |

Reading: in the plains ERA5-Land is close to the stations at 35 °C and 40 °C. It reads far too low at 45 °C everywhere, and far too low at every threshold on the coast (Karachi) and in the highland basin of Quetta. CHIRTS-daily is close to the stations in Karachi and Quetta and reads too high in parts of the plains. This is why the screen uses ERA5-Land first and switches to CHIRTS-daily only where the two differ by a factor of two or more.

## 4. Rainfall at Padidan, August 2022

| Source | Total for August 2022 (mm) | Wettest day (mm) |
|---|---|---|
| Station, NOAA Global Summary of the Day (30 of 31 days reported) | 824 | 355 |
| CHIRPS version 2, 5.5 km cell | 109 | 21 |
| CHIRPS version 3, 5.5 km cell | 373 | 56 |

Reading: gridded rainfall is far below what the gauge recorded in the 2022 monsoon. Version 3 is closer than version 2, which is one reason the screen uses version 3 (the other: version 2 stops being produced after December 2026). Heavy-rain figures in the reports rank sites. They are not design values.

## Note: impossible rain values in the climate projections

A first version took the mean of the 20 yearly wettest days per model. At SITE Karachi, MIROC6 under SSP2-4.5 then gave 343 mm for 2036-2055 against 29 mm in its historical run. A mean that high needs one day with several thousand millimetres, which is an artefact of the dataset. The screen now takes the median of the 20 yearly values, which such a day cannot move. The first version's numbers are kept in `future_mean_version_sample.json`.
