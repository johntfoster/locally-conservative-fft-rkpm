"""Explore cloud-seed sensitivity without changing the prespecified gate."""
import hashlib,json,platform,subprocess,sys,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from validation.scripts.check_formulation_comparison import execute
from rkpm.cloud import perturbed_2d
from rkpm.domains import build_domains
exact=lambda x:1+x[:,0]+np.sin(np.pi*x[:,0])*np.sin(np.pi*x[:,1])
f=lambda x:2*np.pi**2*np.sin(np.pi*x[:,0])*np.sin(np.pi*x[:,1])
rows=[]
for seed in (7,19,41):
 for n in (8,16,32):
  X,_,radius=perturbed_2d(n,n,seed=seed);dom=build_domains(X)
  for path in ('scni_nitsche','vc_nsni_cwf2'):
   _,_,_,p,d=execute(path,X,dom,radius,f,exact)
   err=np.sqrt(np.sum(dom['volume']*(p-exact(X))**2)/np.sum(dom['volume']*exact(X)**2))
   row=dict(seed=seed,n=n,path=path,error=float(err),balance=d['max_relative_balance_error']);rows.append(row);print(row,flush=True)
rates=[]
for seed in (7,19,41):
 for path in ('scni_nitsche','vc_nsni_cwf2'):
  a=[x for x in rows if x['seed']==seed and x['path']==path]
  rates.append(dict(seed=seed,path=path,rate=float(np.polyfit(np.log(1/np.array([x['n'] for x in a])),np.log([x['error'] for x in a]),1)[0])))
files=['rkpm/cloud.py','rkpm/domains.py','rkpm/kernel.py','rkpm/window.py','rkpm/vci.py','rkpm/nsni.py','rkpm/cwf.py','rkpm/eg.py','validation/scripts/check_formulation_comparison.py','validation/scripts/hillman_convergence_sensitivity.py']
obj=dict(category='exploratory numerical convergence, not physical validation',command='OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 validation/scripts/hillman_convergence_sensitivity.py',head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in files},python=sys.version,platform=platform.platform(),notes='Separate random, nonnested clouds at each grid; exploratory sensitivity, not an asymptotic proof. Existing predefined seed-7 gate remains unchanged.',rows=rows,rates=rates)
(ROOT/'validation'/'hillman_convergence_sensitivity_2026-11-03.json').write_text(json.dumps(obj,indent=2)+'\n');print(rates)
