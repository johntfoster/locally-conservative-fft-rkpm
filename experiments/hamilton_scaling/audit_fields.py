"""Independently verify saved pressure fields and bind every raw artifact by hash."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
raw=Path(sys.argv[1]);summary=json.loads((raw/'summary.json').read_text());protocol=json.loads((raw/'protocol.json').read_text())
assert summary['passed'] is True
rows={(r['n'],r['device'],r['method']):r for r in summary['rows']};checks=[]
for n in protocol['grids']:
 with np.load(raw/f'fields_{n}_cpu_cg.npz') as arrays:reference=arrays['pressure']
 for method in ('cg','relaxation'):
  with np.load(raw/f'fields_{n}_cpu_{method}.npz') as a:cpu=a['pressure']
  with np.load(raw/f'fields_{n}_cuda_{method}.npz') as a:gpu=a['pressure']
  error=float(np.max(abs(cpu-gpu)))
  assert error==rows[n,'cuda',method]['cpu_gpu_pressure_difference']
  assert error<protocol['field_tolerance']
  for device,field in [('cpu',cpu),('cuda',gpu)]:
   difference=float(np.max(abs(field-reference)))
   assert difference==rows[n,device,method]['pressure_difference_from_cpu_cg']
   assert difference<protocol['field_tolerance']
  checks.append(dict(n=n,method=method,cpu_gpu_pressure_difference=error,passed=True))
manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(raw.iterdir()) if p.is_file() and p.name!='field-audit.json'}
result=dict(passed=True,checks=checks,sha256=manifest,audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),raw_directory=str(raw.resolve()),verification_category='implementation')
(raw/'field-audit.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS independent saved-field audit',len(checks),'CPU/GPU pairs,',len(manifest),'raw artifacts')
