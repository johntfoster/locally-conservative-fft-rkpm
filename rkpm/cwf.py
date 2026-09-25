"""Enriched VC-NSNI with a conservative CWF-II total-trace extension.

This is a separate numerical path, not a relabeling of :mod:`rkpm.eg`.
Hillman--Lin (2021), Eqs. 37/39/49, supplies the smooth CWF-II terms.
The P0 jump terms, mean-zero smooth Petrov quotient, and explicit total-trace
reaction transfer are the present enriched extension; see the comparison doc.
"""
from __future__ import annotations

import numpy as np
from scipy.sparse import bmat, csr_matrix, diags, hstack, vstack
from scipy.sparse.linalg import splu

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
    """One physical trace node for every (owner, boundary side) pair.

    This avoids imposing a constraint at every auxiliary geometry facet. Fine
    facets remain the integration quadrature; their weighted centroid is the
    independent trace point for that owner's portion of one physical side.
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


def assemble(X, domains, radius, source=None, bc=None, kappa=1., eta=4.,
             correction=True, stabilization=True):
    """Assemble sparse enriched system and independent total-trace constraints.

    Constant/interfacial mobility may be SPD tensor-valued. The interior penalty
    is scaled by mean normal mobility; NSNI has no tunable stabilization weight.
    Dirichlet data are required on the full boundary for this named-path study.
    """
    if bc is None:
        raise ValueError('CWF-II comparison currently requires full Dirichlet data')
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
    Sb, Gb = sparse_shapes(bd['centers'], X, V, radius)
    Fb = _flux(Gb, tensor[bd['owner']], bd['normals'])
    Pb = csr_matrix((np.ones(len(bd['owner'])), (np.arange(len(bd['owner'])), bd['owner'])),
                    shape=(len(bd['owner']), n))
    Wb = diags(bd['weights'])
    # Both CWF-II consistency terms; no boundary penalty.
    Acc -= Sb.T @ Wb @ Fb + Fb.T @ Wb @ Sb
    Aco -= Fb.T @ Wb @ Pb
    Aoc -= Pb.T @ Wb @ Fb
    gf = np.asarray(bc(bd['centers']) if callable(bc) else bc, dtype=float)
    if gf.ndim == 0:
        gf = np.full(len(bd['owner']), float(gf))
    b[:n] -= Fb.T @ (bd['weights'] * gf)
    St, _ = sparse_shapes(bd['nodes'], X, V, radius)
    nt = len(bd['nodes'])
    Pt = csr_matrix((np.ones(nt), (np.arange(nt), bd['trace_owner'])), shape=(nt, n))
    T = hstack([St, Pt], format='csr')
    gt = np.asarray(bc(bd['nodes']) if callable(bc) else bc, dtype=float)
    if gt.ndim == 0:
        gt = np.full(nt, float(gt))
    gauge = np.concatenate([V, np.zeros(n)])
    C = vstack([T, csr_matrix(gauge[None, :])], format='csr')
    A = bmat([[Acc, Aco], [Aoc, Aoo]], format='csr')
    augmented = bmat([[A, C.T], [C, None]], format='csr')
    bd.update(S=Sb, flux=Fb, P=Pb, T=T, Pt=Pt, g=gt)
    return dict(A=A, b=b, augmented=augmented, rhs=np.concatenate([b, gt, [0.]]),
                op=op, X=X, V=V, n=n, dim=d, source=f, boundary=bd,
                jump=jump, avg=avg, penalty=penalty, measure=measure,
                i=ii, j=jj, gauge=gauge, path='vc_nsni_cwf2')


def solve(state):
    A = state['augmented']
    # Two-sided max-norm equilibration keeps trace/gauge rows on a comparable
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
        raw, _ = balance(state, y[:n], y[n:2*n], y[2*n:-1])
        residual[n:2*n] = -raw
        update = correction(residual)
        y += update.astype(np.longdouble)
        if np.max(np.abs(update)) < 2.e-18 * max(float(np.max(np.abs(y))), 1.):
            break
    if not np.all(np.isfinite(y)):
        raise RuntimeError('nonfinite CWF-II quotient/trace solve')
    n = state['n']
    c, o = y[:n], y[n:2*n]
    reactions = y[2*n:-1]
    pressure = np.asarray(state['op']['S'] @ c).ravel() + o
    state['solution'] = y
    state['reactions'] = reactions
    return c, o, pressure


def interface_fluxes(state, c, o):
    return state['measure'].astype(np.longdouble) * (
        -state['avg'].astype(np.longdouble) @ np.asarray(c, dtype=np.longdouble)
        + state['penalty'].astype(np.longdouble) * (state['jump'].astype(np.longdouble) @ np.asarray(o, dtype=np.longdouble)))


def boundary_fluxes(state, c, reactions=None):
    """Integrated outward numerical flux at boundary quadrature facets.

    Reactions have flux units because constraints enter without quadrature
    weights. Distribute each trace reaction over its own physical-side segment
    proportionally to measure; its sum is exactly the original reaction.
    """
    bd = state['boundary']
    reactions = state['reactions'] if reactions is None else reactions
    return (-bd['weights'].astype(np.longdouble) * np.asarray(bd['flux'].astype(np.longdouble) @ np.asarray(c, dtype=np.longdouble)).ravel()
            + np.asarray(reactions, dtype=np.longdouble)[bd['group']] * bd['weights'].astype(np.longdouble) / bd['group_measure'][bd['group']].astype(np.longdouble))


def balance(state, c, o, reactions=None):
    F = interface_fluxes(state, c, o)
    R = np.asarray(state['jump'].T @ F).ravel() - state['V'] * state['source']
    B = boundary_fluxes(state, c, reactions)
    np.add.at(R, state['boundary']['owner'], B)
    scale = np.asarray(abs(state['jump']).T @ np.abs(F)).ravel()
    np.add.at(scale, state['boundary']['owner'], np.abs(B))
    scale += np.abs(state['V'] * state['source'])
    return R, float(np.max(np.abs(R) / np.maximum(scale, 1.e-300)))


def diagnostics(state, c, o):
    y = state['solution']
    residual = state['augmented'] @ y - state['rhs']
    denominator = max(float(np.max(np.abs(state['rhs']))), 1.)
    trace = state['boundary']['T'] @ np.concatenate([c, o]) - state['boundary']['g']
    R, relative = balance(state, c, o)
    return dict(projected_equation_residual=float(np.max(np.abs(residual)) / denominator),
                trace_error=float(np.max(np.abs(trace))),
                max_abs_residual=float(np.max(np.abs(R))),
                max_relative_balance_error=relative,
                gauge_error=float(abs(state['V'] @ c)),
                gauge_multiplier=float(y[-1]))
