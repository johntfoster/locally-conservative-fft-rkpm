"""Same-host CPU/GPU pressure solves with the fast-convolving (FC-RKPM) operator.

Run on Hamilton (AMD Radeon 8060S, ROCm/HIP via CuPy) from a copy of the
current source. For each lattice, the initial-displacement pressure problem of
``validation/scripts/check_pressure_scaling.py`` is solved from zero with
FC-CG and FC relaxation on one CPU thread and on the GPU. Records timings
(median of repeats after a warm solve), iterations, true residuals, cell
balances, CPU/GPU pressure differences and the operator-action difference.
Implementation evidence only; not physical validation.

Usage: python experiments/hamilton_fc/run.py OUTDIR [--grids 64 128 ...] [--repeats 3]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'validation/scripts'))
from rkpm.periodic_flow import PeriodicDarcy  # noqa: E402
from rkpm.spectral_pressure import SpectralPressure  # noqa: E402
from check_pressure_scaling import problem, RTOL  # noqa: E402

SOURCES = ['rkpm/fcrkpm.py', 'rkpm/periodic_flow.py', 'rkpm/spectral_pressure.py', 'rkpm/kernel.py',
           'rkpm/window.py', 'rkpm/nsni.py', 'validation/scripts/check_pressure_scaling.py',
           'experiments/hamilton_fc/run.py']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('outdir')
    parser.add_argument('--grids', type=int, nargs='+', default=[64, 128, 256, 512, 1024])
    parser.add_argument('--repeats', type=int, default=3)
    args = parser.parse_args()
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=False)
    import cupy as cp
    props = cp.cuda.runtime.getDeviceProperties(0)
    meta = dict(source_sha256={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in SOURCES},
                platform=platform.platform(), python=platform.python_version(), numpy=np.__version__,
                cupy=cp.__version__, hip=bool(cp.cuda.runtime.is_hip),
                device=props['name'].decode() if isinstance(props['name'], bytes) else str(props['name']),
                threads={k: os.environ.get(k, 'unset') for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS')},
                grids=args.grids, repeats=args.repeats, pressure_rtol=RTOL,
                scope='initial-displacement pressure solves, zero initial guess; setup and transfers excluded')
    if not meta['hip']:
        raise SystemExit('expected a HIP (ROCm) runtime on Hamilton')
    rows = []
    for n in args.grids:
        host = PeriodicDarcy(n, direct=False)
        k, q = problem(n)
        rng = np.random.default_rng(5)
        z = rng.standard_normal((2, n, n))
        devices = {}
        for device in ('cpu', 'cuda'):
            sp = SpectralPressure(host, device)
            xp = sp.xp
            kd, qd = xp.asarray(k), xp.asarray(q)
            action = sp.apply(xp.asarray(z), kd)
            sp.solve(qd, kd, 'cg', rtol=RTOL)
            sp.synchronize()
            for method in ('cg', 'relaxation'):
                samples = []
                for _ in range(args.repeats):
                    sp.synchronize()
                    t0 = time.perf_counter()
                    result = sp.solve(qd, kd, method, rtol=RTOL)
                    sp.synchronize()
                    samples.append(time.perf_counter() - t0)
                flux = sp.fluxes(result['solution'], kd)
                balance = float(xp.max(abs(sum(flux[d] - xp.roll(flux[d], 1, axis=d) for d in range(2))
                                           - host.volume * qd)))
                load = sp.project(xp.stack([sp.adjoint_value(host.volume * qd), host.volume * qd]))
                limit = 2.0 * RTOL * float(xp.linalg.norm(load))
                pressure = sp.pressure(result['solution'])
                pressure = cp.asnumpy(pressure) if device == 'cuda' else pressure
                devices[(device, method)] = pressure
                rows.append(dict(n=n, device=device, method=method, runtime_samples=samples,
                                 runtime_median=float(np.median(samples)), iterations=result['iterations'],
                                 residual=float(result['residual']), balance=balance, balance_limit=limit))
                print(json.dumps({k2: rows[-1][k2] for k2 in ('n', 'device', 'method', 'runtime_median',
                                                               'iterations')}), flush=True)
            devices[(device, 'action')] = cp.asnumpy(action) if device == 'cuda' else action
        for method in ('cg', 'relaxation'):
            diff = float(np.max(abs(devices[('cpu', method)] - devices[('cuda', method)])))
            for r in rows:
                if r['n'] == n and r['method'] == method:
                    r['cpu_gpu_pressure_difference'] = diff
        action_diff = float(np.max(abs(devices[('cpu', 'action')] - devices[('cuda', 'action')]))
                            / np.max(abs(devices[('cpu', 'action')])))
        for r in rows:
            if r['n'] == n:
                r['cpu_gpu_operator_relative_difference'] = action_diff
    passed = all(r['residual'] <= RTOL and r['balance'] <= r['balance_limit'] and r['cpu_gpu_pressure_difference'] < 1e-8
                 and r['cpu_gpu_operator_relative_difference'] < 1e-12 for r in rows)
    record = dict(meta, rows=rows, passed=bool(passed), verification_category='implementation')
    (out / 'summary.json').write_text(json.dumps(record, indent=1) + '\n')
    print('passed', passed, flush=True)


if __name__ == '__main__':
    main()
