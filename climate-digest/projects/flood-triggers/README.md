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

**Known weakness, found on 27 December 2026.** This trigger would most likely not have paid for the flood near Muridke in late July 2026. Its window starts on 1 August, when most of the water was gone. An earlier start would not
help by itself: 94% of that flood lay on fields that the "unusual water" rule leaves out in July ([test](../recurring-water/)). In August the rule still leaves out up to 27% of the cropland in Punjab's four
main rice districts. The results for 2008 to 2025 do not change. We proposed to compare the wet area of a district with its usual size. **Update, 1 January 2027:** in a second test over five years that rule did worse than the one used here. So this trigger stays as it is, and rice land in July needs its own rule.
