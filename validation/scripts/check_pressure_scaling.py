"""Periodic FC-RKPM pressure solves on progressively finer lattices (one CPU thread).

Implementation measurement on the current source. Holds the initial
displacement state of ``rkpm.periodic_transport`` (saturation 0.05, the same
permeability and wells) and solves one pressure problem per lattice from a zero
initial guess with FC-preconditioned CG and FC relaxation; sparse LU of the
direct image-particle assembly is timed where affordable. Every solve must
reach the true relative residual tolerance, agree with the CG solution, and
balance every cell. Timings are wall-clock medians and are machine dependent.
"""
from __future__ import annotations
import os
import platform
import sys
import time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from rkpm import artifacts
from rkpm.periodic_flow import PeriodicDarcy
from rkpm.spectral_pressure import SpectralPressure

GRIDS = (64, 128, 256, 512, 1024)
SPARSE_MAX = 256
REPEATS = 3
RTOL = 1.e-10
# The cell-balance rows are rows of the linear system, so an iterative solve
# stopped at relative residual RTOL balances every cell only to about
# RTOL * ||b||. The gate is therefore max|R_I| <= 2 RTOL ||b||_2 (factor 2
# for the mean projection). An earlier absolute gate of 1e-12 ignored this
# scale; its failed record is kept in validation/failed/.
GATES = dict(residual=RTOL, balance_factor=2.0, field=1.e-8)


def problem(n):
    x, y = np.meshgrid(np.arange(n) / n, np.arange(n) / n, indexing='ij')
    permeability = np.exp(np.log(3.) * np.sin(2 * np.pi * x) * np.cos(2 * np.pi * y))
    s = .05
    mobility = permeability * (s**2 + (1 - s)**2 / 5.)
    def well(cx, cy):
        dx, dy = (x - cx + .5) % 1. - .5, (y - cy + .5) % 1. - .5
        w = np.exp(-(dx**2 + dy**2) / (2 * .07**2))
        return w / (w.sum() / n**2)
    source = well(.25, .5) - well(.75, .5)
    return mobility, source - source.mean()


def main():
    rows = []
    for n in GRIDS:
        t0 = time.perf_counter()
        host = PeriodicDarcy(n, direct=n <= SPARSE_MAX)
        spectral = SpectralPressure(host)
        setup = time.perf_counter() - t0
        k, q = problem(n)
        spectral.solve(q, k, 'cg', rtol=RTOL)       # warm FFT plans
        reference = None
        for method in ('cg', 'relaxation'):
            samples, result = [], None
            for _ in range(REPEATS):
                t1 = time.perf_counter()
                result = spectral.solve(q, k, method, rtol=RTOL)
                samples.append(time.perf_counter() - t1)
            flux = spectral.fluxes(result['solution'], k)
            balance = float(np.max(np.abs(sum(flux[d] - np.roll(flux[d], 1, axis=d) for d in range(2))
                                          - host.volume * q)))
            load = spectral.project(np.stack([spectral.adjoint_value(host.volume * q), host.volume * q]))
            balance_limit = GATES['balance_factor'] * RTOL * float(np.linalg.norm(load))
            pressure = spectral.pressure(result['solution'])
            if reference is None:
                reference = pressure
            rows.append(dict(n=n, nodes=n * n, method=method, setup_seconds=setup,
                             runtime_samples=samples, runtime_median=float(np.median(samples)),
                             iterations=result['iterations'], residual=result['residual'],
                             balance=balance, balance_limit=balance_limit,
                             pressure_difference_from_cg=float(np.max(np.abs(pressure - reference)))))
            print(rows[-1]['n'], method, rows[-1]['runtime_median'], result['iterations'], flush=True)
        if n <= SPARSE_MAX:
            t1 = time.perf_counter()
            direct = host.solve_sparse(q, k)
            seconds = time.perf_counter() - t1
            pressure = host.pressure(direct['solution'], 'direct')
            rows.append(dict(n=n, nodes=n * n, method='sparse-lu', setup_seconds=setup,
                             runtime_samples=[seconds], runtime_median=seconds, iterations=1,
                             residual=direct['residual'], balance=direct['balance_max'],
                             balance_limit=balance_limit,
                             pressure_difference_from_cg=float(np.max(np.abs(pressure - reference)))))
            print(n, 'sparse-lu', seconds, flush=True)
    passes = all(r['residual'] <= GATES['residual']
                 and r['balance'] <= r['balance_limit'] and r['pressure_difference_from_cg'] < GATES['field']
                 for r in rows)
    results = dict(rows=rows, grids=list(GRIDS), sparse_max=SPARSE_MAX, repeats=REPEATS,
                   pressure_rtol=RTOL, gates=GATES, passed=bool(passes),
                   environment=dict(platform=platform.platform(), python=platform.python_version(),
                                    threads={v: os.environ.get(v, 'unset') for v in
                                             ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')}),
                   note='one CPU thread; initial displacement pressure problem; zero initial guess')
    artifacts.write_artifact('pressure_scaling', 'implementation', results)
    artifacts.write_csv('pressure_scaling', ['n', 'method', 'runtime_median', 'iterations', 'residual',
                        'balance', 'pressure_difference_from_cg'],
                        [[r[c] for c in ('n', 'method', 'runtime_median', 'iterations', 'residual',
                          'balance', 'pressure_difference_from_cg')] for r in rows])
    if not passes:
        raise SystemExit('pressure scaling gate failed; artifact retained')


if __name__ == '__main__':
    main()
