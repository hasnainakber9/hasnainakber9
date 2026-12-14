import json, collections, statistics as st
D=''
A=json.load(open('data/prize-a.json'))['rows']
TO=json.load(open('data/liquidation_tx_to.json'))
RR=json.load(open('data/race_rows.json')); rrm={x['tx']:x for x in RR}
RC=json.load(open('data/receipts.json'))
ATLAS='0x583dcfef0d240dc80753f0f0b26513fee27d9b77'
rows_per_tx=collections.Counter(r['txHash'] for r in A)
def isatl(r): return TO.get(r['txHash'].lower(),{}).get('to')==ATLAS
svr=[r for r in A if r['oracleFlag']=='svr']
d=[r for r in svr if r['txHash'].lower() in TO and not isatl(r)]
print('svr direct rows', len(d), round(sum(r['bonusUsd'] for r in d)), 'unmapped', sum(1 for r in svr if r['txHash'].lower() not in TO))
de=[r for r in d if (r['listed'] or r['whitelisted']) and r['repaidUsd']>=50]
print('svr direct eligible-size', len(de), 'capped bonus', round(sum(r['cappedBonusUsd'] for r in de)), 'capped net', round(sum(r['cappedNetUsd'] for r in de)), 'uncapped', round(sum(r['bonusUsd'] for r in de)))
print(collections.Counter(r['pair'] for r in de).most_common(8))
# race status for direct svr sample
print('race status direct svr', collections.Counter(rrm[r['txHash']]['status'] for r in d if r['txHash'] in rrm))
print('race status atlas svr', collections.Counter(rrm[r['txHash']]['status'] for r in svr if isatl(r) and r['txHash'] in rrm))
# unknown class
un=[r for r in A if r['oracleFlag']=='unknown']
print('unknown atlas', sum(isatl(r) for r in un), len(un), round(sum(r['bonusUsd'] for r in un if isatl(r))))
ue=[r for r in un if (r['listed'] or r['whitelisted']) and r['repaidUsd']>=50]
print('unknown eligible', len(ue), 'atlas', sum(isatl(r) for r in ue), collections.Counter((r['pair'],isatl(r)) for r in ue))
# none class atlas?
no=[r for r in A if r['oracleFlag']=='none']
print('none atlas', sum(isatl(r) for r in no), len(no))
# direct svr: fee-adjusted
tot=0
for r in de:
  rc=RC.get(r['txHash'])
  if rc:
    fee=(rc['gasUsed']*rc['egp']+rc['l1fee'])/1e18*1759/rows_per_tx[r['txHash']]
    tot+=max(0,r['cappedNetUsd']-fee)
print('direct svr fee-adjusted pos (only those with receipts)', round(tot), sum(1 for r in de if r['txHash'] in RC))
