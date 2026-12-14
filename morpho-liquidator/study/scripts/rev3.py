import json, urllib.request, time
U='https://api.morpho.org/graphql'
def q(gte,lte,markets=None):
  w='chainId_in:[8453], type_in:[Liquidation], timestamp_gte:%d, timestamp_lte:%d'%(gte,lte)
  if markets: w+=', marketUniqueKey_in:%s'%json.dumps(markets)
  body={'query':'{ marketTransactions(first:1, where:{%s}) { pageInfo{countTotal} } }'%w}
  req=urllib.request.Request(U,data=json.dumps(body).encode(),headers={'content-type':'application/json'})
  return json.load(urllib.request.urlopen(req,timeout=60))
END=1795036986; DAY=86400
print(q(END-7*DAY,END))
print(q(END-7*DAY,END,['0x0ca10126f6c94cbd9cf0a48cc9516ae5e3dec5aa68303e6d988ee37c5149bf0d']))
