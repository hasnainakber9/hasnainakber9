import json, collections, statistics as st
D='data/'
A=json.load(open(D+'prize-a.json'))['rows']
RR=json.load(open(D+'race_rows.json'))
RC=json.load(open(D+'receipts.json'))
ETH=1759
elig=[r for r in A if r['oracleFlag']=='none' and (r['listed'] or r['whitelisted']) and r['repaidUsd']>=50]
print('race status keys', collections.Counter(x['status'] for x in RR if x['flag']=='none'))
rows_per_tx=collections.Counter(r['txHash'] for r in A)
have=0; tot_after=0; tot_after_pos=0; fees=[]; ratio=[]; small_after=0; big_after=0
for r in elig:
  rc=RC.get(r['txHash'])
  if not rc: continue
  have+=1
  fee=(rc['gasUsed']*rc['egp']+rc['l1fee'])/1e18*ETH/rows_per_tx[r['txHash']]
  fees.append(fee)
  ratio.append(fee/r['bonusUsd'] if r['bonusUsd']>0 else 0)
  n=r['cappedNetUsd']-fee
  tot_after+=n; tot_after_pos+=max(0,n)
  if r['repaidUsd']<=1000: small_after+=max(0,n)
  else: big_after+=max(0,n)
print('receipts', have, 'of', len(elig))
print('fee median', st.median(fees), 'p90', sorted(fees)[int(.9*len(fees))], 'ratio median', st.median(ratio))
print('sum net - winnerfee', round(tot_after), 'positive only', round(tot_after_pos), 'small', round(small_after), 'big', round(big_after))
# compare simple 67% rule
print('5501 - 0.67*6239 =', 5501-0.67*6239)
# race status for strict elig
st_=collections.Counter()
rrm={x['tx']:x for x in RR}
for r in elig:
  x=rrm.get(r['txHash']); st_[x['status'] if x else None]+=1
print(st_)
