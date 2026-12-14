"""Enriched Galerkin assembly for the elliptic Darcy problem.

Implements Section 6 of ``docs/FORMULATION.md``.  The discrete space is

.. math::

    V_h = V_h^{RK} + P_0(T_N),

a sum with a redundant constant representation fixed by the coefficient gauge:
a continuous reproducing-kernel field augmented by a piecewise-constant field on
the nodal representative domains.  The smooth component carries consistency;
the discontinuous component supplies one independent cellwise mode per domain,
which is what turns the discrete equations into local balance statements.

Weak form, with ``kappa`` the mobility tensor (scalar here), ``f`` the source and
``n`` the interface unit normal from ``i`` to ``j``:

.. math::

    a(p, q) = \\sum_J V_J \\kappa_J \\nabla^{VC} p(\\mathbf{x}_J)
              \\cdot \\nabla^{VC} q(\\mathbf{x}_J)
              - \\sum_e |e| \\{\\!\\{\\kappa \\nabla^{VC} p \\cdot \\mathbf{n}\\}\\!\\} [q]
              - \\sum_e |e| \\{\\!\\{\\kappa \\nabla^{VC} q \\cdot \\mathbf{n}\\}\\!\\} [p]
              + \\sum_e \\frac{\\eta}{h_e} |e|\\, [p]\\,[q] ,

with ``h_e = (V_i + V_j) / (2 |e|)`` the interface length scale.  Volume
integrals use nodal integration with the VC gradient of :mod:`rkpm.vci`; traces
of the smooth component are single valued (only P0 coefficients jump).
Smooth forcing uses the quadrature functional ``S.T @ (V*f)`` rather than
collocation. The baseline uses weak Nitsche Dirichlet data, not CWF-II.

Consequences used as validation checks, not assumed:

* the flux ``F_ij = -|e| {{kappa grad p . n_ij}} + (eta/h_e)|e| [p]`` is
  single-valued and antisymmetric, ``F_ji = -F_ij``;
* the row of the system associated with the constant mode of domain ``I`` is
  exactly ``sum_e F_{I,e} = V_I f(\\mathbf{x}_I)``, so the cellwise balance
  residual is bounded by the solved algebraic residual and flux evaluation error.
"""

from __future__ import annotations

import numpy as np
from scipy.sparse import bmat, csr_matrix, diags
from scipy.sparse.linalg import spsolve

from .domains import boundary_facets, boundary_nodes
from .kernel import shape_function_matrix
from .vci import vci_gradient

#: Default interior-penalty parameter.
DEFAULT_ETA = 4.0

#: Default Nitsche penalty parameter for weak Dirichlet data.
DEFAULT_GAMMA = 20.0


def _initial_bc(bc):
    """Normalise ``bc`` into a callable of ``X`` returning nodal values."""
    if bc is None:
        return None
    if callable(bc):
        return lambda X: np.asarray(bc(X), dtype=float).reshape(X.shape[0])
    values = np.asarray(bc, dtype=float).reshape(-1)
    return lambda X: values


