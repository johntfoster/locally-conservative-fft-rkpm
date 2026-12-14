"""Seed sensitivity of manufactured pressure errors on perturbed clouds.

Measurement record (convergence category, no pass gate). The declared 8/16/32
gates of ``check_formulation_comparison.py`` use one seed. Perturbed clouds
are not nested, so a finite sequence can be nonmonotone. This study repeats the
same manufactured problem for both paths on five seeds at n = 16, 32, 64 and
records every error, the location of the largest nodal error and its distance
from the boundary. Nothing here is used to adjust a gate.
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
from rkpm.domains import boundary_facets
from rkpm.kernel import _padded_supports, basis
from rkpm.window import cubic_spline

#: A particle counts as appreciably weighted at a point when its window value
#: is at least this fraction of the window maximum phi(0).
APPRECIABLE = 0.05


def boundary_support(X, dom, a, worst):
    """Support diagnostics at boundary constraint and quadrature points."""
    V = dom['volume']
    trace = cwf.boundary_trace(dom)['nodes']
    facets = np.asarray(dom['face_center'])[boundary_facets(dom)]
    def stats(points):
        idx, vol, cnt, _ = _padded_supports(points, X, V, a)
        r = points[:, None, :] - X[idx]
        w = cubic_spline(np.linalg.norm(r, axis=2) / a)
        keep = np.arange(idx.shape[1])[None, :] < cnt[:, None]
        w = np.where(keep, w, 0.)
        M = np.einsum('mnk,mnl,mn->mkl', basis(r), basis(r), w * vol)
        return (w >= APPRECIABLE * cubic_spline(np.zeros(1))[0]).sum(axis=1), np.linalg.cond(M)
    tc, tcond = stats(trace)
    fcount, fcond = stats(facets)
    nearest = int(np.argmin(np.linalg.norm(trace - worst, axis=1)))
    return dict(min_appreciable_trace=int(tc.min()), min_appreciable_facet=int(fcount.min()),
                appreciable_at_trace_nearest_worst=int(tc[nearest]),
                max_cond_trace=float(tcond.max()), max_cond_facet=float(fcond.max()))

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
                _, _, _, p, diag = execute(path, X, dom, a, SOURCE, EXACT)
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
                    **boundary_support(X, dom, a, X[i])))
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
    results = dict(seeds=list(SEEDS), sizes=list(SIZES), cases=rows, summary=summary,
                   appreciable_window_fraction=APPRECIABLE,
                   note='measurement only; perturbed clouds are not nested; no gate is derived from this study')
    artifacts.write_artifact('perturbed_sensitivity', 'convergence', results)
    artifacts.write_csv('perturbed_sensitivity', ['path', 'seed', 'n', 'l2_relative_error', 'max_nodal_error',
                        'max_error_boundary_distance_in_spacings'],
                        [[r[k] for k in ('path', 'seed', 'n', 'l2_relative_error', 'max_nodal_error',
                          'max_error_boundary_distance_in_spacings')] for r in rows])


if __name__ == '__main__':
    main()
