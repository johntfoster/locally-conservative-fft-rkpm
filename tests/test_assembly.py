"""Unit tests for the enriched assembly of ``docs/FORMULATION.md`` Section 5.

The two hard requirements tested here are those the specification calls out
explicitly:

* the interface flux is single valued and antisymmetric, ``F_ji = -F_ij``,
  exactly in floating point;
* the enrichment row of the assembled system is an exact cellwise balance, so
  the residual is at round-off rather than at a tolerance.
"""

from __future__ import annotations

import numpy as np
import pytest

from rkpm.cloud import perturbed_2d, uniform_1d, uniform_2d
from rkpm.domains import build_domains
from rkpm.eg import (
    assemble_darcy,
    interface_fluxes,
    local_balance_residual,
    solve_darcy,
)


def _zero_mean_source(x):
    """A source with zero mean, so the pure-Neumann problem is consistent."""
    x = np.atleast_2d(x)
    return np.sin(2.0 * np.pi * x[:, 0]) * np.sin(2.0 * np.pi * x[:, 1])


def _state(n=8):
    X, V, a = uniform_2d(n, n)
    dom = build_domains(X)
    state = assemble_darcy(X, 1.0, a, dom, source=_zero_mean_source)
    return X, dom, state


def test_interface_flux_is_single_valued():
    """One flux per interface: the post-processed vector has interface length."""
    _, dom, state = _state()
    F = interface_fluxes(state, np.zeros(state["n"]), np.zeros(state["n"]))
    assert F.shape == (dom["measure"].size,)


def test_interface_flux_antisymmetry_is_exact():
    """Reversing an interface's orientation must flip its flux bitwise.

    The paired arithmetic is exact under this reversal: negating the normal
    negates both one-sided normal fluxes, so the average negates exactly, and
    the jump negates exactly.  Hence the assertion is equality, not a
    tolerance.
    """
    _, _, state = _state()
    n = state["n"]
    rng = np.random.default_rng(11)
    c = rng.standard_normal(n)
    o = rng.standard_normal(n)

    F = interface_fluxes(state, c, o)

    flipped = dict(state)
    flipped["i"] = state["j"]
    flipped["j"] = state["i"]
    flipped["normal"] = -state["normal"]
    F_flipped = interface_fluxes(flipped, c, o)

    assert np.array_equal(F_flipped, -F)


@pytest.mark.parametrize("dims", [(16,), (8, 8)])
def test_cellwise_balance_is_round_off(dims):
    """``sum_e F_{I,e} - V_I f(x_I)`` is at round-off for the solved state."""
    if len(dims) == 1:
        X, V, a = uniform_1d(dims[0])
        dom = build_domains(X)
        source = lambda x: np.sin(2.0 * np.pi * np.atleast_2d(x)[:, 0])
    else:
        X, V, a = uniform_2d(*dims)
        dom = build_domains(X)
        source = _zero_mean_source

    state = assemble_darcy(X, 1.0, a, dom, source=source)
    c, o, _ = solve_darcy(state)
    R = local_balance_residual(state, c, o)

    scale = max(np.max(np.abs(state["V"] * state["source_nodes"])), 1.0)
    assert np.max(np.abs(R)) / scale < 1.0e-10


@pytest.mark.parametrize("weak_bc", [False, True])
def test_sparse_assembly_matches_facet_bilinear_form(weak_bc):
    """Independently evaluate all volume, jump, and boundary contributions."""
    from scipy.sparse import isspmatrix_csr

    X, _, a = perturbed_2d(5, 5, delta=0.3, seed=7)
    dom = build_domains(X)
    state = assemble_darcy(
        X, 1.0 + X[:, 0], a, dom,
        bc=(lambda x: 1.0 + x[:, 0]) if weak_bc else None,
    )
    n = state["n"]
    assert isspmatrix_csr(state["A"])
    rng = np.random.default_rng(13)
    trial, test = rng.standard_normal((2, 2 * n))
    grad_u = np.einsum("jiq,i->jq", state["grad"], trial[:n])
    grad_v = np.einsum("jiq,i->jq", state["grad"], test[:n])
    expected = np.sum(state["V"] * state["kappa"] * np.sum(grad_u * grad_v, axis=1))
    for I, J, m, normal, h in zip(
        state["i"], state["j"], state["measure"], state["normal"], state["h_e"],
    ):
        jump_u = trial[n + I] - trial[n + J]
        jump_v = test[n + I] - test[n + J]
        flux_u = 0.5 * (state["kappa"][I] * grad_u[I] + state["kappa"][J] * grad_u[J]) @ normal
        flux_v = 0.5 * (state["kappa"][I] * grad_v[I] + state["kappa"][J] * grad_v[J]) @ normal
        expected += m * (-flux_u * jump_v - flux_v * jump_u + state["eta"] / h * jump_u * jump_v)
    bd = state["boundary"]
    for f, I in enumerate(bd["owner"]):
        trace_u = bd["S"][f] @ trial[:n]
        trace_v = bd["S"][f] @ test[:n]
        flux_u = state["kappa"][I] * grad_u[I] @ bd["normals"][f]
        flux_v = state["kappa"][I] * grad_v[I] @ bd["normals"][f]
        expected -= bd["lengths"][f] * trace_v * flux_u
        if weak_bc:
            full_u, full_v = trace_u + trial[n + I], trace_v + test[n + I]
            expected -= bd["lengths"][f] * (flux_v * full_u + test[n + I] * flux_u)
            expected += bd["gam"][f] * full_u * full_v
    assert test @ state["A"] @ trial == pytest.approx(expected, rel=1e-12, abs=1e-12)