def assemble_darcy(
    X,
    kappa,
    radius,
    domains,
    source=None,
    degree=1,
    eta=DEFAULT_ETA,
    gamma=DEFAULT_GAMMA,
    bc=None,
    limits=None,
):
    """Assemble the enriched Galerkin system for ``-div(kappa grad p) = f``.

    Parameters
    ----------
    X : numpy.ndarray
        Particle coordinates, shape ``(n, d)``.
    kappa : float or numpy.ndarray
        Mobility, scalar or one value per particle.
    radius : float
        Window radius.
    domains : dict
        Output of :func:`rkpm.domains.build_domains`.
    source : callable or numpy.ndarray, optional
        ``f(x)`` or one value per particle.  Defaults to zero.
    degree : int
        Polynomial degree of the reproducing basis.
    eta : float
        Interior penalty parameter.
    gamma : float
        Nitsche penalty parameter for weak Dirichlet data.
    bc : callable, sequence or None
        Dirichlet data.  ``None`` gives a pure Neumann problem.  Data are
        imposed weakly on the boundary facets, because the particles sit at
        nodal-domain centroids and generally none of them lies on the boundary.
    limits : sequence of (float, float), optional
        Domain bounds; only needed for the Dirichlet node set.

    Returns
    -------
    dict
        ``A``      CSR system matrix, shape ``(2n, 2n)`` for unknowns ``(p, c)`` (stored internally as ``c, o``).
        ``b``      right-hand side, shape ``(2n,)``.
        ``S``      nodal shape-function values, shape ``(n, n)``.
        ``grad``   VC gradient, shape ``(n, n, d)``.
        ``bc_nodes`` indices of Dirichlet nodes.
        ``bc_data``  Dirichlet values there.
        ``eta``, ``h_e``, ``n``, ``V``, ``kappa``, ``source``: assembly state
        reused by the flux and balance helpers.
    """
    X = np.atleast_2d(np.asarray(X, dtype=float))
    n, d = X.shape
    V = np.asarray(domains["volume"], dtype=float)
    kappa = np.full(n, float(kappa)) if np.isscalar(kappa) else np.asarray(kappa, dtype=float)

    if source is None:
        fval = np.zeros(n)
        fcall = lambda x: np.zeros(np.atleast_2d(x).shape[0])
    elif callable(source):
        fcall = source
        fval = np.asarray(source(X), dtype=float).reshape(n)
    else:
        fval = np.asarray(source, dtype=float).reshape(n)
        fcall = lambda x: np.full(np.atleast_2d(x).shape[0], fval[0])

    vc = vci_gradient(X, domains, radius, degree)
    grad = vc["grad"]
    S = vc["S"]

    # Volume term; the P0 component has zero cellwise gradient, so only the
    # (p, p) block receives a contribution. Compact support is retained in
    # sparse products rather than expanded into dense outer products.
    G = [csr_matrix(grad[:, :, q]) for q in range(d)]
    W = diags(V * kappa)
    A_cc = sum((g.T @ W @ g for g in G), csr_matrix((n, n)))

    ii = np.asarray(domains["i"], dtype=int)
    jj = np.asarray(domains["j"], dtype=int)
    meas = np.asarray(domains["measure"], dtype=float)
    nvec = np.asarray(domains["normal"], dtype=float)
    h_e = 0.5 * (V[ii] + V[jj]) / meas
    edges = np.arange(meas.size)
    jump = csr_matrix(
        (np.tile([1.0, -1.0], meas.size),
         (np.repeat(edges, 2), np.column_stack((ii, jj)).ravel())),
        shape=(meas.size, n),
    )
    avg = sum(
        (diags(0.5 * nvec[:, q]) @
         (diags(kappa[ii]) @ G[q][ii] + diags(kappa[jj]) @ G[q][jj])
         for q in range(d)),
        csr_matrix((meas.size, n)),
    )
    # Only P0 jumps: the continuous RK trace is single valued.
    A_co = -avg.T @ diags(meas) @ jump
    A_oc = A_co.T
    A_oo = jump.T @ diags(eta / h_e * meas) @ jump

    b = np.concatenate([S.T @ (V * fval), V * fval])

    # Boundary treatment.  Summing the VC gradient over all nodal domains
    # telescopes to a boundary integral of the shape function,
    #
    #     sum_K V_K grad^VC Psi_I(x_K) = int_{dOmega} Psi_I n dA,
    #
    # which is non-zero here precisely because RKPM shape functions do not
    # vanish on the boundary (unlike conforming finite-element hat functions).
    # The nodal volume term therefore carries an extra boundary flux that the
    # weak form must subtract, otherwise even a linear field fails the patch
    # test.
    #
    # The same fact fixes how Dirichlet data must be imposed.  Particles sit at
    # nodal-domain centroids, so generally no particle lies on the boundary and
    # a strong nodal condition cannot be stated at all.  The facet centres do
    # lie on the boundary, so the data are imposed weakly there (Nitsche):
    #
    #     N1 = -int kappa (grad p . n) q,   N2 = -int kappa (grad q . n) p,
    #     N3 = +int (gamma/h) p q,
    #
    # with the identical facet quadrature used to build the VC gradient, making
    # the cancellation exact to round-off rather than approximate.
    # Boundary state is retained so that the boundary flux can be recomputed
    # from primitives (rather than read back out of the matrix) by
    # :func:`boundary_fluxes`.  Without that, the cellwise balance of cells
    # touching dOmega would omit their boundary control-volume flux.
    boundary_state = {}

    bc_fun = _initial_bc(bc)
    bface = boundary_facets(domains, limits)
    if bface.size:
        cen_b = np.asarray(domains["face_center"], dtype=float)[bface]
        nrm_b = np.asarray(domains["face_normal"], dtype=float)[bface]
        len_b = np.asarray(domains["face_length"], dtype=float)[bface]
        own_b = np.asarray(domains["face_owner"], dtype=int)[bface]

        S_b = shape_function_matrix(cen_b, X, V, radius, degree)
        flux_b = np.einsum("fq,fkq->fk", nrm_b, grad[own_b]) * kappa[own_b][:, None]
        # The boundary length scale must use each owner's *geometric* share
        # of a physical side, not an individual quadrature weight. Using the
        # latter makes the Nitsche penalty vanish as quadrature is refined.
        axis = np.argmax(np.abs(nrm_b), axis=1)
        side_sign = np.sign(nrm_b[np.arange(len(axis)), axis]).astype(int)
        _, boundary_group = np.unique(
            np.column_stack((own_b, axis, side_sign)), axis=0, return_inverse=True)
        side_measure = np.bincount(boundary_group, weights=len_b)
        h_b = V[own_b] / side_measure[boundary_group]
        owner_map = csr_matrix(
            (np.ones(len_b.size), (np.arange(len_b.size), own_b)),
            shape=(len_b.size, n),
        )
        trace = csr_matrix(S_b)
        flux = csr_matrix(flux_b)
        face_weight = diags(len_b)

        boundary_state = {
            "centers": cen_b,
            "normals": nrm_b,
            "lengths": len_b,
            "owner": own_b,
            "S": S_b,
            "flux": flux_b,
            "h": h_b,
        }

        # N1, consistency.
        A_cc -= trace.T @ face_weight @ flux

        if bc_fun is not None:
            gam = gamma / h_b * len_b
            # N2, symmetry (also couples the constant modes at the boundary).
            A_cc -= flux.T @ face_weight @ trace
            A_co -= flux.T @ face_weight @ owner_map
            # N3, penalty.
            penalty = diags(gam)
            A_cc += trace.T @ penalty @ trace
            A_co += trace.T @ penalty @ owner_map

            g_f = bc_fun(cen_b)
            boundary_state["gam"] = gam
            boundary_state["g_f"] = g_f
            b[:n] -= (flux_b * (len_b * g_f)[:, None]).sum(axis=0)
            b[:n] += (S_b * (gam * g_f)[:, None]).sum(axis=0)

            # The Dirichlet boundary carries a flux, so the cellwise balance
            # rows of cells touching dOmega need the same boundary terms.
            # Interior cells have no boundary facet and are untouched, which is
            # what keeps their balance statements exact.
            A_oc -= owner_map.T @ face_weight @ flux
            A_oc += owner_map.T @ penalty @ trace
            A_oo += owner_map.T @ penalty @ owner_map
            # The lifting term int (gamma/h) p_D v enters the weak form with a
            # plus sign for *every* test function, including the constant mode.
            # Subtracting it here instead left the enrichment rows carrying
            # -sum_f gam_f g_f while the smooth rows carried +sum_f gam_f g_f.
            # The gauge direction alpha*(1, -1) is a null vector of A, so the
            # system had no solution: x0.b = 2 sum_f gam_f g_f != 0, and the
            # gauge row turned that inconsistency into a constraint force that
            # corrupted p (the patch test failed with node_err proportional to
            # |x0.b|).  With the sign corrected the two sums cancel exactly.
            b[n:] += owner_map.T @ (gam * g_f)

    if bc_fun is None:
        bc_idx = np.zeros(0, dtype=int)
        bc_data = np.zeros(0)
    else:
        bc_idx = boundary_nodes(X, limits)
        bc_data = bc_fun(X[bc_idx]) if bc_idx.size else np.zeros(0)

    return {
        "A": bmat([[A_cc, A_co], [A_oc, A_oo]], format="csr"),
        "b": b,
        "S": S,
        "grad": grad,
        "V": V,
        "kappa": kappa,
        "eta": eta,
        "h_e": h_e,
        "n": n,
        "dim": d,
        "source": fcall,
        "source_nodes": fval,
        "bc_nodes": bc_idx,
        "bc_data": bc_data,
        "weak_bc": bc_fun is not None,
        "boundary": boundary_state,
        "i": ii,
        "j": jj,
        "measure": meas,
        "normal": nvec,
        "X": X,
    }


