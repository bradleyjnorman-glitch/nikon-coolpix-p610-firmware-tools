"""Test the new-photo fit on older separately captured scenes and sensitivity
to coefficient bounds. No claims about spectrally calibrated colour."""
from fit_colour import *
import re
# parse old full-resolution pair registration transcript
prior=[]
for line in re.sub(r'\n\s+(?=[-+0-9])',' ',(root/'v9stage2/geometry_all.txt').read_text()).splitlines():
 m=re.match(r'(v9stage2/pairs/DSCN\d+.DNG)\s+\[(.*?)\]\s+rms.*corr ([\d.]+)',line)
 if m and float(m[3])>.9:
  p=np.fromstring(m[2],sep=' ')
  if len(p)==5 and .90<p[0]<1.05 and abs(p[3])<.002 and abs(p[4])<.002:prior.append((root/m[1],p))
D=[];A=[]
for i in json.loads((root/'v9stage3/fit_lens.json').read_text()):
 R,J,H=samples(root/'v9stage3/pairs'/(i['file']+'.DNG'),i['p'])
 if len(R)>100:D.append((R,J,H))
for f,p in prior:
 R,J,H=samples(f,p)
 if len(R)>100 and sum(H)>25:
  print('older independent',f.stem,len(R),flush=True);A.append((f.stem,(R,J,H)))
# already computed candidate in previous fit; repeat with stronger regularization
# and relaxed coefficient limits for sensitivity, hold older images fully out.
def fit_variant(D,limit,reg):
 gains=[fit_gain(np.eye(3),R[~H],J[~H]) for R,J,H in D]
 def residual(x):
  M=matrix(x[:6]);pieces=[]
  for i,(R,J,H) in enumerate(D):
   # physically clipping negative output would bias; reject fit if frequent negative
   z=(pred(M,x[6+2*i:8+2*i],R[~H])-J[~H]).ravel();pieces.append(z/np.sqrt(len(z)/1000))
  return np.r_[np.concatenate(pieces),reg*x[:6]]
 fit=least_squares(residual,np.r_[np.zeros(6),np.ravel(gains)],bounds=(np.r_[np.full(6,-limit),np.full(2*len(D),-1.)],np.r_[np.full(6,limit),np.full(2*len(D),2.)]),loss='soft_l1',f_scale=.04,max_nfev=70)
 return matrix(fit.x[:6])
models=[('identity',np.eye(3)),('native_unproven',np.array([[532,-10,-10],[-70,652,-70],[0,-80,592]])/512)]
for limit,reg in [(.85,.07),(1.5,.15),(2.0,.35)]:
 M=fit_variant(D,limit,reg);models.append((f'{limit}/{reg}',M));print('matrix',models[-1][0],M.tolist(),'cond',np.linalg.cond(M),flush=True)
result=[]
for name,M in models:
 scores=[]
 for f,(R,J,H) in A:
  g=fit_gain(M,R[~H],J[~H]);scores.append(score(M,g,R[H],J[H]))
 print(name,'older mean',np.mean(scores),'individual',np.round(scores,5),flush=True)
 result.append(dict(label=name,M=M.tolist(),scores=scores))
(root/'v9stage3/colour_independent.json').write_text(json.dumps(dict(names=[f for f,_ in A],models=result),indent=2))
