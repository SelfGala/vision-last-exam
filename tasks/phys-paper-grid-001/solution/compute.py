"""Measure the curved grid solely from the two normal-light views and the calibration."""
from pathlib import Path
import os, json
from functools import lru_cache
import cv2 as cv
import numpy as np
from scipy.interpolate import interp1d
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.distance import cdist
from scipy.sparse import csr_matrix,eye,kron
from scipy.sparse.linalg import spsolve

def matrix(m,n,edges):
 I=np.arange(m*n).reshape(m,n);out=[]
 for d,h in edges:
  ok=(slice(max(0,-d),min(m,m-d)),slice(max(0,-h),min(n,n-h)))
  p=I[ok].ravel()
  out.append(np.array([p,p+d*n+h]))
 ix=np.hstack(out);r=len(ix[0])
 return csr_matrix((np.tile([-1.,1.],r), (np.repeat(np.arange(r),2),ix.T.ravel())),shape=(r,n*m))


@lru_cache(None)
def ops(m,n,dx,dy,diag):
 L=matrix(m,n,[(1,0),(0,1),(1,1),(1,-1)]if diag else [(1,0),(0,1)])
 y,x=np.indices((m,n));flat=np.c_[x.ravel()*dx,y.ravel()*dy];length=np.linalg.norm(L@flat,axis=1)
 B=[]
 I=eye(m*n).toarray().reshape(m,n,-1)
 for a,b in [(1,0),(0,1),(1,1),(-1,1)]:
  p,q=np.mgrid[abs(a):m-abs(a),abs(b):n-abs(b)]
  B.append((I[p+a,q+b]+I[p-a,q-b]-2*I[p,q]).reshape(-1,n*m)/(a*a+b*b))
 A=csr_matrix(np.vstack(B));S=np.flatnonzero(perim(I).ravel());P=eye(m*n).tocsr()[S]
 return L,length,A,P,S


def perim(x):
 s=np.ones(x.shape[:2],bool);s[1:-1,1:-1]=False;return s


def coons(x):
 u,v=np.meshgrid(np.linspace(0,1,x.shape[1]),np.linspace(0,1,x.shape[0]));u=u[...,None];v=v[...,None]
 top=(1-v)*x[:1]+v*x[-1:];side=(1-u)*x[:,:1]+u*x[:,-1:];m=(1-u)*top[:,:1]+u*top[:,-1:]
 return top+side-m


def detect(im,scale,thresh=(23,16,11,8),debug=False):
 # The inside stroke of the border is the largest enclosed contour.
 s=scale;h,w=im.shape
 U=cv.morphologyEx(im,cv.MORPH_BLACKHAT,cv.getStructuringElement(2,(9,9)))
 def find():
  for t in thresh:
   d=cv.morphologyEx((U>t).astype('uint8'),cv.MORPH_CLOSE,cv.getStructuringElement(2,(7,7)))
   cn=cv.findContours(d,cv.RETR_LIST,cv.CHAIN_APPROX_NONE)[0]
   for y in sorted(cn,key=cv.contourArea,reverse=True):
    if cv.contourArea(y,oriented=True)>h*w*.125:return y[:,0].astype(float)
  raise ValueError('contour missing')
 y=find()
 # Find the four sharp turns by direction change in four corner sectors.
 z=gaussian_filter1d(y,2,mode='wrap',axis=0)
 center=y.mean(0)
 dt=np.roll(z,-round(29*s),0)-z;dt/=np.linalg.norm(dt,axis=1,keepdims=True)
 dt1=np.roll(dt,round(29*s),0)
 turn=1-np.sum(dt*dt1,1)
 corners=[]
 for k in [(-1,-1),(1,-1),(1,1),(-1,1)]:
  d=(z-center)*k
  idx=np.argmax(turn-99*np.any(d<d.max(0)*.08,axis=1))
  corners.append(idx)
 if debug:print('bounds',y.min(0),y.max(0),'corners',z[corners].round(1).tolist())
 edges=[]
 for a,b in zip(corners,corners[1:]+corners[:1]):
  p=z[np.arange(a,b+(b<a)*len(y)+1)%len(y)]
  if len(p)<28:raise ValueError('edge too short')
  t=np.linspace(0,1,101)
  path=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
  base=interp1d(path/path[-1],p,axis=0)(t)
  for _ in range(2):
   delta=np.gradient(base,axis=0);normal=delta[:,::-1]*[1,-1];normal/=np.linalg.norm(normal,axis=1,keepdims=True)
   u=np.arange(-1.75,5.01,.25) if _==0 else np.arange(-2.,2.01,.25)
   q=base[:,None]+normal[:,None]*u[:,None]
   pulse=cv.remap(U,q[:,:,0].astype('f'),q[:,:,1].astype('f'),cv.INTER_LINEAR).astype(float)
   wt=np.maximum(pulse-pulse.max(1,keepdims=True)*.2,0)**1.5
   obs=base+normal*((wt@u)/np.maximum(wt.sum(1),1))[:,None]
   good=(pulse.max(1)>10)&(t>.04)&(t<.96)
   residual=(obs-base)
   fit=np.polynomial.chebyshev.chebvander(t*2-1,7)
   base=base+fit@np.linalg.lstsq(fit[good],residual[good],rcond=None)[0]
  # Fit a smooth curve to samples away from corners.
  fit=np.polynomial.chebyshev.chebvander(t*2-1,8)
  for _ in range(3):
   q=fit@np.linalg.lstsq(fit[good],obs[good],rcond=None)[0]
   good&=np.linalg.norm(obs-q,axis=1)<2.0
  edges.append(q)
 # Corner positions are intersections of adjacent fitted curves.
 for i in range(4):
  p=edges[i];q=edges[i-1];d=p[2]-p[0];f=q[-3]-q[-1];J=np.column_stack([d,f]);u=np.linalg.solve(J,q[-1]-p[0])
  p[0]=q[-1]=p[0]+u[0]*d
 def resample(e):
  l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(e,axis=0),axis=1))]
  return interp1d(l/l[-1],e,axis=0)(np.linspace(0,1,301))
 return [resample(e)for e in edges]


