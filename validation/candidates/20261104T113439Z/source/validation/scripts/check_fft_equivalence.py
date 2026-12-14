"""FFT/stencil equivalence check, ``docs/FORMULATION.md`` Section 7.

On a periodic uniform lattice the reproducing-kernel operator is a circular
convolution, so it can be applied either by the explicit support sum or with one
forward and one inverse FFT.  The two routes must agree to round-off; that
agreement verifies algebraic equivalence, not an asymptotic or universal speedup.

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
import platform
from pathlib import Path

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


def cpu_model():
    """Best-effort hardware observation; unavailable platforms remain explicit."""
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.lower().startswith("model name"):
                return line.partition(":")[2].strip()
    except OSError:
        pass
    return platform.processor().strip() or "unavailable"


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

    derivatives = {}
    for dim in (1, 2):
        coords = np.meshgrid(*[np.arange(GRID_N) / GRID_N for _ in range(dim)], indexing="ij")
        periodic_smooth = sum(np.sin(2 * np.pi * x) for x in coords)
        random_values = rng.random((GRID_N,) * dim)
        for axis in range(dim):
            derivative_op = periodic_operator(GRID_N, 2.0 / GRID_N, dim=dim, derivative=axis)
            kernel_error = stencil_matches_rkpm(GRID_N, 2.0 / GRID_N, dim=dim, derivative=axis)
            moment = np.einsum("n,nd->d", derivative_op["values"],
                               derivative_op["offsets"] * derivative_op["h"])
            moment_error = float(np.max(np.abs(moment - np.eye(dim)[axis])))
            for tag, field in (("smooth", periodic_smooth), ("random", random_values)):
                yd = apply_direct(derivative_op, field)
                yf = apply_fft(derivative_op, field)
                relative = float(np.max(np.abs(yf - yd)) / np.max(np.abs(yd)))
                derivatives[f"{dim}d_axis{axis}_{tag}"] = {
                    "dim": dim, "axis": axis, "field": tag,
                    "max_abs_difference": float(np.max(np.abs(yf - yd))),
                    "max_relative_difference": relative,
                    "stencil_vs_rkpm_error": kernel_error,
                    "linear_moment_error": moment_error,
                    "passes": bool(relative < 1.0e-12 and kernel_error < 1.0e-12
                                   and moment_error < 1.0e-12),
                }

    # Cache kernel transforms, but never cache transformed input data. These
    # timings compare this NumPy support-sum implementation, not optimal CSR,
    # and cannot establish a universal FFT speedup or an FFT Darcy solver.
    crossover = []
    for support_factor in (2.0, 4.0):
        for n_side in (32, 64, 128, 256, 512):
            for derivative in (None, 0):
                item = timing(dim=2, n=n_side**2, a=support_factor/n_side,
                              repeats=3, derivative=derivative)
                item["support_radius_in_spacings"] = support_factor
                item["operator"] = "interpolation" if derivative is None else "gradient_x"
                crossover.append(item)

    max_rel = max(v["max_relative_difference"] for v in per_field.values())

    results = {
        "setup": {"equivalence_support_factor": 2.0, "timing_support_factors": [2.0,4.0], "timing_sizes_2d": [32,64,128,256,512], "timing_repeats": 3, "timing_dimension": 2},
        "grid_n_per_direction": GRID_N,
        "seed": SEED,
        "fields": per_field,
        "fft_max_relative_error": max_rel,
        "stencil_vs_rkpm_error": stencil_error,
        "boundary_fraction_within_radius": frac,
        "timings": timings,
        "derivative_fields": derivatives,
        "derivative_max_relative_error": max(v["max_relative_difference"] for v in derivatives.values()),
        "derivative_stencil_vs_rkpm_error": max(v["stencil_vs_rkpm_error"] for v in derivatives.values()),
        "timing_crossover": crossover,
        "timing_environment": {
            "python": platform.python_version(), "numpy": np.__version__,
            "cpu_model": cpu_model(),
            "machine": platform.machine(), "system": platform.system(),
            "thread_environment": {key: os.environ.get(key, "unset") for key in
                                   ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")},
        },
        "timing_note": "Median of three warm wall-clock applications; kernel FFT cached, input FFT not cached. Machine dependent, informational only. Direct comparator is compact NumPy roll support sum, not optimal sparse BLAS. Fixed support has O(N) direct work versus O(N log N) FFT. No universal speedup or FFT Darcy solve is claimed.",
        "passes": bool(max_rel < 1.0e-12 and stencil_error < 1.0e-12
                       and all(v["passes"] for v in derivatives.values())),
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
    print(f"  max derivative FFT error  = {results['derivative_max_relative_error']:.6e}")
    print(f"  derivative vs RKPM error  = {results['derivative_stencil_vs_rkpm_error']:.6e}")
    if not results["passes"]:
        raise SystemExit("FFT operator equivalence failed; failed artifact retained")


if __name__ == "__main__":
    main()
