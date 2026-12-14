"""Hold particle sites fixed while refining boundary quadrature, both paths."""
import hashlib,json,platform,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from rkpm.cloud import perturbed_2d
from rkpm.domains import build_domains
from validation.scripts.check_formulation_comparison import execute
X,_,radius=perturbed_2d(16,16,seed=19)
exact=lambda x:1+x[:,0]+np.sin(np.pi*x[:,0])*np.sin(np.pi*x[:,1])
f=lambda x:2*np.pi**2*np.sin(np.pi*x[:,0])*np.sin(np.pi*x[:,1])
rows=[]
for refine in (2,4,8,16,32):
 dom=build_domains(X,refine=refine)
 for path in ('scni_nitsche','vc_nsni_cwf2'):
  state,c,o,p,d=execute(path,X,dom,radius,f,exact)
  error=np.sqrt(np.sum(dom['volume']*(p-exact(X))**2)/np.sum(dom['volume']*exact(X)**2))
  row=dict(refine=refine,path=path,l2_relative=float(error),max_relative_balance=d['max_relative_balance_error'])
  if path=='scni_nitsche': row['sum_boundary_penalty_weights']=float(np.sum(state['boundary']['gam']))
  rows.append(row);print(row,flush=True)
files=['rkpm/cloud.py','rkpm/domains.py','rkpm/eg.py','rkpm/nsni.py','rkpm/cwf.py','rkpm/kernel.py','rkpm/vci.py','validation/scripts/check_formulation_comparison.py','validation/scripts/hillman_boundary_quadrature.py']
result=dict(category='implementation and convergence sensitivity; not physical validation',command='OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 validation/scripts/hillman_boundary_quadrature.py',head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),python=sys.version,platform=platform.platform(),source_sha256={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in files},rows=rows)
(ROOT/'validation'/'hillman_boundary_quadrature_2026-11-03.json').write_text(json.dumps(result,indent=2)+'\n')
