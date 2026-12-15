"""Nitsche boundary of the VC-NSNI path: flux identity and the computed penalty.

Replaces the constraint-elimination experiment of the superseded CWF-II
point-constraint method (``validation/superseded/``).
"""
import numpy as np
import pytest

from rkpm.cloud import perturbed_1d, perturbed_2d, uniform_1d, uniform_2d
from rkpm.domains import build_domains
from rkpm import cwf


def _cloud(dim, perturbed, n):
    if dim == 1:
        X, _, radius = perturbed_1d(n, seed=7) if perturbed else uniform_1d(n)
    else:
        X, _, radius = perturbed_2d(n, n, seed=7) if perturbed else uniform_2d(n, n)
    return X, build_domains(X), radius


@pytest.mark.parametrize('dim', [1, 2])
def test_cell_indicator_rows_are_the_balance_closed_with_the_nitsche_flux(dim):
    """Rows of the cell corrections equal sum F + sum F_f^N - V f for ANY vector."""
    X, dom, radius = _cloud(dim, True, 8 if dim == 1 else 5)
    n = len(X)
    mobility = np.where(X[:, 0] < .5, 1.e3, 1.)
    state = cwf.assemble(X, dom, radius, source=lambda x: 1 + x[:, 0],
                         bc=lambda x: 1 + x[:, 0] ** 2, kappa=mobility)
    y = np.random.default_rng(5).standard_normal(2 * n).astype(np.longdouble)
    rows = (state['A'].astype(np.longdouble) @ y - state['b'].astype(np.longdouble))[n:]
    residual, _ = cwf.balance(state, y[:n], y[n:])
    assert np.max(np.abs(rows - residual)) < 1.e-13 * np.max(np.abs(residual))


def test_solved_system_balances_every_cell_and_needs_the_penalty_flux():
    X, dom, radius = _cloud(2, True, 4)
    state = cwf.assemble(X, dom, radius, source=lambda x: 1 + x[:, 0],
                         bc=lambda x: 1 + x[:, 0] ** 2)
    c, o, _ = cwf.solve(state)
    _, closed = cwf.balance(state, c, o)
    assert closed < 1.e-10
    # Dropping the penalty part of F_f^N leaves the boundary cells unbalanced.
    consistency_only = dict(state, boundary=dict(state['boundary'],
                                                 penalty=np.zeros_like(state['boundary']['penalty'])))
    _, open_balance = cwf.balance(consistency_only, c, o)
    assert open_balance > 1.e-3
    # Interior fluxes cancel in the sum, so the boundary fluxes carry the source.
    total = cwf.boundary_fluxes(state, c, o).sum()
    assert abs(total - (state['V'] * state['source']).sum()) < 1.e-10


def test_bordered_system_is_the_enriched_matrix_plus_the_mean_row():
    X, dom, radius = _cloud(2, True, 4)
    state = cwf.assemble(X, dom, radius, bc=lambda x: 1 + x[:, 0])
    n = len(X)
    augmented = state['augmented'].toarray()
    assert augmented.shape == (2 * n + 1, 2 * n + 1)
    assert np.array_equal(augmented[:2 * n, :2 * n], state['A'].toarray())
    assert np.array_equal(augmented[-1, :2 * n], state['gauge'])
    assert np.array_equal(augmented[:2 * n, -1], state['gauge'])
    # (p + alpha, c - alpha) leaves the total pressure unchanged: a null vector of A.
    shift = np.r_[np.ones(n), -np.ones(n)]
    assert np.max(np.abs(state['A'] @ shift)) < 1.e-10 * abs(state['A']).max()


