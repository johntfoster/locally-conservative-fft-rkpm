"""Full periodic pressure action, independent flux balance and convergence."""
import numpy as np
import pytest

from rkpm.periodic_flow import PeriodicDarcy
from rkpm.nsni import implicit_gradient


def test_full_variable_mobility_operator_matches_sparse_assembly():
    op = PeriodicDarcy(12)
    rng = np.random.default_rng(712)
    z = rng.normal(size=2 * op.n**2)
    k = np.exp(rng.uniform(-1, 1, size=(op.n, op.n)))
    matrix = op.assemble(k)
    reference = matrix @ z
    for backend in ('direct', 'fft'):
        np.testing.assert_allclose(op.apply(z, k, backend), reference,
                                   atol=2.e-12, rtol=2.e-12)
    np.testing.assert_allclose(matrix.toarray(), matrix.toarray().T, atol=1.e-13)
    # Exactly the two constant modes are removed; stabilization is included.
    eigenvalues = np.linalg.eigvalsh(matrix.toarray())
    assert np.max(abs(eigenvalues[:2])) < 1.e-11
    assert eigenvalues[2] > 1.e-7


def test_implicit_stencil_against_finite_difference_of_implicit_field():
    """FC-RKPM NSNI derivative H_{0J} against a finite difference of U_J."""
    op = PeriodicDarcy(16, direct=False)
    n = op.n
    impulse = np.zeros((n, n))
    impulse[0, 0] = 1.
    hessian = op.lattice.evaluate(impulse, which=("hessian",))["hessian"]
    reach = int(np.ceil(op.support)) + 1
    offsets = np.array([[a, b] for a in range(-reach, reach + 1)
                        for b in range(-reach, reach + 1)])
    particles = offsets * op.h
    volumes = np.full(len(particles), op.volume)
    epsilon = 1.e-7
    for q in range(2):
        displacement = epsilon * np.eye(2)[q:q + 1]
        up, _ = implicit_gradient(displacement, particles, volumes, op.support * op.h)
        um, _ = implicit_gradient(-displacement, particles, volumes, op.support * op.h)
        for t in range(2):
            fd = ((up[t] - um[t]) / (2 * epsilon)).toarray()[0]
            # H_{0J} = d_q U^(t)_J(0) equals the impulse response at -J.
            fc = hessian[t, q][tuple((-offsets % n).T)]
            np.testing.assert_allclose(fc, fd, atol=2.e-7, rtol=1.e-7)


def test_periodic_manufactured_pressure_converges_and_balances():
    errors = []
    for n in (12, 24, 48):
        op = PeriodicDarcy(n)
        x, y = np.meshgrid(np.arange(n) / n, np.arange(n) / n, indexing='ij')
        exact = np.sin(2 * np.pi * x) * np.cos(2 * np.pi * y)
        source = 8 * np.pi**2 * exact
        result = op.solve(source)
        errors.append(np.sqrt(np.mean((op.pressure(result['solution']) - exact)**2)))
        assert result['residual'] < 1.e-9
        assert result['balance_max'] < 1.e-10
        if n == 12:
            direct = op.solve(source, backend='direct')
            np.testing.assert_allclose(result['solution'], direct['solution'], atol=1.e-9)
    assert errors[0] / errors[1] > 3.5
    assert errors[1] / errors[2] > 3.5


def test_rejects_incompatible_periodic_source():
    with pytest.raises(ValueError, match='zero mean'):
        PeriodicDarcy(12).solve(np.ones((12, 12)))


def test_heterogeneous_fft_solve_against_sparse_lu():
    op = PeriodicDarcy(12)
    x, y = np.meshgrid(np.arange(12) / 12, np.arange(12) / 12, indexing='ij')
    source = np.sin(2 * np.pi * x) * np.cos(2 * np.pi * y)
    k = np.exp(np.sin(2 * np.pi * x) + np.cos(2 * np.pi * y))
    fft = op.solve(source, k)
    direct = op.solve_sparse(source, k)
    np.testing.assert_allclose(fft['solution'], direct['solution'], atol=2.e-10)
    assert fft['balance_max'] < 1.e-11
    assert fft['residual'] < 1.e-9
    assert op.solve(source)['iterations'] == 1


def test_batched_spectral_operator_and_both_solvers_match_sparse():
    from rkpm.spectral_pressure import SpectralPressure
    op = PeriodicDarcy(12)
    spectral = SpectralPressure(op)
    rng = np.random.default_rng(99)
    z = rng.normal(size=(2, 12, 12))
    k = np.exp(rng.uniform(-.5, .5, size=(12, 12)))
    np.testing.assert_allclose(spectral.apply(z, k).ravel(), op.assemble(k) @ z.ravel(),
                               atol=2.e-12, rtol=2.e-12)
    source = rng.normal(size=(12, 12))
    source -= source.mean()
    reference = op.solve_sparse(source, k)
    for method in ('cg', 'relaxation'):
        result = spectral.solve(source, k, method=method)
        np.testing.assert_allclose(result['solution'].ravel(), reference['solution'], atol=2.e-9)
        flux = spectral.fluxes(result['solution'], k)
        balance = sum(flux[q] - np.roll(flux[q], 1, axis=q) for q in range(2)) - op.volume * source
        assert np.max(abs(balance)) < 1.e-10
        assert result['residual'] < 1.e-10


def test_two_dimensional_impes_with_evolving_mobility_all_solvers():
    from rkpm.periodic_transport import displacement
    results = [displacement(n=12, final_time=.002, solver=solver)
               for solver in ('sparse-lu', 'fft-cg', 'fft-relaxation')]
    for result in results:
        assert result['steps'] >= 2
        assert result['max_water_mass_error'] < 1.e-13
        assert result['max_cell_balance'] < 1.e-9
        assert result['history'][-1]['saturation_max'] > .05
        np.testing.assert_allclose(result['saturation'], results[0]['saturation'], atol=1.e-9)
        np.testing.assert_allclose(result['pressure'], results[0]['pressure'], atol=1.e-8)
