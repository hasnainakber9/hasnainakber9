# Which number should trigger a flood payout in Pakistan? Plan

Written 24 December 2026, 22:13 UTC, before any trigger was computed and before the loss table was opened. A helper was still collecting the losses.

## Why
Parametric flood cover pays when a number crosses a line. Laos dropped a trigger based on satellites and models in 2025, because it did not match events on the ground, and moved to people counted by the government. Pakistan's disaster fund plans to widen this kind of cover to hospitals, bridges and other public assets from 2026 to 2029. The [Asia House proposal](../../applications/asia-house-2027/proposal.md) promises this test. This is the first run, for Pakistan only.

## The question
Suppose each province had bought cover that pays in its worst years. Which number would have paid in the right years?

## Truth
Official losses per province and year from the Federal Flood Commission and the National Disaster Management Authority (`data/losses/`):
1. **houses damaged per 1,000 people** (main measure)
2. people affected per 1,000 people (second measure)

Main group: Punjab, Sindh, Khyber Pakhtunkhwa (with the former tribal areas), Balochistan. Gilgit-Baltistan and Azad Kashmir are shown apart, because radar and optical satellites see little there.
Years: every monsoon from 2008 to 2025 with an official figure for the province. A missing figure is left out. It is not a zero.

## Triggers (July to October each year, from data available within days)
| Name | What it counts |
|---|---|
| **Water** | people living where the MODIS satellites saw unusual water: water in at least two 8-day pictures from 1 August to 31 October, in a place that has water in no more than one in five of the other years (this takes out rivers, lakes and most rice) |
| **Rain** | people living where the wettest five days beat the 1-in-5-year level of that place (CHIRPS version 3, July to September) |
| **Runoff** | the largest 10-day water runoff from the land that drains into the province, including upstream land in other provinces and countries (ERA5-Land) |
| **Mix** | the average rank of the three |

All are per 1,000 people or as a ratio to normal, so provinces can be compared.

## The test
For each province and trigger, the line is set so that it pays in the worst 1 in 4 years on record (rounded). The same number of worst years is taken from the losses.
- **Right payouts:** share of the worst loss years in which the trigger paid.
- **Loss covered:** share of all recorded damage that fell in years with a payout, divided by the best possible share with the same number of payouts.
- **Rank agreement** (Spearman) between trigger and losses over the years.
- **Chance level:** the same figures for payouts in random years.
- Ranges: 90% interval from drawing years at random with replacement, 2,000 times, the same years for all provinces.

**Rule for the verdict, for the four main provinces together:**
- *useful:* loss covered at least 0.7, and its lower end above the chance level
- *not useful:* loss covered below 0.5, or its lower end at or below the chance level
- *unclear:* anything else

The result goes on the page whatever it is.

## What would mislead
- About 16 years and four provinces is a small sample, and 2010 and 2022 dominate.
- Official losses are political numbers, and the way they are counted changes between years and provinces.
- The line is set on the same years it is tested on. That flatters every trigger. A second table sets the line without the year being tested.
- The losses include rain damage and flash floods in the hills, which water maps cannot see.
- MODIS cannot see through cloud and misses water that drains within days.
