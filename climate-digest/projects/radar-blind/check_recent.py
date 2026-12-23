"""Has the mask changed since 2021? Same tile and same track, one 2021 image against one from the last months."""
import os, json, time, random
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", SSL_CERT_FILE="/root/.ccr/ca-bundle.crt", CURL_CA_BUNDLE="/root/.ccr/ca-bundle.crt")
import numpy as np, pandas as pd, rasterio, requests
from concurrent.futures import ThreadPoolExecutor
d=pd.read_pickle("items.pkl"); random.seed(1)
tiles=random.sample(sorted(d.tile.unique()),70)
def rd(u):
    with rasterio.open("/vsicurl/"+u) as s: return s.read(1,out_shape=(1875,1875))
def one(t):
    try:
        out=[]
        x=d[d.tile==t]
        from pyproj import CRS
        import rasterio.warp as w
        r=x.iloc[0]
        with rasterio.open("/vsicurl/"+r["mask"]) as s: b=w.transform_bounds(s.crs,4326,*s.bounds)
        q=requests.post("https://stac.eodc.eu/api/v1/search",json=dict(collections=["GFM"],bbox=[max(-180,b[0]),b[1],min(180,b[2]),b[3]],datetime="2026-07-20T00:00:00Z/2026-08-20T00:00:00Z",limit=300),timeout=90).json()
        n=pd.DataFrame([(f["properties"].get("Equi7Tile"),f["properties"]["datetime"],f["assets"]["exclusion_mask"]["href"]) for f in q["features"] if "exclusion_mask" in f["assets"]],columns=["tile","when","mask"])
        n=n[n.tile==t]
        # the same track passes at the same time of day, within a minute
        s=lambda v: int(v[11:13])*3600+int(v[14:16])*60+int(float(v[17:19]))
        best=None
        for _,a in x.iterrows():
            for _,c in n.iterrows():
                k=abs(s(a["when"])-s(c["when"]))
                if k<20 and (best is None or k<best[0]): best=(k,a["mask"],c["mask"],c["when"])
        if not best: return t,None
        A,B=rd(best[1]),rd(best[2]); ok=(A!=255)&(B!=255)
        if ok.sum()<20000: return t,None
        a,c=A[ok]>0,B[ok]>0
        return t,(best[3][:10],int(ok.sum()),float(a.mean()),float(c.mean()),float((a==c).mean()))
    except Exception as e: return t,str(e)[:80]
with ThreadPoolExecutor(8) as ex: r=list(ex.map(one,tiles))
g=[(t,*v) for t,v in r if isinstance(v,tuple)]
print(len(g),"pairs;",[v for t,v in r if isinstance(v,str)][:3])
x=pd.DataFrame(g,columns=["tile","recent","pixels","hidden_2021","hidden_recent","same"]); x.to_csv("recent.csv",index=False)
print(x.round(3).to_string()); w=x.pixels
print("hidden 2021",np.average(x.hidden_2021,weights=w).round(4),"recent",np.average(x.hidden_recent,weights=w).round(4),"same",np.average(x.same,weights=w).round(4))
