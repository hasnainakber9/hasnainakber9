import sqlite3, statistics as st
c=sqlite3.connect('db/scanner.sqlite')
rows=c.execute("select started_at,finished_at,ok,block,positions_read,evaluated,error from cycles order by started_at").fetchall()
print('cycles',len(rows),'ok',sum(r[2] for r in rows))
print('first',rows[0][0],'last',rows[-1][1], 'span h',(rows[-1][1]-rows[0][0])/3.6e6)
def pct(xs,ps=(50,90,99,99.9,100)):
    xs=sorted(xs); return {p: xs[min(len(xs)-1,int(len(xs)*p/100))] for p in ps}
d=[r[1]-r[0] for r in rows if r[2]]
print('ok duration ms', pct(d), 'mean', st.mean(d))
fails=[r for r in rows if not r[2]]
print('failed', len(fails)); 
from collections import Counter
print(Counter((r[6] or '')[:90] for r in fails).most_common(8))
gaps=[rows[i+1][0]-rows[i][0] for i in range(len(rows)-1)]
print('start-to-start ms', pct(gaps))
big=[(rows[i][1],rows[i+1][0]-rows[i][1]) for i in range(len(rows)-1) if rows[i+1][0]-rows[i][1]>30000]
print('gaps>30s between cycles', len(big), 'total blind s', sum(g for _,g in big)/1000)
for t,g in big[:40]: print('  ', t, round(g/1000,1))
# block lag: Base 2s blocks; ref block from heartbeat
REFB,REFT=59171799,1795024735
lag=[r[1]/1000-(REFT+2*(r[3]-REFB)) for r in rows if r[2] and r[3]]
print('finish - pinned block ts (s)', pct(lag), 'mean', st.mean(lag))
lag2=[r[0]/1000-(REFT+2*(r[3]-REFB)) for r in rows if r[2] and r[3]]
print('start - pinned block ts (s)', pct(lag2,(1,50,90,99)))
# evaluation cycles duration
de=[r[1]-r[0] for r in rows if r[2] and r[5]>0]
print('dur with evals', len(de), pct(de) if de else None)
print('positions_read', pct([r[4] for r in rows if r[2]]))
