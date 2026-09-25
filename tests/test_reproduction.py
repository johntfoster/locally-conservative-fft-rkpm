"""Unit tests for the reproducing conditions of ``docs/FORMULATION.md`` Section 2.

Every assertion here corresponds to a property the specification states as a
requirement.  The tolerances are set two orders of magnitude above the observed
round-off floor (``~3e-14`` on the clouds used) so that a genuine regression is
caught without the tests becoming flaky.
"""

from __future__ import annotations

import numpy as np
import pytest

from rkpm.cloud import perturbed_1d, perturbed_2d, uniform_1d, uniform_2d
from rkpm.domains import boundary_facets, build_domains
from rkpm.kernel import shape_function_matrix
from rkpm.vci import linear_exactness_error, vci_gradient, volume_stiffness

#: Machine-precision tolerance for the reproducing conditions.
TOL = 1.0e-11


def _cases():
    """Deterministic clouds spanning both dimensions and both geometries."""
    cases = []
    X, V, a = uniform_1d(16)
    cases.append(pytest.param(X, V, a, id="uniform_1d_16"))
    X, V, a = uniform_2d(8, 8)
    cases.append(pytest.param(X, V, a, id="uniform_2d_8x8"))
    X, V, a = perturbed_1d(32, delta=0.3, seed=7)
    cases.append(pytest.param(X, V, a, id="perturbed_1d_32"))
    X, V, _ = perturbed_2d(8, 8, delta=0.3, seed=7)
    # The 2D perturbed cloud takes its volumes from the nodal domains.
    cases.append(pytest.param(X, build_domains(X)["volume"], 2.0 / 8.0,
                              id="perturbed_2d_8x8"))
    return cases


@pytest.mark.parametrize("X,V,a", _cases())
def test_partition_of_unity(X, V, a):
    """``sum_I Psi_I(x) = 1`` at every particle."""
    S = shape_function_matrix(X, X, V, a)
    assert np.max(np.abs(S.sum(axis=1) - 1.0)) < TOL


@pytest.mark.parametrize("X,V,a", _cases())
def test_linear_reproduction(X, V, a):
    """``sum_I Psi_I(x) (x_I - x) = 0`` at every particle."""
    S = shape_function_matrix(X, X, V, a)
    # residual[j, q] = sum_K S[j, K] * (X[K, q] - X[j, q])
    residual = np.einsum("jk,kq->jq", S, X) - X
    assert np.max(np.abs(residual)) < TOL


@pytest.mark.parametrize("X,V,a", _cases())
def test_vc_gradient_annihilates_constants(X, V, a):
    """The VC gradient rows sum to zero, so constants are annihilated."""
    dom = build_domains(X)
    D = vci_gradient(X, dom, a)
    assert np.max(np.abs(D["grad"].sum(axis=1))) < TOL


@pytest.mark.parametrize("X,V,a", _cases())
def test_vc_gradient_reproduces_identity(X, V, a):
    """``sum_I x_I (x) grad^VC Psi_I(x_J) = I``."""
    dom = build_domains(X)
    D = vci_gradient(X, dom, a)
    assert linear_exactness_error(X, D) < TOL


@pytest.mark.parametrize("X,V,a", _cases())
def test_vc_gradient_boundary_identity(X, V, a):
    """``sum_K V_K grad^VC Psi_I(x_K) = int_{dOmega} Psi_I n dA``.

    This is the telescoping identity quoted in ``rkpm/eg.py``; interior facets
    cancel in pairs and only the domain boundary survives.  It is the reason
    RKPM shape functions, which do not vanish on the boundary, produce a
    non-zero nodal volume term for a linear field.
    """
    dom = build_domains(X)
    Vd = np.asarray(dom["volume"], dtype=float)
    D = vci_gradient(X, dom, a)

    left = np.einsum("k,kiq->iq", Vd, D["grad"])

    bf = boundary_facets(dom)
    centers = dom["face_center"][bf]
    normals = dom["face_normal"][bf]
    lengths = dom["face_length"][bf]
    Sb = shape_function_matrix(centers, X, Vd, a)
    right = np.einsum("fk,f,fq->kq", Sb, lengths, normals)

    assert np.max(np.abs(left - right)) < 1.0e-10


@pytest.mark.parametrize("X,V,a", _cases())
def test_stabilization_annihilates_linear_fields(X, V, a):
    """The gradient-difference stabilization vanishes for linear ``u``, ``v``.

    Both the direct and the VC gradient reproduce the linear basis exactly, so
    their difference annihilates it.  This is what lets the stabilization
    restore rank without perturbing consistency.
    """
    dom = build_domains(X)
    d = X.shape[1]
    r = volume_stiffness(X, dom, a)

    # Constant and each linear coordinate direction.
    fields = [np.ones(X.shape[0])] + [X[:, q].copy() for q in range(d)]
    for u in fields:
        assert np.max(np.abs(r["K_stab"] @ u)) < 1.0e-10
