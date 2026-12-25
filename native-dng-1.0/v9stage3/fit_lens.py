"""Estimate raw-to-JPEG radial mapping from original paired files, no sensor resampling in output.
Independent spatial holdout; use green CFA and contrast matching; neutral optical center retained.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import sys,glob,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.optimize import least_squares
from PIL import Image
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'session2'))
from geometry import read_raw,contrast
def fit(f):
 r=read_raw(str(f));g=(r[::2,1::2].astype(np.float32)+r[1::2,::2])/2
 im=Image.open(f.with_suffix('.JPG'));ex=im.getexif().get_ifd(34665)
 focal=round(float(ex[37386])*10);eq=ex[41989]
 prev=None;stats={}
 for w,h in [(144,108),(288,216),(576,432)]:
  raw=contrast(np.asarray(Image.fromarray(g).resize((w,h),Image.Resampling.BILINEAR))-200)
  jpg=contrast(np.asarray(im.convert('L').resize((w,h),Image.Resampling.BILINEAR)).astype(float))
  iy,ix=np.mgrid[5:h-5:2,5:w-5:2];x=(ix-(w-1)/2)/(w/2);y=(iy-(h-1)/2)/(w/2);q=x*x+y*y
  good=np.abs(jpg[iy,ix])>.3
  # spatial holdout tiles, not merely shuffled adjacent pixels
  train=((ix//16+iy//16)%4!=0)[good]
  x,y,q=x[good],y[good],q[good];target=jpg[iy,ix][good]
  def residual(p):
   s,k,k2,dx,dy=p;m=s+k*q+k2*q*q
   actual=map_coordinates(raw,[(h-1)/2+(y*m+dy)*w/2,(w-1)/2+(x*m+dx)*w/2],order=1,mode='nearest')
   return actual-target
  def fun(p):return residual(p)[train]
  if prev is None:
   grid=[[s,k,0,0,0] for s in np.linspace(.83,1.04,13) for k in np.linspace(-.30,.06,19)]
   grid += [[.993,0,0,0,0],[.994,-.163,.036,0,0]]
   starts=sorted(grid,key=lambda z:np.mean(fun(z)**2))[:4]
  else:starts=[prev]
  candidates=[least_squares(fun,p,bounds=([.65,-.5,-.4,-.1,-.1],[1.2,.5,.4,.1,.1]),loss='soft_l1',f_scale=.5,max_nfev=60,ftol=1e-6) for p in starts]
  opt=min(candidates,key=lambda z:z.cost);prev=opt.x
  if w==576:
   hold=~train
   def score(p):
    res=residual(p)[hold];return [float(np.sqrt(np.mean(res**2))),float(np.corrcoef(target[hold],target[hold]+res)[0,1])]
   centered=prev.copy();centered[3:]=0
   stats=dict(p=prev.tolist(),hold=score(prev),identity=score([1,0,0,0,0]),centered=score(centered),samples=int(len(target)),outer=int(sum(q[hold]>.8)))
 return dict(file=f.stem,focal=focal,eq=eq,**stats)
if __name__=='__main__':
 files=sorted(Path(sys.argv[1]).glob('*.DNG'))
 with ProcessPoolExecutor(max_workers=3) as pool:
  results=[]
  for result in pool.map(fit,files):
   print(json.dumps(result),flush=True); results.append(result)
 Path(sys.argv[2]).write_text(json.dumps(results,indent=2))
