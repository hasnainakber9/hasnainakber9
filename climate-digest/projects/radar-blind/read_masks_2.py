"""For every 300 km tile: how many 160 m samples of each 1.28 km cell can be seen by the radar in at least one image."""
import os, sys, time
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_CACHEMAX="128", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2")
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd, rasterio
OUT=Path("tiles"); OUT.mkdir(exist_ok=True); part,parts=int(sys.argv[1]),int(sys.argv[2])
d=pd.read_pickle("items2.pkl"); d["track"]=d.when.str[11:16]
def read(u):
    for k in range(5):
        try:
            with rasterio.open("/vsicurl/"+u) as s: return s.read(1,out_shape=(1875,1875)),s.crs.to_wkt(),s.bounds
        except Exception: time.sleep(2*(k+1))
    return None
def block(a): return a[:1872,:1872].reshape(234,8,234,8).sum((1,3)).astype("uint8")
names=[n for n in sorted(d.tile.unique())]
old={n:np.load(OUT/f"{n}.npz") for n in names if (OUT/f"{n}.npz").exists()}
names=[n for n in names if n not in old or (old[n]["seen"]==0).mean()>0.01][part::parts]
NEW=Path("tiles2"); NEW.mkdir(exist_ok=True); t0=time.time(); lost=0
with ThreadPoolExecutor(14) as ex:
    for i,n in enumerate(names):
        f=NEW/f"{n}.npz"
        if f.exists(): continue
        x=d[d.tile==n].sort_values("when")
        # one pass per time of day is enough: satellites repeat the same track after 6 or 12 days
        x=x.assign(sec=pd.to_datetime(x.when).dt.hour*3600+pd.to_datetime(x.when).dt.minute*60+pd.to_datetime(x.when).dt.second).sort_values("sec")
        x=x[(x.sec.diff().fillna(99)>3)]
        free,seen,wkt,b=np.zeros((1875,1875),bool),np.zeros((1875,1875),bool),None,None
        for r in ex.map(read,x["mask"]):
            if r is None: lost+=1; continue
            a,wkt,b=r; free|=a==0; seen|=a!=255
        if wkt: np.savez_compressed(f,free=block(free),seen=block(seen),wkt=wkt,bounds=np.array(b))
        if i%25==0: print(time.strftime("%H:%M"),part,i,len(names),n,len(x),"lost",lost,f"{time.time()-t0:.0f}s",flush=True)
print("DONE",part,"lost",lost)
