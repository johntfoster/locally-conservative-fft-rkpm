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

from rkpm.cloud import uniform_1d, uniform_2d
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
