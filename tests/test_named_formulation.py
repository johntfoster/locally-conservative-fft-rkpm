"""Independent algebra/physics gates for the named VC-NSNI path with a Nitsche boundary."""
import numpy as np
import pytest

from rkpm.cloud import uniform_1d, perturbed_1d, uniform_2d, perturbed_2d
from rkpm.domains import build_domains
from rkpm.eg import assemble_darcy
from rkpm.nsni import operators, implicit_gradient, cell_second_moments
from rkpm.cwf import assemble, solve, diagnostics, balance, boundary_fluxes


def test_smooth_source_is_the_quadrature_functional_not_collocation():
    X, _, a = perturbed_2d(5, 5, seed=7)
    dom = build_domains(X)
    f = 1 + X[:, 0] ** 2 + 2 * X[:, 1]
    state = assemble_darcy(X, 1., a, dom, source=f)
    coefficients = np.random.default_rng(11).standard_normal(len(X))
    expected = np.sum(dom['volume'] * f * (state['S'] @ coefficients))
    assert abs(coefficients @ state['b'][:len(X)] - expected) < 1.e-13
    assert np.allclose(state['b'][len(X):], dom['volume'] * f)
    assert np.linalg.norm(state['b'][:len(X)] - dom['volume'] * f) > .01


@pytest.mark.parametrize('dim', [1, 2])
def test_cell_second_moments_are_geometric_not_tuned(dim):
    n = 6
    X, _, _ = uniform_1d(n) if dim == 1 else uniform_2d(n, n)
    dom = build_domains(X)
    assert np.allclose(cell_second_moments(X, dom), (1/n)**(dim+2)/12, rtol=1.e-13)


def test_implicit_derivative_is_analytic_and_reproducing():
    X, V, a = perturbed_2d(6, 6, seed=7)
    V = build_domains(X)['volume']
    U, H = implicit_gradient(X, X, V, a)
    poly = np.column_stack([np.ones(len(X)), X])
    for q in range(2):
        expected = np.zeros_like(poly)
        expected[:, q+1] = 1.
        assert np.max(np.abs(U[q] @ poly - expected)) < 1.e-12
        for r in range(2):
            assert np.max(np.abs(H[q][r] @ poly)) < 1.e-10
            step = np.zeros_like(X)
            eps = 1.e-6 * a
            step[:, r] = eps
            up, _ = implicit_gradient(X + step, X, V, a)
            um, _ = implicit_gradient(X - step, X, V, a)
            fd = (up[q] - um[q]) / (2*eps)
            assert np.max(np.abs((H[q][r] - fd).toarray())) < 2.e-6


def test_vc_is_test_only_and_satisfies_integration_constraint():
    X, _, a = perturbed_2d(6, 6, seed=7)
    dom = build_domains(X)
    op = operators(X, dom, a)
    for q in range(2):
        assert np.max(np.abs(op['Gtest'][q].T @ dom['volume'] - op['integration_target'][:, q])) < 1.e-12
    assert np.max(np.abs((op['K'] - op['K'].T).toarray())) > 1.e-4
    affine = 1+2*X[:, 0]+3*X[:, 1]
    assert np.max(np.abs(op['K_stabilization'] @ affine)) < 1.e-11


@pytest.mark.parametrize('dim', [1, 2])
@pytest.mark.parametrize('perturbed', [False, True])
def test_nonhomogeneous_patch_total_trace_and_every_cell(dim, perturbed):
    X, _, a = ((perturbed_1d(12, seed=7) if perturbed else uniform_1d(12)) if dim == 1
               else (perturbed_2d(6, 6, seed=7) if perturbed else uniform_2d(6, 6)))
    dom = build_domains(X)
    exact = lambda x: 1 + x @ np.arange(2, 2+dim)
    tensor = np.array([[3., .4], [.4, 1.]]) if dim == 2 else 2.
    st = assemble(X, dom, a, bc=exact, kappa=tensor)
    c, o, p = solve(st)
    d = diagnostics(st, c, o)
    assert np.max(np.abs(p - exact(X))) < 1.e-11
    # An affine field is reproduced, so the weakly imposed trace is exact too.
    assert d['weak_trace_error_max'] < 1.e-11
    assert d['weak_trace_error_l2'] < 1.e-11
    assert d['projected_equation_residual'] < 1.e-11
    assert d['max_relative_balance_error'] < 1.e-10
    assert d['gauge_error'] < 1.e-11


