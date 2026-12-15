"""Computed Nitsche boundary penalty of the VC-NSNI path: constants, definiteness, gain.

The boundary value is imposed by symmetric Nitsche terms on the total pressure
with one penalty ``gamma_s = theta C_s`` per boundary segment, ``C_s`` from the
local eigenproblem of :func:`rkpm.cwf.segment_penalty_constants`. This check
records what the choice ``theta = 4`` rests on:

* the distribution of ``C_s`` on every cloud;
* the smallest ``theta`` for which the symmetric part of the enriched operator,
  restricted to the mean-free subspace, is positive definite (bisection with
  Cholesky factorizations, relative resolution ``THETA_RESOLUTION``), on two
  populations of 40 perturbed clouds at ``n = 32``, on the five sensitivity
  seeds at ``n = 16, 32, 64``, on the uniform lattice and in one dimension;
* a ``theta`` sweep on the fifteen sensitivity cases (errors, weak trace error,
  balance, affine patch error, definiteness) and the gain from prescribed trace
  values to the solution at the default ``theta``;
* the sensitivity to the relative eigenvalue floor that defines the range of
  the local energy (``rkpm.cwf.RANGE_TOLERANCE``, 1e-10): on the fifteen
  sensitivity cases the floor is moved to 1e-8 and to 1e-12 and the largest
  per-segment relative change of ``C_s``, the change of the largest ``C_s`` of
  the cloud and the changes of the L2 and maximum nodal errors are recorded.

Declared gates (fixed before execution): the operator is positive definite at
the default ``theta`` on every cloud of the study; the trace-data gain at the
default ``theta`` is at most ``GAIN_LIMIT`` on the fifteen sensitivity cases.
The sweep and the tolerance sensitivity are measurements.

The dense factorizations are independent per cloud. ``RKPM_WORKERS`` (default
1) distributes clouds over processes; the results do not depend on it.

Verification category: implementation.
"""
from __future__ import annotations

import os
import sys
import time
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from rkpm import artifacts, cwf  # noqa: E402
from rkpm.cloud import perturbed_1d, perturbed_2d, uniform_1d, uniform_2d  # noqa: E402
from rkpm.domains import build_domains  # noqa: E402

POPULATION_N = 32
POPULATIONS = (('first', tuple(range(1, 41))), ('second', tuple(range(1001, 1041))))
SENSITIVITY_SEEDS = (7, 19, 41, 101, 211)
SENSITIVITY_SIZES = (16, 32, 64)
LATTICE_SIZES = (8, 16, 32)
ONE_D_SIZES = (16, 32, 64)
THETA_SWEEP = (2.0, 3.0, 4.0, 6.0, 8.0)
THETA_BRACKET = (0.25, 16.0)
THETA_RESOLUTION = 1.02
GAIN_LIMIT = 50.0
LARGE_CONSTANT = 20.0
RANGE_TOLERANCES = (1.e-8, 1.e-12)
RANGE_STUDY_SIZES = (16, 32, 64)
#: The dense definiteness bisection of the floor study is limited to these sizes.
RANGE_THRESHOLD_MAX_N = 32
EXACT = lambda x: 1 + x[:, 0] + np.sin(np.pi * x[:, 0]) * np.sin(np.pi * x[:, 1])
SOURCE = lambda x: 2 * np.pi**2 * np.sin(np.pi * x[:, 0]) * np.sin(np.pi * x[:, 1])
AFFINE = lambda x: 1 + 2 * x[:, 0] + 3 * x[:, 1]


def cloud(kind, seed, n):
    if kind == 'perturbed_2d':
        X, _, a = perturbed_2d(n, n, seed=seed)
    elif kind == 'uniform_2d':
        X, _, a = uniform_2d(n, n)
    elif kind == 'perturbed_1d':
        X, _, a = perturbed_1d(n, seed=seed)
    else:
        X, _, a = uniform_1d(n)
    return X, build_domains(X), a


def reduced_symmetric(matrix, gauge):
    """Symmetric part restricted to ``{gauge . x = 0}`` by one Householder reflector."""
    dense = matrix.toarray()
    dense = .5 * (dense + dense.T)
    u = gauge / np.linalg.norm(gauge)
    v = u.copy()
    v[0] -= 1.
    norm = np.linalg.norm(v)
    if norm > 0:
        v /= norm
        dense -= 2 * np.outer(v, v @ dense)
        dense -= 2 * np.outer(dense @ v, v)
    return dense[1:, 1:]


def positive_definite(matrix):
    try:
        np.linalg.cholesky(matrix)
        return True
    except np.linalg.LinAlgError:
        return False


