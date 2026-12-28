"""Infer a spindle register from five side views, using only released calibration masks."""
from pathlib import Path
import os,json
import cv2 as cv
import numpy as np
from scipy.spatial.distance import cdist


def observation(file,block=32):
    x=cv.imread(str(file),0)[8:1632]
    left=np.argmax(x[:,::2],axis=1)*2
    right=x.shape[1]-1-np.argmax(x[:,::-2],axis=1)*2
    data=np.stack([(left+right)/2,(right-left)/2])
    return data[:,:data.shape[1]//block*block].reshape(-1,block).mean(1)


def recover(cutter,workspace,block=32,noise=.05):
    # The four-fold waveform is strong. The index of the physical flute sits in weaker sidebands.
    y=np.stack([observation(workspace/k,block) for k in cutter['calibration']])
    angles=list(cutter['calibration'].values())
    keys=list(cutter['groups'])
    q=np.stack([observation(workspace/k,block) for group in cutter['groups'].values() for k in group])
    bins=cutter['slots']
    grid=np.arange(bins)*360/bins
    freq=[0]+[z for m in list(range(1,9))+[12,16,20,24,28] for z in (m,-m)]
    def basis(a):
        return np.exp(1j*np.outer(np.radians(a),freq))
    # Regularize close Fourier aliases of the sparse reference lattice.
    avg=y.mean(0)
    y=y-avg
    field=(basis(grid)@np.linalg.pinv(basis(angles),rcond=.06)@y).real
    # Bound the leverage of almost-null components when balancing modes.
    _,s,vh=np.linalg.svd(y,full_matrices=False)
    p=vh.T/np.sqrt(s**2+(noise*s[0])**2)
    d=cdist((q-avg)@p,field@p,'sqeuclidean').reshape(len(keys),-1,bins)
    likelihood=sum(np.roll(d[:,i],-25*i,axis=1) for i in range(d.shape[1]))
    return {key:round(float(grid[idx]),3) for key,idx in zip(keys,likelihood.argmin(1))},likelihood


def solve(workspace):
    manifest=json.loads((workspace/'indexes.json').read_text())
    return {k:v for cutter in manifest.values() for k,v in recover(cutter,workspace)[0].items()}


if __name__=='__main__':
    directory=Path(os.environ.get('VLE_WORKSPACE_DIR','/workspace'))
    (directory/'answer.json').write_text(json.dumps(solve(directory))+'\n',encoding='utf-8')
