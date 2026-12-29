"""Untuned bright-land, connected component, contour and texture controls."""
from pathlib import Path
import json
from functools import lru_cache
import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment
cv.setNumThreads(1)
U=Path(__file__).resolve().parent
A=U.parent/'environment/assets'
D=json.loads((A/'trays.json').read_text())
gold=json.loads((U.parent/'tests/gt.json').read_text())
def feature(im,scale):
 y=cv.cvtColor(im,cv.COLOR_BGR2GRAY);b,g,r=cv.split(im.astype('i'))
 # Exclude the blue fixture.
 roi=(b<r+28)&(np.arange(y.shape[0])[:,None]<575)
 out={}
 for t in [65,90,115,140,165,190,215,0]:
  thr=t or cv.threshold(y[roi],0,255,cv.THRESH_BINARY+cv.THRESH_OTSU)[0]
  m=np.uint8((y>=thr)&roi)
  for radius in [0,4,10]:
   s=2*radius+1
   z=cv.morphologyEx(m,cv.MORPH_CLOSE,np.ones((s,s),'uint8')) if radius else m
   n,l,st,cent=cv.connectedComponentsWithStats(z)
   spots=sorted([a for a in st[1:]if a[0]+a[2]>225 and a[1]<315],key=lambda a:-a[-1])
   key=f'{t}_{s}'
   x0,y0,w,h,area=spots[0] if spots else [0]*5
   out[key]=np.array([h/scale,area/scale**2,m.sum()/scale**2])
 # Regional intensity distribution and texture.
 blocks=[]
 for p in [y, cv.convertScaleAbs(cv.Laplacian(y,cv.CV_32F)), cv.cvtColor(im,cv.COLOR_BGR2HSV)[:,:,1]]:
  blocks.extend(cv.resize(p.astype('f'),(10,10),interpolation=cv.INTER_AREA).ravel())
  blocks.extend(np.percentile(p,[10,25,50,75,90,95,99]))
 return out,np.asarray(blocks)
def evaluate():
 x={};z={}
 for title,scale in {**D['specimens'],**{k:v[0] for k,v in D['examples'].items()}}.items():
  f=(A/('examples' if title.startswith('R') else 'specimens')/(title+'.jpg'))
  x[title],z[title]=feature(cv.imread(str(f)),scale)
 y={k:np.array(q[1:])/100 for k,q in D['examples'].items()}
 def score(fn):
  hits=0
  for tag,deck in D['cards'].items():
   ids=sorted(k for k in D['specimens'] if k.startswith(tag))
   m=np.array([fn(k) for k in ids]);gt0=np.array(list(deck.values()))/100
   i,j=linear_sum_assignment(((m[:,None]-gt0[None,:])**2).sum(-1))
   hits+=sum(gold[ids[a]]==list(deck)[b] for a,b in zip(i,j))
  return int(hits)
 runs={}
 for f in next(iter(x.values())):
  for idx,use in enumerate(['height','area','all bright pixels','height + area']):
   def measurement(k):
    v=x[k][f]
    return np.array([[v[0],0.],[0.,v[1]],[0.,v[2]],v[:2]])[idx]
   runs[use+'_'+f]=score(measurement)
 def ridge(v,k,lam):
  X=np.array([v[i]for i in y]);a=X.mean(0);sig=X.std(0)+1e-5;X=(X-a)/sig
  target=np.array(list(y.values()));mu=target.mean(0)
  return mu+(v[k]-a)/sig@X.T@np.linalg.solve(X@X.T+lam*np.eye(len(X)),target-mu)
 raw={k:np.concatenate(list(v.values())) for k,v in x.items()}
 for lab,v in [('regional',z),('thresholds',raw)]:
  for lam in (.1,1,10,100,1000):
   runs[lab+'_'+str(lam)]=score(lambda k:ridge(v,k,lam))
 return runs
if __name__=='__main__':
 print(json.dumps(evaluate(),indent=2))
