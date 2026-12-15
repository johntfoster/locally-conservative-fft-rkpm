"""Enriched VC-NSNI with a conservative Nitsche boundary on the total pressure.

This is a separate numerical path, not a relabeling of :mod:`rkpm.eg`.
The module keeps its historical name: an earlier revision imposed the boundary
value by CWF-II point constraints with Lagrange-multiplier reactions. That
operator was indefinite on some perturbed clouds (a boundary resonance), and
the superseded results are retained under ``validation/superseded/``.

The boundary form is symmetric Nitsche on the total pressure ``p_h`` (smooth RK
part plus cell correction), with the direct RK gradient in both flux terms::

    a_N(p, v) = - <n.L grad p^RK, v> - <n.L grad v^RK, p> + <(g_s n.L n / h_b) p, v>     (Eq. nitsche-boundary)
    l_N(v)    = - <n.L grad v^RK, p0>                    + <(g_s n.L n / h_b) p0, v>

``h_b = V_I / |side segment|`` and one penalty ``g_s = theta C_s`` per
(owner cell, physical side) segment. ``C_s`` is the largest eigenvalue of a
local generalized eigenproblem (:func:`segment_penalty_constants`), so the
penalty is computed from the cloud and the mobility instead of being tuned.
The cell-indicator rows close every boundary-cell balance with the flux

    F_f^N = -|f| n.L_I grad p^RK(x_f) + |f| (g_s n.L n / h_b) (p_h(x_f) - p0(x_f)).

The P0 jump terms and the mean-pressure multiplier are unchanged.
"""
from __future__ import annotations

import numpy as np
from scipy.sparse import bmat, csr_matrix, diags, hstack, vstack
from scipy.sparse.linalg import LinearOperator, splu, svds

from .domains import boundary_facets
from .nsni import operators, sparse_shapes


def _flux(G, tensor, normals):
    nrow, d = normals.shape
    out = csr_matrix(G[0].shape)
    for q in range(d):
        for r in range(d):
            out += diags(normals[:, q] * tensor[:, q, r]) @ G[r]
    return out


def boundary_trace(domains):
    """Boundary quadrature facets grouped into (owner, boundary side) segments.

    Fine facets are the integration quadrature. ``group`` maps every facet to
    its segment, the owner's portion of one physical side; one Nitsche penalty
    is computed per segment. ``nodes`` are the segment centroids.
    """
    bf = boundary_facets(domains)
    owner = np.asarray(domains['face_owner'])[bf]
    normal = np.asarray(domains['face_normal'])[bf]
    centers = np.asarray(domains['face_center'])[bf]
    weights = np.asarray(domains['face_length'])[bf]
    axis = np.argmax(np.abs(normal), axis=1)
    sign = np.sign(normal[np.arange(len(axis)), axis]).astype(int)
    keys, group = np.unique(np.column_stack([owner, axis, sign]), axis=0, return_inverse=True)
    mass = np.bincount(group, weights=weights)
    nodes = np.column_stack([np.bincount(group, weights=weights * centers[:, q]) / mass
                             for q in range(centers.shape[1])])
    return dict(facets=bf, owner=owner, normals=normal, centers=centers,
                weights=weights, nodes=nodes, trace_owner=keys[:, 0],
                group=group, group_measure=mass)


#: Default safety factor ``theta`` in ``gamma_s = theta * C_s``.
DEFAULT_THETA = 4.0

#: Relative eigenvalue floor defining the range of the local energy in
#: :func:`segment_penalty_constants`. It is part of the rule: on perturbed
#: clouds the local energy has weakly controlled directions between its exact
#: kernel (the constants and, on some segments, one further local mode) and
#: its resolved range, with eigenvalues between about 1e-12 and 1e-8 of the
#: largest, and ``C_s`` changes when the floor is moved. ``check_nitsche_penalty.py`` records that sensitivity.
RANGE_TOLERANCE = 1.e-10