def solve_darcy(state, bc=None):
    """Solve the assembled system and return ``(p, c, p_nodes)`` (internally ``(c, o, p_nodes)``).

    Weak Dirichlet data remove the physical constant mode; the remaining
    enrichment gauge is constrained with a Lagrange multiplier in a sparse
    direct solve. A pure Neumann problem retains the existing dense
    minimum-norm least-squares solve (including its constant-pressure freedom).
    """
    A = state["A"]
    b = state["b"]
    n = state["n"]

    if state.get("weak_bc"):
        # The enrichment carries a one-parameter gauge freedom.  Because the
        # shape functions form a partition of unity, the shift
        #
        #     (p, c) -> (p + alpha, c - alpha)
        #
        # leaves p = sum_K Psi_K p_K + c_owner unchanged, so the matrix is
        # singular even after the Dirichlet data remove the physical constant
        # mode.  Left alone, non-zero boundary data excite that null direction
        # into arbitrary large values of p and c.
        #
        # The freedom is removed with the gauge sum_I V_I p_I = 0, imposed by a
        # Lagrange multiplier.  The gauge vector is not orthogonal to the null
        # direction -- its inner product with (1, -1) is |Omega| -- so the
        # augmented system is non-singular.
        V = state["V"]
        gvec = csr_matrix(np.concatenate([V, np.zeros(n)])[:, None])
        aug = bmat([[A, gvec], [gvec.T, None]], format="csr")
        rhs = np.concatenate([b, [0.0]])
        sol = spsolve(aug, rhs)[: 2 * n]
    else:
        sol, *_ = np.linalg.lstsq(A.toarray(), b, rcond=None)
    return sol[:n], sol[n:], _nodal_pressure(state, sol[:n], sol[n:])


