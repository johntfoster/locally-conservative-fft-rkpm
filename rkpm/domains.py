"""Nodal representative domains, interfaces, and domain boundary facets.

Implements Sections 4 and 5 of ``docs/FORMULATION.md``.  Each particle owns a
nodal representative domain ``T_I``; the volumes ``V_I = |T_I|`` feed the
reproducing-kernel moment matrix, the variationally consistent gradient, and the
cellwise balance statements.

Two constructions are provided.

* One dimension: exact.  Neighbouring particles meet at the midpoint, so the
  domains tile ``[lo, hi]`` to machine precision and interfaces are points of
  unit measure.
* Two dimensions: exact Voronoi polygons clipped to the rectangular domain.
  Tensor-product particle lattices use Cartesian cells directly. Other clouds
  use Voronoi neighbors and perpendicular-bisector clipping. Cell volumes and
  shared straight edges are geometric quantities, independent of quadrature.

Volumes partition the domain to floating-point accuracy. Shared interface fluxes
are counted with opposite signs in their two owning cells.

Facets are returned per *owning domain* (with outward normals), which is the
form consumed by :func:`rkpm.vci.vci_gradient`; interfaces are returned as
antisymmetric owner pairs ``i < j`` with a single unit normal from ``i`` to
``j``, which is the form consumed by the flux assembly.
"""

from __future__ import annotations

import numpy as np

#: Edge quadrature subdivisions per nominal particle spacing in 2D.
DEFAULT_REFINE = 8


def build_domains(X, limits=None, refine=DEFAULT_REFINE):
    """Construct nodal representative domains, interfaces and boundary facets.

    Parameters
    ----------
    X : numpy.ndarray
        Particle coordinates, shape ``(n, d)`` with ``d`` in ``{1, 2}``.
    limits : sequence of (float, float), optional
        Domain bounds per dimension.  Defaults to ``[0, 1]^d``.
    refine : int
        Edge quadrature subdivisions per nominal particle spacing in 2D.
        Kept for API compatibility; does not refine or approximate the geometry.
        Two-point Gauss quadrature is used on each subdivision.

    Returns
    -------
    dict
        ``volume``      ``V_I``, shape ``(n,)``.
        ``centroid``    domain centroids, shape ``(n, d)``.
        ``i``, ``j``    interface owners, shape ``(n_if,)``, ``i < j`` elementwise.
        ``measure``     interface measures, shape ``(n_if,)``.
        ``normal``      unit normals from ``i`` to ``j``, shape ``(n_if, d)``.
        ``face_owner``  owner of each boundary quadrature point, shape ``(n_f,)``.
        ``face_center`` boundary quadrature points, shape ``(n_f, d)``.
        ``face_normal`` outward unit edge normals, shape ``(n_f, d)``.
        ``face_length`` boundary quadrature weights, shape ``(n_f,)``.
        ``exact``       True for exact midpoint or clipped Voronoi geometry.
    """
    X = np.atleast_2d(np.asarray(X, dtype=float))
    n, d = X.shape
    if limits is None:
        limits = [(0.0, 1.0)] * d
    if len(limits) != d:
        raise ValueError("limits must supply one (lo, hi) pair per dimension")

    if d == 1:
        out = _domains_1d(X, limits[0])
    elif d == 2:
        out = _domains_2d(X, limits, refine)
    else:
        raise ValueError(f"unsupported dimension: {d}")

    out["X"] = X
    return out


def boundary_nodes(X, limits=None, tol=1.0e-9):
    """Indices of particles lying on the domain boundary."""
    X = np.atleast_2d(np.asarray(X, dtype=float))
    n, d = X.shape
    if limits is None:
        limits = [(0.0, 1.0)] * d
    mask = np.zeros(n, dtype=bool)
    for q, (lo, hi) in enumerate(limits[:d]):
        mask |= np.abs(X[:, q] - lo) <= tol
        mask |= np.abs(X[:, q] - hi) <= tol
    return np.flatnonzero(mask)


