"""FFT-accelerated RKPM operators on periodic uniform lattices.

Implements Section 7 of ``docs/FORMULATION.md``.  On a periodic uniform lattice
the moment matrix is the same at every particle, because every support is a
translate of every other.  The correction vector ``b`` is therefore constant
and the shape function depends only on the lattice offset,

.. math::

    Psi_I(\\mathbf{x}_J) = \\phi_a(\\mathbf{r}_{J-I}) P(\\mathbf{r}_{J-I})^{T} b\\, V,
    \\qquad \\mathbf{r}_{J-I} = (J - I) h ,

so the operator is a circular convolution.  Its stencil is compact (support
radius ``a``), which makes the convolution exact on the lattice and lets it be
applied with one forward and one inverse FFT instead of a support sum per point.

The module deliberately exposes both routes.  :func:`apply_direct` performs the
explicit circular stencil sum and :func:`apply_fft` performs the same convolution
through the FFT; they agree to round-off, which is the equivalence that
verifies equivalence. FFT work is ``O(n log n)`` whereas a compact direct
support sum is ``O(n s)`` with ``s`` active offsets; equivalence alone is
not evidence of a speedup.  A third check,
:func:`stencil_matches_rkpm`, compares the stencil against the nodal shape
functions of :mod:`rkpm.kernel` for interior particles, which is what ties the
convolution back to the actual reproducing-kernel operator.
"""

from __future__ import annotations

import itertools
import time

import numpy as np

from .kernel import basis, shape_functions
from .window import cubic_spline


def _offset_tuples(max_offset, dim):
    """Integer multi-indices with ``|k|_inf <= max_offset``."""
    return np.array(list(itertools.product(range(-max_offset, max_offset + 1), repeat=dim)))


def periodic_operator(n, a, degree=1, dim=1, derivative=None):
    """Stencil of the periodic uniform-lattice RKPM operator.

    Parameters
    ----------
    n : int
        Number of lattice points per dimension.
    a : float
        Window radius.
    degree : int
        Polynomial degree of the reproducing basis.
    dim : int
        Spatial dimension, 1 or 2.
    derivative : int or None
        Analytic RKPM gradient axis; None selects interpolation.

    Returns
    -------
    dict
        ``stencil`` dense circular stencil, shape ``(n,) * dim``;
        ``values``  stencil values per offset, shape ``(n_off,)``;
        ``offsets`` integer offsets, shape ``(n_off, dim)``;
        ``h``       lattice spacing;
        ``b``       constant correction vector;
        ``V``       particle volume.
    """
    if dim not in (1, 2) or n < 3 or not 0 < a < 0.5:
        raise ValueError("require dim 1/2, n >= 3 and 0 < support radius < half the period")
    if derivative is not None and derivative not in range(dim):
        raise ValueError("derivative must identify a spatial axis")
    h = 1.0 / n
    V = h**dim
    nb = 1 + dim if degree == 1 else 1

    max_offset = int(np.floor(a / h + 1.0e-12))
    offs = _offset_tuples(max_offset, dim)
    r = offs * h
    rad = np.linalg.norm(r, axis=1)

    inside = rad <= a * (1.0 + 1.0e-12)
    offs = offs[inside]
    r = r[inside]

    phi = cubic_spline(np.linalg.norm(r, axis=1) / a)
    P = basis(r, degree)

    M = np.einsum("n,nk,nl->kl", phi * V, P, P)
    P0 = np.zeros(nb)
    P0[0] = 1.0
    b = np.linalg.solve(M, P0)

    values = phi * (P @ b) * V
    if derivative is not None:
        # Source particles are at +k*h relative to the evaluation point, hence
        # r = x - x_I = -k*h. Analytic kernel differentiation includes grad b;
        # b is equal at lattice nodes, but NOT constant between lattice nodes.
        sf = shape_functions(np.zeros((1, dim)), r, V, a, degree)
        values = np.zeros(len(offs))
        count = sf["count"][0]
        values[sf["idx"][0, :count]] = sf["grad"][0, :count, derivative]

    stencil = np.zeros((n,) * dim)
    index = tuple(np.moveaxis((-offs) % n, 1, 0))
    stencil[index] = values

    return {
        "stencil": stencil,
        "symbol": np.fft.fftn(stencil),
        "derivative": derivative,
        "values": values,
        "offsets": offs,
        "h": h,
        "b": b,
        "V": V,
        "n": n,
        "a": a,
        "degree": degree,
        "dim": dim,
    }


