"""Nodal representative domains, interfaces, and domain boundary facets.

Implements Sections 4 and 5 of ``docs/FORMULATION.md``.  Each particle owns a
nodal representative domain ``T_I``; the volumes ``V_I = |T_I|`` feed the
reproducing-kernel moment matrix, the variationally consistent gradient, and the
cellwise balance statements.

Two constructions are provided.

* One dimension: exact.  Neighbouring particles meet at the midpoint, so the
  domains tile ``[lo, hi]`` to machine precision and interfaces are points of
  unit measure.
* Two dimensions: the Voronoi tessellation is sampled on an auxiliary fine
  lattice.  Each fine cell is assigned to its nearest particle; a domain volume
  is the sum of its fine-cell areas and an interface measure is the sum of the
  shared fine-edge lengths.  Deterministic, and convergent to the exact Voronoi
  decomposition under refinement of the fine lattice.

Because volumes come from a disjoint partition, ``sum(V)`` equals the domain
measure exactly.  That makes the cellwise balance an algebraic identity rather
than a tolerance test.

Facets are returned per *owning domain* (with outward normals), which is the
form consumed by :func:`rkpm.vci.vci_gradient`; interfaces are returned as
antisymmetric owner pairs ``i < j`` with a single unit normal from ``i`` to
``j``, which is the form consumed by the flux assembly.
"""

from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree

#: Fine cells per particle spacing, two-dimensional construction.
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
        Fine cells per particle spacing, two dimensions only.

    Returns
    -------
    dict
        ``volume``      ``V_I``, shape ``(n,)``.
        ``centroid``    domain centroids, shape ``(n, d)``.
        ``i``, ``j``    interface owners, shape ``(n_if,)``, ``i < j`` elementwise.
        ``measure``     interface measures, shape ``(n_if,)``.
        ``normal``      unit normals from ``i`` to ``j``, shape ``(n_if, d)``.
        ``face_owner``  owning domain of each facet, shape ``(n_f,)``.
        ``face_center`` facet centres, shape ``(n_f, d)``.
        ``face_normal`` outward unit facet normals, shape ``(n_f, d)``.
        ``face_length`` facet measures, shape ``(n_f,)``.
        ``exact``       True for the one-dimensional construction.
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


