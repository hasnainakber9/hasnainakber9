import json, urllib.request, time, datetime
U='https://api.morpho.org/graphql'
def post(query):
  for a in range(5):
    try:
      req=urllib.request.Request(U,data=json.dumps({'query':query}).encode(),headers={'content-type':'application/json'})
      return json.load(urllib.request.urlopen(req,timeout=60))
    except Exception as e:
      time.sleep(2*2**a)
  raise
def cnt(gte,lte,m=None):
  w='chainId_in:[8453], type_in:[Liquidation], timestamp_gte:%d, timestamp_lte:%d'%(gte,lte)
  if m: w+=', marketUniqueKey_in:%s'%json.dumps(m)
  return post('{ marketTransactions(first:1, where:{%s}) { pageInfo{countTotal} } }'%w)['data']['marketTransactions']['pageInfo']['countTotal']
END=1795036986; DAY=86400; WS=1794558745
CB='0x0ca10126f6c94cbd9cf0a48cc9516ae5e3dec5aa68303e6d988ee37c5149bf0d'
# daily counts last 21 days
for d in range(21,0,-1):
  a=END-d*DAY; b=a+DAY
  print(datetime.datetime.fromtimestamp(a,datetime.UTC).strftime('%m-%d %H:%M'), cnt(a,b), cnt(a,b,[CB]))
  time.sleep(0.3)
# weekly for 26 weeks
print('weekly')
for w in range(26,0,-1):
  a=END-w*7*DAY; b=a+7*DAY
  print(datetime.datetime.fromtimestamp(a,datetime.UTC).strftime('%Y-%m-%d'), cnt(a,b), cnt(a,b,[CB]))
  time.sleep(0.3)
