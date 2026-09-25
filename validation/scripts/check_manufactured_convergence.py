"""Manufactured-solution convergence check, ``docs/FORMULATION.md`` Section 7.

Exact solution ``p* = sin(pi x) sin(pi y)`` on the unit square with
``q = 2 pi^2 p*``, Dirichlet data taken from ``p*``.  The total enriched nodal
discrete solution is compared against ``p*`` at the particles, weighted by the
nodal-domain volumes.

The reported rate is the least-squares fit of ``log e`` against ``log h`` over
the whole sequence; it is measured, not assumed.  The ``H1`` column is
informational and uses the variationally consistent gradient, which is the
gradient the method actually integrates.

Verification category: convergence.
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from validation.scripts.setup_metadata import darcy_setup
from rkpm import artifacts  # noqa: E402
from rkpm.cloud import perturbed_2d, uniform_2d  # noqa: E402
from rkpm.domains import build_domains  # noqa: E402
from rkpm.eg import assemble_darcy, solve_darcy  # noqa: E402
from rkpm.vci import vci_gradient  # noqa: E402

LIMITS = ((0.0, 1.0), (0.0, 1.0))
SIZES = (8, 16, 32, 64)
SEED = 7
DELTA = 0.3


def exact(X):
    return np.sin(np.pi * X[:, 0]) * np.sin(np.pi * X[:, 1])


def exact_grad(X):
    g = np.empty_like(X)
    g[:, 0] = np.pi * np.cos(np.pi * X[:, 0]) * np.sin(np.pi * X[:, 1])
    g[:, 1] = np.pi * np.sin(np.pi * X[:, 0]) * np.cos(np.pi * X[:, 1])
    return g


def source(X):
    return 2.0 * np.pi**2 * np.sin(np.pi * X[:, 0]) * np.sin(np.pi * X[:, 1])


def fit_rate(hs, errs):
    """Least-squares slope of ``log e`` against ``log h``."""
    return float(np.polyfit(np.log(np.asarray(hs)), np.log(np.asarray(errs)), 1)[0])


def solve_case(n, perturbed):
    if perturbed:
        X, _, a = perturbed_2d(n, n, delta=DELTA, seed=SEED)
    else:
        X, _, a = uniform_2d(n, n)
    dom = build_domains(X, limits=LIMITS)
    V = dom["volume"]

    st = assemble_darcy(X, 1.0, a, dom, source=source, bc=exact, limits=LIMITS)
    c, o, pn = solve_darcy(st)

    u = exact(X)
    err = pn - u
    l2 = math.sqrt(float(np.sum(V * err**2)) / float(np.sum(V * u**2)))

    grad_h = np.einsum("jiq,i->jq", vci_gradient(X, dom, a)["grad"], c)
    gex = exact_grad(X)
    num = float(np.sum(V * np.sum((grad_h - gex) ** 2, axis=1)))
    den = float(np.sum(V * np.sum(gex**2, axis=1)))
    h1 = math.sqrt(num / den)

    return {
        "n": int(X.shape[0]),
        "cloud": "perturbed" if perturbed else "uniform",
        "h": 1.0 / n,
        "window_radius": float(a),
        "l2_relative_error": l2,
        "h1_relative_error": h1,
        "enrichment_max": float(np.max(np.abs(o))),
        "dirichlet_nodes": int(st["bc_nodes"].size),
    }


def main():
    cases = []
    for perturbed in (False, True):
        for n in SIZES:
            res = solve_case(n, perturbed)
            cases.append(res)
            print(f"  solved {res['cloud']:<9} n={res['n']:5d} h={res['h']:.4f} "
                  f"L2={res['l2_relative_error']:.6e} H1={res['h1_relative_error']:.6e}")

    def series(cloud, key):
        sel = [c for c in cases if c["cloud"] == cloud]
        hs = [c["h"] for c in sel]
        es = [c[key] for c in sel]
        return hs, es

    rate_regular = fit_rate(*series("uniform", "l2_relative_error"))
    rate_perturbed = fit_rate(*series("perturbed", "l2_relative_error"))
    finest = max(c["l2_relative_error"] for c in cases if c["h"] == 1.0 / max(SIZES))

    results = {
        "cases": cases,
        "setup": darcy_setup(mobility=1.0, boundary="sin(pi*x)*sin(pi*y) on all sides", source="2*pi**2*sin(pi*x)*sin(pi*y)"),
        "sizes": list(SIZES),
        "seed": SEED,
        "delta": DELTA,
        "conv_rate_regular": rate_regular,
        "conv_rate_perturbed": rate_perturbed,
        "conv_error_finest": float(finest),
        "expected_rate": 2.0,
    }

    path = artifacts.write_artifact("manufactured_convergence", "convergence", results)
    artifacts.write_csv(
        "manufactured_convergence",
        ["cloud", "n", "h", "l2_relative_error", "h1_relative_error", "enrichment_max"],
        [[c["cloud"], c["n"], c["h"], c["l2_relative_error"],
          c["h1_relative_error"], c["enrichment_max"]] for c in cases],
    )

    print(f"wrote {path}")
    print(f"  L2 rate, uniform   = {rate_regular:.4f}  (expected 2)")
    print(f"  L2 rate, perturbed = {rate_perturbed:.4f}  (expected 2)")
    print(f"  finest L2 error    = {finest:.6e}")


if __name__ == "__main__":
    main()
