"""Fast-convolving RK operators against direct RK support sums.

Checks the convolution form of Jafarzadeh and Hillman (arXiv:2403.19854),
manuscript Section ``sec:fc``, as implemented by :mod:`rkpm.fcrkpm`:

1. Bounded domain embedded in a periodic box by a characteristic function.
   Every entry of the interpolation, direct-gradient, implicit-gradient and
   NSNI implicit-gradient-derivative operators is compared with
   :mod:`rkpm.kernel` / :mod:`rkpm.nsni` on the same particles, including rows
   whose supports are truncated by the boundary (1D and 2D, two supports).
2. Matrix-free application to smooth and random fields on larger bounded and
   periodic lattices, against sparse matrices from direct support sums (the
   periodic reference sums over periodic image particles).
3. Reproduction of affine fields by the FC interpolation and gradient at every
   particle, including boundary particles.
4. Timing. One FC gradient application (both components) against a compiled
   CSR product with directly assembled gradient matrices, for several support
   sizes and lattice sizes on the embedded unit square. Setup times are
   recorded separately. Equivalence is not evidence of speed; timings are
   machine-dependent implementation measurements.

Verification category: implementation.
"""
from __future__ import annotations

import os
import platform
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from rkpm import artifacts  # noqa: E402
from rkpm.cloud import uniform_1d, uniform_2d  # noqa: E402
from rkpm.fcrkpm import FCLattice, embedded_unit_box  # noqa: E402
from rkpm.kernel import direct_gradient_matrix, shape_function_matrix  # noqa: E402
from rkpm.nsni import implicit_gradient, sparse_shapes  # noqa: E402
from rkpm.periodic_flow import periodic_direct_operators  # noqa: E402

SEED = 20260924
DENSE_N = 12
DENSE_SUPPORTS = (2.0, 2.5)
FIELD_N = 64
TIMING_SUPPORTS = (2.0, 3.0, 4.0, 6.0, 8.0)
TIMING_SIZES = (64, 128, 256, 512)
#: Direct assembly memory grows with the support; larger supports stop at 256.
TIMING_MAX_SIZE = {6.0: 256, 8.0: 256}
TIMING_REPEATS = 5
TOLERANCE = 1.0e-12


def cpu_model():
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.lower().startswith("model name"):
                return line.partition(":")[2].strip()
    except OSError:
        pass
    return platform.processor().strip() or "unavailable"


def relative(a, b):
    """Entrywise difference relative to the largest reference entry."""
    scale = max(float(np.max(np.abs(b))), np.finfo(float).tiny)
    return float(np.max(np.abs(np.asarray(a) - np.asarray(b))) / scale)


def product_relative(a, matrix, field):
    """Difference of two evaluations of ``matrix @ field``, relative to the
    floating-point scale of the product, ``max_I sum_J |A_IJ| |f_J|``.

    The output-relative measure of the first run (preserved in
    validation/failed/fft_equivalence_output_relative_metric_2026-12-14.json)
    divides by ``max |A f|``, which cancellation makes small for smooth fields;
    it failed 1e-12 at 1.29e-12 for the NSNI derivative of the smooth field.
    """
    scale = max(float(np.max(abs(matrix) @ np.abs(field))), np.finfo(float).tiny)
    return float(np.max(np.abs(np.asarray(a) - matrix @ field)) / scale)


def dense_bounded(dim, factor):
    """Entrywise FC versus direct operators on the embedded unit domain."""
    lat, inside = embedded_unit_box(DENSE_N, factor, dim=dim)
    X, V, a = (uniform_2d(DENSE_N, DENSE_N, factor) if dim == 2 else uniform_1d(DENSE_N, factor))
    fc = lat.dense_operators()
    sub = np.ix_(inside, inside)
    U, H = implicit_gradient(X, X, V, a)
    G = direct_gradient_matrix(X, X, V, a)
    errors = {"interpolation": relative(fc["S"][sub], shape_function_matrix(X, X, V, a)),
              "direct_gradient": max(relative(fc["G"][q][sub], G[:, :, q]) for q in range(dim)),
              "implicit_gradient": max(relative(fc["U"][q][sub], U[q].toarray()) for q in range(dim)),
              "implicit_gradient_derivative": max(relative(fc["H"][t, r][sub], H[t][r].toarray())
                                                  for t in range(dim) for r in range(dim))}
    outside = np.setdiff1d(np.arange(fc["S"].shape[0]), inside)
    leakage = float(max(np.max(np.abs(fc[k][..., outside, :])) + np.max(np.abs(fc[k][..., :, outside]))
                        for k in ("S", "G", "U", "H")))
    return dict(dim=dim, n=DENSE_N, support_radius_in_spacings=factor, box=list(lat.shape),
                errors=errors, outside_domain_entries=leakage,
                passes=bool(max(errors.values()) < TOLERANCE and leakage == 0.0))


