import json,urllib.request,time
Q='''query($first:Int,$skip:Int){ marketTransactions(first:$first, skip:$skip, orderBy:Timestamp, orderDirection:Asc, where:{chainId_in:[8453], type_in:[Liquidation], timestamp_gte:1794558745, timestamp_lte:1795036986}) { pageInfo{countTotal count} items{ txHash blockNumber txIndex logIndex timestamp market{ marketId listed lltv loanAsset{address symbol decimals price{usd}} collateralAsset{address symbol decimals price{usd}} oracle{address} } user{address} data{ ... on MarketTransactionLiquidationData { liquidator repaidAssets repaidShares seizedAssets badDebtAssets badDebtShares } } } } }'''
items=[]
for skip in range(0,4000,1000):
  for a in range(4):
    try:
      r=urllib.request.Request('https://api.morpho.org/graphql',data=json.dumps({'query':Q,'variables':{'first':1000,'skip':skip}}).encode(),headers={'content-type':'application/json'})
      d=json.load(urllib.request.urlopen(r,timeout=60)); break
    except Exception as e: print('retry',e); time.sleep(3*(a+1))
  if 'errors' in d: print(d['errors']); break
  mt=d['data']['marketTransactions']; print(skip, mt['pageInfo']); items+=mt['items']
  if skip+1000>=mt["pageInfo"]["countTotal"]: break
keys={(i['txHash'],i['logIndex']) for i in items}
print('items',len(items),'unique',len(keys))
json.dump(items,open('data/liqs.json','w'))
