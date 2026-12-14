"""Observe shared experimental defaults without changing their execution."""
from rkpm.cloud import DEFAULT_RADIUS_FACTOR
from rkpm.domains import DEFAULT_REFINE
from rkpm.eg import DEFAULT_ETA, DEFAULT_GAMMA


def darcy_setup(**specific):
    return dict(support_radius_in_spacings=DEFAULT_RADIUS_FACTOR,
                edge_quadrature_subdivisions_per_spacing=DEFAULT_REFINE,
                edge_quadrature_rule="two-point Gauss on each straight-edge subdivision",
                baseline_eta=DEFAULT_ETA, baseline_gamma=DEFAULT_GAMMA,
                domain="unit interval or unit square, as specified by experiment dimension",
                geometry="exact midpoint segments in 1D; clipped Voronoi polygons in 2D (Cartesian cells for tensor-product lattices)",
                perturbation_distribution="independent uniform coordinate shifts in [-delta*h,delta*h], clipped to domain",
                **specific)
