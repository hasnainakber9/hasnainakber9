"""ERA5-Land seasonal rain for the same districts: an outside judge that does not use CHIRPS or its gauges."""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import concurrent.futures as cf, pandas as pd
from extract import ee, PAK, WIN
def pull(season, years):
    ic = ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR").select("total_precipitation_sum")
    img = ee.Image.cat([ic.filterDate(*WIN[season](y)).sum().multiply(1000).rename(f"y{y}") for y in years])
    fs = img.reduceRegions(PAK, ee.Reducer.mean(), 11132).map(lambda f: f.setGeometry(None)).getInfo()["features"]
    return [(f["properties"]["shapeName"], f["properties"]["shapeID"], season, y, f["properties"].get(f"y{y}")) for f in fs for y in years]
if __name__ == "__main__":
    jobs = [(s, list(range(a, min(a + 12, 2027)))) for s, first in (("monsoon", 1981), ("winter", 1982)) for a in range(first, 2027, 12)]
    with cf.ThreadPoolExecutor(8) as ex: rows = [r for p in ex.map(lambda j: pull(*j), jobs) for r in p]
    df = pd.DataFrame(rows, columns=["district", "id", "season", "year", "era5l"]); df.to_csv(os.path.join(HERE, "data/era5land.csv.gz"), index=False, float_format="%.2f")
    print(df.groupby("season").era5l.agg(["count", "mean"]).round(1), df.era5l.isna().sum())
