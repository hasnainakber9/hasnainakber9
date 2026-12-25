# Flood payout triggers, tested on Pakistan 2008 to 2025

Parametric cover pays when a number crosses a line. This tests which number would have paid in the right years: satellite water, heavy rain, river runoff, or a mix.
**Answer:** satellite water, on the plains, by the end of September. See `results.md`, or open `page/index.html`.

```bash
python3 extract_triggers.py water     # also: rain, runoff. Earth Engine, 1 to 2 minutes each
python3 analyse.py                    # the planned test
python3 stress.py && python3 practical.py && python3 build_page.py
python3 extract_variants.py timing    # also: sensors. Earth Engine, a few minutes
```
`ASIA_HOUSE_NOTE.md` has a paragraph for the fellowship proposal. Sources: MODIS and VIIRS (NASA), CHIRPS version 3 (UC Santa Barbara), ERA5-Land (Copernicus), GHSL population (European Commission), HydroSHEDS (WWF), losses from the Federal Flood Commission and NDMA.

Why the satellite trigger counts only unusual water: in Punjab's rice districts most July water is paddies filled for
planting. The test is in [../paddy-water](../paddy-water/).
