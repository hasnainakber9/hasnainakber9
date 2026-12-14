import json,collections
flags=json.load(open('data/market_flags.json')); eps=json.load(open('data/episodes.json')); race=json.load(open('data/race.json'))
rc=json.load(open('data/receipts.json')) if __import__('os').path.exists('data/receipts.json') else {}
liqs={i['txHash']:i for i in json.load(open('data/liqs.json'))}
ethusd=next(i['market']['collateralAsset']['price']['usd'] for i in liqs.values() if i['market']['collateralAsset']['symbol']=='WETH')
def lif(lltv): 
  l=int(lltv)/1e18; return min(1.15,1/(0.3*l+0.7))
def pct(xs,ps=(10,25,50,75,90,99)):
  xs=sorted(xs); return {p: xs[min(len(xs)-1,int(len(xs)*p/100))] for p in ps} if xs else None
rows=[]
for e in eps:
  k=f"{e['market']}:{e['borrower']}:{e['block']}"
  r=race.get(k)
  if not r: continue
  f=flags.get(e['market'],{})
  L=liqs[e['tx']]
  la=L['market']['loanAsset']; debt_rep=e['firstRepaidUsd']
  rows.append(dict(flag=f.get('flag'),label=f.get('label'),status=r['status'],bb=r.get('blocksBefore'),trigger=r.get('trigger'),repaid=debt_rep,lif=lif(f.get('lltv','0')),bandBefore=e['bandBefore'],saw=e['sawLiquidatable'],tx=e['tx'],rc=rc.get(e['tx'])))
print('ETH usd (current)',ethusd,'measured',len(rows))
for flag in ('none','unknown','svr'):
  R=[r for r in rows if r['flag']==flag]
  if not R: continue
  bb=[r['bb'] for r in R if r['bb'] is not None]
  c=collections.Counter(r['status'] for r in R)
  print(f"\n== {flag}: n={len(R)} status={dict(c)}")
  print(' blocksBefore pct', pct(bb))
  hist=collections.Counter(min(b,50) if b<10 else (10 if b<25 else (25 if b<50 else (50 if b<150 else 150))) for b in bb)
  print(' hist (0..9, 10=10-24, 25=25-49, 50=50-149,150=150+)', sorted(hist.items()))
  print(' triggers', collections.Counter(r['trigger'] for r in R))
  print(' >= 1 block', sum(1 for b in bb if b>=1), '>=2', sum(1 for b in bb if b>=2), '>=5 (1s)', sum(1 for b in bb if b>=5), '>=25 (5s)', sum(1 for b in bb if b>=25), '>=55 (11s, one poll)', sum(1 for b in bb if b>=55))
  E=[r for r in R if r['repaid']>=50]
  print(' repaid>=$50:',len(E),'of which >=2 blocks',sum(1 for r in E if (r['bb'] or 0)>=2),'>=5',sum(1 for r in E if (r['bb'] or 0)>=5))
  bonus=[min(r['repaid'],1000)*(r['lif']-1) for r in E]
  print(' bonus at <=$1000 rung, repaid>=50: sum $%.0f, median $%.2f' % (sum(bonus), pct(bonus,(50,))[50] if bonus else 0))
  G=[r for r in R if r['rc']]
  if G:
    fee=[(r['rc']['gasUsed']*r['rc']['egp'])/1e18*ethusd for r in G]
    gw=[r['rc']['egp']/1e9 for r in G]
    print(' winner L2 fee $ pct',{k:round(v,2) for k,v in pct(fee).items()}, ' effGasPrice gwei pct',{k:round(v,3) for k,v in pct(gw).items()})
    ratio=[((r['rc']['gasUsed']*r['rc']['egp'])/1e18*ethusd)/(r['repaid']*(r['lif']-1)) for r in G if r['repaid']*(r['lif']-1)>1]
    print(' fee / gross bonus pct', {k:round(v,2) for k,v in pct(ratio).items()} if ratio else None, 'n',len(ratio))
    sb=[r for r in G if r['status']=='same_block']; ot=[r for r in G if r['status']!='same_block']
    for nm,S in (('same_block',sb),('later',ot)):
      if S: print('   ',nm,'egp gwei median',round(pct([r['rc']['egp']/1e9 for r in S],(50,))[50],3), 'n',len(S))
    print(' distinct winners', len({r['rc']['from_'] for r in G}), collections.Counter(r['rc']['to'] for r in G).most_common(4))
json.dump(rows,open('data/race_rows.json','w'))