def _nodal_pressure(state, c, o):
    """Nodal pressure values ``p(x_J) = sum_K Psi_K(x_J) p_K + c_J``."""
    return state["S"] @ c + o


def interface_fluxes(state, c, o):
    """Single-valued intercell fluxes ``F_ij`` for every interface.

    Positive ``F`` means transfer from ``i`` to ``j``.  Antisymmetry is
    structural: reversing the interface reverses both the averaged normal
    derivative and the pressure jump.
    """
    grad = state["grad"]
    S = state["S"]
    kappa = state["kappa"]
    V = state["V"]

    ii = state["i"]
    jj = state["j"]
    meas = state["measure"]
    nvec = state["normal"]

    # Averaged normal flux: 0.5 * (kappa_i grad p_i + kappa_j grad p_j) . n,
    # taken from the continuous component; the P0 part has no cellwise gradient.
    gi = np.einsum("ikq,k,iq->i", grad[ii], c, nvec) * kappa[ii]
    gj = np.einsum("ikq,k,iq->i", grad[jj], c, nvec) * kappa[jj]
    avg_flux = 0.5 * (gi + gj)

    # Only the discontinuous enrichment jumps.
    jump = o[ii] - o[jj]

    pen = state["eta"] / state["h_e"] * meas
    return -meas * avg_flux + pen * jump


def boundary_fluxes(state, c, o):
    """Outward Nitsche fluxes on the domain-boundary facets.

    Recomputed from primitives -- the facet geometry, the shape functions at the
    facet centres and the penalty parameter -- rather than read back out of the
    assembled matrix, so that it can serve as an independent term in the
    cellwise balance statement.

    With weak Dirichlet data the outward flux through boundary facet ``f`` owned
    by cell ``I`` is

        Phi_f = |f| (kappa grad p . n)_I - (gamma / h_f) |f| (p_f - p_D)

    i.e. the consistency flux minus the penalty/lifting combination, with
    ``p_f = S_b p + c_I`` the facet pressure including the enrichment.
    Returns an empty array when no boundary facets carry data.
    """
    bd = state.get("boundary") or {}
    if not bd or "gam" not in bd:
        return np.zeros(0)
    c = np.asarray(c, dtype=float)
    o = np.asarray(o, dtype=float)
    owner = bd["owner"]
    normal_derivative = bd["flux"] @ c
    facet_pressure = bd["S"] @ c + o[owner]
    return bd["lengths"] * normal_derivative - bd["gam"] * (facet_pressure - bd["g_f"])


def local_balance_residual(state, c, o, include_boundary=True):
    """Cellwise balance residual ``sum_e F_{I,e} - sum_f Phi_f - V_I f(x_I)``.

    The interface sum runs over the interfaces of ``I`` with the outward sign:
    ``+F`` when ``I == i`` and ``-F`` when ``I == j``.  Boundary control volumes
    additionally carry the outward Nitsche flux of :func:`boundary_fluxes`, so
    cells touching ``dOmega`` balance too; pass ``include_boundary=False`` to
    recover the interior-only statement.
    """
    n = state["n"]
    F = interface_fluxes(state, c, o)
    total = np.zeros(n)
    np.add.at(total, state["i"], F)
    np.add.at(total, state["j"], -F)
    if include_boundary:
        bf = boundary_fluxes(state, c, o)
        if bf.size:
            np.add.at(total, state["boundary"]["owner"], -bf)
    return total - state["V"] * state["source_nodes"]


def global_balance_residual(state, c, o):
    """Sum of all cellwise residuals; zero when interior fluxes cancel."""
    return float(np.sum(local_balance_residual(state, c, o)))
