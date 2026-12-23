# Does the satellite map show water where floods do harm? A test on the whole world

Written on 23 December 2026, 05:50 UTC, **before any flood map was read for this test.** What I knew at this point: the list of floods, the wording of the reports, and how the flood layer marks hidden ground (looked up at two places in Pakistan).

## The question

A flood officer reads a report: three people dead in a town, forty houses damaged. They open the official satellite flood map. How often does the map show water there? When it shows nothing, why?

Earlier tests in this repo used damage counts from four countries. This one uses every place that the UN/EU alert system lists.

## Data

- **Reports:** GDACS (Global Disaster Alert and Coordination System, European Commission and UN), all flood events from January 2020 to 23 December 2026. Each event has a list of reported effects with a place, dates and a number: deaths, missing, displaced, rescued, affected, houses damaged. They come from news and officials. Satellites play no part in them.
- **Places:** matched to coordinates with GeoNames. Only towns and villages that match by name, and by region where the report names one. Provinces and districts as a whole are left out. The match is checked against the areas that GDACS itself draws for 150 events.
- **Flood map:** the Copernicus Global Flood Monitoring ensemble flood layer, 20 m, every image.

**One row** is one place in one event. If the dates of two reports for the same place are more than 10 days apart, they are two rows.

## What is measured, in a circle of 5 km around the place

- **Flood window:** from the first day of the report to 6 days after the last day, at most 14 days in all.
- **Control window:** the same place and the same days one year earlier. If that place has a report within 30 days of it, or if it falls before 2019, one year later. If neither works, the row is left out of the comparison.
- **The map shows a flood** if at least one image has 0.5 km² or more under flood water in the circle (0.6% of the ground).

**Main result: how often the map shows a flood in the flood window, minus how often in the control window.** 95% interval by resampling whole events.

- 40 points or more: the map can be used to confirm a report
- 10 points or less: it cannot

**Second:** the chance that the flood window has more water than its own control window (0.5 is chance).

**Why it shows nothing,** in this order: no image in the window, 60% or more of the ground hidden from the radar, an image that sees the ground and shows no flood.

**Splits fixed now:** kind of harm (deaths, houses, displaced or rescued), hidden ground (under 30%, 30 to 60%, 60% or more), size of the place (under 10,000, 10,000 to 100,000, more), size of the harm (1,000 or more people affected or displaced), world region, year, and days from the first report to the first image.

If all rows take too long, a random sample of whole events is used (seed 1), and the number is stated.

**My guess before looking:** 20% in the flood window, 8% in the control window.

## What would mislead

- Many of these floods last a few hours. The satellite passes every few days. That is part of the answer, not an error, because it is what the flood officer faces.
- A town's name is one point. The flooded street can be outside the 5 km. A second run with 10 km checks this.
- "Flood" in the news includes flash floods, landslides and blocked drains. The map is not made for all of them.
- The control year can have a flood of its own that nobody reported. This makes the difference smaller.
- Places with journalists are reported more. The result is about reported harm.
