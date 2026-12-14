"""Run existing named-path gates without overwriting curated manuscript data."""
import hashlib,json,platform,subprocess,sys
import numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from validation.scripts import check_formulation_comparison as c
cases=c.patch_cases();print('patch',len(cases),flush=True)
manufactured,convergence=c.manufactured_cases();cases+=manufactured;print('manufactured complete',flush=True)
cases+=c.conservation_cases(); algebra,stability=c.algebra_and_stability()
files=['rkpm/cloud.py','rkpm/domains.py','rkpm/kernel.py','rkpm/window.py','rkpm/vci.py','rkpm/nsni.py','rkpm/cwf.py','rkpm/eg.py','validation/scripts/check_formulation_comparison.py','validation/scripts/hillman_recheck_formulations.py']
all_rows=cases+convergence+algebra+stability
obj=dict(category='implementation, analytical and finite-sequence convergence; not physical validation',command='OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 validation/scripts/hillman_recheck_formulations.py',head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in files},python=sys.version,platform=platform.platform(),cases=cases,convergence=convergence,algebra=algebra,stability=stability,passes=all(x['passes'] for x in all_rows))
(ROOT/'validation'/'hillman_recheck_formulations_2026-11-03.json').write_text(json.dumps(obj,indent=2,default=lambda x: x.item() if isinstance(x,np.generic) else str(x))+'\n')
print('passes',obj['passes'],'failures',[r for r in all_rows if not r['passes']],flush=True)
if not obj['passes']:sys.exit(1)
