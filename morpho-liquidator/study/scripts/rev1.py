import json, collections, statistics as st
D='data/'
A=json.load(open(D+'prize-a.json'))['rows']
TO=json.load(open(D+'liquidation_tx_to.json'))
RR=json.load(open(D+'race_rows.json'))
ATLAS='0x583dcfef0d240dc80753f0f0b26513fee27d9b77'
print('tx_to coverage', sum(1 for r in A if r['txHash'].lower() in TO), len(A))
elig=[r for r in A if r['oracleFlag']=='none' and (r['listed'] or r['whitelisted']) and r['repaidUsd']>=50]
print('strict eligible', len(elig), round(sum(r['cappedBonusUsd'] for r in elig)), round(sum(r['cappedNetUsd'] for r in elig)))
print(collections.Counter(r['pair'] for r in elig))
print('atlas among strict', collections.Counter(TO.get(r['txHash'].lower(),{}).get('to')==ATLAS for r in elig))
print('distinct tx', len({r['txHash'] for r in elig}), 'distinct borrowers', len({r['borrower'] for r in elig}), 'distinct (tx,borrower)', len({(r['txHash'],r['borrower']) for r in elig}))
# rows per (tx,borrower)
c=collections.Counter((r['txHash'],r['borrower']) for r in elig); print('multi rows same tx+borrower', [v for v in c.values() if v>1][:20])
# block-level duplicates for same borrower
cb=collections.Counter((r['blockNumber'],r['borrower']) for r in elig); print('same block+borrower multi', sum(v-1 for v in cb.values() if v>1))
# if we cap per borrower per block (one $1k opportunity), recompute
best={}
for r in elig:
  k=(r['blockNumber'],r['borrower'])
  best[k]=max(best.get(k,0), r['cappedNetUsd'])
print('net if 1 capped opp per (block,borrower)', round(sum(best.values())))
# per borrower total over window
cbor=collections.Counter(r['borrower'] for r in elig); print('top borrowers', cbor.most_common(5))
# size distribution
big=[r for r in elig if r['repaidUsd']>1000]; print('elig >1k', len(big), round(sum(r['cappedNetUsd'] for r in big)))
# by day
import datetime
byd=collections.defaultdict(float)
for r in elig: byd[datetime.datetime.utcfromtimestamp(r['timestamp']).date().isoformat()]+=r['cappedNetUsd']
print({k:round(v) for k,v in sorted(byd.items())})
# liquidator counts
print(collections.Counter(r['liquidator'].lower()[:10] for r in elig).most_common(5), len({r['liquidator'] for r in elig}))
json.dump([r['txHash'] for r in elig], open(D+'rev_elig_tx.json','w'))
