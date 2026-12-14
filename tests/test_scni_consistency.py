"""Conforming-cell smoothing versus direct nodal VC: distinct identities."""
import numpy as np
import pytest

from rkpm.cloud import uniform_2d, perturbed_2d
from rkpm.domains import build_domains
from rkpm.nsni import operators
from rkpm.vci import vci_gradient, partition_of_unity_error, linear_exactness_error


@pytest.mark.parametrize('perturbed', [False, True])
def test_smoothed_gradient_global_boundary_identity(perturbed):
    X, _, radius = (perturbed_2d(6, 6, seed=7) if perturbed else uniform_2d(6, 6))
    cells = build_domains(X)
    smoothed = vci_gradient(X, cells, radius)
    nodal = operators(X, cells, radius)
    # Shared-face quadrature cancels when each cell is summed; the target is
    # computed independently from the physical boundary facets by operators().
    integrated = np.einsum('j,jiq->iq', cells['volume'], smoothed['grad'])
    assert np.max(np.abs(integrated - nodal['integration_target'])) < 1.e-12
    assert partition_of_unity_error(smoothed) < 1.e-12
    assert linear_exactness_error(X, smoothed) < 1.e-12
    # This identity does not imply the direct nodal gradient also satisfies it.
    direct = np.column_stack([g.T @ cells['volume'] for g in nodal['G']])
    assert np.max(np.abs(direct - nodal['integration_target'])) > 1.e-5
    corrected = np.column_stack([g.T @ cells['volume'] for g in nodal['Gtest']])
    assert np.max(np.abs(corrected - nodal['integration_target'])) < 1.e-12


def test_uncorrected_direct_nodal_method_fails_perturbed_affine_patch():
    from rkpm import cwf
    X, _, radius = perturbed_2d(6, 6, seed=7)
    cells = build_domains(X)
    exact = lambda x: 1 + 2*x[:, 0] + 3*x[:, 1]
    corrected = cwf.assemble(X, cells, radius, bc=exact, correction=True)
    _, _, p_corrected = cwf.solve(corrected)
    uncorrected = cwf.assemble(X, cells, radius, bc=exact, correction=False)
    _, _, p_uncorrected = cwf.solve(uncorrected)
    assert np.max(np.abs(p_corrected - exact(X))) < 1.e-11
    assert np.max(np.abs(p_uncorrected - exact(X))) > 1.e-3
    # Conservation is not a substitute for the patch test.
    assert cwf.diagnostics(uncorrected, *uncorrected['solution'][:2*len(X)].reshape(2, -1))['max_relative_balance_error'] < 1.e-10


def test_boundary_penalty_scale_independent_of_quadrature_refinement():
    from rkpm import eg
    X, _, radius = perturbed_2d(6, 6, seed=19)
    exact = lambda x: 1 + x[:, 0] + x[:, 1]
    totals = []
    for refine in (2, 4, 8, 16):
        cells = build_domains(X, refine=refine)
        state = eg.assemble_darcy(X, 1., radius, cells, bc=exact)
        totals.append(np.sum(state['boundary']['gam']))
        _, _, pressure = eg.solve_darcy(state)
        assert np.max(np.abs(pressure-exact(X))) < 1.e-10
    # Identical physical cells and penalty scales despite different Gauss rules.
    np.testing.assert_allclose(totals, totals[0], rtol=1.e-12, atol=1.e-12)