def _domains_1d(X, limits):
    lo, hi = limits
    n = X.shape[0]
    x = X[:, 0]
    order = np.argsort(x)
    xs = x[order]

    edges = np.empty(n + 1)
    edges[1:-1] = 0.5 * (xs[:-1] + xs[1:])
    edges[0] = lo
    edges[-1] = hi

    volume = np.diff(edges)
    centroid = np.array([0.5 * (edges[k] + edges[k + 1]) for k in range(n)])[:, None]

    # Interfaces are the shared endpoints, of unit measure in one dimension.
    i = order[:-1].copy()
    j = order[1:].copy()
    measure = np.ones(n - 1)
    normal = np.sign(xs[1:] - xs[:-1])[:, None]

    # Two facets per domain: left endpoint with outward normal -1, right with +1.
    face_owner = np.repeat(order, 2)
    face_center = np.empty((2 * n, 1))
    face_normal = np.empty((2 * n, 1))
    face_length = np.ones(2 * n)
    face_center[0::2, 0] = edges[:-1]
    face_center[1::2, 0] = edges[1:]
    face_normal[0::2, 0] = -1.0
    face_normal[1::2, 0] = 1.0

    return {
        "volume": volume,
        "centroid": centroid,
        "i": i,
        "j": j,
        "measure": measure,
        "normal": normal,
        "face_owner": face_owner,
        "face_center": face_center,
        "face_normal": face_normal,
        "face_length": face_length,
        "exact": True,
    }


def _clip_polygon(polygon, direction, midpoint):
    """Clip a CCW polygon to the half-plane containing its owning particle."""
    result = []
    previous = polygon[-1]
    dp = np.dot(previous - midpoint, direction)
    for current in polygon:
        dc = np.dot(current - midpoint, direction)
        if (dp <= 0) != (dc <= 0):
            result.append(previous + (dp / (dp - dc)) * (current - previous))
        if dc <= 0:
            result.append(current)
        previous, dp = current, dc
    return np.asarray(result).reshape(-1, 2)


