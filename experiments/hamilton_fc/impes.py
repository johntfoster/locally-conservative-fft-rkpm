"""Complete IMPES displacements with the FC operator, one CPU thread vs GPU (Hamilton).

Runs ``rkpm.periodic_transport.displacement`` with FC-CG on CPU and on the HIP
device for each lattice, one measured trajectory each after a short warm run,
and compares final saturation and pressure. Implementation evidence only.

Usage: python experiments/hamilton_fc/impes.py OUTDIR [--grids 128 256 512]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from rkpm.periodic_transport import displacement  # noqa: E402

SOURCES = ['rkpm/fcrkpm.py', 'rkpm/periodic_flow.py', 'rkpm/spectral_pressure.py',
           'rkpm/periodic_transport.py', 'experiments/hamilton_fc/impes.py']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('outdir')
    parser.add_argument('--grids', type=int, nargs='+', default=[128, 256, 512])
    parser.add_argument('--final-time', type=float, default=.02)
    args = parser.parse_args()
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=False)
    import cupy as cp
    rows = []
    for n in args.grids:
        results = {}
        for device in ('cpu', 'cuda'):
            displacement(n=n, final_time=.0005, solver='fft-cg', device=device)   # warm
            r = displacement(n=n, final_time=args.final_time, solver='fft-cg', device=device)
            results[device] = r
            rows.append(dict(n=n, device=device, runtime_seconds=r['runtime_seconds'],
                             pressure_seconds=r['pressure_seconds'], steps=r['steps'],
                             pressure_iterations=r['pressure_iterations'],
                             max_pressure_residual=r['max_pressure_residual'],
                             max_cell_balance=r['max_cell_balance'],
                             max_water_mass_error=r['max_water_mass_error']))
            print(json.dumps(rows[-1]), flush=True)
        sat = float(np.max(abs(results['cpu']['saturation'] - results['cuda']['saturation'])))
        prs = float(np.max(abs(results['cpu']['pressure'] - results['cuda']['pressure'])))
        for r in rows:
            if r['n'] == n:
                r.update(cpu_gpu_saturation_difference=sat, cpu_gpu_pressure_difference=prs)
    passed = all(r['max_water_mass_error'] < 1e-11 and r['max_pressure_residual'] < 2e-10
                 and r['cpu_gpu_saturation_difference'] < 1e-8 for r in rows)
    record = dict(source_sha256={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in SOURCES},
                  platform=platform.platform(), cupy=cp.__version__, hip=bool(cp.cuda.runtime.is_hip),
                  final_time=args.final_time, solver='fft-cg', rows=rows, passed=bool(passed),
                  verification_category='implementation',
                  scope='one measured trajectory per lattice and device after a short warm run')
    (out / 'summary.json').write_text(json.dumps(record, indent=1) + '\n')
    print('passed', passed, flush=True)


if __name__ == '__main__':
    main()
