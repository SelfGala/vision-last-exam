"""Match shifts by learning the transfer from the top sheet to the bed rim."""
from pathlib import Path
import json, os
import cv2 as cv
import numpy as np
from scipy.spatial.distance import cdist
from scipy.optimize import linear_sum_assignment as lsa

def flat(x):return x.reshape(len(x),-1)


def norm(x,eps=1e-5):
 return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),eps)


def edge(x):
 mask=np.zeros((12,6),bool)
 mask[[0,-1]]=True;mask[:,[0,-1]]=True
 return x[...,mask]


def sample(upper,p=.72,ys=5.5,yo=3.,xs=4.8,xo=0.,spread=5.,ratio=1.,compress=False):
 h,w=upper.shape[1:];Y=np.arange(12)*ys+yo;X=(np.arange(6)-2.5)*xs+(w-1)/2+xo
 v=np.arange(h);q=np.arange(w)
 a=np.exp(-.5*((v[None]-Y[:,None])/(spread*ratio))**2)
 b=np.exp(-.5*((q[None]-X[:,None])/spread)**2)
 t=upper.clip(0)**p
 z=a@t@b.T
 if compress:z=z/(z.mean((1,2),keepdims=True)+.01)
 return z


def assign_nested(X,Y,iv):
 res=[];costs=[]
 for i,k in zip(iv,iv[1:]):
  C=cdist(X[i:k],Y[i:k],'sqeuclidean');d=lsa(C)[1]+i
  res.extend(d);costs.append(C)
 return np.array(res),costs


def mk(x,iv):
 return np.concatenate([x[i:k]-x[i:k].mean((0,1),keepdims=True)for i,k in zip(iv,iv[1:])])


def global_features(a,iv,reg=.7,alpha=.55,delta=1.,mode='v',mult=.3):
 x=mk(a,iv)
 n=x.std((0,1),keepdims=True)
 x=x/np.maximum(n.mean()*reg,n)**alpha
 d=np.diff(x,axis=1)
 if mode=='v':return norm(flat(np.concatenate([x,d*delta],axis=1)))
 if mode=='m':return flat(np.concatenate([x,d*delta],axis=1))
 if mode=='d':return np.column_stack((norm(flat(x)),delta*norm(flat(d))))
 if mode=='s':return np.column_stack((norm(flat(x)),delta*norm(flat(d)),mult*norm(flat(np.diff(d,axis=1)))))


def initial(U,ys=5.25,yo=5.5,xs=4.3,spread=4.,p=.72):
 A=sample(U.reshape(-1,64,27),p=p,ys=ys,yo=yo,xs=xs,spread=spread).reshape(len(U),3,12,6)
 return A


def predict_lout(X,Y,iv,reg=.3):
 Z=flat(mk(X,iv).reshape(-1,*X.shape[2:]))
 G=Z.T@Z
 Yp=flat(mk(Y,iv).reshape(-1,*Y.shape[2:]))
 W=Z@np.linalg.inv(G+reg*np.eye(len(G))*np.trace(G)/len(G))
 pred=Z@(W.T@Yp)
 out=[]
 for i,j in zip(iv,iv[1:]):
  p=slice(i*3,j*3)
  P=Z[p]@W[p].T
  out.append(np.linalg.solve(np.eye(len(P))-P,pred[p]-P@Yp[p]))
 return np.vstack(out).reshape(Y.shape)


def jointly(A,Y,iv,steps=5,reg=.3,keep=.15,**kw):
 x0=global_features(edge(A),iv,**kw);y=global_features(Y,iv,**kw)
 x=x0
 P=[];C=[]
 for step in range(steps):
  r,cc=assign_nested(x,y,iv);P.append(r);C.append(cc)
  if step==steps-1:break
  fit=predict_lout(A,Y[r],iv,reg=reg)
  x=keep*x0+(1-keep)*global_features(fit,iv,**kw)
 return np.array(P),C


def learned(U,V,iv,p=.72,spread=3.5,ys=5.2,yo=5.8,xs=4.3,reg=.16,steps=3,allopts=None):
 A=initial(U,ys=ys,yo=yo,xs=xs,p=p,spread=spread)
 if allopts:estimate=allopts
 else:estimate=dict(mode='v',delta=1.5,alpha=0.)
 p0,C=jointly(A,V,iv,steps=steps,reg=reg,**estimate)
 fit=predict_lout(A,V[p0[-1]],iv,reg=reg)
 observed=mk(V,iv)
 return fit,observed,p0,C


def repr3(z):
 # orthogonal static, end-to-end and middle departure
 z=flat(z).reshape(len(z),3,-1)
 x,y,w=z.transpose(1,0,2)
 return np.stack([(x+y+w)/np.sqrt(3.),(x-w)/np.sqrt(2.), (x-2*y+w)/np.sqrt(6.)],1)


def whiten(z,reg=.2,exponent=.5):
 G=z.T@z
 v,q=np.linalg.eigh(G)
 return (q*(np.maximum(v,0.)+np.mean(v)*reg)**(-exponent))@q.T


def scoreZ(x,y,b,method='phase',reg=.2,exponent=.45,mult=1.,delta=1.,normal=0.):
 X=repr3(x);Y=repr3(y)
 if method=='phase':
  Ws=np.stack([whiten(e,reg,exponent)for e in (X-Y[b]).transpose(1,0,2)])
  X=np.einsum('ijk,jkl->ijl',X,Ws);Y=np.einsum('ijk,jkl->ijl',Y,Ws)
 if method=='whole':
  W=whiten(flat(X-Y[b]),reg,exponent)
  X=(flat(X)@W).reshape(X.shape)
  Y=(flat(Y)@W).reshape(Y.shape)
 if method=='independent':
  W=whiten((X-Y[b]).reshape(-1,X.shape[-1]),reg,exponent)
  X=X@W;Y=Y@W
 def transform(q):
  u=q.copy();u[:,1:]*=delta;u[:,2]*=mult
  z=flat(u)
  return z/np.linalg.norm(z,axis=1,keepdims=True)**normal
 return transform(X),transform(Y)



def split(path,h,w):
    raw = cv.imread(str(path), cv.IMREAD_UNCHANGED).astype(float)
    return raw.reshape(7,h,4,3,w).transpose(0,2,3,1,4).reshape(28,3,h,w)


def inputs(root):
    top = sorted(root.glob('U*.png'))
    under = sorted(root.glob('D*.png'))
    U = np.vstack([split(p,64,27)/500 for p in top])
    V = np.vstack([edge(split(p,12,6))/10+475 for p in under])
    return U,V,28*np.arange(61)


def solve(root, details=False):
    U,V,iv=inputs(root)
    # Square root compression, then learn how loads spread. Hold out one session
    # at a time when computing the predicted profiles.
    fit, measured, perms, costs=learned(U,V,iv,p=.5)
    # Separate the static profile, total shift and middle departure. The noise
    # affecting each channel of the three components has different covariance.
    u,v=scoreZ(fit,measured,perms[-1],normal=.5)
    perm,C=assign_nested(u,v,iv)
    mapping={f'U{k//28+1:02d}_{k%28+1:02d}':f'D{j//28+1:02d}_{j%28+1:02d}' for k,j in enumerate(perm)}
    return (mapping,perm,C,perms) if details else mapping


if __name__ == '__main__':
    root=Path(os.environ.get('VLE_WORKSPACE_DIR','/workspace'))
    (root/'answer.json').write_text(json.dumps(solve(root))+'\n',encoding='utf-8')
