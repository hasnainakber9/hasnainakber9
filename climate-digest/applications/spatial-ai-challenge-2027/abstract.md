# I-GUIDE Spatial AI Challenge 2027: abstract submission (draft)

Form: https://i-guide.io/spatial-ai-challenge-2027/spatial-ai-challenge-2027-abstract-submission-form/
Deadline: 15 January 2027, 11:59 pm US Central (checked 11 Dec). Built on `../../projects/atlas/` and `../../projects/thin-evidence/`.

## Title
Atlas of the Uncounted: AI-ready district data on women's climate exposure, and a model that shows where it cannot be trusted

## Abstract (300-word limit)
Decisions about women's health and safety under climate stress need local figures, but household surveys reach few places and research clusters where data already exist. We propose three linked products on the I-GUIDE Platform.

First, an AI-ready dataset. For 49,488 populated districts and 3,202 provinces worldwide (geoBoundaries v6), it gives the number of women and girls aged 10 to 49 exposed to freezing nights, extreme heat, flooding, failed rains, conflict, unlit settlements and long travel to health care, derived from open Earth observation and population grids. These are joined to regional survey results from the DHS Program (for example marriage before 18, home births and partner violence) and to counts of published studies that name each place. A working prototype with a public map exists; the challenge work is to package it as analysis-ready tables with a datasheet, licence, DOI and provenance for every layer.

Second, a spatial model. Gradient-boosted and spatial baseline models will predict the survey indicators for unsurveyed units. Evaluation uses country-blocked cross-validation and conformal prediction intervals, and compares every model with simply quoting the national figure.

Third, an application: maps of the predictions and of interval width, showing where estimates are usable and where only new data collection will do, with a layer marking places that research has passed by.

The notebook will run top to bottom on CPU from the registered dataset, with no credentials, and will report failures as plainly as successes. In earlier work the author found that five language models could not beat the national figure on these questions, so the baseline is a real test. The outputs are reusable data and a tested template for honest small-area prediction in data-poor regions.

## Societal/Sustainability Challenge and Proposed Solution (1000-character limit)
Climate hazards fall hardest on women and girls in places with the least data. Surveys such as the DHS report results for large regions only, and research concentrates where data already exist, so planners and aid agencies often work from a national average or from nothing. We address this with an open, district-level dataset of how many women and girls live with cold, heat, floods, failed rains, conflict and distance from health care, joined to survey results and to a measure of how much has been published about each place. A spatial model then estimates key indicators for unsurveyed districts and attaches a tested uncertainty interval to each estimate. The maps show where a prediction can support a decision and where it cannot, which tells funders where new data collection matters most. Everything runs on CPU in one reproducible notebook.

## Data Description
- Atlas of the Uncounted tables (own work): 49,488 populated ADM2 and 3,202 ADM1 units, about 25 exposure columns; under 100 MB as Parquet/CSV plus simplified boundaries (about 500 MB with geometry).
- Sources behind the tables, processed in Google Earth Engine and not redistributed: LandScan Global 2024, GPWv4.11 age and sex shares, MODIS land-surface temperature (MYD11A2), ERA5-Land, Global Flood Database v1, MERIT Hydro, CHIRPS 2.0, VIIRS night lights, Malaria Atlas Project travel time, UCDP GED 26.1, geoBoundaries v6.0.0.
- Labels: DHS Program regional indicators (1,348 province-level units in 79 countries have at least one regional result), UNICEF and UN SDG national figures.
- Evidence counts: Europe PMC title and abstract searches per country and province.

## Computing Resources
CPU only: the I-GUIDE Platform's standard notebook environment. The work needs a few gigabytes of memory and under 1 GB of storage. No GPU requested. The source rasters are already reduced to tables, so the notebook needs no cloud credentials.

## Team Information
- Team name: (your choice)
- Individual or team: Individual
- Full name, email, position: enter yourself
- Affiliation: Karachi School of Business & Leadership

## General questions
- Background: Geospatial Application, Remote Sensing, Spatial Analysis, Machine Learning (tick what you agree with)
- How did you hear: Website