def test_heterogeneous_anisotropic_balance_includes_nitsche_boundary_flux():
    X, _, a = perturbed_2d(8, 8, seed=7)
    dom = build_domains(X)
    tensor = np.broadcast_to(np.array([[3., .4], [.4, 1.]]), (len(X),2,2)).copy()
    tensor[X[:,0] > .5] *= 1000.
    src = lambda x: 1 + x[:,0]
    st = assemble(X, dom, a, source=src, bc=lambda x: 1-x[:,0], kappa=tensor)
    c, o, _ = solve(st)
    R, relative = balance(st, c, o)
    assert relative < 1.e-10
    physical_only = -st['boundary']['weights'] * np.asarray(st['boundary']['flux'] @ np.asarray(c, dtype=float))
    corrected = np.asarray(boundary_fluxes(st, c, o), dtype=float)
    assert np.linalg.norm(corrected-physical_only) > 1.e-6
    # Independently sum interface cancellation plus boundary flux and source.
    assert abs(corrected.sum() - (st['V']*st['source']).sum()) < 1.e-8


def test_bordered_nonsymmetric_system_has_no_unexplained_null_mode():
    X, _, a = perturbed_2d(5, 5, seed=7)
    st = assemble(X, build_domains(X), a, bc=lambda x: 1+x[:,0])
    sv = np.linalg.svd(st['augmented'].toarray(), compute_uv=False)
    assert sv[-1] / sv[0] > 1.e-10


def test_refined_solver_resolves_high_contrast_anisotropic_flux_and_exact_trace():
    X, _, a = uniform_2d(8, 8)
    dom = build_domains(X)
    angle = .37
    Q = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    tensor = np.where(X[:, 0] < .5, 1.e3, 1.)[:, None, None] * (Q @ np.diag([100.,1.]) @ Q.T)[None,:,:]
    st = assemble(X, dom, a, source=lambda x: np.ones(len(x)),
                  bc=lambda x: 1-x[:, 0], kappa=tensor, eta=10.)
    c, o, _ = solve(st)
    report = diagnostics(st, c, o)
    assert report['max_relative_balance_error'] < 1.e-10
    assert report['projected_equation_residual'] < 1.e-11
    # The data are imposed weakly; the trace is exact only when the solution
    # is reproduced. The same material with the affine field 1 - x and no
    # source is such a case.
    st = assemble(X, dom, a, bc=lambda x: 1-x[:, 0], kappa=tensor[0], eta=10.)
    c, o, p = solve(st)
    report = diagnostics(st, c, o)
    assert np.max(np.abs(p - (1 - X[:, 0]))) < 1.e-11
    assert report['weak_trace_error_max'] < 1.e-11
    assert report['max_relative_balance_error'] < 1.e-10


def test_tensor_nsni_energy_matches_source_implicit_displacement_expansion():
    """Integrate Eq.32 expansion, independently differentiating implicit fields.

    The source uses grad(uhat_t), not derivative_t of an implicit gradient
    vector; those indices do not commute for this approximation. Rectangular
    perturbed cells and rotated anisotropy expose an accidental swap.
    """
    X, _, a = perturbed_2d(6, 4, seed=31)
    dom = build_domains(X)
    V = dom['volume']
    K = np.array([[7., 2.], [2., 1.]])
    op = operators(X, dom, a, kappa=K)
    coefficients = np.random.default_rng(19).standard_normal(len(X))
    implicit_field_gradients = np.empty((len(X), 2, 2))
    eps = a * 1.e-6
    for spatial in range(2):
        shift = np.zeros_like(X); shift[:, spatial] = eps
        plus, _ = implicit_gradient(X+shift, X, V, a)
        minus, _ = implicit_gradient(X-shift, X, V, a)
        for implicit in range(2):
            implicit_field_gradients[:, implicit, spatial] = (
                (plus[implicit] @ coefficients) - (minus[implicit] @ coefficients)) / (2*eps)
    signs = np.array([[-1.,-1.],[-1.,1.],[1.,-1.],[1.,1.]])
    offsets = np.sqrt(op['moments']/V[:,None])[:,None,:] * signs[None,:,:]
    # Symmetric cubature has the exact diagonal second moments used by NSNI.
    expanded = np.einsum('lkt,ltq->lkq', offsets, implicit_field_gradients)
    integrated_energy = np.sum(V[:,None] * np.einsum('lkq,qr,lkr->lk', expanded,K,expanded))/4
    assembled_energy = float(coefficients @ op['K_stabilization'] @ coefficients)
    assert abs(assembled_energy-integrated_energy)/abs(integrated_energy) < 2.e-8
    assert np.max(np.abs(op['moments'][:,0]-op['moments'][:,1])) > 1.e-5
    assert np.max(np.abs(implicit_field_gradients[:,0,1]-implicit_field_gradients[:,1,0])) > .01
