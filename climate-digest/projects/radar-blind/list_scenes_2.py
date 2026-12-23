"""All GFM scenes of 12 days in August 2021 (both Sentinel-1 satellites, one full repeat cycle)."""
import json, time, urllib.request, sys
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
def day(d):
    out=[]; url="https://stac.eodc.eu/api/v1/search"
    for h in range(0,24,2):
        body={"collections":["GFM"],"datetime":f"{d}T{h:02d}:00:00Z/{d}T{h+1:02d}:59:59Z","limit":500,"fields":{"include":["id","properties.Equi7Tile","properties.datetime","properties.proj:bbox","properties.floodable_pixels","assets.exclusion_mask.href"]}}
        u,b=url,body
        while u:
            for k in range(6):
                try: r=json.load(urllib.request.urlopen(urllib.request.Request(u,json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=180)); break
                except Exception as e: err=e; time.sleep(5*(k+1))
            else: raise err
            for f in r["features"]:
                m=f["assets"].get("exclusion_mask"); p=f["properties"]
                if m: out.append((f["id"],p.get("Equi7Tile"),p.get("datetime"),p.get("proj:bbox"),p.get("floodable_pixels"),m["href"]))
            n=[x for x in r.get("links",[]) if x["rel"]=="next"]
            u,b=(n[0]["href"],n[0]["body"]) if n and r["features"] else (None,None)
    print(d,len(out),flush=True); return out
days=[f"2021-08-{x:02d}" for x in range(13,25)]+[f"2021-02-{x:02d}" for x in range(1,13)]
with ThreadPoolExecutor(6) as ex: rows=sum(ex.map(day,days),[])
d=pd.DataFrame(rows,columns=["id","tile","when","bbox","floodable","mask"]); d.to_pickle("items2.pkl"); print(len(d),d.tile.nunique())
