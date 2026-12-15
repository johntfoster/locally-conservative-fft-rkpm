"""Seed sensitivity of manufactured pressure errors on perturbed clouds.

Measurement record (convergence category, no pass gate). The declared 8/16/32
gates of ``check_formulation_comparison.py`` use one seed. Perturbed clouds
are not nested, so a finite sequence can be nonmonotone. This study repeats the
same manufactured problem for both paths on five seeds at n = 16, 32, 64 and
records every error, the location of the largest nodal error and its distance
from the boundary. For the named path it also records the distribution of the
computed boundary penalty constants, the weak boundary trace error and the
gain from prescribed trace values to the solution. Nothing here is used to
adjust a gate.
"""
from __future__ import annotations
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from rkpm import artifacts
from rkpm.cloud import perturbed_2d
from rkpm.domains import build_domains
from validation.scripts.check_formulation_comparison import PATHS, execute
from rkpm import cwf

#: Segments whose penalty constant exceeds this value are counted; with the
#: default theta their penalty exceeds the smallest global Nitsche parameter
#: that made the operator definite on every tested cloud.
LARGE_CONSTANT = 20.0


def boundary_penalty(state):
    """Distribution of the computed segment constants and the trace-data gain."""
    constants = state['penalty_constants']
    return dict(theta=state['theta'], boundary_segments=int(len(constants)),
                penalty_constant_min=float(constants.min()),
                penalty_constant_median=float(np.median(constants)),
                penalty_constant_p90=float(np.quantile(constants, .9)),
                penalty_constant_max=float(constants.max()),
                penalty_constant_fraction_large=float(np.mean(constants > LARGE_CONSTANT)),
                trace_data_gain=cwf.trace_data_gain(state))


NO_PENALTY = dict(theta=None, boundary_segments=None, penalty_constant_min=None,
                  penalty_constant_median=None, penalty_constant_p90=None, penalty_constant_max=None,
                  penalty_constant_fraction_large=None, trace_data_gain=None,
                  weak_trace_error_l2=None, weak_trace_error_max=None)

SEEDS = (7, 19, 41, 101, 211)
SIZES = (16, 32, 64)
EXACT = lambda x: 1 + x[:, 0] + np.sin(np.pi * x[:, 0]) * np.sin(np.pi * x[:, 1])
SOURCE = lambda x: 2 * np.pi**2 * np.sin(np.pi * x[:, 0]) * np.sin(np.pi * x[:, 1])


def main():
    rows = []
    for path in PATHS:
        for seed in SEEDS:
            for n in SIZES:
                X, _, a = perturbed_2d(n, n, seed=seed)
                dom = build_domains(X)
                state, _, _, p, diag = execute(path, X, dom, a, SOURCE, EXACT)
                named = path == PATHS[1]
                affine = lambda x: 1 + 2 * x[:, 0] + 3 * x[:, 1]
                _, _, _, p_affine, _ = execute(path, X, dom, a, None, affine)
                patch_error = float(np.max(np.abs(p_affine - affine(X))))
                V = dom['volume']
                err = np.abs(p - EXACT(X))
                i = int(np.argmax(err))
                rows.append(dict(path=path, seed=seed, n=n, radius_in_spacings=a * n,
                    l2_relative_error=float(np.sqrt(np.sum(V * (p - EXACT(X))**2) / np.sum(V * EXACT(X)**2))),
                    max_nodal_error=float(err[i]), max_error_location=X[i].tolist(),
                    max_error_boundary_distance_in_spacings=float(min(X[i, 0], 1 - X[i, 0], X[i, 1], 1 - X[i, 1]) * n),
                    median_nodal_error=float(np.median(err)),
                    max_relative_balance_error=diag['max_relative_balance_error'],
                    affine_patch_error=patch_error,
                    **(dict(boundary_penalty(state), weak_trace_error_l2=diag['weak_trace_error_l2'],
                            weak_trace_error_max=diag['weak_trace_error_max']) if named else NO_PENALTY)))
                print(path, seed, n, rows[-1]['l2_relative_error'], rows[-1]['max_nodal_error'], flush=True)
    summary = {}
    for path in PATHS:
        for n in SIZES:
            e = [r['l2_relative_error'] for r in rows if r['path'] == path and r['n'] == n]
            summary[f'{path}_{n}'] = dict(path=path, n=n, median=float(np.median(e)),
                                         minimum=float(min(e)), maximum=float(max(e)))
        for seed in SEEDS:
            e = [r['l2_relative_error'] for r in rows if r['path'] == path and r['seed'] == seed]
            summary[f'{path}_seed{seed}_monotone'] = bool(np.all(np.diff(e) < 0))
    named = [r for r in rows if r['path'] == PATHS[1]]
    summary['max_trace_data_gain'] = max(r['trace_data_gain'] for r in named)
    for n in SIZES:
        summary[f'weak_trace_error_l2_median_{n}'] = float(np.median([r['weak_trace_error_l2'] for r in named if r['n'] == n]))
        summary[f'weak_trace_error_max_median_{n}'] = float(np.median([r['weak_trace_error_max'] for r in named if r['n'] == n]))
    results = dict(seeds=list(SEEDS), sizes=list(SIZES), cases=rows, summary=summary,
                   theta=cwf.DEFAULT_THETA, large_constant=LARGE_CONSTANT,
                   note='measurement only; perturbed clouds are not nested; no gate is derived from this study')
    artifacts.write_artifact('perturbed_sensitivity', 'convergence', results)
    columns = ['path', 'seed', 'n', 'l2_relative_error', 'max_nodal_error',
               'max_error_boundary_distance_in_spacings', 'trace_data_gain', 'weak_trace_error_l2',
               'penalty_constant_median', 'penalty_constant_max']
    artifacts.write_csv('perturbed_sensitivity', columns, [[r[k] for k in columns] for r in rows])


if __name__ == '__main__':
    main()
