"""Reproducing-kernel shape functions and gradients.

Implements Section 2 of ``docs/FORMULATION.md``:

    Psi_I(x) = phi_a(x - x_I) P(x - x_I)^T b(x) V_I,   b(x) = M(x)^{-1} P(0)
    M(x)     = sum_J P(x - x_J) P(x - x_J)^T phi_a(x - x_J) V_J

with a linear monomial basis by default.  Evaluation uses the natural sparse
support structure: for every evaluation point only the particles inside the
window contribute, so the dense ``(n_eval, n_particle)`` operator is never
formed.  Supports are padded to the maximum size and masked by setting the
particle volume to zero, which keeps the arithmetic vectorised.
"""

from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree

from .window import cubic_spline, cubic_spline_grad

#: Pseudo-inverse fallback threshold on the reciprocal condition number.
_RCOND_FLOOR = 1.0e-12


def basis(xi, degree=1):
    """Monomial basis ``P(xi)``.

    Parameters
    ----------
    xi : numpy.ndarray
        Relative coordinates, shape ``(..., d)``.
    degree : int
        Polynomial degree; only 0 and 1 are supported.

    Returns
    -------
    numpy.ndarray
        Basis values with shape ``(..., nb)``.
    """
    xi = np.asarray(xi, dtype=float)
    d = xi.shape[-1]
    if degree == 0:
        return np.ones(xi.shape[:-1] + (1,))
    if degree == 1:
        return np.concatenate([np.ones(xi.shape[:-1] + (1,)), xi], axis=-1)
    raise ValueError(f"unsupported degree: {degree!r} (only 0 and 1)")


def basis_grad(degree=1, dim=1):
    """Constant matrix ``dP/dxi`` with shape ``(nb, d)``."""
    if degree == 0:
        return np.zeros((1, dim))
    if degree == 1:
        return np.vstack([np.zeros((1, dim)), np.eye(dim)])
    raise ValueError(f"unsupported degree: {degree!r} (only 0 and 1)")


def supports(X, Y, a):
    """Indices of particles ``Y`` inside the window radius of each ``X``.

    Returns
    -------
    list of numpy.ndarray
        One integer index array per evaluation point.  Never empty: each
        evaluation point always includes at least itself when ``X`` is a
        subset of ``Y``.
    """
    tree = cKDTree(Y)
    return tree.query_ball_point(X, a)


def _padded_supports(X, Y, V, a):
    """Padded support index/volume arrays plus the multiplicity of each row."""
    idx_list = supports(X, Y, a)
    counts = np.array([len(ix) for ix in idx_list], dtype=int)
    smax = int(counts.max())
    m = X.shape[0]

    idx = np.zeros((m, smax), dtype=int)
    vol = np.zeros((m, smax))
    for i, ix in enumerate(idx_list):
        k = len(ix)
        idx[i, :k] = ix
        vol[i, :k] = V[ix]
    if smax == 0:
        raise ValueError("empty supports: window radius too small for the cloud")
    return idx, vol, counts, idx_list


