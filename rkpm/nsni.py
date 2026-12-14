"""Hillman--Chen (2016) VC-NSNI operators, separately from the SCNI baseline.

Equations 27--30, 37--39, 47--49 and Appendix C.1--C.2 determine this
implementation. The corrected gradients are TEST gradients only. The implicit
gradient's direct derivative supplies the parameter-free stabilization.
"""
from __future__ import annotations

import numpy as np
from scipy.sparse import csr_matrix, diags
from scipy.spatial import cKDTree

from .kernel import _padded_supports, basis, basis_grad, shape_functions
from .window import cubic_spline, cubic_spline_grad
from .domains import boundary_facets
from .fcrkpm import SUPPORT_TOLERANCE


def sparse_shapes(points, X, V, radius):
    sf = shape_functions(points, X, V, radius)
    m, width = sf['idx'].shape
    rows = np.repeat(np.arange(m), width)
    cols = sf['idx'].ravel()
    shape = (m, len(X))
    S = csr_matrix((sf['psi'].ravel(), (rows, cols)), shape=shape)
    G = [csr_matrix((sf['grad'][:, :, q].ravel(), (rows, cols)), shape=shape)
         for q in range(X.shape[1])]
    return S, G


def implicit_gradient(points, X, V, radius):
    """Implicit gradients and their analytic spatial derivatives as CSR lists.

    Returns U[q][point,I] and H[q][r][point,I] = d_r U[q]. No ordinary
    second derivative of an RK shape is substituted for this quantity.
    """
    points, X, V = np.asarray(points), np.asarray(X), np.asarray(V)
    idx, vol, counts, _ = _padded_supports(points, X, V, radius)
    m, width = idx.shape
    d = X.shape[1]
    r = points[:, None, :] - X[idx]
    distance = np.linalg.norm(r, axis=2)
    phi = cubic_spline(distance / radius)
    direction = np.divide(r, distance[:, :, None], out=np.zeros_like(r),
                          where=distance[:, :, None] > 0)
    dphi = cubic_spline_grad(distance / radius, radius)[:, :, None] * direction
    P = basis(r)
    dP = np.broadcast_to(basis_grad(1, d), (m, width, d + 1, d))
    w = phi * vol
    M = np.einsum('mnk,mnl,mn->mkl', P, P, w)
    inv = np.linalg.inv(M)
    if np.any(np.linalg.cond(M) > 1.e12):
        raise ValueError('ill-conditioned moment matrix in implicit gradient')
    dM = (np.einsum('mnkq,mnl,mn->mklq', dP, P, w)
          + np.einsum('mnk,mnlq,mn->mklq', P, dP, w)
          + np.einsum('mnk,mnl,mnq->mklq', P, P, dphi * vol[:, :, None]))
    rows = np.repeat(np.arange(m), width)
    cols = idx.ravel()
    keep = np.arange(width)[None, :] < counts[:, None]
    def pack(a):
        return csr_matrix((np.where(keep, a, 0.).ravel(), (rows, cols)),
                          shape=(m, len(X)))
    U, H = [], []
    for q in range(d):
        b = -inv[:, :, q + 1]
        db = -np.einsum('mkl,mljr,mj->mkr', inv, dM, b)
        correction = np.einsum('mnk,mk->mn', P, b)
        dc = np.einsum('mnkr,mk->mnr', dP, b) + np.einsum('mnk,mkr->mnr', P, db)
        U.append(pack(correction * phi * vol))
        H.append([pack((dc[:, :, r] * phi + correction * dphi[:, :, r]) * vol)
                  for r in range(d)])
    return U, H


def mobility_tensor(kappa, n, d):
    a = np.asarray(kappa, dtype=float)
    if a.ndim == 0:
        a = np.broadcast_to(float(a) * np.eye(d), (n, d, d)).copy()
    elif a.shape == (n,):
        a = a[:, None, None] * np.eye(d)[None, :, :]
    elif a.shape == (d, d):
        a = np.broadcast_to(a, (n, d, d)).copy()
    elif a.shape != (n, d, d):
        raise ValueError('mobility must be scalar, (n,), (d,d), or (n,d,d)')
    if not np.all(np.isfinite(a)) or not np.allclose(a, a.transpose(0, 2, 1), atol=1.e-14):
        raise ValueError('mobility must be finite symmetric positive definite')
    if np.any(np.linalg.eigvalsh(a) <= 0):
        raise ValueError('mobility must be positive definite')
    return a


def cell_second_moments(X, domains):
    """Diagonal moments from the boundary integral of (x_q-Xq)^3 n_q / 3.

    Two-point Gauss quadrature integrates this cubic exactly on every straight
    Voronoi edge, including oblique edges.
    """
    owners = np.asarray(domains['face_owner'])
    offsets = np.asarray(domains['face_center']) - X[owners]
    values = (np.asarray(domains['face_length'])[:, None]
              * np.asarray(domains['face_normal']) * offsets**3 / 3.)
    moment = np.zeros_like(X)
    np.add.at(moment, owners, values)
    if np.any(moment <= 0):
        raise ValueError('nonpositive nodal-cell second moment')
    return moment


def operators(X, domains, radius, kappa=1., correction=True, stabilization=True):
    X = np.asarray(X, dtype=float)
    n, d = X.shape
    V = np.asarray(domains['volume'])
    S, G = sparse_shapes(X, X, V, radius)
    U, H = implicit_gradient(X, X, V, radius)
    # Support indicator of Eq. nsni-support-indicator. Points on the compact
    # edge, where the window vanishes, are included; the relative tolerance
    # makes that decision independent of coordinate roundoff and identical to
    # the kernel of rkpm.fcrkpm.
    pairs = cKDTree(X).query_ball_point(X, radius * (1. + SUPPORT_TOLERANCE))
    rows = np.repeat(np.arange(n), [len(p) for p in pairs])
    cols = np.concatenate([np.asarray(p, dtype=int) for p in pairs])
    R = csr_matrix((np.ones(len(cols)), (rows, cols)), shape=(n, n))
    bf = boundary_facets(domains)
    Sb, _ = sparse_shapes(np.asarray(domains['face_center'])[bf], X, V, radius)
    weighted_normal = (np.asarray(domains['face_length'])[bf, None]
                       * np.asarray(domains['face_normal'])[bf])
    target = np.asarray(Sb.T @ weighted_normal)
    support_volume = np.asarray(R.T @ V).ravel()
    delta = np.column_stack([(target[:, q] - G[q].T @ V) / support_volume
                             for q in range(d)])
    Gtest = [G[q] + R @ diags(delta[:, q]) if correction else G[q] for q in range(d)]
    M = cell_second_moments(X, domains)
    tensor = mobility_tensor(kappa, n, d)
    K0, Ks = csr_matrix((n, n)), csr_matrix((n, n))
    for q in range(d):
        for r in range(d):
            K0 += Gtest[q].T @ diags(V * tensor[:, q, r]) @ G[r]
            for t in range(d):
                Ks += H[t][q].T @ diags(M[:, t] * tensor[:, q, r]) @ H[t][r]
    return dict(S=S, G=G, Gtest=Gtest, implicit=U, H=H, moments=M,
                delta=delta, integration_target=target, K=K0 + (Ks if stabilization else 0),
                K_unstabilized=K0, K_stabilization=Ks, tensor=tensor)
