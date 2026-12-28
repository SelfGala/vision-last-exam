"""Read cup silhouettes and compare their transients to a forced free-surface mode."""
from pathlib import Path
import os,json
import numpy as np
import cv2 as cv
from scipy.ndimage import median_filter
from scipy.optimize import linear_sum_assignment

def curve(scan):
    panels = scan.reshape(4,256,6,258).transpose(0,2,1,3).reshape(24,256,258)
    y = ((panels > 127).sum(1) - 128) / 2.8
    right = np.median(y[:,-22:],axis=1)
    left = np.median(y[:,:22],axis=1)
    tilt = (right-left) / (2*.82)
    crest = np.max(median_filter(y, (1,9)),axis=1)
    return tilt, crest

def mode(track, damping=.012, omega=18.9, vertical=True):
    # Integrate the two horizontal components. Vertical drive changes the restoring force.
    ts=np.arange(156)*1001/24000
    dt=.002
    t=np.arange(0.,max(ts[-1],track[-1,0])+.003,dt)
    acc=np.stack([np.interp(t,track[:,0],a,right=0.) for a in track[:,1:].T],axis=1)
    pos=np.zeros((len(t),2))
    vel=np.zeros(2)
    for j,(ax,ay,az) in enumerate(acc[:-1]):
        load=1.+(az/9.81 if vertical else 0.)
        drive=(42/9.81)*np.array([ax,ay])
        vel-=dt*(2*damping*omega*vel+omega**2*(load*pos[j]+drive))
        pos[j+1]=pos[j]+dt*vel
    return np.stack([np.interp(ts,t,z) for z in pos.T],-1)

def estimate(clips, tracks, damping=.012, omega=18.9, weight=.35, vertical=True, start=0, end=132):
    Y=np.array([mode(t,damping,omega,vertical) for t in tracks])
    p=np.lib.stride_tricks.sliding_window_view(Y[:,start:end+24],24,axis=1).transpose(0,1,3,2)
    tilt,peak=np.array([curve(c) for c in clips]).transpose(1,0,2)
    err_y=p[None,:,:,:,1]-tilt[:,None,None,:]
    err_h=np.linalg.norm(p,axis=3)[None]-peak[:,None,None,:]
    loss=(np.log1p((err_y/3)**2)+weight*np.log1p((err_h/3)**2)).mean(3)
    return loss.min(2),loss.argmin(2)+start

def load(folder):
    pf=sorted((folder/'cup').glob('*.png'))
    tf=sorted((folder/'motion').glob('*.csv'))
    images=[cv.imread(str(f),cv.IMREAD_GRAYSCALE) for f in pf]
    paths=[np.loadtxt(f,delimiter=',',skiprows=1) for f in tf]
    return [p.stem for p in pf],[t.stem for t in tf],images,paths

def main():
    root=Path(os.environ.get('VLE_WORKSPACE_DIR','/workspace'))
    cups,logs,images,tracks=load(root)
    costs,_=estimate(images,tracks)
    answer={cups[i]:logs[j] for i,j in zip(*linear_sum_assignment(costs))}
    (root/'answer.json').write_text(json.dumps(answer,sort_keys=True),encoding='utf-8')

if __name__=='__main__':
    main()
