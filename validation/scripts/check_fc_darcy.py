"""Bounded enriched VC-NSNI/CWF-II Darcy problem in fast-convolving form.

Compares the matrix-free FC-RKPM operator of :mod:`rkpm.fc_darcy` (unit square
embedded in a periodic box, manuscript Section ``sec:fc``) with the direct sparse
assembly of :mod:`rkpm.cwf` on the same uniform particles.

Artifact ``fc_darcy_equivalence`` (implementation):
  operator action, load, VC correction and constraints for variable mobility
  and two supports; FC GMRES versus sparse LU solutions; cell balance of both.
Artifact ``fc_darcy_convergence`` (convergence):
  manufactured pressure refinement solved only through the FC route, with the
  direct solution where affordable; setup, preconditioner, solve and operator-
  application timings on one thread.

Declared gates (fixed before execution): operator relative difference < 1e-12;
FC/direct pressure difference < 1e-8; FC true residual < 1e-11; trace error
< 1e-10; flux-relative cell balance < 1e-7 for the iterative FC solve (it is
limited by the solver residual) and < 1e-10 for the direct solve; decreasing
manufactured errors with fitted rate >= 1.5.
"""
from __future__ import annotations

import os
import platform
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from rkpm import artifacts, cwf  # noqa: E402
from rkpm.cloud import uniform_2d  # noqa: E402
from rkpm.domains import build_domains  # noqa: E402
from rkpm.fc_darcy import FCDarcy  # noqa: E402

EXACT = lambda x: 1 + x[:, 0] + np.sin(np.pi * x[:, 0]) * np.sin(np.pi * x[:, 1])
SOURCE = lambda x: 2 * np.pi**2 * np.sin(np.pi * x[:, 0]) * np.sin(np.pi * x[:, 1])
MOBILITY = lambda x: np.exp(np.sin(2 * np.pi * x[:, 0]) * np.cos(2 * np.pi * x[:, 1]))
EQUIVALENCE_CASES = ((8, 2.0), (12, 2.0), (16, 2.0), (12, 2.5), (16, 2.5))
CONVERGENCE_SIZES = (16, 32, 64, 128, 256)
DIRECT_MAX = 128
APPLY_SIZES = (64, 128, 256)
REPEATS = 3
SEED = 20261214
GATES = dict(operator=1.e-12, pressure=1.e-8, residual=1.e-11, trace=1.e-10,
             fc_balance=1.e-7, direct_balance=1.e-10, min_rate=1.5)


def relative(a, b):
    return float(np.max(np.abs(a - b)) / max(np.max(np.abs(b)), np.finfo(float).tiny))


def direct_solve(n, factor, mobility, source, bc, eta=4.):
    X, V, a = uniform_2d(n, n, factor)
    t0 = time.perf_counter()
    dom = build_domains(X)
    state = cwf.assemble(X, dom, a, source=source, bc=bc, kappa=mobility(X), eta=eta)
    assembly = time.perf_counter() - t0
    t0 = time.perf_counter()
    c, o, p = cwf.solve(state)
    solve = time.perf_counter() - t0
    return state, c, o, p, cwf.diagnostics(state, c, o), assembly, solve