def segment_penalty_constants(G, H, V, moments, tensor, flux, weights, group, h_b,
                              normal_mobility, stabilization=True, segments=None,
                              range_tolerance=RANGE_TOLERANCE):
    """Local inverse-estimate constant ``C_s`` of every boundary segment.

    For segment ``s`` (one owner cell on one physical side)::

        C_s = max_v  sum_{f in s} |f| h_b / (n.L n) (n.L grad v^RK(x_f))^2  /  E_s(v),
        E_s(v) = sum_{J in P_s} [ V_J grad v(x_J).L_J grad v(x_J)
                                  + sum_t M_Jt d_t(grad~ v)(x_J).L_J d_t(grad~ v)(x_J) ].

    ``P_s`` holds the particles whose kernel support contains a quadrature
    point of the segment (the nonzero columns of the segment's flux rows). The
    unknowns are all particles in the gradient stencils of ``P_s``. ``E_s`` is
    the symmetric nodal energy with the direct (uncorrected) gradient plus the
    NSNI implicit-gradient term; interior-face terms are excluded, so ``C_s``
    is independent of the interior penalty. The eigenproblem is solved on the
    range of ``E_s``: eigenvalues below ``range_tolerance`` times the largest
    are discarded (the kernel contains the constants; see ``RANGE_TOLERANCE``).
    This is manuscript Eq. ``nitsche-local-penalty``.

    ``C_s`` is dimensionless. It depends on the cloud geometry and the mobility
    tensor only, and is invariant under a uniform rescaling of the mobility.

    Parameters are the direct gradients ``G[q]`` and implicit-gradient
    derivatives ``H[t][r]`` as ``(n, n)`` sparse matrices (only the rows of
    particles near the boundary are read), nodal volumes, diagonal second
    moments ``(n, d)``, mobility tensors ``(n, d, d)``, and the boundary flux
    rows ``n.L grad Psi`` with their quadrature weights, segment index, length
    scale and normal mobility per facet. ``segments`` restricts the
    computation to a subset; other entries are returned as ``nan``.
    """
    d = len(G)
    n = G[0].shape[1]
    G = [g.tocsr() for g in G]
    H = [[h.tocsr() for h in row] for row in H]
    scaled = (diags(np.sqrt(weights * h_b / normal_mobility)) @ flux).tocsr()
    order = np.argsort(group, kind='stable')
    count = int(group.max()) + 1
    bounds = np.searchsorted(group[order], np.arange(count + 1))
    constants = np.full(count, np.nan)
    for s in (range(count) if segments is None else segments):
        Fs = scaled[order[bounds[s]:bounds[s + 1]]]
        P = np.unique(Fs.indices)
        local_G = [g[P] for g in G]
        local_H = [[H[t][r][P] for r in range(d)] for t in range(d)] if stabilization else []
        U = np.unique(np.concatenate([m.indices for m in local_G]
                                     + [m.indices for row in local_H for m in row] + [P]))
        Gd = np.stack([m[:, U].toarray() for m in local_G])
        energy = np.einsum('qpu,pqr,rpv->uv', Gd, V[P, None, None] * tensor[P], Gd)
        for t in range(d if stabilization else 0):
            Hd = np.stack([local_H[t][r][:, U].toarray() for r in range(d)])
            energy += np.einsum('qpu,pqr,rpv->uv', Hd, moments[P, t][:, None, None] * tensor[P], Hd)
        values, vectors = np.linalg.eigh(energy)
        keep = values > range_tolerance * values[-1]
        reduced = (Fs[:, U].toarray() @ vectors[:, keep]) / np.sqrt(values[keep])
        constants[s] = np.linalg.svd(reduced, compute_uv=False)[0]**2
    return constants


