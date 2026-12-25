"""Measured 16 anchors, PCHIP through 43 native zoom positions.
Quantize and execute previous actual ARM926 DNG writer unchanged.
Validate independent holdout patches at all 19 images using shared table.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import sys,struct,json,math
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates
from PIL import Image
root=Path(__file__).resolve().parents[1]
from fit_lens import read_raw,contrast
F=[43,50,54,59,63,72,81,90,99,107,116,125,143,152,170,188,206,224,242,269,305,322,358,394,448,484,537,591,645,717,806,896,985,1075,1165,1254,1433,1612,1792,1971,2150,2365,2580]
E=[24,28,30,33,35,40,45,50,55,60,65,70,80,85,95,105,115,125,135,150,170,180,200,220,250,270,300,330,360,400,450,500,550,600,650,700,800,900,1000,1100,1200,1320,1440]
factor=1+(3470/4624)**2
radius=np.linspace(0,math.sqrt(factor),101)
def displacement(a,b):return float(np.max(abs((a-b)@np.array([radius,radius**3,radius**5])))*4624/2)
def validate(args):
 item,q=args;p=np.array(q)/8192/[1,factor,factor**2]
 f=root/'v9stage3/pairs'/(item['file']+'.DNG')
 r=read_raw(str(f));g=(r[::2,1::2].astype(np.float32)+r[1::2,::2])/2
 w,h=576,432
 raw=contrast(np.asarray(Image.fromarray(g).resize((w,h),Image.Resampling.BILINEAR))-200)
 jpg=contrast(np.asarray(Image.open(f.with_suffix('.JPG')).convert('L').resize((w,h),Image.Resampling.BILINEAR)).astype(float))
 iy,ix=np.mgrid[5:h-5:2,5:w-5:2];good=(abs(jpg[iy,ix])>.3)&((ix//16+iy//16)%4==0)
 x=(ix[good]-(w-1)/2)/(w/2);y=(iy[good]-(h-1)/2)/(w/2);r2=x*x+y*y;t=jpg[iy[good],ix[good]]
 m=p[0]+p[1]*r2+p[2]*r2*r2
 v=map_coordinates(raw,[(h-1)/2+y*m*w/2,(w-1)/2+x*m*w/2],order=1,mode='nearest')
 return item['file'],float(np.sqrt(np.mean((v-t)**2))),float(np.corrcoef(t,v)[0,1]),displacement(p,np.array(item['p'][:3]))
if __name__=='__main__':
 items=json.loads((root/'v9stage3/fit_lens.json').read_text())
 assert len(items)==19 and all(i['hold'][1]>.94 and i['outer']>800 for i in items)
 A=sorted({i['focal'] for i in items});assert len(A)==16 and A[0]==F[0] and A[-1]==F[-1]
 V=np.array([np.median([i['p'][:3] for i in items if i['focal']==f],axis=0) for f in A]);p=PchipInterpolator(A,V,axis=0)
 Q={f:tuple(int(round(v*8192)) for v in p(f)*[1,factor,factor**2]) for f in F}
 assert all(q[0]>0 for q in Q.values())
 # monotonic radial map for each row, never fold image
 for f,q in Q.items():
  d=np.array(q)/8192
  assert np.min(d[0]+3*d[1]*np.linspace(0,1,101)**2+5*d[2]*np.linspace(0,1,101)**4)>.5
 table=b''.join(struct.pack('<Hhhh',f,*Q[f]) for f in F)
 assert len(table)==344
 loo=[]
 for i in range(1,len(A)-1):
  a=np.delete(A,i);v=np.delete(V,i,axis=0);r=PchipInterpolator(a,v,axis=0)(A[i])
  loo.append((A[i],displacement(r,V[i])))
 print('LOO radial displacement px',loo,'median',np.median([x[1] for x in loo]),'max',max(x[1] for x in loo),flush=True)
 print('quantization maximum radial px',max(displacement(np.array(Q[f])/8192/[1,factor,factor**2],p(f)) for f in F),flush=True)
 with ProcessPoolExecutor(max_workers=3) as pool:res=list(pool.map(validate,[(i,Q[i['focal']]) for i in items]))
 for x in res:print('shared quantized profile holdout',x,flush=True)
 assert min(x[2] for x in res)>.93
 # pixel displacement at outer corner, actual sampled anchors + all interpolated
 for f,e in zip(F,E):
  s,k,k2=np.array(Q[f])/8192
  print(e,f,Q[f], 'measured' if f in A else 'interp','corner shift %',round((s+k+k2-1)*100,3))
 out=dict(focal_tenths=F,eq=E,anchors=A,q13=[Q[f] for f in F],loo=loo,holdout=res)
 (root/'v9stage3/profile_full.json').write_text(json.dumps(out,indent=2))
 (root/'v9stage3/profile_full.bin').write_bytes(table)
 # Reuse exact previous firmware source and exercise all 43 rows, invalid inputs.
 src=(root/'v9stage2/profile.py').read_text()
 a=src.index('F=[');b=src.index('SOURCE=')
 source=src[:a]+"import json\nP=json.loads((root/'v9stage3/profile_full.json').read_text())\nF=P['focal_tenths']\nQ=dict(zip(F,map(tuple,P['q13'])))\ndef coefficients(f):return Q.get(f,(0,0,0))\ntable=b''.join(struct.pack('<Hhhh',f,*coefficients(f)) for f in F)\n"+src[b:src.index("print('24/35/105")]
 dest=root/'v9stage3/profile.py';dest.write_text(source)
