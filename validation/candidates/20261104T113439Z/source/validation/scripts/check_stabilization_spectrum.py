"""Stabilization spectrum check, ``docs/FORMULATION.md`` Section 7.

Measurement, not the anticipated result
---------------------------------------
The anticipated finding was that nodally integrated gradients leave *spurious
near-null modes* that stabilization removes.  On the clouds tested here that is
**not what happens**, and this check reports the measurement:

* the smooth-block stiffness has exactly one null eigenvalue -- the constant
  mode -- with and without stabilization.  No spurious modes appear below
  ``1e-10 * lambda_max`` at any tested size or distortion, so the operator is
  never rank deficient and stabilization is not needed for solvability;
* the VC correction *degrades* conditioning relative to direct nodal
  gradients, which is expected, because it replaces the pointwise gradient by a
  domain-averaged one and therefore acts as a smoother;
* the gradient-difference stabilization recovers most of that loss, which is
  its actual measured effect here.

The macro names ``NullModeDirect`` / ``NullModeStabilized`` are retained for the
manuscript contract, and their measured values are 0 and 0.  The genuine effect
is carried by ``CondDirect`` / ``CondStabilized`` / ``CondImprovement``.

Conditioning is reported with the null mode excluded: including a null mode
makes ``cond`` a ratio against its own round-off and therefore meaningless.

Verification category: implementation.
"""

from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from validation.scripts.setup_metadata import darcy_setup
from rkpm import artifacts  # noqa: E402
from rkpm.cloud import perturbed_2d, uniform_2d  # noqa: E402
from rkpm.domains import build_domains  # noqa: E402
from rkpm.vci import spurious_modes, volume_stiffness  # noqa: E402

TOL = 1.0e-10
LIMITS = ((0.0, 1.0), (0.0, 1.0))


def spectrum(K):
    """Null-mode count, null-excluded conditioning, and the null residual."""
    ev = np.sort(np.abs(np.linalg.eigvalsh(K)))
    lmax = float(ev[-1])
    below = int(np.sum(ev < TOL * lmax))
    # Round-off floor: an exact null mode appears at ~eps * lmax.
    floor = 1.0e-12 * lmax
    nonzero = ev[ev > floor]
    lam1 = float(nonzero[0]) if nonzero.size else 0.0
    cond = lmax / lam1 if lam1 > 0.0 else float("inf")
    return {
        "eigenvalues_below_tol": below,
        "excluding_constant_mode": max(below - 1, 0),
        "lambda_max": lmax,
        "lambda_min_nonzero": lam1,
        "condition_excluding_null": float(cond),
    }


def case(n, perturbed, seed=7, delta=0.3):
    X, _, a = perturbed_2d(n, n, delta=delta, seed=seed) if perturbed else uniform_2d(n, n)
    dom = build_domains(X, limits=LIMITS)
    out = {"n": int(X.shape[0]), "cloud": "perturbed" if perturbed else "uniform",
           "delta": delta if perturbed else 0.0}
    for tag, alpha in (("direct", 0.0), ("stabilized", 1.0)):
        K = volume_stiffness(X, dom, a, kappa=1.0, alpha=alpha)["K"]
        stats = spectrum(K)
        out[f"{tag}_constant_mode_residual"] = float(np.max(np.abs(K @ np.ones(X.shape[0]))))
        for key, value in stats.items():
            out[f"{tag}_{key}"] = value
    out["cond_improvement"] = (
        out["direct_condition_excluding_null"] / out["stabilized_condition_excluding_null"]
        if out["stabilized_condition_excluding_null"] > 0 else float("inf")
    )
    return out


def main():
    cases = [case(n, perturbed)
             for n in (16, 24, 32)
             for perturbed in (True, False)]

    perturbed = [c for c in cases if c["cloud"] == "perturbed"]
    results = {
        "cases": cases,
        "setup": darcy_setup(seed=7, delta=0.3, sizes=[16,24,32], alpha=[0.0,1.0], eigenvalue_floor_relative=1.0e-12, mobility=1.0, boundary="unconstrained smooth volume block; no boundary penalty"),
        "null_modes_direct": max(c["direct_excluding_constant_mode"] for c in cases),
        "null_modes_stabilized": max(c["stabilized_excluding_constant_mode"] for c in cases),
        "cond_direct": max(c["direct_condition_excluding_null"] for c in perturbed),
        "cond_stabilized": max(c["stabilized_condition_excluding_null"] for c in perturbed),
        "cond_improvement": min(c["cond_improvement"] for c in perturbed),
        "tolerance_relative": TOL,
        "physical_null_space_dimension": 1,
        "finding": (
            "No spurious near-null modes were measured, with or without "
            "stabilization, beyond the single constant mode; the operator is not "
            "rank deficient on the tested clouds. The measured effect of the "
            "gradient-difference stabilization is a reduction of the "
            "null-excluded condition number, not the removal of spurious modes."
        ),
    }

    path = artifacts.write_artifact("stabilization_spectrum", "implementation", results)
    artifacts.write_csv(
        "stabilization_spectrum",
        ["cloud", "n", "null_direct", "null_stabilized",
         "cond_direct", "cond_stabilized", "improvement"],
        [[c["cloud"], c["n"], c["direct_excluding_constant_mode"],
          c["stabilized_excluding_constant_mode"],
          c["direct_condition_excluding_null"],
          c["stabilized_condition_excluding_null"],
          c["cond_improvement"]] for c in cases],
    )

    print(f"wrote {path}")
    print(f"  null modes (excl. constant), direct     = {results['null_modes_direct']}")
    print(f"  null modes (excl. constant), stabilized = {results['null_modes_stabilized']}")
    print(f"  cond direct (worst perturbed)           = {results['cond_direct']:.3e}")
    print(f"  cond stabilized (worst perturbed)       = {results['cond_stabilized']:.3e}")
    for c in cases:
        print(f"    {c['cloud']:<9} n={c['n']:4d} "
              f"null={c['direct_excluding_constant_mode']}/{c['stabilized_excluding_constant_mode']} "
              f"cond={c['direct_condition_excluding_null']:.3e}"
              f"->{c['stabilized_condition_excluding_null']:.3e} "
              f"({c['cond_improvement']:.2f}x)")


if __name__ == "__main__":
    main()
