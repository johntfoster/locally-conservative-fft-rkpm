"""Patch test check, ``docs/FORMULATION.md`` Section 7.

The patch test asks whether the discrete operator reproduces a linear field
exactly.  Measured on the *bare* smooth-block volume stiffness, a linear field
leaves the residual

    r_I = c . int_{dOmega} Psi_I n dA ,

which is non-zero for every particle whose support meets the boundary, because
reproducing-kernel shape functions do not vanish there.  That is a property of
the unassembled operator, not a patch-test failure.

This check therefore reports a nested pair of measurements per case:

``*_interior``
    the residual at particles whose window does not touch ``dOmega``.  There the
    boundary trace is identically zero, so the number shows directly whether the
    gradient in question is linearly exact under nodal integration.
``assembled_node_error``
    the max nodal error of the *assembled* enriched system against the exact
    field.  This is the actual pass/fail patch test.

Verification category: analytical (a closed-form field must be reproduced).
"""

from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from validation.scripts.setup_metadata import darcy_setup
from rkpm import artifacts  # noqa: E402
from rkpm.cloud import perturbed_1d, perturbed_2d, uniform_1d, uniform_2d  # noqa: E402
from rkpm.domains import build_domains  # noqa: E402
from rkpm.eg import assemble_darcy, solve_darcy  # noqa: E402
from rkpm.kernel import direct_gradient_matrix  # noqa: E402
from rkpm.vci import vci_gradient  # noqa: E402

LIMITS_2D = ((0.0, 1.0), (0.0, 1.0))
LIMITS_1D = ((0.0, 1.0),)


def linear_2d(X):
    return 1.0 + 2.0 * X[:, 0] + 3.0 * X[:, 1]


def linear_1d(X):
    return 1.0 + 2.0 * X[:, 0]


def interior_mask(X, a):
    """Particles whose window lies strictly inside the unit domain."""
    return np.all((X > a) & (X < 1.0 - a), axis=1)


def stiffness(G, weight):
    """Nodal-integrated stiffness from a gradient array ``G[k, i, q]``."""
    return np.einsum("k,kiq,kjq->ij", weight, G, G)


def unassembled(X, V, a, gradient_field):
    g_vc = vci_gradient(X, gradient_field["domains"], a)["grad"]
    g_std = direct_gradient_matrix(X, X, V, a)
    mask = interior_mask(X, a)
    out = {}
    for tag, G in (("direct", g_std), ("vci", g_vc)):
        r = stiffness(G, V) @ gradient_field["exact"](X)
        out[f"{tag}_interior_error"] = float(np.max(np.abs(r[mask]))) if mask.any() else 0.0
        out[f"{tag}_full_error"] = float(np.max(np.abs(r)))
    return out


def case_2d(n, perturbed, seed=7, delta=0.3):
    X, _, a = perturbed_2d(n, n, delta=delta, seed=seed) if perturbed else uniform_2d(n, n)
    dom = build_domains(X, limits=LIMITS_2D)
    V = dom["volume"]
    exact = linear_2d
    res = unassembled(X, V, a, {"domains": dom, "exact": exact})

    st = assemble_darcy(X, 1.0, a, dom, source=None, bc=exact, limits=LIMITS_2D)
    c, o, pn = solve_darcy(st)
    res["assembled_node_error"] = float(np.max(np.abs(pn - exact(X))))
    res["assembled_enrichment_max"] = float(np.max(np.abs(o)))
    sol = np.concatenate([c, o])
    scale = float(np.max(np.abs(st["A"])) * max(float(np.max(np.abs(sol))), 1.0))
    res["assembled_relative_residual"] = float(np.max(np.abs(st["A"] @ sol - st["b"])) / scale)
    res["window_radius"] = float(a)
    res["n"] = int(X.shape[0])
    return res


def case_1d(n, perturbed, seed=7, delta=0.3):
    X, _, a = perturbed_1d(n, delta=delta, seed=seed) if perturbed else uniform_1d(n)
    dom = build_domains(X, limits=LIMITS_1D)
    V = dom["volume"]
    exact = linear_1d
    res = unassembled(X, V, a, {"domains": dom, "exact": exact})

    st = assemble_darcy(X, 1.0, a, dom, source=None, bc=exact, limits=LIMITS_1D)
    c, o, pn = solve_darcy(st)
    res["assembled_node_error"] = float(np.max(np.abs(pn - exact(X))))
    res["assembled_enrichment_max"] = float(np.max(np.abs(o)))
    sol = np.concatenate([c, o])
    scale = float(np.max(np.abs(st["A"])) * max(float(np.max(np.abs(sol))), 1.0))
    res["assembled_relative_residual"] = float(np.max(np.abs(st["A"] @ sol - st["b"])) / scale)
    res["window_radius"] = float(a)
    res["n"] = int(X.shape[0])
    return res


def main():
    cases = []
    for dim, builder, ns in (
        (2, case_2d, (8, 16, 24)),
        (1, case_1d, (16, 32, 64, 128)),
    ):
        for n in ns:
            for perturbed in (False, True):
                res = builder(n, perturbed)
                res["dim"] = dim
                res["cloud"] = "perturbed" if perturbed else "uniform"
                cases.append(res)

    direct = max(c["direct_interior_error"] for c in cases)
    vci = max(c["vci_interior_error"] for c in cases)
    assembled = max(c["assembled_node_error"] for c in cases)
    ratio = direct / vci if vci > 0 else float("inf")

    results = {
        "cases": cases,
        "setup": darcy_setup(seed=7, delta=0.3, sizes_1d=[16,32,64,128], sizes_2d=[8,16,24], mobility=1.0, source=0.0, boundary="p=1+2*x in 1D; p=1+2*x+3*y in 2D, on all sides"),
        "patch_direct_interior_error": direct,
        "patch_vci_interior_error": vci,
        "patch_assembled_node_error": assembled,
        "patch_direct_over_vci": ratio,
        "tolerance": 1.0e-11,
        "passes": bool(assembled < 1.0e-11),
    }

    path = artifacts.write_artifact("patch_test", "analytical", results)
    artifacts.write_csv(
        "patch_test",
        ["dim", "cloud", "n", "direct_interior", "vci_interior",
         "direct_full", "vci_full", "assembled_node_error"],
        [[c["dim"], c["cloud"], c["n"], c["direct_interior_error"],
          c["vci_interior_error"], c["direct_full_error"], c["vci_full_error"],
          c["assembled_node_error"]] for c in cases],
    )

    print(f"wrote {path}")
    print(f"  direct interior residual (max)  = {direct:.6e}")
    print(f"  VC     interior residual (max)  = {vci:.6e}")
    print(f"  assembled node error     (max)  = {assembled:.6e}")
    print(f"  direct / VC                     = {ratio:.3e}")
    print(f"  patch test passes               = {results['passes']}")
    for c in cases:
        print(f"    {c['dim']}D {c['cloud']:<9} n={c['n']:4d} "
              f"asm={c['assembled_node_error']:.3e} "
              f"vc={c['vci_interior_error']:.3e} "
              f"dir={c['direct_interior_error']:.3e}")

    if not results["passes"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