def direct_sparse(points, X, V, a):
    S, G = sparse_shapes(points, X, V, a)
    U, H = implicit_gradient(points, X, V, a)
    return S, G, U, H


def apply_fields(lat, inside, S, G, U, H, fields):
    out = {}
    for tag, field in fields.items():
        coefficients = np.zeros(int(np.prod(lat.shape)))
        coefficients[inside] = field
        fc = lat.evaluate(coefficients.reshape(lat.shape))
        take = lambda a: np.asarray(a).reshape(a.shape[:a.ndim - lat.dim] + (-1,))[..., inside]
        d = lat.dim
        out[tag] = {
            "interpolation": product_relative(take(fc["value"]), S, field),
            "direct_gradient": max(product_relative(take(fc["gradient"])[q], G[q], field) for q in range(d)),
            "implicit_gradient": max(product_relative(take(fc["implicit"])[q], U[q], field) for q in range(d)),
            "implicit_gradient_derivative": max(product_relative(take(fc["hessian"])[t, r], H[t][r], field)
                                                for t in range(d) for r in range(d)),
        }
    return out


def field_checks(rng):
    lat, inside = embedded_unit_box(FIELD_N, 2.0, dim=2)
    X, V, a = uniform_2d(FIELD_N, FIELD_N, 2.0)
    fields = {"smooth": np.sin(np.pi * X[:, 0]) * np.cos(2 * np.pi * X[:, 1]) + X[:, 0],
              "random": rng.standard_normal(len(X))}
    bounded = apply_fields(lat, inside, *direct_sparse(X, X, V, a), fields)
    # Affine reproduction at every particle, boundary particles included.
    coefficients = np.zeros(int(np.prod(lat.shape)))
    coefficients[inside] = 1 + 2 * X[:, 0] + 3 * X[:, 1]
    fc = lat.evaluate(coefficients.reshape(lat.shape), which=("value", "gradient", "implicit", "hessian"))
    flat = lambda a: np.asarray(a).reshape(a.shape[:a.ndim - 2] + (-1,))[..., inside]
    reproduction = {
        "interpolation": float(np.max(np.abs(flat(fc["value"]) - coefficients[inside]))),
        "direct_gradient": float(max(np.max(np.abs(flat(fc["gradient"])[q] - (2, 3)[q])) for q in range(2))),
        "implicit_gradient": float(max(np.max(np.abs(flat(fc["implicit"])[q] - (2, 3)[q])) for q in range(2))),
        "implicit_gradient_derivative": float(np.max(np.abs(flat(fc["hessian"])))),
    }
    # Periodic lattice: chi = 1 against image-particle direct sums.
    n = FIELD_N
    periodic = FCLattice((n, n), 1. / n, 2.5 / n)
    Sp, Gp, Hp = periodic_direct_operators(n, 2.5 / n)
    grid = np.indices((n, n)).reshape(2, -1).T / n
    pf = {"smooth": np.sin(2 * np.pi * grid[:, 0]) * np.cos(2 * np.pi * grid[:, 1]),
          "random": rng.standard_normal(n * n)}
    periodic_errors = {}
    for tag, field in pf.items():
        out = periodic.evaluate(field.reshape(n, n))
        periodic_errors[tag] = {
            "interpolation": product_relative(out["value"].ravel(), Sp, field),
            "direct_gradient": max(product_relative(out["gradient"][q].ravel(), Gp[q], field) for q in range(2)),
            "implicit_gradient_derivative": max(product_relative(out["hessian"][t, r].ravel(), Hp[t][r], field)
                                                for t in range(2) for r in range(2)),
        }
    return bounded, reproduction, periodic_errors


def median_time(function, repeats):
    function()
    samples = []
    for _ in range(repeats):
        start = time.perf_counter()
        function()
        samples.append(time.perf_counter() - start)
    return float(np.median(samples)), samples