def definiteness_threshold(state):
    """Smallest theta with a positive definite reduced operator (monotone in theta)."""
    unit = cwf.assemble(state['X'], state['domains'], state['radius'], bc=lambda x: np.zeros(len(x)),
                        theta=1., penalty_constants=state['penalty_constants'])
    zero = cwf.assemble(state['X'], state['domains'], state['radius'], bc=lambda x: np.zeros(len(x)),
                        theta=0., penalty_constants=state['penalty_constants'])
    base = reduced_symmetric(zero['A'], zero['gauge'])
    slope = reduced_symmetric(unit['A'] - zero['A'], zero['gauge'])
    lo, hi = THETA_BRACKET
    if not positive_definite(base + hi * slope):
        return None
    if positive_definite(base + lo * slope):
        return lo
    while hi / lo > THETA_RESOLUTION:
        mid = float(np.sqrt(lo * hi))
        if positive_definite(base + mid * slope):
            hi = mid
        else:
            lo = mid
    return hi


def constants_summary(constants):
    return dict(boundary_segments=int(len(constants)), penalty_constant_min=float(constants.min()),
                penalty_constant_median=float(np.median(constants)),
                penalty_constant_p90=float(np.quantile(constants, .9)),
                penalty_constant_max=float(constants.max()),
                penalty_constant_fraction_large=float(np.mean(constants > LARGE_CONSTANT)))


def threshold_case(args):
    kind, seed, n = args
    X, dom, a = cloud(kind, seed, n)
    state = cwf.assemble(X, dom, a, bc=lambda x: np.zeros(len(x)))
    state.update(domains=dom, radius=a)
    threshold = definiteness_threshold(state)
    row = dict(cloud=kind, seed=seed, n=n, theta_threshold=threshold, **constants_summary(state['penalty_constants']))
    row['positive_definite_at_default'] = bool(threshold is not None and threshold <= cwf.DEFAULT_THETA)
    return row


def sweep_case(args):
    seed, n = args
    X, dom, a = cloud('perturbed_2d', seed, n)
    V = dom['volume']
    constants = None
    rows = []
    for theta in THETA_SWEEP:
        state = cwf.assemble(X, dom, a, source=SOURCE, bc=EXACT, theta=theta, penalty_constants=constants)
        constants = state['penalty_constants']
        c, o, p = cwf.solve(state)
        diag = cwf.diagnostics(state, c, o)
        error = np.asarray(p, dtype=float) - EXACT(X)
        worst = int(np.argmax(np.abs(error)))
        affine = cwf.assemble(X, dom, a, bc=AFFINE, theta=theta, penalty_constants=constants)
        _, _, pa = cwf.solve(affine)
        row = dict(seed=seed, n=n, theta=theta,
                   l2_relative_error=float(np.sqrt(np.sum(V * error**2) / np.sum(V * EXACT(X)**2))),
                   max_nodal_error=float(abs(error[worst])),
                   max_error_boundary_distance_in_spacings=float(
                       min(X[worst, 0], 1 - X[worst, 0], X[worst, 1], 1 - X[worst, 1]) * n),
                   weak_trace_error_l2=diag['weak_trace_error_l2'],
                   weak_trace_error_max=diag['weak_trace_error_max'],
                   max_relative_balance_error=diag['max_relative_balance_error'],
                   affine_patch_error=float(np.max(np.abs(np.asarray(pa, dtype=float) - AFFINE(X)))),
                   penalty_gamma_median=float(np.median(state['penalty_gamma'])),
                   penalty_gamma_max=float(state['penalty_gamma'].max()),
                   trace_data_gain=cwf.trace_data_gain(state) if theta == cwf.DEFAULT_THETA else None)
        rows.append(row)
    return rows


def errors(X, V, p):
    error = np.abs(np.asarray(p, dtype=float) - EXACT(X))
    return float(np.sqrt(np.sum(V * error**2) / np.sum(V * EXACT(X)**2))), float(error.max())


def range_case(args):
    """Constants and errors with the eigenvalue floor moved from its declared value."""
    seed, n = args
    X, dom, a = cloud('perturbed_2d', seed, n)
    V = dom['volume']
    reference = cwf.assemble(X, dom, a, source=SOURCE, bc=EXACT)
    _, _, p = cwf.solve(reference)
    l2_reference, max_reference = errors(X, V, p)
    op, bd = reference['op'], reference['boundary']
    rows = []
    for tolerance in RANGE_TOLERANCES:
        constants = cwf.segment_penalty_constants(
            op['G'], op['H'], V, op['moments'], op['tensor'], bd['flux'], bd['weights'], bd['group'],
            bd['h'], bd['normal_mobility'], range_tolerance=tolerance)
        state = cwf.assemble(X, dom, a, source=SOURCE, bc=EXACT, penalty_constants=constants)
        _, _, p = cwf.solve(state)
        l2, worst = errors(X, V, p)
        state.update(domains=dom, radius=a)
        ratio = constants / reference['penalty_constants']
        largest = float(reference['penalty_constants'].max())
        rows.append(dict(seed=seed, n=n, range_tolerance=tolerance,
                         reference_range_tolerance=cwf.RANGE_TOLERANCE,
                         max_relative_change=float(np.max(np.abs(ratio - 1))),
                         median_relative_change=float(np.median(np.abs(ratio - 1))),
                         segments_changed_by_one_percent=int(np.sum(np.abs(ratio - 1) > .01)),
                         boundary_segments=int(len(constants)),
                         penalty_constant_max=float(constants.max()),
                         penalty_constant_max_reference=largest,
                         largest_constant_relative_change=float(abs(constants.max() / largest - 1)),
                         theta_threshold=definiteness_threshold(state) if n <= RANGE_THRESHOLD_MAX_N else None,
                         l2_relative_error=l2, l2_relative_error_reference=l2_reference,
                         l2_error_relative_change=float(abs(l2 / l2_reference - 1)),
                         max_nodal_error=worst, max_nodal_error_reference=max_reference,
                         max_nodal_error_relative_change=float(abs(worst / max_reference - 1))))
    return rows


