import json,sqlite3,bisect
from collections import Counter,defaultdict
c=sqlite3.connect('db/scanner.sqlite')
it=json.load(open('data/liqs.json'))
wl={m['id'].lower() for m in json.load(open('../config/markets.base.json'))['markets']}
ev=defaultdict(list)
for ts,mid,b,fb,tb,hf,debt,blk,note in c.execute("select ts,market_id,borrower,from_band,to_band,health_factor,debt_usd,block,note from band_events order by ts"):
  ev[(mid.lower(),b.lower())].append((ts,fb,tb,hf,debt,blk,note))
pos={(m.lower(),b.lower()):(fs,ls,band) for m,b,fs,ls,band in c.execute("select market_id,borrower,first_seen_at,last_seen_at,band from positions")}
def usd(i):
  la=i['market']['loanAsset']; return int(i['data']['repaidAssets'])/10**la['decimals']*la['price']['usd']
DBEND=1795024737
w=sorted([i for i in it if i['market']['marketId'].lower() in wl and i['timestamp']<=DBEND],key=lambda i:(i['blockNumber'],i['txIndex'],i['logIndex']))
# episodes: same position, gap < 600s
eps=[];last={}
for i in w:
  k=(i['market']['marketId'].lower(),i['user']['address'].lower())
  if k in last and i['timestamp']-last[k][-1]['timestamp']<600: last[k].append(i)
  else:
    last[k]=[i]; eps.append(last[k])
print('liqs',len(w),'episodes',len(eps))
cnt=Counter(); rows=[]
for e in eps:
  i=e[0]; k=(i['market']['marketId'].lower(),i['user']['address'].lower()); t=i['timestamp']*1000
  evs=ev.get(k,[])
  before=[x for x in evs if x[0]<=t]
  band = before[-1][2] if before else ('tracked_no_band' if k in pos and pos[k][0] and pos[k][0]<=t else 'untracked')
  sawliq = any(x[2]=='liquidatable' for x in evs if t-3600_000<=x[0]<=t+60_000)
  rep=sum(usd(x) for x in e)
  cnt[(band,sawliq)]+=1
  rows.append(dict(market=k[0],borrower=k[1],block=i['blockNumber'],ts=i['timestamp'],txIndex=i['txIndex'],nliq=len(e),repaidUsd=rep,firstRepaidUsd=usd(i),bandBefore=band,sawLiquidatable=sawliq,liquidator=i['data']['liquidator'],tx=i['txHash'],pair=i['market']['collateralAsset']['symbol']+'/'+i['market']['loanAsset']['symbol']))
for k,v in sorted(cnt.items(),key=lambda x:-x[1]): print(k,v)
json.dump(rows,open('data/episodes.json','w'))
print('episodes first-liq <=1000:',sum(1 for r in rows if r['firstRepaidUsd']<=1000))
# the 46 liquidatable entries
print('--- liquidatable episodes from DB')
out=[]
for k,evs in ev.items():
  for j,x in enumerate(evs):
    if x[2]=='liquidatable':
      nxt=next((y for y in evs[j+1:] if y[1]=='liquidatable'),None)
      prev=evs[j-1] if j>0 else None
      out.append((k,x,nxt,prev))
lq=[i for i in w]
byk=defaultdict(list)
for i in w: byk[(i['market']['marketId'].lower(),i['user']['address'].lower())].append(i)
res=[]
for k,x,nxt,prev in out:
  dur=(nxt[0]-x[0])/1000 if nxt else None
  ls=[i for i in byk.get(k,[]) if x[0]/1000-3600<=i['timestamp']<=(nxt[0]/1000 if nxt else x[0]/1000+86400)]
  first=ls[0] if ls else None
  res.append(dict(market=k[0][:10],borrower=k[1][:10],detect_ts=x[0],detect_block=x[5],hf=x[3],debt=round(x[4] or 0,2),resolved_after_s=dur,note=nxt[6] if nxt else 'open',to=nxt[2] if nxt else None,liq_block=first['blockNumber'] if first else None,liq_minus_detect_blocks=(first['blockNumber']-x[5]) if first else None, nliq=len(ls), liq_usd=round(sum(usd(i) for i in ls),2)))
res.sort(key=lambda r:r['detect_ts'])
for r in res: print(r)
json.dump(res,open('data/liquidatable_episodes.json','w'))