def test_penalty_constants_are_invariant_under_mobility_rescaling():
    X, dom, radius = _cloud(2, True, 8)
    bc = lambda x: 1 - x[:, 0]
    tensor = np.broadcast_to(np.array([[3., .4], [.4, 1.]]), (len(X), 2, 2)).copy()
    tensor[X[:, 0] > .5] *= 1000.
    for mobility, factor in ((1., 1.e-5), (tensor, 7.3e4)):
        reference = cwf.assemble(X, dom, radius, bc=bc, kappa=mobility)['penalty_constants']
        scaled = cwf.assemble(X, dom, radius, bc=bc, kappa=factor * np.asarray(mobility))['penalty_constants']
        assert np.max(np.abs(scaled / reference - 1)) < 1.e-6
    # The constants do depend on the tensor itself, and not on eta, source or data.
    isotropic = cwf.assemble(X, dom, radius, bc=bc)['penalty_constants']
    anisotropic = cwf.assemble(X, dom, radius, bc=bc, kappa=tensor)['penalty_constants']
    assert np.max(np.abs(anisotropic / isotropic - 1)) > .1
    other = cwf.assemble(X, dom, radius, bc=lambda x: x[:, 1] ** 2, source=lambda x: x[:, 0], eta=.3)
    assert np.array_equal(other['penalty_constants'], isotropic)


def test_lattice_edge_and_corner_constants():
    """Radius 2 spacings: four values, set by the distance from the corner."""
    for n in (12, 20):
        X, dom, radius = _cloud(2, False, n)
        state = cwf.assemble(X, dom, radius, bc=lambda x: 1 + x[:, 0])
        bd = state['boundary']
        first = np.unique(bd['group'], return_index=True)[1]
        centre = bd['nodes']
        tangent = np.where(np.abs(bd['normals'][first, 0]) > 0, centre[:, 1], centre[:, 0])
        cell = np.minimum(np.floor(tangent * n).astype(int), n - 1)
        distance = np.minimum(cell, n - 1 - cell)
        C = state['penalty_constants']
        expected = {0: 0.73285482, 1: 0.79318792, 2: 0.98879708}
        for d in range(n // 2):
            assert np.allclose(C[distance == d], expected.get(d, 1.03609653), rtol=1.e-7)
        assert np.allclose(state['penalty_gamma'], cwf.DEFAULT_THETA * C)


def test_one_dimensional_endpoint_constants():
    for n in (8, 16, 40):
        X, dom, radius = _cloud(1, False, n)
        state = cwf.assemble(X, dom, radius, bc=lambda x: 1 + x[:, 0])
        assert np.allclose(state['penalty_constants'], [.8, .8], rtol=1.e-9)
    X, dom, radius = _cloud(1, True, 16)
    C = cwf.assemble(X, dom, radius, bc=lambda x: 1 + x[:, 0])['penalty_constants']
    assert C.shape == (2,) and np.all(C > .5) and np.all(C < 2.)


def test_supplied_penalty_constants_and_theta_are_used():
    X, dom, radius = _cloud(2, True, 5)
    bc = lambda x: 1 + x[:, 0]
    state = cwf.assemble(X, dom, radius, bc=bc)
    again = cwf.assemble(X, dom, radius, bc=bc, penalty_constants=state['penalty_constants'])
    assert abs(again['A'] - state['A']).max() == 0.
    doubled = cwf.assemble(X, dom, radius, bc=bc, theta=2 * cwf.DEFAULT_THETA)
    half = cwf.assemble(X, dom, radius, bc=bc, penalty_constants=2 * state['penalty_constants'])
    assert abs(doubled['A'] - half['A']).max() < 1.e-12 * abs(half['A']).max()
    assert np.allclose(doubled['boundary']['penalty'], 2 * state['boundary']['penalty'])


def test_symmetric_part_is_positive_definite_on_the_mean_free_subspace():
    X, dom, radius = _cloud(2, True, 10)
    bc = lambda x: 1 + x[:, 0]
    def smallest(theta):
        state = cwf.assemble(X, dom, radius, bc=bc, theta=theta)
        A = state['A'].toarray()
        g = state['gauge'] / np.linalg.norm(state['gauge'])
        P = np.eye(len(g)) - np.outer(g, g)
        values = np.linalg.eigvalsh(P @ (.5 * (A + A.T)) @ P)
        return values[1]            # values[0] is the removed mean direction
    assert smallest(cwf.DEFAULT_THETA) > 0
    assert smallest(.25) < 0      # too small a safety factor loses definiteness


def test_trace_data_gain_is_moderate_at_the_default_safety_factor():
    X, dom, radius = _cloud(2, True, 12)
    state = cwf.assemble(X, dom, radius, bc=lambda x: 1 + x[:, 0])
    assert 0 < cwf.trace_data_gain(state) < 50
