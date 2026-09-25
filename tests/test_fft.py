"""Gradient orientation, polynomial exactness and analytic RKPM equivalence."""
import numpy as np
import pytest
from rkpm.fft import periodic_operator, apply_direct, apply_fft, stencil_matches_rkpm


@pytest.mark.parametrize('dim', [1, 2])
@pytest.mark.parametrize('degree', [0, 1])
def test_periodic_derivative_matches_direct_and_analytic_kernel(dim, degree):
    n = 24
    rng = np.random.default_rng(4)
    field = rng.normal(size=(n,) * dim)
    for axis in range(dim):
        op = periodic_operator(n, 2.5 / n, degree=degree, dim=dim, derivative=axis)
        np.testing.assert_allclose(apply_fft(op, field), apply_direct(op, field), atol=1e-13)
        assert stencil_matches_rkpm(n, 2.5 / n, degree=degree, dim=dim, derivative=axis) < 1e-12
        assert np.max(np.abs(apply_fft(op, np.ones_like(field)))) < 1e-12


def test_linear_reproduction_and_derivative_orientation():
    n = 32
    for axis in range(2):
        op = periodic_operator(n, 2.5 / n, dim=2, derivative=axis)
        moments = np.einsum('n,nd->d', op['values'], op['offsets'] * op['h'])
        np.testing.assert_allclose(moments, np.eye(2)[axis], atol=1e-13)


def test_periodic_sine_gradient_converges_with_correct_sign():
    errors = []
    for n in (16, 32, 64):
        x = np.arange(n) / n
        op = periodic_operator(n, 2 / n, dim=1, derivative=0)
        numerical = apply_fft(op, np.sin(2 * np.pi * x))
        errors.append(np.max(np.abs(numerical - 2 * np.pi * np.cos(2 * np.pi * x))))
    assert errors[0] / errors[1] > 3.8
    assert errors[1] / errors[2] > 3.8


def test_fft_reuses_operator_transform(monkeypatch):
    op = periodic_operator(16, 2 / 16, derivative=0)
    original = np.fft.fftn
    calls = []
    def counted(value):
        calls.append(value)
        return original(value)
    monkeypatch.setattr(np.fft, 'fftn', counted)
    apply_fft(op, np.arange(16))
    assert len(calls) == 1  # input transform only, not a second kernel transform


def test_analytic_gradient_matches_shifted_interpolation_finite_difference():
    from rkpm.kernel import shape_functions
    n = 32
    op = periodic_operator(n, 2.5 / n, dim=1, derivative=0)
    particles = op['offsets'] * op['h']
    delta = 1e-7
    plus = shape_functions(np.array([[delta]]), particles, op['V'], op['a'])
    minus = shape_functions(np.array([[-delta]]), particles, op['V'], op['a'])
    def scatter(sf):
        out = np.zeros(len(particles))
        count = sf['count'][0]
        out[sf['idx'][0, :count]] = sf['psi'][0, :count]
        return out
    difference = (scatter(plus) - scatter(minus)) / (2 * delta)
    np.testing.assert_allclose(op['values'], difference, atol=1e-8, rtol=1e-8)
