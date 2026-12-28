import numpy as np,cv2 as cv,time,itertools,concurrent.futures
from scipy.optimize import linear_sum_assignment as lsa,milp,Bounds,LinearConstraint
from scipy.sparse import csc_matrix
cv.setNumThreads(1)
def hull(x):
 h=np.zeros_like(x,'u1')
 cv.fillConvexPoly(h,cv.convexHull(cv.findNonZero((x>0.27).astype('u1'))),1)
 return h
def field(pic,ext=0.5):
 X=pic.astype('f')/255
 if not ext:return X
 return np.stack([x+ext*(1-hull(x))for x in X.transpose(2,0,1)],-1).astype('f')
def grid(V,scale):
 m=round(125*scale);n=m*2+1
 F=np.array([[scale,0,m-scale*125],[0,scale,m-scale*125]])
 G=cv.GaussianBlur(V,(0,0),max(.12,.34/scale)) if scale<.8 else V
 return cv.warpAffine(G,F,(n,n),flags=cv.INTER_LINEAR)
def table(A,B,scale=.32,step=5,bnd=16,ext=.5,jobs=4):
 t0=time.time()
 full=[grid(b.astype('f')/255,scale) for b in B]
 m=len(full[0])//2
 xlo,hi,yh=0,round(88*scale)+1,round(91*scale)+1
 kernels=[np.ascontiguousarray(v[m-yh:m+yh+1,m+xlo:m+hi+1]) for v in full]
 assert max(x.sum()-y.sum()for x,y in zip(full,kernels))<.02
 sr=int(np.ceil(scale*bnd))
 out=2*sr+1
 theta=np.arange(0,360,step)
 assert 180%step==0
 cols=np.empty((len(A),len(theta),out,len(B)),dtype='f')
 offs=np.empty(cols.shape,dtype=np.int8)
 def one(ix):
  src=grid(field(A[ix],ext),scale)
  maps=np.empty((len(B),out,out),'f')
  for u,alpha in enumerate(theta):
   M=cv.getRotationMatrix2D((m,m),float(alpha),1)
   M[:,2]+=np.array([-m-xlo+sr,-m+yh+sr])
   sub=cv.warpAffine(src,M,(hi-xlo+out,2*yh+out),flags=cv.INTER_LINEAR,borderValue=(ext,ext,ext))
   for k,pat in enumerate(kernels):cv.matchTemplate(sub,pat,cv.TM_CCORR,maps[k])
   cols[ix,u]=maps.min(1).T
   offs[ix,u]=maps.argmin(1).T-sr
 with concurrent.futures.ThreadPoolExecutor(jobs) as pool:list(pool.map(one,range(len(A))))
 print('table',len(A),round(time.time()-t0,1),scale,step,bnd,flush=True)
 return cols,offs


def pairscores(table,extra=0):
 n,h,s,k=table.shape
 left,right=np.triu_indices(k,1)
 t=table.reshape(n,-1,k)
 t2=np.roll(table,h//2,axis=1)[:,:,::-1,:].reshape(n,-1,k)
 if extra:
  import scipy.ndimage as ndi
  t=ndi.minimum_filter1d(table,extra*2+1,axis=2).reshape(n,-1,k)
 F=np.empty((n,len(left)),dtype='f');loc=np.empty(F.shape,int)
 for i in range(n):
  c=t[i].T[left]+t2[i].T[right]
  u=np.argmin(c,1);loc[i]=u;F[i]=c[np.arange(len(u)),u]
 return F,left,right,loc
def assign(F,left,right,show=True):
 n,l=F.shape
 from scipy.optimize import linprog
 m=F.size
 i,j=np.indices(F.shape).reshape(2,-1)
 A=csc_matrix((np.ones(3*m),(np.r_[i,n+left[j],n+right[j]],np.tile(np.arange(m),3))),shape=(3*n,m))
 g=F.ravel().astype('d')
 r=linprog(g,A_eq=A,b_eq=np.ones(n*3),bounds=(0,None),method='highs')
 if not r.success or np.any(abs(r.x-r.x.round())>1e-6):
  r=milp(g,integrality=1,constraints=LinearConstraint(A,1,1),bounds=Bounds(0,1),options={'mip_rel_gap':1e-10})
 if not r.success:raise ValueError(r.message)
 idx=np.flatnonzero(r.x>.5)
 if len(idx)!=n or np.any(A[:,idx]@np.ones(n)!=1):raise ValueError("No exact cover")
 if show:print('cover',len(idx),m,round(float(r.fun),3))
 return idx%l

from pathlib import Path
import os,json

def load(d):
    files = sorted(d.glob("*.png"))
    images = []
    for file in files:
        page = cv.imread(str(file), cv.IMREAD_GRAYSCALE)
        images.append(np.stack(np.hsplit(page, 3), axis=-1))
    return [f.stem for f in files], np.stack(images)

def main():
    root = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    shells, A = load(root / "shells")
    halves, B = load(root / "pieces")
    table0, _ = table(A, B, scale=.50, step=3)
    costs, left, right, locations = pairscores(table0)
    pairs = assign(costs, left, right, show=False)
    out = {}
    for i, p in enumerate(pairs):
        theta = int(locations[i, p] // table0.shape[2]) * 3
        out[halves[left[p]]] = [shells[i], theta]
        out[halves[right[p]]] = [shells[i], (theta+180) % 360]
    (root / "answer.json").write_text(json.dumps(out, sort_keys=True), encoding="utf-8")

if __name__ == "__main__":
    main()
