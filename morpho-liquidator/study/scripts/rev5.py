import json, urllib.request, time, datetime, collections
U='https://api.morpho.org/graphql'
def post(query):
  for a in range(6):
    try:
      req=urllib.request.Request(U,data=json.dumps({'query':query}).encode(),headers={'content-type':'application/json'})
      j=json.load(urllib.request.urlopen(req,timeout=90))
      if 'errors' in j: raise Exception(str(j['errors'])[:200])
      return j
    except Exception as e:
      print('retry',e); time.sleep(2*2**a)
  raise SystemExit('fail')
MK={'0x0ca10126f6c94cbd9cf0a48cc9516ae5e3dec5aa68303e6d988ee37c5149bf0d':1.0741138560687433,'0x1a3e69d0109bb1be42b80e11034bb6ee98fc466721f26845dc83b2aa8d979137':1.0261672652642382}
def fetch(a,b):
  w='chainId_in:[8453], type_in:[Liquidation], timestamp_gte:%d, timestamp_lte:%d, marketUniqueKey_in:%s'%(a,b,json.dumps(list(MK)))
  j=post('{ marketTransactions(first:1000, where:{%s}) { pageInfo{countTotal count} items{ txHash logIndex timestamp market{marketId} user{address} data{ ... on MarketTransactionLiquidationData { liquidator repaidAssets seizedAssets badDebtAssets } } } } }'%w)
  mt=j['data']['marketTransactions']
  if mt['pageInfo']['countTotal']>mt['pageInfo']['count'] or mt['pageInfo']['countTotal']>900:
    m=(a+b)//2; return fetch(a,m)+fetch(m+1,b)
  return mt['items']
END=1795036986; DAY=86400; START=END-26*7*DAY
rows=[]; s=START
while s<END:
  e=min(s+14*DAY,END); rows+=fetch(s,e); s=e+1; time.sleep(0.3)
u={(r['txHash'],r['logIndex']):r for r in rows}
rows=list(u.values()); print('rows',len(rows))
json.dump(rows,open('data/rev_none_26w.json','w'))
WS=1794558745
wk=collections.defaultdict(lambda:[0,0.0,0.0]); 
for r in rows:
  lif=MK[r['market']['marketId']]
  rep=int(r['data']['repaidAssets'])/1e6
  if rep<50: continue
  cap=min(rep,1000); bonus=cap*(lif-1); net=bonus-0.008*cap*lif-0.05
  w=(END-r['timestamp'])//(7*DAY)
  wk[w][0]+=1; wk[w][1]+=bonus; wk[w][2]+=net
tot=[0,0,0]
for w in sorted(wk,reverse=True):
  a=END-(w+1)*7*DAY
  print(datetime.datetime.fromtimestamp(a,datetime.UTC).strftime('%Y-%m-%d'), wk[w][0], round(wk[w][1]), round(wk[w][2]))
  for i in range(3): tot[i]+=wk[w][i]
print('26w total', [round(x) for x in tot], 'per week net', round(tot[2]/26), 'per day', round(tot[2]/182))
win=[r for r in rows if WS<=r['timestamp']<=END and int(r['data']['repaidAssets'])/1e6>=50]
print('window check rows', len(win))
