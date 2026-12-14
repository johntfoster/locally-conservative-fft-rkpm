"""Exploratory matched-path and correction/stabilization study; no publication artifacts."""
import hashlib, json, os, platform, subprocess, sys, time
from pathlib import Path
import numpy as np
from scipy.sparse import bmat, csr_matrix
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from rkpm.cloud import uniform_2d, perturbed_2d
from rkpm.domains import build_domains
from rkpm import cwf
from validation.scripts.check_formulation_comparison import execute

exact=lambda x: 1+x[:,0]+np.sin(np.pi*x[:,0])*np.sin(np.pi*x[:,1])
source=lambda x: 2*np.pi**2*np.sin(np.pi*x[:,0])*np.sin(np.pi*x[:,1])
patch=lambda x: 1+2*x[:,0]+3*x[:,1]
paths=['scni_nitsche','c1_s1','c0_s1','c1_s0','c0_s0']
rows=[]
for seed in [None,7,19,41]:
 for n in [6,8,12,16]:
  X,_,radius=uniform_2d(n,n) if seed is None else perturbed_2d(n,n,seed=seed)
  dom=build_domains(X)
  for path in paths:
   def run(bc,src):
    if path=='scni_nitsche':
     state,c,o,p,diag=execute(path,X,dom,radius,src,bc)
     return state,c,o,p,diag
    a=cwf.assemble(X,dom,radius,source=src,bc=bc,correction=path[1]=='1',stabilization=path[4]=='1')
    c,o,p=cwf.solve(a)
    return a,c,o,p,cwf.diagnostics(a,c,o)
   t=time.perf_counter(); state,c,o,p,diag=run(exact,source); elapsed=time.perf_counter()-t
   l2=np.sqrt(np.sum(dom['volume']*(p-exact(X))**2)/np.sum(dom['volume']*exact(X)**2))
   _,_,_,pp,pd=run(patch,None)
   row=dict(seed=seed,n=n,path=path,l2_relative=float(l2),patch_error=float(np.max(np.abs(pp-patch(X)))),balance=diag['max_relative_balance_error'],solve_and_assembly_seconds=elapsed)
   if seed == 7 and n in (8,16):
    samples=[]
    for _ in range(5):
     t0=time.perf_counter(); run(exact,source); samples.append(time.perf_counter()-t0)
    row['timing_repeats_seconds']=samples
    row['timing_median_seconds']=float(np.median(samples))
   if n==6:
    if path=='scni_nitsche':
     g=csr_matrix(np.r_[state['V'],np.zeros(len(X))][:,None]); A=bmat([[state['A'],g],[g.T,None]]).toarray()
    else: A=state['augmented'].toarray()
    s=np.linalg.svd(A,compute_uv=False)
    row.update(svd_relative_cutoff=1e-10,nullity=int(np.sum(s<1e-10*s[0])),condition=float(s[0]/s[-1]))
   rows.append(row)
   print(seed,n,path,'error',float(l2),'balance',diag['max_relative_balance_error'],flush=True)
files=['rkpm/cloud.py','rkpm/domains.py','rkpm/kernel.py','rkpm/window.py','rkpm/vci.py','rkpm/nsni.py','rkpm/cwf.py','rkpm/eg.py','validation/scripts/check_formulation_comparison.py','validation/scripts/hillman_factorial.py']
obj=dict(category='exploratory numerical verification; not physical validation',command='OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 validation/scripts/hillman_factorial.py',head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in files},python=sys.version,platform=platform.platform(),notes='Timing includes assembly and solve, excludes domain construction; seed 7 at n=8,16 has five sequential warmed repeats; no randomization or host isolation. Exploratory, not a general performance comparison. Paths differ in boundary enforcement and integration; not isolated effects. Different n perturbed clouds are nonnested.',rows=rows)
output=ROOT/'validation'/'hillman_factorial_2026-11-03.json'
output.write_text(json.dumps(obj,indent=2)+'\n')
print(output)