def _domains_2d(X, limits, refine):
    n = X.shape[0]
    (x0, x1), (y0, y1) = limits
    span_x = x1 - x0
    span_y = y1 - y0
    h = np.sqrt(span_x * span_y / n)

    nfx = max(2, int(round(refine * span_x / h)))
    nfy = max(2, int(round(refine * span_y / h)))
    hfx = span_x / nfx
    hfy = span_y / nfy

    xc = x0 + (np.arange(nfx) + 0.5) * hfx
    yc = y0 + (np.arange(nfy) + 0.5) * hfy
    Px, Py = np.meshgrid(xc, yc, indexing="ij")
    flat_pts = np.column_stack([Px.ravel(), Py.ravel()])

    _, owner_flat = cKDTree(X).query(flat_pts)
    owner = owner_flat.reshape(nfx, nfy)

    area = hfx * hfy
    volume = np.bincount(owner_flat, minlength=n).astype(float) * area
    counts = np.maximum(np.bincount(owner_flat, minlength=n), 1)
    centroid = np.stack(
        [
            np.bincount(owner_flat, weights=flat_pts[:, k], minlength=n) / counts
            for k in range(2)
        ],
        axis=1,
    )

    xwall = x0 + np.arange(nfx + 1) * hfx
    ywall = y0 + np.arange(nfy + 1) * hfy

    fo, fc, fn, fl = [], [], [], []
    ia, ib, imeas, ivec = [], [], [], []

    def facet(owner_id, centers, normals, length):
        fo.append(np.asarray(owner_id, dtype=int).ravel())
        fc.append(np.asarray(centers, dtype=float).reshape(-1, 2))
        fn.append(np.asarray(normals, dtype=float).reshape(-1, 2))
        fl.append(np.full(np.size(owner_id), length, dtype=float))

    def interface(owner_a, owner_b, centers, normal_a, length):
        owner_a = np.asarray(owner_a, dtype=int).ravel()
        owner_b = np.asarray(owner_b, dtype=int).ravel()
        centers = np.asarray(centers, dtype=float).reshape(-1, 2)
        normal_a = np.asarray(normal_a, dtype=float).reshape(-1, 2)
        low = np.minimum(owner_a, owner_b)
        high = np.maximum(owner_a, owner_b)
        sign = np.where(owner_a < owner_b, 1.0, -1.0)[:, None]
        ia.append(low)
        ib.append(high)
        imeas.append(np.full(low.size, length))
        ivec.append(sign * normal_a)

    # Interior facets normal to x, between cells (a, b) and (a + 1, b).
    a_side = owner[:-1, :].ravel()
    b_side = owner[1:, :].ravel()
    differs = a_side != b_side
    if np.any(differs):
        cols = np.repeat(np.arange(nfx - 1), nfy)[differs]
        rows = np.tile(np.arange(nfy), nfx - 1)[differs]
        centers = np.column_stack([xwall[cols + 1], yc[rows]])
        interface(a_side[differs], b_side[differs], centers,
                  np.tile([1.0, 0.0], (int(differs.sum()), 1)), hfy)
        facet(a_side[differs], centers,
              np.tile([1.0, 0.0], (int(differs.sum()), 1)), hfy)
        facet(b_side[differs], centers,
              np.tile([-1.0, 0.0], (int(differs.sum()), 1)), hfy)

    # Interior facets normal to y, between cells (a, b) and (a, b + 1).
    a_side = owner[:, :-1].ravel()
    b_side = owner[:, 1:].ravel()
    differs = a_side != b_side
    if np.any(differs):
        rows = np.repeat(np.arange(nfx), nfy - 1)[differs]
        cols = np.tile(np.arange(nfy - 1), nfx)[differs]
        centers = np.column_stack([xc[rows], ywall[cols + 1]])
        interface(a_side[differs], b_side[differs], centers,
                  np.tile([0.0, 1.0], (int(differs.sum()), 1)), hfx)
        facet(a_side[differs], centers,
              np.tile([0.0, 1.0], (int(differs.sum()), 1)), hfx)
        facet(b_side[differs], centers,
              np.tile([0.0, -1.0], (int(differs.sum()), 1)), hfx)

    # Domain-boundary facets, one per fine cell on the four sides.
    row_all = np.arange(nfy)
    col_all = np.arange(nfx)
    facet(owner[0, :], np.column_stack([np.full(nfy, x0), yc[row_all]]),
          np.tile([-1.0, 0.0], (nfy, 1)), hfy)
    facet(owner[-1, :], np.column_stack([np.full(nfy, x1), yc[row_all]]),
          np.tile([1.0, 0.0], (nfy, 1)), hfy)
    facet(owner[:, 0], np.column_stack([xc[col_all], np.full(nfx, y0)]),
          np.tile([0.0, -1.0], (nfx, 1)), hfx)
    facet(owner[:, -1], np.column_stack([xc[col_all], np.full(nfx, y1)]),
          np.tile([0.0, 1.0], (nfx, 1)), hfx)

    ia = np.concatenate(ia)
    ib = np.concatenate(ib)
    imeas = np.concatenate(imeas)
    ivec = np.concatenate(ivec)

    # Collapse each owner pair into one interface.  The interface must carry the
    # *vector* sum of its fine-edge contributions, sum_f |e_f| n_f, because that
    # is the quantity the discrete divergence theorem needs.  Recording only the
    # direction together with the scalar sum of the measures loses the corners of
    # a staircase ridge; for a single 90 degree corner the loss is exactly
    # 1 - 1/sqrt(2) = 29.29% of the measure, and it does not vanish under
    # refinement because the corner is topological rather than a resolution
    # artefact.  On a uniform lattice every ridge is axis aligned, the two
    # definitions coincide, and the collapse is exact -- which is why only
    # perturbed clouds showed the defect.
    key = ia.astype(np.int64) * n + ib
    uniq, inverse = np.unique(key, return_inverse=True)
    vec = np.zeros((uniq.size, 2))
    np.add.at(vec, inverse, imeas[:, None] * ivec)

    measure = np.linalg.norm(vec, axis=1)
    normal = np.divide(vec, measure[:, None], out=np.zeros_like(vec),
                       where=measure[:, None] > 0.0)

    return {
        "volume": volume,
        "centroid": centroid,
        "i": (uniq // n).astype(int),
        "j": (uniq % n).astype(int),
        "measure": measure,
        "normal": normal,
        "face_owner": np.concatenate(fo),
        "face_center": np.concatenate(fc),
        "face_normal": np.concatenate(fn),
        "face_length": np.concatenate(fl),
        "exact": False,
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
