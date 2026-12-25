"""Provisional JPEG-rendering colour proxy, not a measured spectral profile.
Fit one neutral-preserving WB-adjusted RGB->linear sRGB matrix; per-image
WB nuisance terms; holdout by image and spatial tile. Same Bayer pixels.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import sys,json,struct
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter
from scipy.optimize import least_squares
from PIL import Image
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'session2'))
from geometry import read_raw
def samples(f,p):
 r=read_raw(str(f)).astype(np.float32)-200
 raw=np.stack([r[::2,::2],(r[::2,1::2]+r[1::2,::2])/2,r[1::2,1::2]],axis=-1)
 w,h=288,216
 a=np.stack([np.asarray(Image.fromarray(raw[:,:,i]).resize((w,h),Image.Resampling.BOX)) for i in range(3)],axis=-1)
 jpg=np.asarray(Image.open(f.with_suffix('.JPG')).convert('RGB').resize((w,h),Image.Resampling.BOX),dtype=float)/255
 lin=np.where(jpg<=.04045,jpg/12.92,((jpg+.055)/1.055)**2.4)
 iy,ix=np.mgrid[8:h-8:4,8:w-8:4];x=(ix-(w-1)/2)/(w/2);y=(iy-(h-1)/2)/(w/2);q=x*x+y*y
 s,k,k2,dx,dy=p;m=s+k*q+k2*q*q
 coord=[(h-1)/2+(y*m+dy)*w/2,(w-1)/2+(x*m+dx)*w/2]
 R=np.stack([map_coordinates(a[:,:,i],coord,order=1) for i in range(3)],axis=-1);J=lin[iy,ix]
 variation=gaussian_filter(lin**2,(2,2,0))-gaussian_filter(lin,(2,2,0))**2
 good=(R.min(axis=-1)>60)&(R.max(axis=-1)<3300)&(jpg[iy,ix].max(axis=-1)<.93)&(jpg[iy,ix].min(axis=-1)>.07)&(np.max(variation[iy,ix],axis=-1)<.004)
 # sample spatial tiles, raw normalized by total (removes exposure)
 R=R[good];J=J[good];J=J/J.sum(axis=1,keepdims=True);R=R/R.sum(axis=1,keepdims=True)
 hold=((ix//16+iy//16)%4==0)[good]
 return R,J,hold
def matrix(x):
 a=np.zeros((3,3))
 for i in range(3):
  other=[j for j in range(3) if j!=i];a[i,other]=x[2*i:2*i+2];a[i,i]=1-sum(a[i,other])
 return a
def pred(M,g,R):
 z=(R*np.exp([g[0],0,g[1]]))@M.T
 return z/np.maximum(z.sum(axis=1,keepdims=True),.01)
def score(M,g,R,J):
 return float(np.sqrt(np.mean((pred(M,g,R)-J)**2)))
def fit_gain(M,R,J):
 return least_squares(lambda g:(pred(M,g,R)-J).ravel(),[.5,.35],bounds=([-1,-1],[2,2]),loss='soft_l1',f_scale=.04).x
def fit(D,learn=True):
 if not learn:return np.eye(3)
 # equal contribution from each scene rather than weighting by resolution/texture.
 gains=[fit_gain(np.eye(3),R[~H],J[~H]) for R,J,H in D]
 def residual(x):
  M=matrix(x[:6]);pieces=[]
  for i,(R,J,H) in enumerate(D):
   r=(pred(M,x[6+2*i:8+2*i],R[~H])-J[~H]).ravel()
   pieces.append(r/np.sqrt(len(r)/1000))
  return np.r_[np.concatenate(pieces),.07*x[:6]]
 result=least_squares(residual,np.r_[np.zeros(6),np.ravel(gains)],bounds=(np.r_[np.full(6,-.85),np.full(2*len(D),-1.)],np.r_[np.full(6,.85),np.full(2*len(D),2.)]),loss='soft_l1',f_scale=.04,max_nfev=100)
 return matrix(result.x[:6])
if __name__=='__main__':
 data=[];names=[]
 for path,meta in [(Path(sys.argv[1]),Path(sys.argv[2]))]:
  for item in json.loads(meta.read_text()):
   if item['hold'][1]<.86:continue
   R,J,H=samples(path/(item['file']+'.DNG'),item['p'])
   if len(R)<100 or sum(H)<25 or sum(~H)<75:continue
   data.append((R,J,H));names.append(item['file'])
   print('patches',item['file'],len(R),'chroma spread',np.std(J,axis=0).round(3),flush=True)
 assert len(data)>=4
 M=fit(data);print('candidate neutral-preserving matrix',M.tolist(),flush=True)
 native=np.array([[532,-10,-10],[-70,652,-70],[0,-80,592]])/512
 scores=[]
 for i,(R,J,H) in enumerate(data):
  L=fit(data[:i]+data[i+1:]);res=[]
  for N in [np.eye(3),native,L]:
   g=fit_gain(N,R[~H],J[~H]);res.append(score(N,g,R[H],J[H]))
  scores.append(res);print('heldout scene',names[i],np.round(res,6),flush=True)
 # measured paper-neutral in daylight; D65 proxy only. Matrix inverse check.
 XYZ=np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.0721750],[.0193339,.1191920,.9503041]])
 C=np.diag([.572,1,.706])@np.linalg.inv(M)@np.linalg.inv(XYZ)
 print('mean heldout errors',np.mean(scores,axis=0),'median',np.median(scores,axis=0),'det',np.linalg.det(M),'cond',np.linalg.cond(M),flush=True)
 print('provisional XYZ->camera D65',C.tolist(),flush=True)
 Path(sys.argv[3]).write_text(json.dumps(dict(names=names,scores=scores,M=M.tolist(),C=C.tolist()),indent=2))
