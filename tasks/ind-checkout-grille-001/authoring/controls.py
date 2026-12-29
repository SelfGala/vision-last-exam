"""Test catalog matching even with privileged package locations."""
from pathlib import Path
from itertools import groupby
import json,collections
import cv2 as cv
import numpy as np
cv.setNumThreads(1)
cv.setRNGSeed(0)
U=Path(__file__).resolve().parent
D=U.parent/'environment/assets'
source=json.loads((U/'source.json').read_text())
def read(p):
 return cv.imread(str(p))
def labels(boxes):
 return np.array([int(o['id'][1:])-1 for o in boxes])
def histogram(img,k):
 hsv=cv.cvtColor(img,cv.COLOR_BGR2HSV)
 hist=cv.calcHist([hsv],[0,1,2],None,[k,4,4],[0,180,0,256,0,256])
 return np.sqrt(hist.ravel()/max(hist.sum(),1))
def recover(img):
 h,w=img.shape[:2]
 y=np.arange(h);good=y%32<10
 src=np.interp(y,y[good],np.arange(good.sum())).astype('f')
 return cv.remap(img[good],np.tile(np.arange(w,dtype='f'),(h,1)),np.tile(src[:,None],(1,w)),cv.INTER_LINEAR)
def cropboxes(name,frame):
 im=recover(read(D/'baskets'/(name+'.jpg')))
 for o in frame['objects']:
  x,y,w,h=o['xywh']
  x,y,a,b=np.rint(np.array([x,y,x+w,y+h])*896/(frame['shape']*2)).astype(int).clip(0,896)
  yield im[y:b,x:a]
def run():
 catalog=[tile for p in sorted((D/'catalog').glob('*.jpg')) for tile in np.split(read(p),3,axis=1)]
 sift=cv.SIFT_create(nfeatures=300,contrastThreshold=0.012)
 def desc(b):
  d=sift.detectAndCompute(cv.cvtColor(b,cv.COLOR_BGR2GRAY),None)[1]
  return np.zeros((0,128),'f') if d is None else d
 index=cv.FlannBasedMatcher(dict(algorithm=1,trees=4),dict(checks=64))
 index.add([desc(b) for b in catalog])
 index.train()
 hist0={k:np.array([histogram(b,k) for b in catalog]) for k in (8,16,32)}
 rec=collections.defaultdict(list);truth=[]
 for name,frame in sorted(source['views'].items()):
  truth.append(np.bincount(labels(frame['objects']),minlength=29))
  vals=collections.defaultdict(list)
  for b in cropboxes(name,frame):
   dist=index.knnMatch(desc(b),k=2)
   for q in (.65,.75,.85,.95):
    votes=np.bincount([x.imgIdx//3 for x,y in dist if x.distance < q*y.distance],minlength=29)
    vals['SIFT@'+str(q)].append(votes.argmax() if votes.max() else 29)
   for k,H in hist0.items():
    vals['HSV@'+str(k)].append(np.argmax(H@histogram(b,k))//3)
  for method,top in vals.items():
   rec[method].append(np.bincount(top,minlength=30)[:29])
 gold=np.array(truth).reshape(-1,3,29)
 assert np.all(gold==gold[:,0:1,:])
 gold=gold[:,0,:]
 totals={}
 for m,c in rec.items():
  predicted=np.median(np.array(c).reshape(-1,3,29),axis=1)
  totals[m]=dict(baskets=int((predicted==gold).all(axis=1).sum()),count_L1=int(abs(predicted-gold).sum()),positive_SKUs_correct=int(((predicted==gold)&(gold>0)).sum()),positive_SKUs=int((gold>0).sum()))
 print(json.dumps(totals,indent=2))
 return totals
if __name__=='__main__':
 run()