def shape_functions(X, Y, V, a, degree=1):
    """Reproducing-kernel shape functions and gradients at ``X``.

    Parameters
    ----------
    X : numpy.ndarray
        Evaluation points, shape ``(m, d)``.
    Y : numpy.ndarray
        Particles, shape ``(n, d)``.
    V : numpy.ndarray
        Particle volumes, shape ``(n,)``.
    a : float
        Window radius.
    degree : int
        Polynomial degree of the reproducing basis.

    Returns
    -------
    dict
        ``idx``   padded support indices, shape ``(m, smax)``;
        ``psi``   shape function values, shape ``(m, smax)``, zero in the pad;
        ``grad``  shape function gradients, shape ``(m, smax, d)``;
        ``count`` true support sizes, shape ``(m,)``;
        ``pinv``  boolean, True where a pseudo-inverse fallback was used.
    """
    X = np.atleast_2d(np.asarray(X, dtype=float))
    Y = np.atleast_2d(np.asarray(Y, dtype=float))
    V = np.asarray(V, dtype=float)
    if V.ndim == 0:
        V = np.full(Y.shape[0], float(V))
    d = Y.shape[1]

    idx, vol, counts, _ = _padded_supports(X, Y, V, a)
    m, smax = idx.shape

    r = X[:, None, :] - Y[idx]                       # (m, smax, d)
    rr = np.linalg.norm(r, axis=2)                   # (m, smax)
    z = rr / a

    phi = cubic_spline(z)                            # (m, smax)
    dphi_dr = cubic_spline_grad(z, a)                # (m, smax)
    with np.errstate(invalid="ignore", divide="ignore"):
        unit = np.where(rr[:, :, None] > 0.0, r / np.maximum(rr, 1e-300)[:, :, None], 0.0)
    dphi = dphi_dr[:, :, None] * unit                # (m, smax, d)

    P = basis(r, degree)                             # (m, smax, nb)
    nb = P.shape[-1]
    dP = np.broadcast_to(basis_grad(degree, d), (m, smax, nb, d))

    w = phi * vol                                    # (m, smax)
    # Moment matrix M = sum_n w_n P_n (x) P_n.
    M = np.einsum("mnk,mnl->mkl", w[:, :, None] * P, P)
    P0 = np.zeros(nb)
    P0[0] = 1.0

    pinv_used = np.zeros(m, dtype=bool)
    rhs = np.broadcast_to(P0.reshape(1, nb, 1), (m, nb, 1))
    try:
        b = np.linalg.solve(M, rhs)[:, :, 0]
    except np.linalg.LinAlgError:
        pinv_used[:] = True
        b = np.stack([np.linalg.pinv(M[i]) @ P0 for i in range(m)])

    # Guard against ill-conditioned moment matrices row by row.
    cond = np.linalg.cond(M)
    bad = ~np.isfinite(cond) | (cond > 1.0 / _RCOND_FLOOR)
    if np.any(bad):
        pinv_used[bad] = True
        for i in np.flatnonzero(bad):
            b[i] = np.linalg.pinv(M[i]) @ P0

    c = np.einsum("mnk,mk->mn", P, b)                # (m, smax)
    psi = c * phi * vol

    # Gradient of the correction vector: grad b = -M^{-1} (grad M) b.
    dM = (
        np.einsum("mnkq,mnl->mklq", dP, w[:, :, None] * P)
        + np.einsum("mnk,mnlq->mklq", w[:, :, None] * P, dP)
        + np.einsum("mnk,mnl,mnq->mklq", P, P, dphi * vol[:, :, None])
    )

    # Jacobian of the correction vector: grad b = -M^{-1} (grad M) b, with b
    # contracting the *second* index pair of dM (the trial index), since
    # (grad M b)_lq = sum_j dM_{ljq} b_j.
    tmp = np.einsum("mljq,mj->mlq", dM, b)
    db = -np.einsum("mkl,mlq->mkq", _minv(M), tmp)
    dc = np.einsum("mnk,mkq->mnq", P, db)

    grad = (
        dphi * c[:, :, None] * vol[:, :, None]
        + np.einsum("mnkq,mk->mnq", dP, b) * phi[:, :, None] * vol[:, :, None]
        + dc * phi[:, :, None] * vol[:, :, None]
    )

    # Zero the pad so that downstream sums are unaffected by padding.
    keep = np.arange(smax)[None, :] < counts[:, None]
    psi = np.where(keep, psi, 0.0)
    grad = np.where(keep[:, :, None], grad, 0.0)

    return {
        "idx": idx,
        "psi": psi,
        "grad": grad,
        "count": counts,
        "pinv": pinv_used,
    }


def _minv(M):
    """Batched inverse with a pseudo-inverse fallback for singular rows."""
    try:
        return np.linalg.inv(M)
    except np.linalg.LinAlgError:
        return np.stack([np.linalg.pinv(M[i]) for i in range(M.shape[0])])


def direct_gradient_matrix(X, Y, V, a, degree=1):
    """Dense directly differentiated shape-function gradients, shape ``(m, n, d)``.

    Complements the variationally consistent gradient of :mod:`rkpm.vci`: the
    two agree for fields that are linear in the reproduced basis, so their
    difference annihilates the linear field and acts as a consistency-preserving
    stabilisation when added to the nodal stiffness.
    """
    sf = shape_functions(X, Y, V, a, degree)
    X = np.atleast_2d(np.asarray(X, dtype=float))
    Y = np.atleast_2d(np.asarray(Y, dtype=float))
    m = X.shape[0]
    n = Y.shape[0]
    d = Y.shape[1]
    out = np.zeros((m, n, d))

    idx = sf["idx"]
    keep = np.arange(idx.shape[1])[None, :] < sf["count"][:, None]
    rows = np.broadcast_to(np.arange(m)[:, None], idx.shape)[keep]
    cols = idx[keep]
    for q in range(d):
        np.add.at(out[:, :, q], (rows, cols), sf["grad"][:, :, q][keep])
    return out


def shape_function_matrix(X, Y, V, a, degree=1):
    """Dense shape-function matrix, for small clouds and unit tests only.

    Only the real support entries are scattered; the padded columns of
    :func:`rkpm.kernel.shape_functions` carry zero values but repeat index
    ``0``, so scattering them would silently overwrite a genuine entry.
    """
    sf = shape_functions(X, Y, V, a, degree)
    X = np.atleast_2d(np.asarray(X, dtype=float))
    m = X.shape[0]
    n = np.atleast_2d(np.asarray(Y, dtype=float)).shape[0]
    out = np.zeros((m, n))

    idx = sf["idx"]
    keep = np.arange(idx.shape[1])[None, :] < sf["count"][:, None]
    rows = np.broadcast_to(np.arange(m)[:, None], idx.shape)[keep]
    np.add.at(out, (rows, idx[keep]), sf["psi"][keep])
    return out
