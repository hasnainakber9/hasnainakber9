# Does ERA5-Land winter snowfall predict MODIS spring snow cover? r and leave-one-winter-out RMSE / climatology RMSE (<1 = skill).
# Run from climate-digest/: python3 projects/mountain-watch/era5land_check.py projects/mountain-watch/data/era5land_monthly.csv
import sys, numpy as np, pandas as pd
e = pd.read_csv(sys.argv[1]); e["y"]=e.date.str[:4].astype(int); e["m"]=e.date.str[5:7].astype(int)
e["wy"]=np.where(e.m>=10,e.y+1,e.y)  # water year labelled by ending year (Oct 2025 -> 2026)
sf=lambda ms: e[e.m.isin(ms)].groupby(["wy","unit"]).sf.sum()*1000
X=pd.concat({"sf_on":sf([10,11]),"sf_ofeb":sf([10,11,12,1,2]),"sf_djf":sf([12,1,2])},axis=1)
swe=e[e.m==4].set_index(["wy","unit"]).swe*1000; X["swe_apr"]=swe
# count months per wy to drop incomplete
n=e[e.m.isin([10,11,12,1,2])].groupby(["wy","unit"]).size(); X=X[n.reindex(X.index)==5].copy() if False else X
m=pd.read_csv("projects/mountain-watch/data/snow_monthly.csv"); m["y"]=m.date.str[:4].astype(int); m["mm"]=m.date.str[5:7].astype(int)
ma=m[m.mm.isin([3,4])].groupby(["y","unit"]).scf.mean().rename("scf_ma"); mj=m[m.mm.isin([5,6])].groupby(["y","unit"]).scf.mean().rename("scf_mj")
early=pd.read_csv("projects/mountain-watch/data/snow_to_date.csv").set_index(["water_year","unit"]).scf_to_date
# early water_year label: check convention
print(pd.read_csv("projects/mountain-watch/data/snow_to_date.csv").tail(2)[["water_year","unit","scf_to_date"]])
X.index.names=["y","unit"]; early.index.names=["y","unit"]
D=X.join(ma).join(mj).join(early.rename("early"))
def loo(d,cols,t):
    d=d.dropna(subset=cols+[t]); E=[];C=[]
    for y in d.index.get_level_values(0):
        tr=d[d.index.get_level_values(0)!=y]; te=d[d.index.get_level_values(0)==y]
        A=np.c_[np.ones(len(tr)),tr[cols]]; b=np.linalg.lstsq(A,tr[t],rcond=None)[0]
        E.append((np.r_[1,te[cols].values[0]]@b-te[t].values[0])**2); C.append((tr[t].mean()-te[t].values[0])**2)
    return np.sqrt(np.mean(E))/np.sqrt(np.mean(C)), len(d)
rows=[]
for u,d in D.groupby(level=1):
    d=d.droplevel(1).loc[2001:2026]
    r={"unit":u}
    for p in ["early","sf_on","sf_ofeb","swe_apr"]:
        for t in ["scf_ma","scf_mj"]:
            dd=d[[p,t]].dropna(); r[f"r_{p}_{t[4:]}"]=dd.corr().iloc[0,1]
            r[f"skill_{p}_{t[4:]}"]=loo(d.reset_index().set_index(["y"]).assign(unit=u).set_index("unit",append=True),[p],t)[0]
    r["r_early_sfON"]=d[["early","sf_on"]].dropna().corr().iloc[0,1]
    cur=d.sf_on.dropna(); r["sf_on_2027_rank_hi"]=int((cur>=cur.loc[2027]).sum()) if 2027 in cur.index else None; r["sf_on_2027_anom_pct"]=100*(cur.loc[2027]/cur.loc[2001:2026].mean()-1) if 2027 in cur.index else None
    r["n"]=len(d.dropna(subset=["sf_ofeb","scf_ma"]))
    rows.append(r)
R=pd.DataFrame(rows).set_index("unit").round(2)
pd.set_option("display.width",250); print(R.T.to_string())
