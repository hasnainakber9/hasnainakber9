import json,urllib.request,time,datetime as dt,sys
def get(u,n=4):
    for k in range(n):
        try:
            r=urllib.request.Request(u,headers={'User-Agent':'flood-list'}); return json.load(urllib.request.urlopen(r,timeout=90))
        except Exception as e: err=e; time.sleep(2*(k+1))
    print('fail',u,err); return None
ev={}
d=dt.date(2020,1,1)
while d<dt.date(2026,12,24):
    e=d+dt.timedelta(days=9)
    j=get(f'https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH?eventlist=FL&fromDate={d}&toDate={e}&alertlevel=Green;Orange;Red')
    f=(j or {}).get('features',[]) or []
    for x in f:
        p=x['properties']; ev[p['eventid']]={k:p.get(k) for k in('eventid','episodeid','name','iso3','fromdate','todate','alertlevel','alertscore','source')}|{'lon':x['geometry']['coordinates'][0],'lat':x['geometry']['coordinates'][1]}
    if len(f)>=100: print('many',d,len(f))
    d=e+dt.timedelta(days=1)
json.dump(list(ev.values()),open('events.json','w'))
import collections
print(len(ev), collections.Counter(v['fromdate'][:4] for v in ev.values()), collections.Counter(v['source'] for v in ev.values()))
