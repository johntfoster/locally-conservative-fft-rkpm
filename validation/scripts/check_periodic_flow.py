"""Full 2D FFT pressure and IMPES/relaxation comparison; preserves failed runs."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
from rkpm.artifacts import write_artifact, write_csv
from rkpm.periodic_flow import PeriodicDarcy
from rkpm.spectral_pressure import SpectralPressure
from rkpm.periodic_transport import displacement


def run(device='cpu', grids=(12, 24, 48), repeats=3, final_time=.02):
    source_paths = ['rkpm/periodic_flow.py', 'rkpm/spectral_pressure.py', 'rkpm/fcrkpm.py',
                    'rkpm/periodic_transport.py', 'rkpm/nsni.py',
                    'rkpm/kernel.py', 'rkpm/window.py', 'validation/scripts/check_periodic_flow.py']
    hashes = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in source_paths}
    metadata = dict(source_sha256=hashes, platform=platform.platform(),
        processor=platform.processor(), device=device, repeats=repeats,
        thread_environment={k: os.environ.get(k) for k in
            ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')},
        pressure_tolerance=1.e-10, final_time=final_time,
        scope='Periodic unit square; evolving scalar mobility; quadratic relative permeabilities; '
              'incompressible gravity-free IMPES. Relaxation is a pressure solver, not physical pressure evolution.')
    comparisons, convergence, applications = [], [], []
    try:
        for n in grids:
            host = PeriodicDarcy(n)
            spectral = SpectralPressure(host, device)
            xp = spectral.xp
            rng = np.random.default_rng(723)
            z = rng.normal(size=(2, n, n))
            k = np.exp(rng.uniform(-.5, .5, size=(n, n)))
            zd, kd = xp.asarray(z), xp.asarray(k)
            reference = host.apply(z, k, 'direct').reshape(z.shape)
            spectral.apply(zd, kd)
            host.apply(z, k, 'direct')
            samples = {'fft': [], 'direct_sparse_stencils': []}
            for _ in range(repeats):
                spectral.synchronize()
                start = time.perf_counter()
                actual = spectral.apply(zd, kd)
                spectral.synchronize()
                samples['fft'].append(time.perf_counter() - start)
                start = time.perf_counter()
                host.apply(z, k, 'direct')
                samples['direct_sparse_stencils'].append(time.perf_counter() - start)
            actual_host = xp.asnumpy(actual) if device == 'cuda' else actual
            operator_error = float(np.max(abs(actual_host - reference)))
            assert operator_error < 1.e-10
            applications.append(dict(n=n, samples=samples, max_error=operator_error,
                speedup=float(np.median(samples['direct_sparse_stencils']) / np.median(samples['fft']))))
            x, y = np.meshgrid(np.arange(n) / n, np.arange(n) / n, indexing='ij')
            exact = np.sin(2 * np.pi * x) * np.cos(2 * np.pi * y)
            solved = host.solve(8 * np.pi**2 * exact)
            pressure_error = float(np.sqrt(np.mean((host.pressure(solved['solution']) - exact)**2)))
            convergence.append(dict(n=n, pressure_l2_error=pressure_error,
                balance=solved['balance_max'], residual=solved['residual']))
            baseline = None
            for solver in ('sparse-lu', 'fft-cg', 'fft-relaxation'):
                runs = []
                for repeat in range(repeats):
                    result = displacement(n=n, final_time=final_time, solver=solver,
                                          device='cpu' if solver == 'sparse-lu' else device)
                    assert result['max_water_mass_error'] < 1.e-11
                    assert result['max_cell_balance'] < 1.e-9
                    assert result['max_pressure_residual'] < 2.e-10
                    runs.append(result)
                last = runs[-1]
                if baseline is None:
                    baseline = last
                saturation_error = float(np.max(abs(last['saturation'] - baseline['saturation'])))
                pressure_error = float(np.max(abs(last['pressure'] - baseline['pressure'])))
                assert saturation_error < 1.e-8
                assert pressure_error < 1.e-7
                row = {key: value for key, value in last.items()
                       if key not in ('runtime_seconds', 'setup_seconds', 'pressure_seconds')}
                row.update(runtime_samples=[r['runtime_seconds'] for r in runs],
                    setup_samples=[r['setup_seconds'] for r in runs],
                    pressure_samples=[r['pressure_seconds'] for r in runs],
                    runtime_median=float(np.median([r['runtime_seconds'] for r in runs])),
                    saturation_difference_from_sparse=saturation_error,
                    pressure_difference_from_sparse=pressure_error)
                comparisons.append(row)
                print(json.dumps({k: row[k] for k in ('n', 'solver', 'steps', 'runtime_median',
                    'pressure_iterations', 'saturation_difference_from_sparse')}), flush=True)
        errors = [row['pressure_l2_error'] for row in convergence]
        rates = [float(np.log(errors[i] / errors[i + 1]) / np.log(grids[i + 1] / grids[i]))
                 for i in range(len(grids) - 1)]
        assert all(rate > 1.5 for rate in rates)
        results = dict(comparisons=comparisons, applications=applications,
                       manufactured_convergence=convergence, pressure_rates=rates, passed=True)
    except Exception as error:
        write_artifact(f'periodic_flow_{device}_failed_{time.time_ns()}', 'implementation',
            dict(comparisons=comparisons, applications=applications, convergence=convergence,
                 passed=False, error=repr(error)), directory=str(ROOT / 'validation/failed'), **metadata)
        raise
    path = write_artifact(f'periodic_flow_{device}', 'implementation', results, **metadata)
    write_csv(f'periodic_flow_{device}',
        ['n', 'solver', 'runtime_median', 'pressure_iterations', 'steps',
         'saturation_difference_from_sparse', 'max_cell_balance', 'max_water_mass_error'],
        [[r[k] for k in ['n', 'solver', 'runtime_median', 'pressure_iterations', 'steps',
         'saturation_difference_from_sparse', 'max_cell_balance', 'max_water_mass_error']]
         for r in comparisons])
    print(path, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--device', choices=['cpu', 'cuda'], default='cpu')
    parser.add_argument('--grids', type=int, nargs='+', default=[12, 24, 48])
    parser.add_argument('--repeats', type=int, default=3)
    parser.add_argument('--final-time', type=float, default=.02)
    args = parser.parse_args()
    run(args.device, tuple(args.grids), args.repeats, args.final_time)