def _domains_2d(X, limits, refine):
    """Exact box-clipped Voronoi polygons, with Gauss quadrature on their edges."""
    from scipy.spatial import Voronoi, QhullError

    n = len(X)
    bounds = np.asarray(limits, dtype=float)
    if (n == 0 or not np.all(np.isfinite(X)) or bounds.shape != (2, 2)
            or not np.all(np.isfinite(bounds)) or np.any(bounds[:, 1] <= bounds[:, 0])):
        raise ValueError("finite particles and positive rectangular bounds required")
    if np.any(X < bounds[:, 0]) or np.any(X > bounds[:, 1]):
        raise ValueError("particles must lie within the domain")
    if len(np.unique(X, axis=0)) != n:
        raise ValueError("duplicate particles do not define unique Voronoi cells")
    if not np.isscalar(refine) or int(refine) != refine or refine < 1:
        raise ValueError("refine must be a positive integer quadrature subdivision count")

    # Normalize for geometric predicates; no perturbation of the sites is used.
    origin = bounds[:, 0]
    scale = np.max(bounds[:, 1] - origin)
    sites = (X - origin) / scale
    extent = (bounds[:, 1] - origin) / scale
    box = np.array([[0., 0.], [extent[0], 0.],
                    [extent[0], extent[1]], [0., extent[1]]])
    axes = [np.unique(sites[:, q]) for q in range(2)]
    neighbors = [set() for _ in range(n)]
    polygons = []
    cartesian = len(axes[0]) * len(axes[1]) == n
    if cartesian:
        # Tensor-product sites have rectangular Voronoi cells, including clipped
        # boundary cells. Preserve input order rather than assuming grid order.
        indices = np.column_stack([np.searchsorted(axes[q], sites[:, q])
                                   for q in range(2)])
        owners = {tuple(index): i for i, index in enumerate(indices)}
        edges = [np.r_[0., (axis[:-1] + axis[1:]) / 2, extent[q]]
                 for q, axis in enumerate(axes)]
        for i, (ix, iy) in enumerate(indices):
            xa, xb = edges[0][ix:ix+2]
            ya, yb = edges[1][iy:iy+2]
            polygons.append(np.array([[xa, ya], [xb, ya], [xb, yb], [xa, yb]]))
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                j = owners.get((ix+dx, iy+dy))
                if j is not None:
                    neighbors[i].add(j)
    else:
        try:
            pairs = Voronoi(sites).ridge_points
            for i, j in pairs:
                neighbors[i].add(int(j))
                neighbors[j].add(int(i))
        except QhullError:
            # Small or collinear clouds still have well-defined clipped cells.
            # All bisectors provide a deterministic exact fallback, without QJ.
            neighbors = [set(range(n)) - {i} for i in range(n)]
        for i in range(n):
            polygon = box.copy()
            for j in sorted(neighbors[i]):
                polygon = _clip_polygon(polygon, sites[j] - sites[i],
                                        (sites[i] + sites[j]) / 2)
                if len(polygon) < 3:
                    raise ValueError("degenerate clipped Voronoi cell")
            polygons.append(polygon)

    volume, centroid = [], []
    fo, fc, fn, fl = [], [], [], []
    ia, ib, measures, normals, centers = [], [], [], [], []
    segments = []
    nominal_h = np.sqrt(np.prod(extent) / n)
    gauss = np.array([.5 - .5 / np.sqrt(3.), .5 + .5 / np.sqrt(3.)])
    tolerance = 128 * np.finfo(float).eps

    def quadrature(i, start, end, normal):
        length = np.linalg.norm(end - start)
        # Tolerance keeps roundoff in an edge length from adding a subdivision.
        count = max(1, int(np.ceil(int(refine) * length / nominal_h - 1.e-9)))
        fractions = ((np.arange(count)[:, None] + gauss) / count).ravel()
        points = start + fractions[:, None] * (end - start)
        fo.extend([i] * len(points))
        fc.extend(origin + scale * points)
        fn.extend([normal] * len(points))
        fl.extend([scale * length / len(points)] * len(points))

    for i, polygon in enumerate(polygons):
        # Use a local origin to avoid cancellation in small polygon moments.
        local = polygon - sites[i]
        following = np.roll(local, -1, axis=0)
        cross = local[:, 0] * following[:, 1] - following[:, 0] * local[:, 1]
        area = .5 * np.sum(cross)
        if area <= 0:
            raise ValueError("nonpositive Voronoi cell area")
        volume.append(area * scale**2)
        centroid.append(origin + scale * (sites[i] +
                        np.sum((local + following) * cross[:, None], axis=0) / (6 * area)))
        for start, end in zip(polygon, np.roll(polygon, -1, axis=0)):
            tangent = end - start
            length = np.linalg.norm(tangent)
            if length <= tolerance:
                continue  # repeated vertex, not a finite interface
            normal = np.array([tangent[1], -tangent[0]]) / length
            on_boundary = any(
                abs(start[q] - wall) <= tolerance and abs(end[q] - wall) <= tolerance
                for q in range(2) for wall in (0., extent[q]))
            if on_boundary:
                quadrature(i, start, end, normal)
                continue
            midpoint = (start + end) / 2
            candidates = sorted(neighbors[i])
            residuals = [abs(np.dot(midpoint - (sites[i] + sites[j]) / 2,
                                   (sites[j] - sites[i]) / np.linalg.norm(sites[j] - sites[i])))
                         for j in candidates]
            k = int(np.argmin(residuals))
            if residuals[k] > 8 * tolerance:
                raise ValueError("unidentified Voronoi interface")
            j = candidates[k]
            if i > j:
                continue
            normal = (sites[j] - sites[i]) / np.linalg.norm(sites[j] - sites[i])
            ia.append(i)
            ib.append(j)
            measures.append(length * scale)
            normals.append(normal)
            centers.append(origin + scale * midpoint)
            segments.append(origin + scale * np.array([start, end]))
            # Both owners receive identical quadrature and opposite normals.
            quadrature(i, start, end, normal)
            quadrature(j, start, end, -normal)

    return {
        "volume": np.asarray(volume), "centroid": np.asarray(centroid),
        "i": np.asarray(ia, dtype=int), "j": np.asarray(ib, dtype=int),
        "measure": np.asarray(measures),
        "normal": np.asarray(normals).reshape(-1, 2),
        "interface_center": np.asarray(centers).reshape(-1, 2),
        "interface_vertices": np.asarray(segments).reshape(-1, 2, 2),
        "vertices": [origin + scale * polygon for polygon in polygons],
        "face_owner": np.asarray(fo, dtype=int),
        "face_center": np.asarray(fc).reshape(-1, 2),
        "face_normal": np.asarray(fn).reshape(-1, 2),
        "face_length": np.asarray(fl),
        "exact": True,
        "geometry": "cartesian_voronoi" if cartesian else "clipped_voronoi",
    }


def interface_map(domains):
    """Map ``(i, j)`` with ``i < j`` to the interface index."""
    return {(int(a), int(b)): k for k, (a, b) in enumerate(zip(domains["i"], domains["j"]))}


def boundary_facets(domains, limits=None, tol=1.0e-9):
    """Indices of the facets lying on the domain boundary.

    These are the facets that survive the divergence-theorem cancellation and
    carry the boundary consistency terms of the weak form.
    """
    n, d = domains["X"].shape
    if limits is None:
        limits = [(0.0, 1.0)] * d
    centers = domains["face_center"]
    mask = np.zeros(centers.shape[0], dtype=bool)
    for q, (lo, hi) in enumerate(limits[:d]):
        mask |= np.abs(centers[:, q] - lo) <= tol
        mask |= np.abs(centers[:, q] - hi) <= tol
    return np.flatnonzero(mask)