def tril(Ps,xy):
 a,b=Ps
 v=cv.triangulatePoints(a,b,np.array(xy[0]).T.copy(),np.array(xy[1]).T.copy())
 return (v[:3]/v[3:]).T


def rays(X,P):
 r=X@P[:,:3].T+P[:,3]
 uv=r[:,:2]/r[:,2:]
 J=(P[None,:2,:3]-uv[:,:,None]*P[2,None,:3])/r[:,2,None,None]
 return uv,J


def curve(E,Ps,m,length,lam=.08):
 # Recover a curve with approximately equal step distances and prescribed endpoints.
 ii=np.arange(m);jj=np.linspace(0,300,m).astype(int)
 start=tril(Ps,[e[jj]for e in E])
 std=np.array([2.3,1.0]);L=np.diff(np.eye(m),axis=0)
 B=np.diff(L,axis=0);x=start.copy()
 # for each node, point-to-line distances to closest point on spline in each camera.
 for it in range(22):
  G=np.kron(B.T@B*lam**2,np.eye(3))
  grad=G@x.ravel()
  for e,P,sc in zip(E,Ps,std):
   uv,J=rays(x,P)
   near=cdist(uv,e).argmin(1)
   near[[0,-1]]=[0,len(e)-1]
   pt=e[near];R=uv-pt
   tg=np.gradient(e,axis=0)[near];tg=tg/np.linalg.norm(tg,axis=1,keepdims=True)
   W=np.eye(2)-tg[:,:,None]*tg[:,None,:]
   W[[0,-1]]=np.eye(2)
   H=J.transpose(0,2,1)@W/sc**2
   A=np.einsum('ijk,ikl->ijl',H,J)
   for i in ii:G[3*i:3*i+3,3*i:3*i+3]+=A[i]
   grad+=np.einsum('ijk,ik->ij',H,R).ravel()
  # Keep the sheet nearly isometric.
  d=L@x;dist=np.linalg.norm(d,axis=1)
  weight=3.
  A=(L[:,:,None]*(d/dist[:,None])[:,None]).reshape(m-1,m*3)
  G+=weight*(A.T@A)
  grad+=weight*A.T@(dist-length)
  diff=np.linalg.solve(G+np.eye(3*m)*(.14*.62**it+.0001),grad)
  x-=diff.reshape(-1,3)
  if abs(diff).max()<.0005:break
 return x


