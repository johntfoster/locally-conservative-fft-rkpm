"""Fast-convolving RK operators and the bounded FC Darcy operator."""
import numpy as np
import pytest

from rkpm.cloud import uniform_1d, uniform_2d
from rkpm.domains import build_domains
from rkpm.fcrkpm import embedded_unit_box
from rkpm.fc_darcy import FCDarcy
from rkpm.kernel import direct_gradient_matrix, shape_function_matrix
from rkpm.nsni import implicit_gradient
from rkpm import cwf


@pytest.mark.parametrize('dim,factor', [(1, 2.0), (2, 2.0), (2, 2.5)])
def test_corrected_kernel_operators_match_direct_sums(dim, factor):
    n = 9
    lat, inside = embedded_unit_box(n, factor, dim=dim)
    X, V, a = uniform_2d(n, n, factor) if dim == 2 else uniform_1d(n, factor)
    np.testing.assert_allclose(lat.points.reshape(-1, dim)[inside], X, atol=1e-15)
    fc = lat.dense_operators()
    sub = np.ix_(inside, inside)
    S = shape_function_matrix(X, X, V, a)
    G = direct_gradient_matrix(X, X, V, a)
    U, H = implicit_gradient(X, X, V, a)
    scale = lambda A: np.max(np.abs(A))
    assert np.max(np.abs(fc['S'][sub] - S)) < 1e-12 * scale(S)
    for i in range(dim):
        assert np.max(np.abs(fc['G'][i][sub] - G[:, :, i])) < 1e-12 * scale(G)
        assert np.max(np.abs(fc['U'][i][sub] - U[i].toarray())) < 1e-12 * scale(U[i].toarray())
        for j in range(dim):
            ref = H[i][j].toarray()
            assert np.max(np.abs(fc['H'][i, j][sub] - ref)) < 1e-12 * max(scale(ref), 1.)
    outside = np.setdiff1d(np.arange(fc['S'].shape[0]), inside)
    assert np.all(fc['S'][outside] == 0) and np.all(fc['S'][:, outside] == 0)


def test_bounded_fc_operator_and_solution_match_direct_assembly():
    n = 10
    exact = lambda x: 1 + x[:, 0] + np.sin(np.pi * x[:, 0]) * np.sin(np.pi * x[:, 1])
    source = lambda x: 2 * np.pi**2 * np.sin(np.pi * x[:, 0]) * np.sin(np.pi * x[:, 1])
    mobility = lambda x: np.exp(np.sin(2 * np.pi * x[:, 0]) * np.cos(2 * np.pi * x[:, 1]))
    fc = FCDarcy(n, 2.0, mobility=mobility, source=source, bc=exact)
    X, V, a = uniform_2d(n, n, 2.0)
    independent = cwf.assemble(X, build_domains(X), a, source=source, bc=exact, kappa=mobility(X), eta=4.)
    # The penalty constants are eigenvalues: the strip sums of the FC path and
    # the direct assembly agree to the conditioning of that eigenproblem.
    assert np.max(np.abs(fc.penalty_constants / independent['penalty_constants'] - 1)) < 1e-8
    # With the same constants the operators agree to roundoff.
    state = cwf.assemble(X, build_domains(X), a, source=source, bc=exact, kappa=mobility(X), eta=4.,
                         penalty_constants=fc.penalty_constants)
    z = np.random.default_rng(3).standard_normal(2 * n * n)
    reference = state['A'] @ z
    assert np.max(np.abs(fc.apply(z) - reference)) < 1e-12 * np.max(np.abs(reference))
    np.testing.assert_allclose(fc.b, state['b'], atol=1e-12 * np.max(np.abs(state['b'])))
    _, _, pressure = cwf.solve(state)
    solved = fc.solve()
    assert solved['residual'] < 1e-11
    assert np.max(np.abs(solved['pressure'] - pressure)) < 1e-8
    assert solved['balance'] < 1e-7


def test_affine_patch_through_fc_solver():
    affine = lambda x: 1 + 2 * x[:, 0] + 3 * x[:, 1]
    fc = FCDarcy(12, 2.0, source=None, bc=affine)
    solved = fc.solve()
    assert np.max(np.abs(solved['pressure'] - affine(fc.X))) < 1e-10


@pytest.mark.parametrize('n,factor,shortcut', [(24, 2.0, True), (28, 2.5, True), (12, 2.0, False)])
def test_fc_penalty_constants_match_the_direct_patch_rule(n, factor, shortcut):
    """Representative-segment shortcut (uniform mobility, large lattice) and full strip sums."""
    exact = lambda x: 1 + x[:, 0]
    fc = FCDarcy(n, factor, bc=exact)
    assert (fc.penalty_representatives is not None) == shortcut
    if shortcut:
        assert fc.penalty_representatives < 4 * n
    X, V, a = uniform_2d(n, n, factor)
    direct = cwf.assemble(X, build_domains(X), a, bc=exact)['penalty_constants']
    assert np.max(np.abs(fc.penalty_constants / direct - 1)) < 1e-8


def test_box_inverse_alone_reaches_the_same_solution_in_more_iterations():
    exact = lambda x: 1 + x[:, 0] + np.sin(np.pi * x[:, 0]) * np.sin(np.pi * x[:, 1])
    source = lambda x: 2 * np.pi**2 * np.sin(np.pi * x[:, 0]) * np.sin(np.pi * x[:, 1])
    corrected = FCDarcy(16, 2.0, source=source, bc=exact).solve()
    plain = FCDarcy(16, 2.0, source=source, bc=exact, boundary_correction=False).solve()
    assert plain['residual'] < 1e-11 and corrected['residual'] < 1e-11
    assert np.max(np.abs(plain['pressure'] - corrected['pressure'])) < 1e-9
    assert corrected['iterations'] < plain['iterations']
    assert corrected['balance'] < 1e-7
