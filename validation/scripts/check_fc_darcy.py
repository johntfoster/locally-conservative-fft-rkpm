"""Bounded enriched VC-NSNI Darcy problem with a Nitsche boundary in fast-convolving form.

Compares the matrix-free FC-RKPM operator of :mod:`rkpm.fc_darcy` (unit square
embedded in a periodic box, manuscript Section ``sec:fc``) with the direct sparse
assembly of :mod:`rkpm.cwf` on the same uniform particles.

Artifact ``fc_darcy_equivalence`` (implementation):
  boundary penalty constants, operator action, load and VC correction for
  variable mobility and two supports; FC GMRES versus sparse LU solutions; cell
  balance and weak boundary trace of both.
Artifact ``fc_darcy_convergence`` (convergence):
  manufactured pressure refinement solved only through the FC route, with the
  direct solution where affordable; setup, preconditioner, solve and operator-
  application timings on one thread; GMRES iterations with and without the
  boundary correction of the preconditioner.

Declared gates (fixed before execution): operator and load relative difference
< 1e-12 with the same penalty constants in both assemblies; relative difference
of the independently computed penalty constants < 1e-8 (they are eigenvalues of
a truncated local pseudo-inverse and reproduce to its conditioning, not to
roundoff); FC/direct pressure difference < 1e-8, both with shared and with
independently computed constants; FC true residual < 1e-11; FC/direct
difference of the weak boundary trace error < 1e-8; flux-relative cell balance
< 1e-7 for the iterative FC solve (it is limited by the solver residual) and
< 1e-10 for the direct solve; decreasing manufactured errors with fitted rate
>= 1.5. The boundary value is imposed weakly, so the trace error itself is a
discretization error and is recorded, not gated; the superseded point-constraint
method gated a strong trace error at 1e-10 (``validation/superseded/``).

Timings are host dependent. ``setup.timing_status`` marks a run that was not
made on the Hamilton reference host as provisional.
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
BOX_ONLY_MAX = 64
GATES = dict(operator=1.e-12, penalty=1.e-8, pressure=1.e-8, residual=1.e-11,
             trace_difference=1.e-8, fc_balance=1.e-7, direct_balance=1.e-10, min_rate=1.5)
REFERENCE_CPU = 'Ryzen AI MAX'


def cpu_model():
    try:
        with open('/proc/cpuinfo', encoding='utf-8') as stream:
            for line in stream:
                if line.startswith('model name'):
                    return line.split(':', 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or 'unrecorded'


def relative(a, b):
    return float(np.max(np.abs(a - b)) / max(np.max(np.abs(b)), np.finfo(float).tiny))


def direct_solve(n, factor, mobility, source, bc, eta=4., penalty_constants=None):
    X, V, a = uniform_2d(n, n, factor)
    t0 = time.perf_counter()
    dom = build_domains(X)
    state = cwf.assemble(X, dom, a, source=source, bc=bc, kappa=mobility(X), eta=eta,
                         penalty_constants=penalty_constants)
    assembly = time.perf_counter() - t0
    t0 = time.perf_counter()
    c, o, p = cwf.solve(state)
    solve = time.perf_counter() - t0
    return state, c, o, p, cwf.diagnostics(state, c, o), assembly, solve


def equivalence(rng):
    rows = []
    for n, factor in EQUIVALENCE_CASES:
        fc = FCDarcy(n, factor, mobility=MOBILITY, source=SOURCE, bc=EXACT)
        # Independent direct assembly: its own penalty constants.
        own, _, _, p_own, diag_own, _, _ = direct_solve(n, factor, MOBILITY, SOURCE, EXACT)
        # Direct assembly with the FC constants: operators comparable to roundoff.
        state, c, o, p, diag, _, _ = direct_solve(n, factor, MOBILITY, SOURCE, EXACT,
                                                  penalty_constants=fc.penalty_constants)
        z = rng.standard_normal(2 * n * n)
        A = state['A']
        solved = fc.solve()
        row = dict(n=n, support_radius_in_spacings=factor, box=list(fc.box),
                   boundary_segments=int(len(fc.penalty_constants)),
                   penalty_constant_min=float(fc.penalty_constants.min()),
                   penalty_constant_max=float(fc.penalty_constants.max()),
                   penalty_constant_relative_difference=relative(fc.penalty_constants, own['penalty_constants']),
                   operator_relative_difference=relative(fc.apply(z), A @ z),
                   independent_operator_relative_difference=relative(fc.apply(z), own['A'] @ z),
                   load_relative_difference=relative(fc.b, state['b']),
                   vc_correction_relative_difference=relative(fc.delta, state['op']['delta']),
                   pressure_difference=float(np.max(np.abs(solved['pressure'] - p))),
                   independent_pressure_difference=float(np.max(np.abs(solved['pressure'] - p_own))),
                   fc_residual=solved['residual'], fc_iterations=solved['iterations'],
                   fc_balance=solved['balance'],
                   fc_weak_trace_error_l2=solved['weak_trace_error_l2'],
                   fc_weak_trace_error_max=solved['weak_trace_error_max'],
                   direct_balance=max(diag['max_relative_balance_error'], diag_own['max_relative_balance_error']),
                   direct_weak_trace_error_l2=diag['weak_trace_error_l2'],
                   direct_weak_trace_error_max=diag['weak_trace_error_max'])
        row['weak_trace_difference'] = abs(row['fc_weak_trace_error_max'] - row['direct_weak_trace_error_max'])
        row['passes'] = bool(row['operator_relative_difference'] < GATES['operator']
                             and row['load_relative_difference'] < GATES['operator']
                             and row['vc_correction_relative_difference'] < GATES['operator']
                             and row['penalty_constant_relative_difference'] < GATES['penalty']
                             and row['pressure_difference'] < GATES['pressure']
                             and row['independent_pressure_difference'] < GATES['pressure']
                             and row['fc_residual'] < GATES['residual']
                             and row['weak_trace_difference'] < GATES['trace_difference']
                             and row['fc_balance'] < GATES['fc_balance']
                             and row['direct_balance'] < GATES['direct_balance'])
        rows.append(row)
        print('equivalence', {k: row[k] for k in ('n', 'support_radius_in_spacings',
              'operator_relative_difference', 'penalty_constant_relative_difference',
              'pressure_difference', 'fc_iterations', 'fc_balance', 'passes')}, flush=True)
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
        row = dict(n=n, unknowns=2 * n * n, boundary_segments=int(len(fc.penalty_constants)),
                   preconditioner_rank=int(fc.K.shape[0]), box=list(fc.box),
                   penalty_constant_min=float(fc.penalty_constants.min()),
                   penalty_constant_max=float(fc.penalty_constants.max()),
                   l2_relative_error=error, fc_setup_seconds=setup,
                   fc_penalty_seconds=fc.penalty_seconds,
                   fc_preconditioner_seconds=fc.preconditioner_seconds,
                   fc_solve_seconds=solved['seconds'], fc_iterations=solved['iterations'],
                   fc_residual=solved['residual'], fc_balance=solved['balance'],
                   fc_weak_trace_error_l2=solved['weak_trace_error_l2'],
                   fc_weak_trace_error_max=solved['weak_trace_error_max'],
                   fc_apply_seconds=float(np.median(samples)), fc_apply_samples=samples)
        if n <= BOX_ONLY_MAX:
            plain = FCDarcy(n, 2.0, mobility=one, source=SOURCE, bc=EXACT, boundary_correction=False).solve()
            row.update(fc_iterations_box_only=plain['iterations'], fc_residual_box_only=plain['residual'],
                       fc_solve_seconds_box_only=plain['seconds'])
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
                       direct_weak_trace_error_max=diag['weak_trace_error_max'],
                       weak_trace_difference=abs(solved['weak_trace_error_max'] - diag['weak_trace_error_max']),
                       penalty_constant_relative_difference=relative(fc.penalty_constants, state['penalty_constants']),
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
    trace_rate = float(np.polyfit(np.log(1 / sizes), np.log([r['fc_weak_trace_error_l2'] for r in rows]), 1)[0])
    return rows, rate, successive, trace_rate


def main():
    rng = np.random.default_rng(SEED)
    model = cpu_model()
    metadata = dict(platform=platform.platform(), python=platform.python_version(),
                    host=platform.node(), cpu_model=model,
                    timing_reference_host=bool(REFERENCE_CPU.lower() in model.lower()),
                    load_average_at_start=list(os.getloadavg()),
                    timing_status=('reference host' if REFERENCE_CPU.lower() in model.lower() else
                                   'local-host provisional: not measured on the Hamilton reference host; '
                                   'regenerate with experiments/hamilton_cpu/run.sh'),
                    theta=cwf.DEFAULT_THETA, penalty_range_tolerance=cwf.RANGE_TOLERANCE,
                    preconditioner='box inverse with Woodbury boundary correction and mean row',
                    threads={k: os.environ.get(k, 'unset') for k in
                             ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')},
                    gates=GATES, exact='1+x+sin(pi x) sin(pi y)', source='2 pi^2 sin(pi x) sin(pi y)',
                    equivalence_mobility='exp(sin(2 pi x) cos(2 pi y))', eta=4.0,
                    edge_quadrature_subdivisions=8, seed=SEED)
    eq = equivalence(rng)
    eq_results = dict(cases=eq, setup=metadata,
                      max_operator_relative_difference=max(r['operator_relative_difference'] for r in eq),
                      max_pressure_difference=max(max(r['pressure_difference'], r['independent_pressure_difference']) for r in eq),
                      max_penalty_constant_relative_difference=max(r['penalty_constant_relative_difference'] for r in eq),
                      max_independent_operator_relative_difference=max(r['independent_operator_relative_difference'] for r in eq),
                      max_fc_balance=max(r['fc_balance'] for r in eq),
                      max_direct_balance=max(r['direct_balance'] for r in eq),
                      passes=bool(all(r['passes'] for r in eq)))
    artifacts.write_artifact('fc_darcy_equivalence', 'implementation', eq_results)
    artifacts.write_csv('fc_darcy_equivalence',
        ['n', 'support_radius_in_spacings', 'operator_relative_difference', 'pressure_difference',
         'fc_iterations', 'fc_balance', 'direct_balance', 'passes'],
        [[r[k] for k in ('n', 'support_radius_in_spacings', 'operator_relative_difference',
          'pressure_difference', 'fc_iterations', 'fc_balance', 'direct_balance', 'passes')] for r in eq])
    rows, rate, successive, trace_rate = convergence(rng)
    direct_rows = [r for r in rows if 'pressure_difference' in r]
    conv = dict(cases=rows, setup=dict(metadata, sizes=list(CONVERGENCE_SIZES), direct_max=DIRECT_MAX,
                                       box_only_max=BOX_ONLY_MAX,
                                       repeats=REPEATS, support_radius_in_spacings=2.0, mobility=1.0),
                fitted_rate=rate, successive_rates=successive, weak_trace_rate=trace_rate,
                max_pressure_difference=max(r['pressure_difference'] for r in direct_rows),
                max_fc_balance=max(r['fc_balance'] for r in rows),
                max_fc_residual=max(r['fc_residual'] for r in rows),
                passes=bool(rate >= GATES['min_rate']
                            and all(np.diff([r['l2_relative_error'] for r in rows]) < 0)
                            and all(r['fc_residual'] < GATES['residual'] for r in rows)
                            and all(r['weak_trace_difference'] < GATES['trace_difference'] for r in direct_rows)
                            and all(r['penalty_constant_relative_difference'] < GATES['penalty'] for r in direct_rows)
                            and all(r['direct_balance'] < GATES['direct_balance'] for r in direct_rows)
                            and all(r['fc_balance'] < GATES['fc_balance'] for r in rows)
                            and all(r['pressure_difference'] < GATES['pressure'] for r in direct_rows)))
    artifacts.write_artifact('fc_darcy_convergence', 'convergence', conv)
    artifacts.write_csv('fc_darcy_convergence',
        ['n', 'l2_relative_error', 'fc_iterations', 'fc_iterations_box_only', 'fc_setup_seconds', 'fc_preconditioner_seconds',
         'fc_solve_seconds', 'fc_apply_seconds', 'direct_assembly_seconds', 'direct_solve_seconds',
         'csr_apply_seconds'],
        [[r.get(k) for k in ('n', 'l2_relative_error', 'fc_iterations', 'fc_iterations_box_only', 'fc_setup_seconds',
          'fc_preconditioner_seconds', 'fc_solve_seconds', 'fc_apply_seconds',
          'direct_assembly_seconds', 'direct_solve_seconds', 'csr_apply_seconds')] for r in rows])
    print('rate', rate, successive, 'passes', eq_results['passes'], conv['passes'], flush=True)
    if not (eq_results['passes'] and conv['passes']):
        raise SystemExit('FC Darcy gate failed; artifacts retained')


if __name__ == '__main__':
    main()
