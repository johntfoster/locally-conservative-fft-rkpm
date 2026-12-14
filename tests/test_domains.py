"""Implementation/analytical checks for exact clipped Voronoi control volumes."""
import numpy as np
import pytest

from rkpm.cloud import perturbed_2d, uniform_2d
from rkpm.domains import boundary_facets, build_domains
from rkpm.nsni import cell_second_moments


def test_cartesian_lattice_uses_rectangular_cells():
    X, _, _ = uniform_2d(5, 3)
    dom = build_domains(X)
    assert dom["exact"] and dom["geometry"] == "cartesian_voronoi"
    np.testing.assert_allclose(dom["volume"], 1 / 15, atol=1.e-14)
    np.testing.assert_allclose(dom["centroid"], X, atol=1.e-14)
    assert len(dom["i"]) == 4 * 3 + 5 * 2
    assert all(len(p) == 4 for p in dom["vertices"])
    np.testing.assert_allclose(np.sum(abs(dom["normal"]), axis=1), 1.)
    expected = np.tile(np.array([(.2)**2, (1/3)**2]) / (15 * 12), (15, 1))
    np.testing.assert_allclose(cell_second_moments(X, dom), expected, atol=1.e-14)


def test_oblique_interface_has_exact_triangle_geometry_and_moments():
    X = np.array([[.25, .25], [.75, .75]])
    dom = build_domains(X, refine=1)
    np.testing.assert_allclose(dom["volume"], [.5, .5], atol=1.e-14)
    np.testing.assert_allclose(dom["centroid"], [[1/3, 1/3], [2/3, 2/3]], atol=1.e-14)
    np.testing.assert_allclose(dom["measure"], [np.sqrt(2)], atol=1.e-14)
    np.testing.assert_allclose(dom["normal"], [[1/np.sqrt(2)] * 2], atol=1.e-14)
    np.testing.assert_allclose(cell_second_moments(X, dom), np.full((2, 2), 1/32),
                               atol=1.e-14)


@pytest.mark.parametrize("refine", [1, 3, 8])
def test_irregular_partition_bisectors_and_divergence(refine):
    X, _, _ = perturbed_2d(7, 5, seed=17)
    dom = build_domains(X, refine=refine)
    assert dom["exact"]
    np.testing.assert_allclose(sum(dom["volume"]), 1., atol=1.e-14)
    assert np.all(dom["volume"] > 0)
    for i, polygon in enumerate(dom["vertices"]):
        distance = np.sum((polygon[:, None, :] - X[None, :, :])**2, axis=2)
        assert np.all(distance[:, i, None] <= distance + 1.e-13)
    for i, j, segment, normal in zip(dom["i"], dom["j"],
                                     dom["interface_vertices"], dom["normal"]):
        np.testing.assert_allclose(np.sum((segment-X[i])**2, axis=1),
                                   np.sum((segment-X[j])**2, axis=1), atol=1.e-13)
        np.testing.assert_allclose(normal, (X[j]-X[i])/np.linalg.norm(X[j]-X[i]),
                                   atol=1.e-13)
    owners = dom["face_owner"]
    weighted = dom["face_length"][:, None] * dom["face_normal"]
    closure = np.zeros_like(X)
    np.add.at(closure, owners, weighted)
    np.testing.assert_allclose(closure, 0, atol=1.e-13)
    first = np.zeros((len(X), 2, 2))
    np.add.at(first, owners, dom["face_center"][:, :, None] * weighted[:, None, :])
    np.testing.assert_allclose(first, dom["volume"][:, None, None]*np.eye(2), atol=1.e-13)
    np.testing.assert_allclose(sum(dom["face_length"][boundary_facets(dom)]), 4.,
                               atol=1.e-13)


def test_geometry_and_second_moments_do_not_depend_on_edge_quadrature():
    X, _, _ = perturbed_2d(6, 5, seed=9)
    coarse, fine = [build_domains(X, refine=r) for r in (1, 8)]
    for key in ("volume", "centroid", "i", "j", "measure", "normal"):
        np.testing.assert_array_equal(coarse[key], fine[key])
    np.testing.assert_allclose(cell_second_moments(X, coarse),
                               cell_second_moments(X, fine), atol=1.e-14)


@pytest.mark.parametrize("irregular", [False, True])
def test_input_order_does_not_change_cells(irregular):
    X, _, _ = (perturbed_2d if irregular else uniform_2d)(5, 4)
    order = np.random.default_rng(11).permutation(len(X))
    original, permuted = build_domains(X), build_domains(X[order])
    np.testing.assert_allclose(permuted["volume"], original["volume"][order], atol=1.e-14)
    np.testing.assert_allclose(permuted["centroid"], original["centroid"][order], atol=1.e-14)


def test_single_cell_clipped_to_nonunit_box():
    X = np.array([[3., -1.]])
    limits = [(2., 6.), (-3., 2.)]
    dom = build_domains(X, limits=limits)
    np.testing.assert_allclose(dom["volume"], [20.])
    np.testing.assert_allclose(dom["centroid"], [[4., -.5]])
    assert dom["normal"].shape == (0, 2)
    assert len(boundary_facets(dom, limits)) == len(dom["face_owner"])


@pytest.mark.parametrize("X", [np.array([[.2, .2], [.2, .2]]),
                               np.array([[1.1, .2]]), np.array([[np.nan, .2]])])
def test_invalid_sites_are_rejected(X):
    with pytest.raises(ValueError):
        build_domains(X)
