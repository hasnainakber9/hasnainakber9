"""Details of every flood event, 4 at a time. Restarts where it stopped."""
import json,urllib.request,time,os
from concurrent.futures import ThreadPoolExecutor
os.makedirs('ev',exist_ok=True)
E=json.load(open('events.json'))
def one(v):
    f=f"ev/{v['eventid']}.json"
    if os.path.exists(f): return 0
    for k in range(4):
        try:
            r=urllib.request.Request(f"https://www.gdacs.org/gdacsapi/api/events/geteventdata?eventtype=FL&eventid={v['eventid']}",headers={'User-Agent':'flood-list'})
            p=json.load(urllib.request.urlopen(r,timeout=90))['properties']
            json.dump({'eventid':v['eventid'],'sendai':p.get('sendai'),'countries':p.get('affectedcountries'),'episodeid':p.get('episodeid'),'from':p['fromdate'],'to':p['todate'],'geometry':(p.get('url')or{}).get('geometry')},open(f,'w')); return 1
        except Exception as x: err=x; time.sleep(3*(k+1))
    print(v['eventid'],err,flush=True); return 0
t=time.time()
with ThreadPoolExecutor(4) as ex: n=sum(ex.map(one,E[::-1]))
print(n,'done',round(time.time()-t))