def assemble(X, domains, radius, source=None, bc=None, kappa=1., eta=4.,
             correction=True, stabilization=True, theta=DEFAULT_THETA,
             penalty_constants=None, range_tolerance=RANGE_TOLERANCE):
    """Assemble the sparse enriched system with a Nitsche boundary on the total pressure.

    Constant/interfacial mobility may be SPD tensor-valued. The interior penalty
    is scaled by mean normal mobility; NSNI has no tunable stabilization weight.
    The boundary penalty of segment ``s`` is ``theta * C_s * n.L n / h_b`` with
    ``C_s`` from :func:`segment_penalty_constants`; pass ``penalty_constants``
    to reuse constants computed for the same cloud and mobility.
    ``range_tolerance`` is the relative eigenvalue floor of that eigenproblem.
    Dirichlet data are required on the full boundary for this named-path study.
    """
    if bc is None:
        raise ValueError('the Nitsche boundary path currently requires full Dirichlet data')
    X = np.asarray(X, dtype=float)
    n, d = X.shape
    V = np.asarray(domains['volume'])
    op = operators(X, domains, radius, kappa, correction, stabilization)
    G, tensor = op['G'], op['tensor']
    ii, jj = np.asarray(domains['i']), np.asarray(domains['j'])
    measure, normal = np.asarray(domains['measure']), np.asarray(domains['normal'])
    m = len(ii)
    jump = csr_matrix((np.tile([1., -1.], m),
                      (np.repeat(np.arange(m), 2), np.column_stack([ii, jj]).ravel())),
                      shape=(m, n))
    avg = .5 * (_flux([g[ii] for g in G], tensor[ii], normal)
                + _flux([g[jj] for g in G], tensor[jj], normal))
    h = .5 * (V[ii] + V[jj]) / measure
    normal_mobility = np.einsum('mq,mqr,mr->m', normal, .5 * (tensor[ii] + tensor[jj]), normal)
    penalty = eta * normal_mobility / h
    W = diags(measure)
    Aco = -avg.T @ W @ jump
    Aoc = -jump.T @ W @ avg
    Aoo = jump.T @ diags(measure * penalty) @ jump
    Acc = op['K'].copy()
    f = np.zeros(n) if source is None else np.asarray(source(X) if callable(source) else source)
    if f.ndim == 0:
        f = np.full(n, float(f))
    b = np.concatenate([op['S'].T @ (V * f), V * f])

    bd = boundary_trace(domains)
    owner, weights = bd['owner'], bd['weights']
    Sb, Gb = sparse_shapes(bd['centers'], X, V, radius)
    Fb = _flux(Gb, tensor[owner], bd['normals'])
    Pb = csr_matrix((np.ones(len(owner)), (np.arange(len(owner)), owner)),
                    shape=(len(owner), n))
    Wb = diags(weights)
    # Boundary length scale: the owner's geometric share of a physical side,
    # as in rkpm.eg, so the penalty does not depend on the quadrature density.
    h_b = V[owner] / bd['group_measure'][bd['group']]
    boundary_mobility = np.einsum('fq,fqr,fr->f', bd['normals'], tensor[owner], bd['normals'])
    if penalty_constants is None:
        penalty_constants = segment_penalty_constants(
            G, op['H'], V, op['moments'], tensor, Fb, weights, bd['group'], h_b,
            boundary_mobility, stabilization=stabilization,
            range_tolerance=range_tolerance)
    penalty_constants = np.asarray(penalty_constants, dtype=float)
    gamma = float(theta) * penalty_constants
    boundary_penalty = gamma[bd['group']] * boundary_mobility / h_b
    Wp = diags(weights * boundary_penalty)
    # Consistency and symmetry terms on the total pressure, then the penalty.
    Acc -= Sb.T @ Wb @ Fb + Fb.T @ Wb @ Sb
    Aco -= Fb.T @ Wb @ Pb
    Aoc -= Pb.T @ Wb @ Fb
    Acc += Sb.T @ Wp @ Sb
    Aco += Sb.T @ Wp @ Pb
    Aoc += Pb.T @ Wp @ Sb
    Aoo += Pb.T @ Wp @ Pb
    gf = np.asarray(bc(bd['centers']) if callable(bc) else bc, dtype=float)
    if gf.ndim == 0:
        gf = np.full(len(owner), float(gf))
    lifted = weights * boundary_penalty * gf
    b[:n] += Sb.T @ lifted - Fb.T @ (weights * gf)
    b[n:] += Pb.T @ lifted
    gauge = np.concatenate([V, np.zeros(n)])
    A = bmat([[Acc, Aco], [Aoc, Aoo]], format='csr')
    column = csr_matrix(gauge[:, None])
    augmented = bmat([[A, column], [column.T, None]], format='csr')
    bd.update(S=Sb, flux=Fb, P=Pb, data=gf, h=h_b, normal_mobility=boundary_mobility,
              penalty=boundary_penalty, penalty_constants=penalty_constants, gamma=gamma)
    return dict(A=A, b=b, augmented=augmented, rhs=np.concatenate([b, [0.]]),
                op=op, X=X, V=V, n=n, dim=d, source=f, boundary=bd,
                jump=jump, avg=avg, penalty=penalty, measure=measure,
                i=ii, j=jj, gauge=gauge, theta=float(theta),
                penalty_constants=penalty_constants, penalty_gamma=gamma,
                range_tolerance=float(range_tolerance), path='vc_nsni_nitsche')


