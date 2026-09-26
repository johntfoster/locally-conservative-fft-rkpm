"""Verify raw pressure fields and generate a reproducible scaling report."""
from pathlib import Path
import csv,hashlib,json,statistics
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

base=Path(__file__).resolve().parent
import sys
root=base.parents[1]
sys.path.insert(0,str(root/'scripts'))
from check_scaling_evidence import check, ARCHIVE
protocol,rows=check(root,verify_fields=True)
raw=root/ARCHIVE/'pressure-01'
audit=json.loads((raw/'field-audit.json').read_text())
field_checks={(r['n'],r['method']):r for r in audit['checks']}
max_error=0.;max_balance=0.;max_residual=0.;table=[]
for n in protocol['grids']:
 for method in ('cg','relaxation'):
  c,g=[rows[n,d,method] for d in ('cpu','cuda')]
  for row in (c,g):
   assert row['passed']
   assert statistics.median(row['runtime_samples'])==row['runtime_median']
   assert len(row['runtime_samples'])==protocol['repeats']
   assert max(row['residuals'])<=protocol['pressure_rtol']
   assert row['balance_max']<protocol['balance_tolerance']
   assert row['operator_relative_error']<protocol['operator_relative_tolerance']
   max_balance=max(max_balance,row['balance_max']);max_residual=max(max_residual,max(row['residuals']))
  assert field_checks[n,method]['passed'] is True
  error=field_checks[n,method]['cpu_gpu_pressure_difference']
  assert error==g['cpu_gpu_pressure_difference'] and error<protocol['field_tolerance']
  assert c['iterations']==g['iterations']
  max_error=max(max_error,error)
  table.append(dict(n=n,nodes=n*n,method=method,cpu_seconds=c['runtime_median'],gpu_seconds=g['runtime_median'],speedup=c['runtime_median']/g['runtime_median'],iterations=c['iterations'][0],cpu_gpu_pressure_error=error))
with (base/'comparison.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(table[0]));w.writeheader();w.writerows(table)
text=['# CPU/AMD GPU scaling through one million nodes','',
 'Implementation verification and performance measurement on Hamilton (Ryzen AI MAX+ 395 / Radeon 8060S, HIP/ROCm).',
 '', 'These are **single heterogeneous pressure solves from a zero initial guess**, at the initial saturation of the periodic displacement. They are not full IMPES trajectory runtimes. The complete stabilized enriched operator is unchanged. CPU uses one thread. Values are medians of three synchronized repetitions; setup and field transfer are excluded. Raw samples retain the observed spread. Other host/display activity was not disabled.',
 '', '| Nodes | Method | CPU (s) | GPU (s) | CPU/GPU ratio | Iterations |','|---:|---|---:|---:|---:|---:|']
for row in table:
 text.append(f"| {row['nodes']:,} | {row['method']} | {row['cpu_seconds']:.4g} | {row['gpu_seconds']:.4g} | {row['speedup']:.4g} | {row['iterations']} |")
text+=['',f'True relative residual maximum: `{max_residual!r}` (required at most `{protocol["pressure_rtol"]!r}`).',f'Maximum CPU/GPU pressure difference: `{max_error!r}`.',f'Maximum independently recomputed cell-balance residual: `{max_balance!r}`.',
 '', 'The largest grid is 1000 × 1000 nodes, with two million pressure coefficients before the two mean constraints. Matching CPU/GPU iteration counts and checked final fields support the timing comparison. This is implementation evidence, not physical validation, and gives no full-trajectory speedup claim.',
 '', 'Full-precision tabulated values are in `comparison.csv`. The raw JSON, NPZ fields, execution log, protocol, source hashes, software lock and independent field audit are archived locally in `validation/hardware/hamilton-scaling-20260926/`. The publication supplement includes these fields for offline audit. Reproduce the report with `python experiments/hamilton_scaling/report.py`. The manuscript table is generated from these same raw artifacts.']
text += ['', '## Full stabilized operator application', '',
 '| Nodes | CPU FFT action (s) | GPU FFT action (s) | CPU/GPU ratio |',
 '|---:|---:|---:|---:|']
for n in protocol['grids']:
 cpu,gpu=[statistics.median(rows[n,d,'cg']['operator_samples']) for d in ('cpu','cuda')]
 text.append(f'| {n*n:,} | {cpu:.4g} | {gpu:.4g} | {cpu/gpu:.4g} |')
text += ['', '## Recorded pressure-solve ranges', '',
 '| Nodes | Method | CPU min–max (s) | GPU min–max (s) |',
 '|---:|---|---:|---:|']
for n in protocol['grids']:
 for method in ('cg','relaxation'):
  cpu,gpu=[rows[n,d,method]['runtime_samples'] for d in ('cpu','cuda')]
  text.append(f'| {n*n:,} | {method} | {min(cpu):.4g}–{max(cpu):.4g} | {min(gpu):.4g}–{max(gpu):.4g} |')
(base/'REPORT.md').write_text('\n'.join(text)+'\n')
fig,axes=plt.subplots(1,2,figsize=(10,4),layout='constrained')
for method,style in [('cg','-o'),('relaxation','--s')]:
 for device,color in [('cpu','tab:blue'),('cuda','tab:orange')]:
  chosen=[rows[n,device,method] for n in protocol['grids']]
  med=np.array([r['runtime_median'] for r in chosen]);lo=np.array([min(r['runtime_samples']) for r in chosen]);hi=np.array([max(r['runtime_samples']) for r in chosen])
  axes[0].errorbar([r['nodes'] for r in chosen],med,yerr=[med-lo,hi-med],fmt=style,color=color,label=f'{"CPU" if device=="cpu" else "GPU"} {"CG" if method=="cg" else method}')
 selected=[r for r in table if r['method']==method]
 axes[1].plot([r['nodes'] for r in selected],[r['speedup'] for r in selected],style,label='CG' if method=='cg' else method)
axes[0].set(xscale='log',yscale='log',xlabel='Nodes',ylabel='Pressure solve time (s)',title='Median and recorded range')
axes[1].set(xscale='log',xlabel='Nodes',ylabel='CPU time / GPU time',title='Same-host speedup');axes[1].axhline(1,color='gray',linewidth=1)
for ax in axes:ax.grid(True,which='both',alpha=.25);ax.legend()
fig.savefig(base/'scaling.png',dpi=180);fig.savefig(base/'scaling.pdf',metadata={'CreationDate':None,'ModDate':None});fig.savefig(root/'figures/pressure_scaling.pdf',metadata={'CreationDate':None,'ModDate':None})
manifest={str(p.relative_to(base)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(base.rglob('*')) if p.is_file() and p.name!='SHA256.json' and '__pycache__' not in p.parts}
(base/'SHA256.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('\n'.join(text))