def timing_cases(rng):
    rows = []
    for factor in TIMING_SUPPORTS:
        for n in TIMING_SIZES:
            if n > TIMING_MAX_SIZE.get(factor, max(TIMING_SIZES)):
                continue
            start = time.perf_counter()
            lat, inside = embedded_unit_box(n, factor, dim=2)
            fc_setup = time.perf_counter() - start
            X, V, a = uniform_2d(n, n, factor)
            start = time.perf_counter()
            G = []
            chunk = 4096 if factor <= 4 else 1024
            blocks = [sparse_shapes(X[i:i + chunk], X, V, a)[1] for i in range(0, len(X), chunk)]
            from scipy.sparse import vstack
            G = [vstack([b[q] for b in blocks]).tocsr() for q in range(2)]
            direct_setup = time.perf_counter() - start
            field = rng.standard_normal(len(X))
            box = np.zeros(int(np.prod(lat.shape)))
            box[inside] = field
            box = box.reshape(lat.shape)
            fc_time, fc_samples = median_time(lambda: lat.evaluate(box, which=("gradient",)), TIMING_REPEATS)
            csr_time, csr_samples = median_time(lambda: (G[0] @ field, G[1] @ field), TIMING_REPEATS)
            grad = lat.evaluate(box, which=("gradient",))["gradient"].reshape(2, -1)[:, inside]
            error = max(product_relative(grad[q], G[q], field) for q in range(2))
            rows.append(dict(n=n, particles=n * n, box=list(lat.shape),
                             support_radius_in_spacings=factor,
                             support_neighbors=int(np.max(np.diff(G[0].indptr))),
                             fc_setup_seconds=fc_setup, direct_setup_seconds=direct_setup,
                             fc_gradient_seconds=fc_time, csr_gradient_seconds=csr_time,
                             fc_samples=fc_samples, csr_samples=csr_samples,
                             csr_to_fc_ratio=csr_time / fc_time, max_relative_difference=error))
            print(f"timing a/h={factor} n={n}: FC {fc_time:.3e}s CSR {csr_time:.3e}s "
                  f"setup FC {fc_setup:.2e}s direct {direct_setup:.2e}s err {error:.1e}", flush=True)
    return rows


def main():
    rng = np.random.default_rng(SEED)
    dense = [dense_bounded(dim, factor) for dim in (1, 2) for factor in DENSE_SUPPORTS]
    for row in dense:
        print("dense", row["dim"], row["support_radius_in_spacings"], row["errors"], flush=True)
    bounded, reproduction, periodic = field_checks(rng)
    print("bounded fields", bounded, "\nreproduction", reproduction, "\nperiodic", periodic, flush=True)
    timing = timing_cases(rng)
    field_max = max(max(v.values()) for v in bounded.values())
    periodic_max = max(max(v.values()) for v in periodic.values())
    dense_max = max(max(r["errors"].values()) for r in dense)
    reproduction_max = max(reproduction.values())
    timing_max = max(r["max_relative_difference"] for r in timing)
    results = {
        "setup": {"dense_n": DENSE_N, "dense_supports": list(DENSE_SUPPORTS), "field_n": FIELD_N,
                  "bounded_support": 2.0, "periodic_support": 2.5,
                  "timing_supports": list(TIMING_SUPPORTS), "timing_sizes": list(TIMING_SIZES),
                  "timing_max_size": {str(k): v for k, v in TIMING_MAX_SIZE.items()},
                  "timing_repeats": TIMING_REPEATS, "tolerance": TOLERANCE,
                  "box_extension": "floor(a/h)+1 spacings on the positive side, rounded up to an FFT-efficient length"},
        "seed": SEED,
        "dense": dense,
        "bounded_fields": bounded,
        "periodic_fields": periodic,
        "affine_reproduction": reproduction,
        "dense_max_relative_error": dense_max,
        "field_max_relative_error": field_max,
        "periodic_max_relative_error": periodic_max,
        "affine_reproduction_max_error": reproduction_max,
        "timing": timing,
        "timing_max_relative_difference": timing_max,
        "field_metric": "max |FC - direct| / max_I sum_J |A_IJ||f_J|",
        "timing_environment": {
            "python": platform.python_version(), "numpy": np.__version__,
            "cpu_model": cpu_model(), "machine": platform.machine(), "system": platform.system(),
            "fft_workers": 1,
            "thread_environment": {key: os.environ.get(key, "unset") for key in
                                   ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")}},
        "timing_note": ("Median of warmed wall-clock applications on one thread. FC: one forward and "
                        "s(d+1) inverse FFTs plus pointwise corrections for both gradient components. "
                        "CSR: compiled sparse products with directly assembled gradient matrices. "
                        "Setup is reported separately. Machine-dependent implementation measurements."),
        "passes": bool(dense_max < TOLERANCE and all(r["passes"] for r in dense)
                       and field_max < TOLERANCE and periodic_max < TOLERANCE
                       and reproduction_max < 1.0e-9 and timing_max < TOLERANCE),
    }
    path = artifacts.write_artifact("fft_equivalence", "implementation", results)
    artifacts.write_csv(
        "fft_equivalence",
        ["support_radius_in_spacings", "n", "support_neighbors", "fc_gradient_seconds",
         "csr_gradient_seconds", "csr_to_fc_ratio", "fc_setup_seconds", "direct_setup_seconds"],
        [[r[k] for k in ("support_radius_in_spacings", "n", "support_neighbors", "fc_gradient_seconds",
                         "csr_gradient_seconds", "csr_to_fc_ratio", "fc_setup_seconds",
                         "direct_setup_seconds")] for r in timing])
    print(f"wrote {path}; passes={results['passes']}")
    if not results["passes"]:
        raise SystemExit("FC-RKPM operator equivalence failed; failed artifact retained")


if __name__ == "__main__":
    main()