def solve(state):
    A = state['augmented']
    # Two-sided max-norm equilibration keeps the mean row on a comparable
    # scale to material-weighted flux equations at large mobility contrast.
    row = 1. / np.asarray(abs(A).max(axis=1).toarray()).ravel()
    RA = diags(row) @ A
    col = 1. / np.asarray(abs(RA).max(axis=0).toarray()).ravel()
    lu = splu((RA @ diags(col)).tocsc())
    def correction(rhs):
        return col * lu.solve(np.asarray(row * rhs, dtype=float))
    y = correction(state['rhs']).astype(np.longdouble)
    # Extended-precision residual evaluation avoids cancelling large opposite
    # interface/penalty terms in the P0 balance. The P0 residual is evaluated
    # from the original flux factors, independently of assembled matrix sums.
    Ald = A.astype(np.longdouble)
    rhsld = state['rhs'].astype(np.longdouble)
    n = state['n']
    for _ in range(5):
        residual = rhsld - Ald @ y
        raw, _ = balance(state, y[:n], y[n:2*n])
        residual[n:2*n] = -raw
        update = correction(residual)
        y += update.astype(np.longdouble)
        if np.max(np.abs(update)) < 2.e-18 * max(float(np.max(np.abs(y))), 1.):
            break
    if not np.all(np.isfinite(y)):
        raise RuntimeError('nonfinite Nitsche-boundary solve')
    c, o = y[:n], y[n:2*n]
    pressure = np.asarray(state['op']['S'] @ c).ravel() + o
    state['solution'] = y
    return c, o, pressure


def interface_fluxes(state, c, o):
    return state['measure'].astype(np.longdouble) * (
        -state['avg'].astype(np.longdouble) @ np.asarray(c, dtype=np.longdouble)
        + state['penalty'].astype(np.longdouble) * (state['jump'].astype(np.longdouble) @ np.asarray(o, dtype=np.longdouble)))


def boundary_trace_mismatch(state, c, o):
    """``p_h(x_f) - p0(x_f)`` at the boundary quadrature facets."""
    bd = state['boundary']
    c = np.asarray(c, dtype=np.longdouble)
    o = np.asarray(o, dtype=np.longdouble)
    return (np.asarray(bd['S'].astype(np.longdouble) @ c).ravel() + o[bd['owner']]
            - bd['data'].astype(np.longdouble))


