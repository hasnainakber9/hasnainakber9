# I-GUIDE Spatial AI Challenge 2027: abstract on the flood benchmark (recommended)

Form: https://i-guide.io/spatial-ai-challenge-2027/spatial-ai-challenge-2027-abstract-submission-form/
**Deadline: 15 January 2027, 11:59 pm US Central** (10:59 am on 16 January in Pakistan). Page read again on 22 December.

**Why this one and not `abstract.md`:** the dataset and the baseline already exist, the test is fair and new, it covers 108 US floods, and "Extreme Events & Disaster Resilience" is one of I-GUIDE's own
themes. Send one of the two. The older abstract (women's exposure atlas) stays here as the other choice.

## Title
FloodHomes: an AI-ready benchmark that tests whether maps and models find the homes a flood damaged

## Abstract (297 words, limit 300)
After a flood, satellite maps are often used to decide where help should go first. We know of no shared dataset that tests whether such maps, or any AI model, point to the places where homes were damaged. We propose one on the I-GUIDE Platform, with a fair test and an open baseline.

First, an AI-ready dataset. It covers 137 floods since 2016 in the United States and Brazil: 13,713 ZIP code areas and municipalities with official counts of damaged homes, 1.5 million in total. Each area has about 15 signals: water seen by Sentinel-1 radar, the official Copernicus flood map and its exclusion mask, rain, flood hazard, terrain, trees, buildings, population and damage in earlier disasters. Four floods in Pakistan and Sudan are a distant test set. A working version exists.

Second, a benchmark. The task is to rank areas by damage. Models are tested on storms and on countries left out of training. The first results: the official flood map reaches a rank agreement of only 0.10 with damaged homes, earlier damage 0.26, and gradient boosting 0.31 on storms it has not seen. Training on one country does not yet help in the other.

Third, spatial AI models that try to beat this baseline. We will add neighbourhood and river-network context, and learn when to trust a flood map. A model that does not beat the list of earlier damage is reported as a failure.

The notebook will run from the registered dataset on CPU in under 30 minutes, without credentials. A user can pick any flood, see the map beside the damage, and put a new model through the same test. The dataset will have a datasheet, a DOI, a licence for every source, and a note on who is missing from damage records.

## Societal/Sustainability Challenge and Proposed Solution (836 characters, limit 1,000)
Relief after a flood depends on knowing where homes were damaged. Satellite maps are fast, but in 122 floods we found that they say almost nothing about where the damage is, because radar cannot see water among buildings and trees. In St. Louis in July 2022, inspectors found 11,360 homes with flood damage in the region, and the official satellite map showed flood water in 2 of 76 ZIP codes. Families in places that a map leaves blank may wait longer for help. We address this with an open dataset that joins satellite, rain, terrain and population data to official damage counts, and with a test that any team can use to check whether its model really finds the damage. The baseline model shows what is possible today. The result for relief agencies is practical: when to trust a flood map, and what to use when it cannot be trusted.

## Data Description
- Own tables: 20,826 rows, one for each area and flood (13,713 different areas in 137 floods), with damaged homes and about 15 signals, plus 473 areas in two Pakistani floods and one Sudanese flood, and 23 districts in Sindh. Under 20 MB as CSV or Parquet, about 60 MB with simplified shapes.
- Damage: FEMA Individuals and Households Program (OpenFEMA, public domain; only counts per ZIP code are kept), Atlas Digital de Desastres no Brasil (CC BY), IOM, OCHA and PDMA Sindh reports.
- Signals, reduced to one number per area and not redistributed as images: Copernicus Sentinel-1, Global Flood Monitoring, NASA IMERG, JRC flood hazard map, MERIT Hydro, Copernicus DEM, ESA WorldCover, WorldPop.

## Computing Resources
CPU only, the standard notebook environment. A few gigabytes of memory, under 1 GB of storage. No GPU requested.

## Team Information
- Team name: (your choice)
- Individual or team: Individual
- Full name, email, position: enter yourself
- Affiliation: Karachi School of Business & Leadership

## General questions
- Background: Geospatial Application, Remote Sensing, Spatial Analysis, Machine Learning (tick what you agree with)
- How did you hear: Website

## Where the numbers come from
`../../projects/flood-benchmark/README.md` and `out/`. Page: https://claude.ai/artifact/XT7GoJVTGYi2bRhtNabbzF
The dataset package is ready: [`../../projects/flood-benchmark/dataset/`](../../projects/flood-benchmark/dataset/DATASHEET.md). Its own baseline gives 0.09, 0.26 and 0.33 where the abstract says 0.10, 0.26 and 0.31 (the numbers of the paper),
because it adds the Copernicus signals to the model and counts areas without an observation as dry.
