"""FFT/stencil equivalence check, ``docs/FORMULATION.md`` Section 7.

On a periodic uniform lattice the reproducing-kernel operator is a circular
convolution, so it can be applied either by the explicit support sum or with one
forward and one inverse FFT.  The two routes must agree to round-off; that
agreement is what substantiates the ``O(n log n)`` claim rather than assuming it.

The stencil is additionally compared against the nodal shape functions of
:mod:`rkpm.kernel` for an interior particle, which ties the convolution
reformulation back to the actual reproducing-kernel operator.

For a non-periodic lattice the convolution wraps, so the fraction of particles
lying within one window radius of the boundary is reported: those are the rows
the periodic operator cannot represent.

Verification category: implementation.
"""

from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from rkpm import artifacts  # noqa: E402
from rkpm.cloud import uniform_2d  # noqa: E402
from rkpm.fft import (  # noqa: E402
    apply_direct,
    apply_fft,
    periodic_operator,
    stencil_matches_rkpm,
    timing,
)

GRID_N = 64
SEED = 20260924
LIMITS = ((0.0, 1.0), (0.0, 1.0))


def boundary_fraction(n, radius_factor=2.0):
    """Fraction of lattice particles within one window radius of ``dOmega``."""
    X, _, a = uniform_2d(n, n)
    near = np.any((X < a) | (X > 1.0 - a), axis=1)
    return float(np.mean(near))


def main():
    op = periodic_operator(GRID_N, 2.0 / GRID_N, dim=2)
    grid = np.stack(
        np.meshgrid(*[np.arange(GRID_N) / GRID_N for _ in range(2)], indexing="ij"),
        axis=-1,
    )

    smooth = np.sin(np.pi * grid[..., 0]) * np.sin(np.pi * grid[..., 1])
    rng = np.random.default_rng(SEED)
    random_field = rng.random(smooth.shape)

    # "Interior rows" are those whose support does not wrap; the direct sum and
    # the FFT both apply the *circular* convolution, so they agree everywhere,
    # and restricting to the interior is the conservative statement.
    interior = slice(3, GRID_N - 3)
    per_field = {}
    for tag, field in (("smooth", smooth), ("random", random_field)):
        yf = apply_fft(op, field)
        yd = apply_direct(op, field)
        full = float(np.max(np.abs(yf - yd)) / np.max(np.abs(yd)))
        inner = float(np.max(np.abs(yf[interior, interior] - yd[interior, interior]))
                      / np.max(np.abs(yd)))
        per_field[tag] = {
            "max_abs_difference": float(np.max(np.abs(yf - yd))),
            "max_relative_difference": full,
            "interior_relative_difference": inner,
        }

    stencil_error = stencil_matches_rkpm(GRID_N, 2.0 / GRID_N, dim=2)
    frac = boundary_fraction(GRID_N)

    timings = {}
    for dim, n in ((1, 4096), (2, 1024)):
        t = timing(dim=dim, n=n, repeats=3)
        timings[f"{dim}d_{n}"] = {
            "t_direct": t["t_direct"],
            "t_fft": t["t_fft"],
            "speedup": t["speedup"],
            "error": t["error"],
        }

    max_rel = max(v["max_relative_difference"] for v in per_field.values())

    results = {
        "grid_n_per_direction": GRID_N,
        "seed": SEED,
        "fields": per_field,
        "fft_max_relative_error": max_rel,
        "stencil_vs_rkpm_error": stencil_error,
        "boundary_fraction_within_radius": frac,
        "timings": timings,
        "timing_note": "wall clock, machine dependent; informational only",
        "passes": bool(max_rel < 1.0e-12),
    }

    path = artifacts.write_artifact("fft_equivalence", "implementation", results)
    artifacts.write_csv(
        "fft_equivalence",
        ["field", "max_abs_difference", "max_relative_difference",
         "interior_relative_difference"],
        [[tag, v["max_abs_difference"], v["max_relative_difference"],
          v["interior_relative_difference"]] for tag, v in per_field.items()],
    )

    print(f"wrote {path}")
    print(f"  grid N per direction      = {GRID_N}")
    print(f"  max relative FFT error    = {max_rel:.6e}")
    print(f"  stencil vs RKPM error     = {stencil_error:.6e}")
    print(f"  boundary fraction         = {frac:.6f}")
    for tag, v in per_field.items():
        print(f"    {tag:<7} rel={v['max_relative_difference']:.3e} "
              f"interior={v['interior_relative_difference']:.3e}")
    for tag, t in timings.items():
        print(f"    timing {tag:<8} direct={t['t_direct']:.4e}s "
              f"fft={t['t_fft']:.4e}s speedup={t['speedup']:.2f}")


if __name__ == "__main__":
    main()