def boundary_fluxes(state, c, o):
    """Integrated outward Nitsche flux ``F_f^N``, Eq. ``nitsche-flux``, at boundary quadrature facets.

    Recomputed from primitives: the direct-gradient flux of the smooth part
    plus the penalty on the total-trace mismatch. These are exactly the
    boundary terms of the cell-indicator rows.
    """
    bd = state['boundary']
    weights = bd['weights'].astype(np.longdouble)
    return (-weights * np.asarray(bd['flux'].astype(np.longdouble) @ np.asarray(c, dtype=np.longdouble)).ravel()
            + weights * bd['penalty'].astype(np.longdouble) * boundary_trace_mismatch(state, c, o))


def balance(state, c, o):
    F = interface_fluxes(state, c, o)
    R = np.asarray(state['jump'].T @ F).ravel() - state['V'] * state['source']
    B = boundary_fluxes(state, c, o)
    np.add.at(R, state['boundary']['owner'], B)
    scale = np.asarray(abs(state['jump']).T @ np.abs(F)).ravel()
    np.add.at(scale, state['boundary']['owner'], np.abs(B))
    scale += np.abs(state['V'] * state['source'])
    return R, float(np.max(np.abs(R) / np.maximum(scale, 1.e-300)))


def weak_trace_errors(state, c, o):
    """Boundary trace error of the weakly imposed data: ``(relative L2, max)``.

    The L2 norm over the boundary is relative to the norm of the data; when the
    data vanish identically the absolute norm is returned.
    """
    bd = state['boundary']
    mismatch = np.asarray(boundary_trace_mismatch(state, c, o), dtype=float)
    reference = float(np.sqrt(np.sum(bd['weights'] * bd['data']**2)))
    l2 = float(np.sqrt(np.sum(bd['weights'] * mismatch**2)))
    return (l2 / reference if reference > 0 else l2), float(np.max(np.abs(mismatch)))


def trace_data_gain(state):
    """2-norm of the map from prescribed trace values to the solution ``(p, c)``.

    One prescribed value per boundary segment is fed through the Nitsche load.
    A large gain flags a near-singular boundary mode; it is a robustness
    diagnostic, not a gate on the solution itself.
    """
    bd = state['boundary']
    n = state['n']
    size = state['augmented'].shape[0]
    group = bd['group']
    count = int(group.max()) + 1
    spread = csr_matrix((np.ones(len(group)), (np.arange(len(group)), group)), shape=(len(group), count))
    weights = bd['weights']
    load = csr_matrix(vstack([
        (bd['S'].T @ diags(weights * bd['penalty']) - bd['flux'].T @ diags(weights)) @ spread,
        bd['P'].T @ diags(weights * bd['penalty']) @ spread]))
    lu = splu(state['augmented'].tocsc())
    def forward(x):
        r = np.zeros(size)
        r[:2*n] = load @ np.ravel(x)
        return lu.solve(r)[:2*n]
    def adjoint(x):
        r = np.zeros(size)
        r[:2*n] = np.ravel(x)
        return load.T @ lu.solve(r, trans='T')[:2*n]
    values = svds(LinearOperator((2*n, count), matvec=forward, rmatvec=adjoint, dtype=float),
                  k=1, tol=1.e-7, return_singular_vectors=False)
    return float(np.max(values))


def diagnostics(state, c, o):
    y = state['solution']
    residual = state['augmented'] @ y - state['rhs']
    denominator = max(float(np.max(np.abs(state['rhs']))), 1.)
    R, relative = balance(state, c, o)
    trace_l2, trace_max = weak_trace_errors(state, c, o)
    return dict(projected_equation_residual=float(np.max(np.abs(residual)) / denominator),
                weak_trace_error_l2=trace_l2,
                weak_trace_error_max=trace_max,
                max_abs_residual=float(np.max(np.abs(R))),
                max_relative_balance_error=relative,
                gauge_error=float(abs(state['V'] @ c)),
                gauge_multiplier=float(y[-1]))