def equivalence(rng):
    rows = []
    for n, factor in EQUIVALENCE_CASES:
        fc = FCDarcy(n, factor, mobility=MOBILITY, source=SOURCE, bc=EXACT)
        state, c, o, p, diag, _, _ = direct_solve(n, factor, MOBILITY, SOURCE, EXACT)
        z = rng.standard_normal(2 * n * n)
        A = state['A']
        nc = fc.C.shape[0]
        solved = fc.solve()
        nt = fc.T.shape[0]
        row = dict(n=n, support_radius_in_spacings=factor, box=list(fc.box),
                   operator_relative_difference=relative(fc.apply(z), A @ z),
                   load_relative_difference=relative(fc.b, state['b']),
                   constraint_difference=float(np.max(np.abs(
                       fc.C.toarray() - state['augmented'][2 * n * n:, :2 * n * n].toarray()))),
                   vc_correction_relative_difference=relative(fc.delta, state['op']['delta']),
                   pressure_difference=float(np.max(np.abs(solved['pressure'] - p))),
                   reaction_relative_difference=relative(solved['reactions'],
                                                         state['reactions'][:nt].astype(float)),
                   fc_residual=solved['residual'], fc_iterations=solved['iterations'],
                   fc_balance=solved['balance'], fc_trace_error=solved['trace_error'],
                   direct_balance=diag['max_relative_balance_error'],
                   direct_trace_error=diag['trace_error'], constraints=nc)
        row['passes'] = bool(row['operator_relative_difference'] < GATES['operator']
                             and row['load_relative_difference'] < GATES['operator']
                             and row['constraint_difference'] < GATES['operator']
                             and row['vc_correction_relative_difference'] < GATES['operator']
                             and row['pressure_difference'] < GATES['pressure']
                             and row['fc_residual'] < GATES['residual']
                             and row['fc_trace_error'] < GATES['trace']
                             and row['fc_balance'] < GATES['fc_balance']
                             and row['direct_balance'] < GATES['direct_balance'])
        rows.append(row)
        print('equivalence', {k: row[k] for k in ('n', 'support_radius_in_spacings',
              'operator_relative_difference', 'pressure_difference', 'fc_iterations',
              'fc_balance', 'passes')}, flush=True)
    return rows


def convergence(rng):
    rows = []
    one = lambda x: np.ones(len(x))
    for n in CONVERGENCE_SIZES:
        t0 = time.perf_counter()
        fc = FCDarcy(n, 2.0, mobility=one, source=SOURCE, bc=EXACT)
        setup = time.perf_counter() - t0
        solved = fc.solve()
        exact = EXACT(fc.X)
        error = float(np.sqrt(np.sum((solved['pressure'] - exact)**2) / np.sum(exact**2)))
        z = rng.standard_normal(2 * n * n)
        fc.apply(z)
        samples = []
        for _ in range(REPEATS):
            t1 = time.perf_counter()
            fc.apply(z)
            samples.append(time.perf_counter() - t1)
        row = dict(n=n, unknowns=2 * n * n, constraints=fc.C.shape[0], box=list(fc.box),
                   l2_relative_error=error, fc_setup_seconds=setup,
                   fc_preconditioner_seconds=fc.preconditioner_seconds,
                   fc_solve_seconds=solved['seconds'], fc_iterations=solved['iterations'],
                   fc_residual=solved['residual'], fc_balance=solved['balance'],
                   fc_trace_error=solved['trace_error'],
                   fc_apply_seconds=float(np.median(samples)), fc_apply_samples=samples)
        if n <= DIRECT_MAX:
            state, c, o, p, diag, assembly, direct = direct_solve(n, 2.0, one, SOURCE, EXACT)
            A = state['A']
            A @ z
            samples = []
            for _ in range(REPEATS):
                t1 = time.perf_counter()
                A @ z
                samples.append(time.perf_counter() - t1)
            row.update(direct_assembly_seconds=assembly, direct_solve_seconds=direct,
                       direct_l2_relative_error=float(np.sqrt(np.sum((p - exact)**2) / np.sum(exact**2))),
                       direct_balance=diag['max_relative_balance_error'],
                       pressure_difference=float(np.max(np.abs(solved['pressure'] - p))),
                       csr_apply_seconds=float(np.median(samples)), csr_apply_samples=samples,
                       matrix_nonzeros=int(A.nnz))
        rows.append(row)
        print('convergence', {k: row.get(k) for k in ('n', 'l2_relative_error', 'fc_iterations',
              'fc_solve_seconds', 'direct_solve_seconds', 'pressure_difference')}, flush=True)
    errors = [r['l2_relative_error'] for r in rows]
    sizes = np.asarray(CONVERGENCE_SIZES, dtype=float)
    rate = float(np.polyfit(np.log(1 / sizes), np.log(errors), 1)[0])
    successive = [float(np.log(errors[i] / errors[i + 1]) / np.log(sizes[i + 1] / sizes[i]))
                  for i in range(len(errors) - 1)]
    return rows, rate, successive


