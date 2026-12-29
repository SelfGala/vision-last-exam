"""Measure disjoint evidence and draw the original labels on RELEASED strips."""
import argparse, json
from pathlib import Path
import cv2 as cv
import numpy as np
from collections import defaultdict
U=Path(__file__).resolve().parent
A=U.parent/'environment/assets'
def run(out=None):
 source=json.loads((U/'source.json').read_text())
 evidence=defaultdict(dict)
 for na,scene in source['views'].items():
  group,letter=na.split('_')
  im=cv.imread(str(A/'baskets'/(na+'.jpg')))
  H,W=im.shape[:2]
  tx,ty=np.array([W,H])/scene['shape']
  grating=(np.arange(H)%32<10)[:,None]
  sat=cv.cvtColor(im,cv.COLOR_BGR2HSV)[:,:,1]
  detail=(np.abs(cv.Sobel(cv.cvtColor(im,cv.COLOR_BGR2GRAY),cv.CV_32F,1,0))>45)|(sat>85)
  region=[]
  overlap=np.zeros((H,W),np.int16)
  for obj in scene['objects']:
   x,y,w,h=obj['xywh']
   box=np.rint([tx*x,ty*y,tx*(x+w),ty*(y+h)]).astype(int)
   x,y,X,Y=box
   overlap[y:Y,x:X]+=1
   region.append((obj['id'],x,y,X,Y))
  mark=grating & (overlap==1) & detail
  for pid,x,y,X,Y in region:
   ix=mark[y:Y,x:X]
   entry=evidence[group+'_'+pid].setdefault(letter,[])
   entry.append(int(ix.sum()))
   if out:
    cv.rectangle(im,(x,y),(X,Y),(40,255,255),1)
    cx,cy=map(int,((x+X)/2-15,(y+Y)/2))
    cv.putText(im,pid,(cx,cy),0,.5,(0,0,0),4,cv.LINE_AA)
    cv.putText(im,pid,(cx,cy),0,.5,(255,255,255),1,cv.LINE_AA)
  if out:
   out.mkdir(parents=True,exist_ok=True)
   cv.imwrite(str(out/(na+'.jpg')),im)
 result={}
 for k,v in evidence.items():
  best=max(v,key=lambda t:min(v[t]))
  result[k]=dict(pick=best,weakest=min(v[best]),counts=v)
 return dict(sorted(result.items(),key=lambda item:item[1]['weakest']))
if __name__=='__main__':
 parser=argparse.ArgumentParser()
 parser.add_argument('out',type=Path,nargs='?')
 print(json.dumps(run(parser.parse_args().out),indent=2))
