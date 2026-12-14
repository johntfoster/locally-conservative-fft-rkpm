"""Cell-boundary-smoothed (SCNI-type) gradients on nodal domains.

Implements Section 5 of ``docs/FORMULATION.md``.  Direct differentiation of the
reproducing-kernel shape functions and subsequent nodal integration breaks
linear exactness, so the gradient used by the volume integrals is obtained from
the divergence theorem over each nodal representative domain,

.. math::

    \\nabla^{VC}\\Psi_I(\\mathbf{x}_J) = \\frac{1}{V_J}
        \\int_{\\partial T_J} \\Psi_I(\\mathbf{x})\\,\\mathbf{n}\\,\\mathrm{d}A ,

with ``dT_J`` the facet set returned by :func:`rkpm.domains.build_domains` and
``n`` the outward facet normal.

Two properties follow from the identity ``sum_I Psi_I(x) x_I = x`` and are used
as validation checks rather than assumed:

* the gradient rows annihilate constants, ``sum_I \\nabla^{VC}\\Psi_I(x_J) = 0``;
* the gradient rows reproduce the identity,
  ``sum_I x_I \\otimes \\nabla^{VC}\\Psi_I(x_J) = I``.

Both hold to machine precision wherever the moment matrix is well conditioned,
when boundary quadrature resolves the reproduced affine moments and the local
moment matrices remain well conditioned. The shape-function integrals themselves
are approximated by quadrature, not assumed exact. This smoothed-gradient path
is distinct from the explicit nodal test-gradient correction in ``rkpm.nsni``.
"""

from __future__ import annotations

import numpy as np

from .kernel import shape_functions, shape_function_matrix


def vci_gradient(X, domains, radius, degree=1):
    """Cell-averaged smoothed shape gradients; legacy name retained for API compatibility.

    Parameters
    ----------
    X : numpy.ndarray
        Particle coordinates, shape ``(n, d)``.
    domains : dict
        Output of :func:`rkpm.domains.build_domains`.
    radius : float
        Window radius.
    degree : int
        Polynomial degree of the reproducing basis.

    Returns
    -------
    dict
        ``grad``  ``D[J, I, q]`` is the boundary-integrated cell-average
                  of ``d Psi_I / d x_q`` for cell ``J``,
                  shape ``(n, n, d)``;
        ``S``     nodal shape-function values ``S[J, K] = Psi_K(x_J)``,
                  shape ``(n, n)``.
    """
    X = np.atleast_2d(np.asarray(X, dtype=float))
    n, d = X.shape
    V = np.asarray(domains["volume"], dtype=float)

    centers = np.asarray(domains["face_center"], dtype=float)
    normals = np.asarray(domains["face_normal"], dtype=float)
    lengths = np.asarray(domains["face_length"], dtype=float)
    owner = np.asarray(domains["face_owner"], dtype=int)

    # Sample shape functions at the supplied boundary quadrature points.
    sf = shape_functions(centers, X, V, radius, degree)
    psi = sf["psi"]
    idx = sf["idx"]

    grad = np.zeros((n, n, d))
    flat = grad.reshape(n * n, d)
    rows = np.repeat(owner, idx.shape[1])
    cols = idx.ravel()
    lin = rows * n + cols

    for q in range(d):
        contrib = (psi * lengths[:, None] * normals[:, q][:, None]).ravel()
        np.add.at(flat[:, q], lin, contrib)

    grad /= V[:, None, None]
    S = shape_function_matrix(X, X, V, radius, degree)
    return {"grad": grad, "S": S}


def partition_of_unity_error(D):
    """Max absolute row sum of the VC gradient, ``sum_I grad Psi_I``."""
    return float(np.max(np.abs(D["grad"].sum(axis=1))))


def linear_exactness_error(X, D):
    """Max deviation of ``sum_I x_I (x) grad Psi_I(x_J)`` from the identity."""
    X = np.atleast_2d(np.asarray(X, dtype=float))
    d = X.shape[1]
    # A[J, p, q] = sum_I X[I, p] * grad[J, I, q]
    A = np.einsum("ip,jiq->jpq", X, D["grad"])
    eye = np.broadcast_to(np.eye(d), A.shape)
    return float(np.max(np.abs(A - eye)))


def nodal_reproduction_error(X, D):
    """Max deviation of ``sum_K Psi_K(x_J)`` from one."""
    return float(np.max(np.abs(D["S"].sum(axis=1) - 1.0)))


def volume_stiffness(X, domains, radius, kappa=None, degree=1, alpha=1.0):
    """Stabilised variationally consistent nodal stiffness.

    This standalone spectrum comparator adds a gradient-difference penalty
    to the cell-smoothed stiffness. It is not Hillman--Chen NSNI, and it is
    not called by the baseline Darcy assembler. Whether it changes rank or
    conditioning is measured, not assumed. The comparison operator is

    .. math::

        K = K_{VC} + \\alpha K_{stab},\\qquad
        K_{stab}[I,J] = \\sum_K V_K \\kappa_K
            \\bigl(\\nabla\\Psi_I - \\nabla^{VC}\\Psi_I\\bigr)(\\mathbf{x}_K)
            \\cdot
            \\bigl(\\nabla\\Psi_J - \\nabla^{VC}\\Psi_J\\bigr)(\\mathbf{x}_K)

    Because the direct and VC gradients are both exact for fields in the
    reproduced basis, their difference annihilates those fields.  The added
    term therefore preserves polynomial consistency. Rank and conditioning
    are assessed by the spectrum experiment; rank restoration is not promised.

    Returns
    -------
    dict
        ``K``           stabilised stiffness, shape ``(n, n)``.
        ``K_vc``        VC nodal stiffness alone, shape ``(n, n)``.
        ``K_stab``      stabilisation term, shape ``(n, n)``.
        ``grad_vci``, ``grad_std``, ``grad_diff``: the gradients involved.
    """
    from .kernel import direct_gradient_matrix

    X = np.atleast_2d(np.asarray(X, dtype=float))
    n, d = X.shape
    V = np.asarray(domains["volume"], dtype=float)
    if kappa is None:
        kappa = np.ones(n)
    else:
        kappa = np.full(n, float(kappa)) if np.isscalar(kappa) else np.asarray(kappa, dtype=float)

    g_vci = vci_gradient(X, domains, radius, degree)["grad"]
    g_std = direct_gradient_matrix(X, X, V, radius, degree)
    g_dif = g_std - g_vci
    w = V * kappa

    K_vc = np.zeros((n, n))
    K_stab = np.zeros((n, n))
    for q in range(d):
        K_vc += (g_vci[:, :, q] * w[:, None]).T @ g_vci[:, :, q]
        K_stab += (g_dif[:, :, q] * w[:, None]).T @ g_dif[:, :, q]

    return {
        "K": K_vc + alpha * K_stab,
        "K_vc": K_vc,
        "K_stab": K_stab,
        "grad_vci": g_vci,
        "grad_std": g_std,
        "grad_diff": g_dif,
    }


def spurious_modes(K, tol=1.0e-10):
    """Number of eigenvalues below ``tol`` relative to the spectral radius."""
    ev = np.linalg.eigvalsh(K)
    scale = np.max(np.abs(ev))
    return int(np.sum(np.abs(ev) < tol * scale)), ev
