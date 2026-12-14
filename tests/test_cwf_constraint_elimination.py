"""Small dense algebraic experiment, not a scalable or new CWF formulation."""
import numpy as np
import pytest
from scipy.linalg import null_space
from scipy.sparse import vstack, csr_matrix

from rkpm.cloud import perturbed_1d, perturbed_2d
from rkpm.domains import build_domains
from rkpm import cwf


@pytest.mark.parametrize('dim', [1, 2])
def test_eliminate_constraints_then_recover_flux_reactions(dim):
    X, _, radius = (perturbed_1d(8, seed=7) if dim == 1
                    else perturbed_2d(4, 4, seed=7))
    dom = build_domains(X)
    source = lambda x: 1 + x[:, 0]
    boundary = lambda x: 1 + x[:, 0] ** 2
    state = cwf.assemble(X, dom, radius, source=source, bc=boundary)
    c, o, _ = cwf.solve(state)
    reference = np.asarray(state['solution'], dtype=float)
    A = state['A'].toarray()
    C = vstack([state['boundary']['T'], csr_matrix(state['gauge'][None, :])]).toarray()
    d = np.r_[state['boundary']['g'], 0.]
    # Null-space elimination solves the same constrained Petrov-Galerkin
    # equations, not a different strong-BC or Nitsche discretization.
    particular = np.linalg.lstsq(C, d, rcond=None)[0]
    Z = null_space(C)
    y = particular + Z @ np.linalg.solve(Z.T @ A @ Z, Z.T @ (state['b'] - A @ particular))
    reactions = np.linalg.lstsq(C.T, state['b'] - A @ y, rcond=None)[0]
    assert np.max(np.abs(C @ y - d)) < 1.e-11
    assert np.max(np.abs(A @ y + C.T @ reactions - state['b'])) < 1.e-10
    assert np.max(np.abs(np.r_[y, reactions] - reference)) < 1.e-9
    _, rel = cwf.balance(state, y[:len(X)], y[len(X):], reactions[:-1])
    assert rel < 1.e-10


def test_boundary_reaction_is_required_for_cellwise_conservation():
    X, _, radius = perturbed_2d(4, 4, seed=7)
    dom = build_domains(X)
    state = cwf.assemble(X, dom, radius, source=lambda x: 1+x[:, 0],
                         bc=lambda x: 1+x[:, 0]**2)
    c, o, _ = cwf.solve(state)
    _, recovered_balance = cwf.balance(state, c, o, state['reactions'])
    _, omitted_balance = cwf.balance(state, c, o, np.zeros_like(state['reactions']))
    assert recovered_balance < 1.e-10
    assert omitted_balance > 1.e-3