def frame(sides,Ps,shape,lam=.08):
 m,n=shape.shape[:2];X=np.zeros_like(shape)
 nodes=[(0,slice(None)),(slice(None),-1),(-1,slice(None,None,-1)),(slice(None,None,-1),0)]
 for i,j in enumerate(nodes):
  e=np.stack([s[i]for s in sides])
  length=np.linalg.norm(np.diff(shape[j],axis=0),axis=1)
  X[j]+=curve(e,Ps,len(length)+1,length,lam=lam)
 X[[0,0,-1,-1],[0,-1,-1,0]]/=2
 return X


def geometry(E,Ps,rest,b=.58,w=.05,dxy=(1,1),eps=0.,sweeps=26):
    # Directly fit a developable patch to the two planar curves.
    E=[[q+u for q in e]for e,u in zip(E,dxy)]
    X=frame(E,Ps,rest);V=coons(X).reshape(-1,3)
    m,n=rest.shape[:2];L,_,A,P,S=ops(m,n,13.1,13.1,True)
    length=np.linalg.norm(L@rest.reshape(-1,3),axis=1)
    H=kron(L,eye(3)).tocsr()
    D=kron(A.T@A*w*w,eye(3)).tocsr()
    row=np.repeat(np.arange(len(length)),3);col=np.arange(3*len(length));z=eye(3*n*m)
    pp=np.arange(n*m).reshape(m,n);orders=[pp[0],pp[:,-1],pp[-1,::-1],pp[::-1,0]]
    sides=[np.stack([e[l]for e in E])for l in range(4)]
    SI=np.concatenate(orders)
    si=np.repeat(SI,9)*3+np.tile(np.repeat(np.arange(3),3),len(SI))
    sj=np.repeat(SI,9)*3+np.tile(np.tile(np.arange(3),3),len(SI))
    for it in range(sweeps):
        G=np.zeros((len(SI),3,3));grad=np.zeros((len(SI),3))
        for j,((e0,e1,e2,e3),proj)in enumerate(zip(E,Ps)):
            uv,J=rays(V[SI],proj)
            weights=[];deltas=[]
            for e,Pc in zip((e0,e1,e2,e3),np.split(uv,[n,n+m,2*n+m])):
                nearest=cdist(Pc,e).argmin(1)
                nearest[[0,-1]]=[0,len(e)-1]
                pt=e[nearest];deltas.append(Pc-pt)
                tg=np.gradient(e,axis=0)[nearest];tg=tg/np.linalg.norm(tg,axis=1,keepdims=True)
                W=np.eye(2)-tg[:,:,None]*tg[:,None,:]
                W[[0,-1]]=.26*np.eye(2)
                weights.append(W)
            delta=np.vstack(deltas)
            W=np.vstack(weights)
            A=J.transpose(0,2,1)@W*(b/(2.2 if j==0 else 1.))**2
            G+=A@J
            grad+=np.einsum('ijk,ik->ij',A,delta)
        d=L@V;dist=np.linalg.norm(d,axis=1);delta=dist-length
        J=csr_matrix(((d/dist[:,None]).ravel(),(row,col)),shape=(len(dist),len(row)))@H
        g=J.T@delta+D@V.ravel()
        np.add.at(g.reshape(-1,3),SI,grad)
        Q=csr_matrix((G.ravel(),(si,sj)),shape=D.shape)
        damp=.0001+.025*.60**it
        u=spsolve(J.T@J+D+Q+damp*z,g)
        V-=u.reshape(-1,3)
        if abs(u).max()<.0005:break
    return V.reshape(m,n,3)



def read_pair(path,stem):
    return [detect(cv.imread(str(path/(stem+'_'+view+'.png')),0),s) for view,s in [('A',1.),('B',.5)]]

def solve(root):
    cfg=json.loads((root/'calibration.json').read_text())
    Ps=[np.array(cam) for cam in cfg['projection_matrices'].values()]
    rest=np.array(cfg['reference_xyz'])
    result={}
    for i in range(1,21):
        name=f'Q{i:02d}'
        sides=read_pair(root,name)
        x=geometry(sides,Ps,rest)
        for a in (3,6,9):
            for b in (3,7,11):
                result[f'{name}_r{a}_c{b}']=x[a,b].round(5).tolist()
    return result

if __name__=='__main__':
    root=Path(os.environ.get('VLE_WORKSPACE_DIR','/workspace'))
    (root/'answer.json').write_text(json.dumps(solve(root))+'\n',encoding='utf-8')
