"""People per 0.01 degree cell (GHS-POP 2020) and people on ground that floods once in 100 years (JRC). 5 x 5 degree blocks, read at 0.0025 degrees (about 280 m) and averaged."""
import sys, time, numpy as np
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[2] / 'tools'))
from ee_auth import init; import ee
init(); OUT=Path('pop'); OUT.mkdir(exist_ok=True)
G=ee.Image('JRC/GHSL/P2023A/GHS_POP/2020').select(0).unmask(0)
haz=ee.ImageCollection('JRC/CEMS_GLOFAS/FloodHazard/v2_1').select('RP100_depth').mosaic().unmask(0).gt(0)
img=ee.Image.cat([G.rename('p'),haz.rename('h').toFloat()]).toFloat()
S=0.0025; N=2000
def one(xy):
    x,y=xy; f=OUT/f"{x}_{y}.npy"
    if f.exists(): return
    out=np.zeros((2,500,500),'float32'); lat=y+5-(np.arange(N)+.5)*S; km2=((1.11319*S/0.01)**2)*np.cos(np.radians(lat))[:,None]
    for i in range(2):
        for j in range(2):
            grid={'dimensions':{'width':1000,'height':1000},'affineTransform':{'scaleX':S,'shearX':0,'translateX':x+j*2.5,'shearY':0,'scaleY':-S,'translateY':y+5-i*2.5},'crsCode':'EPSG:4326'}
            for k in range(6):
                try: a=ee.data.computePixels({'expression':img,'fileFormat':'NUMPY_NDARRAY','grid':grid}); break
                except Exception as e: err=str(e)[:150]; time.sleep(5*(k+1))
            else: print('failed',xy,err,flush=True); return
            p=np.clip(a['p'],0,None)*100*km2[i*1000:(i+1)*1000]; h=p*np.clip(a['h'],0,1)
            for b,v in enumerate((p,h)): out[b,i*250:(i+1)*250,j*250:(j+1)*250]=v.reshape(250,4,250,4).sum((1,3))
    np.save(f,out)
if __name__=='__main__':
    if len(sys.argv)>1:
        t=time.time(); one((70,25)); a=np.load('pop/70_25.npy'); print(a.sum((1,2))/1e6,round(time.time()-t,1),'s')
    else:
        jobs=[(x,y) for y in range(-60,80,5) for x in range(-180,180,5)]
        with ThreadPoolExecutor(16) as ex: list(ex.map(one,jobs))
        print('DONE',len(list(OUT.glob('*.npy'))),'of',len(jobs))
