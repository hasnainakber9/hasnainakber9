"""Does the engine of the page find the same share of damaged homes as simple.py? python3 test_engine.py"""
import json
import subprocess
import numpy as np
import pandas as pd
from run import load
a = load(); J = [{"flood": f, "p": g[["lat", "lon", "people", "homes_damaged"]].to_numpy(float).tolist()} for f, g in a.groupby("flood")]
js = """const E=require('./page/engine.js');const J=JSON.parse(require('fs').readFileSync(0));const o=[];for(const{flood,p}of J){const P=p.map(q=>({lat:q[0],lon:q[1],people:q[2],homes:null}));const N=P.length,T=Math.ceil(.2*N);
let c=[...new Set(Array.from({length:11},(_,i)=>{const x=T*i/10,r=Math.round(x);return Math.abs(x%1-.5)<1e-9&&r%2?r-1:r}))],got=0,t0=Date.now();for(let k=1;k<c.length;k++)for(const i of E.next(P,c[k]-c[k-1]).order){P[i].homes=p[i][3];got+=p[i][3]}o.push([flood,got/p.reduce((s,q)=>s+q[3],0),Date.now()-t0])}console.log(JSON.stringify(o))"""
r = pd.DataFrame(json.loads(subprocess.run(["node", "-e", js], input=json.dumps(J), capture_output=True, text=True, check=True).stdout), columns=["flood", "js", "ms"]).merge(pd.read_csv("out/simple_floods.csv")[["flood", "people", "ten rounds"]], on="flood")
d = r.js - r["ten rounds"]
print(f"{len(r)} floods: page {100 * r.js.mean():.1f}%, simple.py {100 * r['ten rounds'].mean():.1f}%, by people {100 * r.people.mean():.1f}%; same within 1 point in {(d.abs() < .01).mean():.0%}, largest gap {100 * d.abs().max():.1f} points, slowest {r.ms.max()} ms")
assert abs(d.mean()) < .005
