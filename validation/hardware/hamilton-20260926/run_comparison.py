"""Same-host CPU/HIP comparison using the unchanged recorded numerical driver."""
from pathlib import Path
import hashlib
import json
import os
import runpy
import shutil
import sys
import time

root=Path(os.environ['RKPM_GPU_ROOT'])
checkout=root/'checkout'
sys.path.insert(0,str(checkout))
from rkpm.periodic_transport import displacement
import cupy as cp
assert cp.cuda.runtime.is_hip, 'This Hamilton run must record actual AMD HIP execution'
results=root/'results'/'comparison-01'
results.mkdir(parents=True,exist_ok=False)
metadata=dict(runtime='HIP/ROCm',legacy_driver_option='cuda',warmup_final_time=.002,
              grids=[12,24,48],repeats=3,final_time=.02,
              wrapper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              verification_category='implementation',
              timing_scope='Sequential warmed CPU and AMD GPU runs on the same host; scalar checks synchronize. GPU display/other-system activity is not disabled.')
(results/'protocol.json').write_text(json.dumps(metadata,indent=2)+'\n')
shutil.copy2(root/'hardware-environment.json',results/'hardware-environment.json')
shutil.copy2(root/'requirements-lock.txt',results/'requirements-lock.txt')
try:
    warmup=[]
    for n in metadata['grids']:
        for device in ('cpu','cuda'):
            for solver in ('fft-cg','fft-relaxation'):
                r=displacement(n=n,device=device,solver=solver,final_time=.002)
                assert r['max_cell_balance'] < 1.e-9
                assert r['max_water_mass_error'] < 1.e-11
                assert r['max_pressure_residual'] < 2.e-10
                warmup.append(dict(n=n,device=device,solver=solver,steps=r['steps']))
                print('warmup',warmup[-1],flush=True)
    (results/'warmup.json').write_text(json.dumps(warmup,indent=2)+'\n')
    run=runpy.run_path(str(checkout/'validation/scripts/check_periodic_flow.py'))['run']
    for device in ('cpu','cuda'):
        print('measured run',device,flush=True)
        run(device=device,grids=tuple(metadata['grids']),repeats=3,final_time=.02)
        for suffix in ('json','csv'):
            source=checkout/'validation'/f'periodic_flow_{device}.{suffix}'
            shutil.copy2(source,results/source.name)
    (results/'completion.json').write_text(json.dumps(dict(passed=True,scope='CPU/HIP implementation and matched-accuracy timings; not physical validation'),indent=2)+'\n')
except Exception as error:
    (results/f'failed_{time.time_ns()}.json').write_text(json.dumps(dict(passed=False,error=repr(error)),indent=2)+'\n')
    raise
print('COMPARISON COMPLETE',results,flush=True)