def test_sparse_dirichlet_solve_preserves_dense_gauge_and_boundary_lifting():
    """The sparse constrained solve agrees with the original dense system."""
    X, _, a = perturbed_2d(5, 5, delta=0.3, seed=7)
    state = assemble_darcy(
        X, 1.0, a, build_domains(X),
        source=lambda x: np.sin(x[:, 0]), bc=lambda x: 1.0 + x[:, 0],
    )
    n = state["n"]
    gauge = np.concatenate([state["V"], np.zeros(n)])
    aug = np.zeros((2 * n + 1, 2 * n + 1))
    aug[:-1, :-1] = state["A"].toarray()
    aug[:-1, -1] = aug[-1, :-1] = gauge
    reference = np.linalg.solve(aug, np.r_[state["b"], 0.0])[:-1]
    c, o, p = solve_darcy(state)
    np.testing.assert_allclose(np.r_[c, o], reference, rtol=1e-10, atol=1e-11)
    np.testing.assert_allclose(p, state["S"] @ reference[:n] + reference[n:], rtol=1e-10, atol=1e-11)
    assert abs(state["V"] @ c) < 1e-12
    assert np.max(np.abs(state["A"] @ np.r_[c, o] - state["b"])) < 1e-11
    assert np.max(np.abs(local_balance_residual(state, c, o))) < 1e-11


def test_enrichment_row_matches_flux_balance():
    """The assembled enrichment block equals the recomputed flux balance.

    This pins the consistency between the matrix rows and the flux
    post-processing used by the conservation check.
    """
    _, _, state = _state()
    c, o, _ = solve_darcy(state)
    n = state["n"]
    sol = np.concatenate([c, o])

    from_matrix = state["A"][n:, :] @ sol - state["b"][n:]
    flux_balance = local_balance_residual(state, c, o)

    scale = max(np.max(np.abs(state["b"][n:])), 1.0)
    assert np.max(np.abs(from_matrix - flux_balance)) / scale < 1.0e-12


def test_conservation_includes_boundary_control_volumes():
    """Boundary cells balance too, with heterogeneous permeability.

    The cellwise statement is ``sum_e F_Ie - sum_f Phi_f = V_I f``.  Interior
    cells have no boundary facet, so extending the balance to the boundary
    control volumes is exactly where the discrete divergence theorem is easiest
    to lose: the facet owner must carry its outward Nitsche flux, recomputed
    from primitives rather than read back out of the matrix.
    """
    X, V, a = uniform_2d(8, 8)
    dom = build_domains(X)
    kappa = np.where(X[:, 0] < 0.5, 1.0e3, 1.0)

    def bc(x):
        return 1.0 - np.atleast_2d(x)[:, 0]

    state = assemble_darcy(
        X, kappa, a, dom, source=lambda x: np.ones(np.atleast_2d(x).shape[0]),
        bc=bc, limits=((0.0, 1.0), (0.0, 1.0)),
    )
    c, o, _ = solve_darcy(state)
    R = local_balance_residual(state, c, o)

    owner = state["boundary"]["owner"]
    assert owner.size > 0, "expected boundary facets with weak Dirichlet data"

    scale = max(np.max(np.abs(state["V"] * state["source_nodes"])), 1.0)
    assert R.size == state["n"]
    # Every cell, boundary control volumes included.
    assert np.max(np.abs(R)) / scale < 1.0e-10
