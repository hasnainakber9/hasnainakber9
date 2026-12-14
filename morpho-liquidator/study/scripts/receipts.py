import json,urllib.request,time,os
from concurrent.futures import ThreadPoolExecutor
RPC='https://mainnet.base.org'
def call(m,p):
  for a in range(5):
    try:
      r=urllib.request.Request(RPC,data=json.dumps({'jsonrpc':'2.0','id':1,'method':m,'params':p}).encode(),headers={'content-type':'application/json','user-agent':'curl/8.5.0'})
      d=json.load(urllib.request.urlopen(r,timeout=20))
      if d.get('result') is not None: return d['result']
    except Exception as e: pass
    time.sleep(1.5*(a+1))
flags=json.load(open('data/market_flags.json'))
eps=json.load(open('data/episodes.json'))
non=[e for e in eps if flags.get(e['market'],{}).get('flag')!='svr']
svr=[e for e in eps if flags.get(e['market'],{}).get('flag')=='svr'][::7]
out={}
if os.path.exists('data/receipts.json'): out=json.load(open('data/receipts.json'))
todo=[e for e in non+svr if e['tx'] not in out]
def job(e):
  r=call('eth_getTransactionReceipt',[e['tx']]); time.sleep(0.3)
  if not r: return e['tx'],None
  return e['tx'],dict(idx=int(r['transactionIndex'],16),gasUsed=int(r['gasUsed'],16),egp=int(r['effectiveGasPrice'],16),l1fee=int(r.get('l1Fee','0x0'),16),from_=r['from'],to=r['to'],status=r['status'])
with ThreadPoolExecutor(2) as ex:
  for i,(tx,v) in enumerate(ex.map(job,todo)):
    out[tx]=v
    if i%50==0: json.dump(out,open('data/receipts.json','w')); print(i,flush=True)
json.dump(out,open('data/receipts.json','w')); print('done',len(out))
