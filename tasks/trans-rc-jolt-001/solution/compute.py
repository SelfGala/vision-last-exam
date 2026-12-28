import numpy as np, cv2 as cv
from scipy.integrate import cumulative_trapezoid
from scipy.optimize import linear_sum_assignment as lsa
cv.setNumThreads(1)
def features(im,num=300):
 q=cv.goodFeaturesToTrack(im,num,.003,11,blockSize=5)
 groups=[q]
 for a,b in [(.0,.4),(.4,.56)]:
  m,n=int(a*len(im)),int(b*len(im))
  s=cv.goodFeaturesToTrack(im[m:n],num//2,.004,9,blockSize=5)
  if s is not None:groups.append(s+[0,m])
 return np.vstack(groups).reshape(-1,2).astype('f')
def flow(A,B,win=21,**kw):
 p=features(A,**kw)
 params=dict(winSize=(win,win),maxLevel=3,criteria=(3,24,.012))
 q,m,e=cv.calcOpticalFlowPyrLK(A,B,p,None,**params)
 r,l,d=cv.calcOpticalFlowPyrLK(B,A,q,None,**params)
 g=(m.ravel()>0)&(l.ravel()>0)&(np.linalg.norm(p-r,axis=1)<.75)
 return np.concatenate((p[g],q[g]),1)

def rays(P,Q):
 q=(P-Q['K'][:2,2])/np.diag(Q['K'])[:2]
 w=Q['wc'];u=q-w
 gam=float(Q['lgamma'])
 r=np.linalg.norm(u,axis=-1,keepdims=True)
 v=u*(np.tan(r*gam)/(2*np.tan(gam/2)*np.maximum(r,1.e-9)))+w
 x=np.hstack([v,np.ones((len(v),1))])
 return x/np.linalg.norm(x,axis=1,keepdims=True)

def unitflow(a,Q):
 X,Y=rays(a[:,:2],Q),rays(a[:,2:],Q)
 n=X+Y
 M=n/np.linalg.norm(n,axis=1,keepdims=True)
 return M,Y-X

def simple(x,IM,Q,ms=4,top=640,method='epi',static=False,rs=True,reverse=False,count=110):
 X=x[(x[:,1]<top)&(x[:,1]>20)]
 if len(X)<20:X=x
 X=X[np.linspace(0,len(X)-1,min(len(X),count)).round().astype('i')]
 if reverse:X=X[:,[2,3,0,1]]
 M,d=[np.float32(a)for a in unitflow(X,Q)]
 if rs:
  a=X[:,1]*Q['readout']/1.08
  b=X[:,3]*Q['readout']/1.08
 else:a=b=np.full(len(M),Q['readout']*500)
 def timing(v):
  z=np.minimum(len(IM[0])-1.01,np.maximum(0.,ms+10+v))
  k=z.astype('i')
  return IM[:,k]+(IM[:,k+1]-IM[:,k])*np.float32(z-k)[None,:,None]
 theta=timing(b+1000/Q['fps'])-timing(a)
 res=d-np.cross(M,theta)
 energy=np.sum(res**2,2)*870**2
 if method=='full':return np.log1p(energy).mean(1)
 if method=='l2':return np.sqrt(energy).mean(1)
 if method=='epi' or method=='signed':
  w=np.cross(M,np.array([0,0,1],'f'))
  w/=np.maximum(np.linalg.norm(w,axis=1,keepdims=True),.01)
  side=(res*w).sum(2)**2*870**2
  if method=='signed':
   r=np.cross(M,w)
   side+=np.minimum((res*r).sum(2),0)**2*870**2
  return (np.log1p(side)+.33*np.log1p(energy)).mean(1)
 if method=='affine':
  v=np.linalg.norm(res,axis=2)
  return np.median(v,axis=1)
 raise ValueError(method)
def bundle(L,measure,Q,**kw):
 p=cumulative_trapezoid(measure.astype('f'),dx=.001,axis=1,initial=0)
 return np.stack([[simple(x,p,Q,reverse=rev,**kw)for x in L]for rev in [False,True]])

from pathlib import Path
import os,json,csv

def data(root):
    params = json.loads((root / 'camera.json').read_text())
    signals = {}
    with (root / 'gyro.csv').open() as fh:
        for key,ms,*xyz in list(csv.reader(fh))[1:]:
            signals.setdefault(key, []).append(list(map(float,xyz)))
    keys = sorted(signals)
    all_g = np.array([signals[x] for x in keys])
    return {k:np.array(v) for k,v in params.items()},keys,all_g

def solve(root, delay=4, win=21, count=125, method='signed', top=1050, rs=True):
    Q, logs, measure = data(root)
    ids,L = [],[]
    for a in sorted((root / 'pairs').glob('*_A.jpg')):
        pair = a.stem.split('_')[0]
        X = cv.imread(str(a),0)
        Y = cv.imread(str(a.with_name(pair+'_B.jpg')),0)
        ids.append(pair)
        L.append((flow(X,Y,win=win,num=290)+.5)*(1920/X.shape[1])-.5)
    scores = bundle(L,measure,Q,ms=delay,top=top,method=method,rs=rs,count=count)
    C = scores.min(0)
    result = {}
    for a,b in zip(*lsa(C)):
        result[ids[a]] = [logs[b], 'A' if scores[0,a,b]<scores[1,a,b] else 'B']
    return result, scores, L

if __name__=='__main__':
    root=Path(os.environ.get('VLE_WORKSPACE_DIR','/workspace'))
    result,_,_=solve(root)
    (root / 'answer.json').write_text(json.dumps(result,sort_keys=True),encoding='utf-8')