def main():
    rng = np.random.default_rng(SEED)
    metadata = dict(platform=platform.platform(), python=platform.python_version(),
                    threads={k: os.environ.get(k, 'unset') for k in
                             ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')},
                    gates=GATES, exact='1+x+sin(pi x) sin(pi y)', source='2 pi^2 sin(pi x) sin(pi y)',
                    equivalence_mobility='exp(sin(2 pi x) cos(2 pi y))', eta=4.0,
                    edge_quadrature_subdivisions=8, seed=SEED)
    eq = equivalence(rng)
    eq_results = dict(cases=eq, setup=metadata,
                      max_operator_relative_difference=max(r['operator_relative_difference'] for r in eq),
                      max_pressure_difference=max(r['pressure_difference'] for r in eq),
                      max_fc_balance=max(r['fc_balance'] for r in eq),
                      max_direct_balance=max(r['direct_balance'] for r in eq),
                      passes=bool(all(r['passes'] for r in eq)))
    artifacts.write_artifact('fc_darcy_equivalence', 'implementation', eq_results)
    artifacts.write_csv('fc_darcy_equivalence',
        ['n', 'support_radius_in_spacings', 'operator_relative_difference', 'pressure_difference',
         'fc_iterations', 'fc_balance', 'direct_balance', 'passes'],
        [[r[k] for k in ('n', 'support_radius_in_spacings', 'operator_relative_difference',
          'pressure_difference', 'fc_iterations', 'fc_balance', 'direct_balance', 'passes')] for r in eq])
    rows, rate, successive = convergence(rng)
    direct_rows = [r for r in rows if 'pressure_difference' in r]
    conv = dict(cases=rows, setup=dict(metadata, sizes=list(CONVERGENCE_SIZES), direct_max=DIRECT_MAX,
                                       repeats=REPEATS, support_radius_in_spacings=2.0, mobility=1.0),
                fitted_rate=rate, successive_rates=successive,
                max_pressure_difference=max(r['pressure_difference'] for r in direct_rows),
                max_fc_balance=max(r['fc_balance'] for r in rows),
                max_fc_residual=max(r['fc_residual'] for r in rows),
                passes=bool(rate >= GATES['min_rate']
                            and all(np.diff([r['l2_relative_error'] for r in rows]) < 0)
                            and all(r['fc_residual'] < GATES['residual'] for r in rows)
                            and all(r['fc_trace_error'] < GATES['trace'] for r in rows)
                            and all(r['fc_balance'] < GATES['fc_balance'] for r in rows)
                            and all(r['pressure_difference'] < GATES['pressure'] for r in direct_rows)))
    artifacts.write_artifact('fc_darcy_convergence', 'convergence', conv)
    artifacts.write_csv('fc_darcy_convergence',
        ['n', 'l2_relative_error', 'fc_iterations', 'fc_setup_seconds', 'fc_preconditioner_seconds',
         'fc_solve_seconds', 'fc_apply_seconds', 'direct_assembly_seconds', 'direct_solve_seconds',
         'csr_apply_seconds'],
        [[r.get(k) for k in ('n', 'l2_relative_error', 'fc_iterations', 'fc_setup_seconds',
          'fc_preconditioner_seconds', 'fc_solve_seconds', 'fc_apply_seconds',
          'direct_assembly_seconds', 'direct_solve_seconds', 'csr_apply_seconds')] for r in rows])
    print('rate', rate, successive, 'passes', eq_results['passes'], conv['passes'], flush=True)
    if not (eq_results['passes'] and conv['passes']):
        raise SystemExit('FC Darcy gate failed; artifacts retained')


if __name__ == '__main__':
    main()