def apply_direct(op, u):
    """Explicit circular stencil sum ``y_J = sum_k s_k u_{J + k}``."""
    u = np.asarray(u, dtype=float)
    out = np.zeros_like(u)
    offs = op["offsets"]
    values = op["values"]
    n = op["n"]
    for k, w in zip(offs, values):
        if w == 0.0:
            continue
        out += w * np.roll(u, shift=tuple(-k), axis=tuple(range(u.ndim)))
    return out


def apply_fft(op, u):
    """Circular support sum through FFT with cached kernel transform.

    The input is transformed each call; operator setup is not part of the apply.
    The negative-offset stencil convention is essential for odd derivatives.
    """
    u = np.asarray(u, dtype=float)
    return np.real(np.fft.ifftn(np.fft.fftn(u) * op["symbol"]))


def fft_direct_error(op, u):
    """Max difference between the FFT route and the explicit stencil sum."""
    return float(np.max(np.abs(apply_fft(op, u) - apply_direct(op, u))))


def stencil_matches_rkpm(n, a, degree=1, dim=1, interior=None, derivative=None):
    """Compare the convolution stencil with the nodal RKPM shape functions.

    Uses a non-periodic lattice and an interior particle, where wrapping is
    irrelevant, so the comparison isolates the convolution reformulation.
    """
    op = periodic_operator(n, a, degree=degree, dim=dim, derivative=derivative)
    h = op["h"]
    V = op["V"]

    grid = np.stack(
        np.meshgrid(*[np.arange(n) * h for _ in range(dim)], indexing="ij"),
        axis=-1,
    ).reshape(-1, dim)
    Xall = grid

    if interior is None:
        interior = np.array([n // 2] * dim)
    J = int(np.ravel_multi_index(tuple(interior), (n,) * dim))

    sf = shape_functions(Xall[J : J + 1], Xall, V, a, degree)
    S = np.zeros(len(Xall))
    count = sf["count"][0]
    local = sf["psi"][0] if derivative is None else sf["grad"][0, :, derivative]
    S[sf["idx"][0, :count]] = local[:count]

    err = 0.0
    for k, w in zip(op["offsets"], op["values"]):
        idx = tuple((interior + k) % n)
        if np.any((interior + k) < 0) or np.any((interior + k) >= n):
            continue  # wrapped; not comparable without periodic supports
        err = max(err, abs(S[np.ravel_multi_index(idx, (n,) * dim)] - w))
    return float(err)


def timing(dim=2, n=1024, a=None, repeats=5, derivative=None):
    """Wall-clock comparison of the direct and FFT routes.

    Parameters
    ----------
    dim : int
        Spatial dimension.
    n : int
        Total number of lattice points (``n = m**dim``).
    a : float, optional
        Window radius; defaults to two lattice spacings.
    repeats : int
        Number of timed repetitions; median after one warm-up per route.

    Returns
    -------
    dict
        ``n``, ``m``, ``t_direct``, ``t_fft``, ``speedup``, ``error``.
    """
    m = int(round(n ** (1.0 / dim)))
    op = periodic_operator(m, a if a is not None else 2.0 / m, dim=dim, derivative=derivative)
    rng = np.random.default_rng(20260924)
    u = rng.random((m,) * dim)

    if repeats < 1:
        raise ValueError("repeats must be positive")
    # Warm both routes. The cached symbol is created during operator setup;
    # changing u still requires a forward FFT on every timed call.
    apply_direct(op, u)
    apply_fft(op, u)
    samples = {"direct": [], "fft": []}
    for _ in range(repeats):
        t0 = time.perf_counter()
        yd = apply_direct(op, u)
        samples["direct"].append(time.perf_counter() - t0)
        t0 = time.perf_counter()
        yf = apply_fft(op, u)
        samples["fft"].append(time.perf_counter() - t0)
    t_direct = float(np.median(samples["direct"]))
    t_fft = float(np.median(samples["fft"]))

    err = float(np.max(np.abs(yf - yd)))
    return {
        "n": m**dim,
        "derivative": derivative,
        "active_offsets": int(np.count_nonzero(op["values"])),
        "samples": samples,
        "kernel_transform_cached": True,
        "m": m,
        "t_direct": t_direct,
        "t_fft": t_fft,
        "speedup": t_direct / t_fft if t_fft > 0 else np.inf,
        "error": err,
    }