def run(function, cases):
    workers = int(os.environ.get('RKPM_WORKERS', '1'))
    if workers <= 1:
        return [function(case) for case in cases]
    with Pool(workers) as pool:
        return pool.map(function, cases, chunksize=1)


def main():
    start = time.perf_counter()
    thresholds = []
    for name, seeds in POPULATIONS:
        rows = run(threshold_case, [('perturbed_2d', seed, POPULATION_N) for seed in seeds])
        for row in rows:
            row['study'] = 'population_' + name
        thresholds += rows
        print('population', name, 'threshold max', max(r['theta_threshold'] for r in rows), flush=True)
    for study, cases in (('sensitivity', [('perturbed_2d', s, n) for n in SENSITIVITY_SIZES for s in SENSITIVITY_SEEDS]),
                         ('lattice', [('uniform_2d', 0, n) for n in LATTICE_SIZES]),
                         ('one_dimensional', [(kind, 7, n) for kind in ('uniform_1d', 'perturbed_1d') for n in ONE_D_SIZES])):
        rows = run(threshold_case, cases)
        for row in rows:
            row['study'] = study
        thresholds += rows
        print(study, 'threshold max', max(r['theta_threshold'] for r in rows), flush=True)
    sweep = [row for rows in run(sweep_case, [(s, n) for n in SENSITIVITY_SIZES for s in SENSITIVITY_SEEDS]) for row in rows]
    by_cloud = {(r['seed'], r['n']): r['theta_threshold'] for r in thresholds if r['study'] == 'sensitivity'}
    for row in sweep:
        row['positive_definite'] = bool(row['theta'] >= by_cloud[(row['seed'], row['n'])])
    print('sweep complete', flush=True)
    ranges = [row for rows in run(range_case, [(s, n) for n in RANGE_STUDY_SIZES for s in SENSITIVITY_SEEDS]) for row in rows]

    def summary(study):
        rows = [r for r in thresholds if r['study'] == study]
        values = [r['theta_threshold'] for r in rows]
        return dict(clouds=len(rows), theta_threshold_min=min(values), theta_threshold_median=float(np.median(values)),
                    theta_threshold_max=max(values),
                    penalty_constant_min=min(r['penalty_constant_min'] for r in rows),
                    penalty_constant_median_of_medians=float(np.median([r['penalty_constant_median'] for r in rows])),
                    penalty_constant_p90_median=float(np.median([r['penalty_constant_p90'] for r in rows])),
                    penalty_constant_max=max(r['penalty_constant_max'] for r in rows),
                    penalty_constant_fraction_large_median=float(np.median([r['penalty_constant_fraction_large'] for r in rows])),
                    all_positive_definite_at_default=bool(all(r['positive_definite_at_default'] for r in rows)))
    studies = {study: summary(study) for study in
               ('population_first', 'population_second', 'sensitivity', 'lattice', 'one_dimensional')}
    sweep_summary = {}
    for theta in THETA_SWEEP:
        rows = [r for r in sweep if r['theta'] == theta]
        item = dict(theta=theta, positive_definite_cases=sum(r['positive_definite'] for r in rows), cases=len(rows),
                    monotone_seeds=sum(bool(np.all(np.diff([r['l2_relative_error'] for r in sorted(
                        (q for q in rows if q['seed'] == seed), key=lambda q: q['n'])]) < 0)) for seed in SENSITIVITY_SEEDS),
                    max_nodal_error=max(r['max_nodal_error'] for r in rows),
                    max_affine_patch_error=max(r['affine_patch_error'] for r in rows),
                    max_relative_balance_error=max(r['max_relative_balance_error'] for r in rows))
        for n in SENSITIVITY_SIZES:
            item[f'median_l2_{n}'] = float(np.median([r['l2_relative_error'] for r in rows if r['n'] == n]))
            item[f'median_weak_trace_l2_{n}'] = float(np.median([r['weak_trace_error_l2'] for r in rows if r['n'] == n]))
        sweep_summary[f'theta_{theta:g}'] = item
    gains = [r['trace_data_gain'] for r in sweep if r['theta'] == cwf.DEFAULT_THETA]
    perturbed = [r for r in thresholds if r['cloud'] == 'perturbed_2d']
    range_summary = {}
    for tolerance in RANGE_TOLERANCES:
        rows = [r for r in ranges if r['range_tolerance'] == tolerance]
        bounded = [r['theta_threshold'] for r in rows if r['theta_threshold'] is not None]
        range_summary[f'{tolerance:g}'] = dict(
            range_tolerance=tolerance, cases=len(rows),
            max_relative_change=max(r['max_relative_change'] for r in rows),
            min_of_case_max_relative_change=min(r['max_relative_change'] for r in rows),
            largest_constant_relative_change=max(r['largest_constant_relative_change'] for r in rows),
            l2_error_relative_change=max(r['l2_error_relative_change'] for r in rows),
            max_nodal_error_relative_change=max(r['max_nodal_error_relative_change'] for r in rows),
            segments_changed_by_one_percent=sum(r['segments_changed_by_one_percent'] for r in rows),
            segments=sum(r['boundary_segments'] for r in rows),
            theta_threshold_cases=len(bounded),
            theta_threshold_max=max(bounded), theta_threshold_min=min(bounded))
    all_thresholds = [r['theta_threshold'] for r in thresholds]
    definite = bool(all(r['positive_definite_at_default'] for r in thresholds))
    results = dict(
        setup=dict(theta=cwf.DEFAULT_THETA, range_tolerance=cwf.RANGE_TOLERANCE, population_n=POPULATION_N,
                   populations={name: [seeds[0], seeds[-1]] for name, seeds in POPULATIONS},
                   population_size=len(POPULATIONS[0][1]),
                   sensitivity_seeds=list(SENSITIVITY_SEEDS), sensitivity_sizes=list(SENSITIVITY_SIZES),
                   lattice_sizes=list(LATTICE_SIZES), one_dimensional_sizes=list(ONE_D_SIZES),
                   theta_sweep=list(THETA_SWEEP), theta_bracket=list(THETA_BRACKET),
                   theta_resolution=THETA_RESOLUTION, gain_limit=GAIN_LIMIT, large_constant=LARGE_CONSTANT,
                   range_tolerances=list(RANGE_TOLERANCES), range_study_sizes=list(RANGE_STUDY_SIZES),
                   range_threshold_max_n=RANGE_THRESHOLD_MAX_N,
                   workers=int(os.environ.get('RKPM_WORKERS', '1')),
                   eta=4.0, delta=0.3, exact='1+x+sin(pi x) sin(pi y)',
                   definiteness='Cholesky of the symmetric part of the enriched matrix on the subspace of zero volume-weighted mean of the smooth coefficients'),
        thresholds=thresholds, studies=studies, sweep=sweep, sweep_summary=sweep_summary,
        range_tolerance_study=ranges, range_tolerance_summary=range_summary,
        clouds=len(thresholds), perturbed_clouds=len(perturbed),
        theta_threshold_max=max(all_thresholds),
        theta_threshold_perturbed_min=min(r['theta_threshold'] for r in perturbed),
        theta_threshold_perturbed_max=max(r['theta_threshold'] for r in perturbed),
        theta_margin=cwf.DEFAULT_THETA / max(all_thresholds),
        max_trace_data_gain=max(gains), median_trace_data_gain=float(np.median(gains)),
        gates=dict(positive_definite_at_default_theta=definite, gain_limit=GAIN_LIMIT,
                   gain_within_limit=bool(max(gains) <= GAIN_LIMIT)),
        seconds=time.perf_counter() - start,
        passes=bool(definite and max(gains) <= GAIN_LIMIT))
    path = artifacts.write_artifact('nitsche_penalty', 'implementation', results)
    columns = ['study', 'cloud', 'seed', 'n', 'theta_threshold', 'penalty_constant_min', 'penalty_constant_median',
               'penalty_constant_p90', 'penalty_constant_max', 'penalty_constant_fraction_large',
               'positive_definite_at_default']
    artifacts.write_csv('nitsche_penalty', columns, [[r[k] for k in columns] for r in thresholds])
    print(path)
    for name, item in studies.items():
        print(name, item)
    for name, item in sweep_summary.items():
        print(name, item)
    print('range tolerance', range_summary)
    print('gain max', max(gains), 'threshold max', max(all_thresholds), 'passes', results['passes'])
    if not results['passes']:
        raise SystemExit('Nitsche penalty gate failed; artifact retained')


if __name__ == '__main__':
    main()
