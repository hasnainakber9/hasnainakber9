import json,urllib.request,time,sys
RPC='https://mainnet.base.org'
def call(m,p):
  for a in range(4):
    try:
      r=urllib.request.Request(RPC,data=json.dumps({'jsonrpc':'2.0','id':1,'method':m,'params':p}).encode(),headers={'content-type':'application/json','user-agent':'curl/8.5.0'})
      d=json.load(urllib.request.urlopen(r,timeout=20))
      if 'result' in d and d['result'] is not None: return d['result']
      err=d.get('error')
    except Exception as e: err=str(e)
    time.sleep(1+a)
  print('  fail',m,err); return None
ANS='0x0559884fd3a460db3073b7fc896cc77986f16e378210ded43186175bf646fc5f'
NT='0xc797025feeeaf2cd924c99e9205acb8ec04d5cad21c41ce637a38fb6dee6016a'
race=json.load(open('data/race.json')); eps={f"{e['market']}:{e['borrower']}:{e['block']}":e for e in json.load(open('data/episodes.json'))}
want=sys.argv[1]; n=int(sys.argv[2])
picked=[k for k,v in race.items() if v.get('flag')==want and v['status']=='same_block'][:n]
for k in picked:
  e=eps[k]; L=e['block']
  lr=call('eth_getTransactionReceipt',[e['tx']])
  if not lr: continue
  li=int(lr['transactionIndex'],16)
  blk=call('eth_getBlockByNumber',[hex(L),False]); ntx=len(blk['transactions']) if blk else None
  ups=[]
  for j in range(max(0,li-6),li):
    r=call('eth_getTransactionReceipt',[blk['transactions'][j]])
    if r and any(l['topics'] and l['topics'][0] in (ANS,NT) for l in r['logs']): ups.append((j,r['from'][:10],(r['to'] or '')[:10]))
  print(e['pair'],'blk',L,'ntx',ntx,'liq idx',li,'liq from',lr['from'][:10],'to',(lr['to'] or '')[:10],'prio-incl gasPrice gwei',round(int(lr['effectiveGasPrice'],16)/1e9,4),'gasUsed',int(lr['gasUsed'],16),'| feed-update txs just before (idx,from,to):',ups)
