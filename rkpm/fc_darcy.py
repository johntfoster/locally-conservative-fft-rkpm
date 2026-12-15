"""Bounded enriched VC-NSNI Darcy operator with a Nitsche boundary, in fast-convolving form.

This is the matrix-free counterpart of :mod:`rkpm.cwf` for a uniform lattice of
cell-centred particles on the unit square, embedded in a periodic box as in
Jafarzadeh and Hillman (2024), Section 4.1. Each term of the enriched pressure
equations (manuscript Section ``sec:fc``) is evaluated as follows.

* Volume terms. The direct-gradient flow term, the support-wise variational
  consistency (VC) correction of the test gradient, and the NSNI implicit-
  gradient stabilization are convolutions: :class:`rkpm.fcrkpm.FCLattice`
  evaluates them with FFTs. Mobility multiplies in physical space.
* Interior interface terms. The averaged flux, the adjoint jump coupling and
  the jump penalty act between lattice neighbours. They are shifts masked by
  the characteristic function: ``O(N)`` work, with no FFT needed.
* Physical-boundary terms. The Nitsche consistency, symmetry and penalty terms
  on the total pressure and the VC boundary target are sampled at edge
  quadrature points. These points do not lie on the particle lattice, so the
  convolution theorem does not apply to them (JH remark after (63)). They are
  evaluated by direct RK support sums at ``O(N_Gamma M_Gamma)`` cost and stored
  as sparse matrices, as JH Section 5.4.2 permits. The per-segment penalty
  constants of :func:`rkpm.cwf.segment_penalty_constants` need the direct and
  implicit gradients only at the particles whose support reaches the boundary;
  those rows are also direct sums over the boundary strip.

Unknown vectors are packed over the physical particles only, in the order of
:func:`rkpm.cloud.uniform_2d`, so every quantity can be compared entry by entry
with the direct sparse assembly of :func:`rkpm.cwf.assemble`.
"""
from __future__ import annotations

import time

import numpy as np
from scipy.sparse import csr_matrix, diags, hstack, vstack

from .cwf import DEFAULT_THETA, RANGE_TOLERANCE, segment_penalty_constants
from .fcrkpm import embedded_unit_box
from .nsni import implicit_gradient, sparse_shapes


def unit_square_boundary(n, refine):
    """Edge quadrature and trace points of the Cartesian cells on the boundary.

    Reproduces the boundary part of :func:`rkpm.domains.build_domains` for a
    cell-centred ``n x n`` lattice: ``refine`` subdivisions of each boundary
    cell side, two-point Gauss points on each, one trace point at the midpoint
    of each (cell, side) pair.
    """
    h = 1.0 / n
    gauss = np.array([.5 - .5 / np.sqrt(3.), .5 + .5 / np.sqrt(3.)])
    fractions = ((np.arange(refine)[:, None] + gauss) / refine).ravel()
    owner, center, normal, weight, group = [], [], [], [], []
    nodes, trace_owner = [], []
    for side, (axis, wall, sign) in enumerate(((1, 0., -1), (0, 1., 1), (1, 1., 1), (0, 0., -1))):
        other = 1 - axis
        for k in range(n):
            ij = [0, 0]
            ij[axis] = 0 if wall == 0. else n - 1
            ij[other] = k
            cell = ij[0] * n + ij[1]
            pts = np.zeros((len(fractions), 2))
            pts[:, axis] = wall
            pts[:, other] = (k + fractions) * h
            g = len(nodes)
            owner.extend([cell] * len(pts))
            center.extend(pts)
            nrm = np.zeros(2)
            nrm[axis] = sign
            normal.extend([nrm] * len(pts))
            weight.extend([h / len(pts)] * len(pts))
            group.extend([g] * len(pts))
            mid = np.zeros(2)
            mid[axis] = wall
            mid[other] = (k + .5) * h
            nodes.append(mid)
            trace_owner.append(cell)
    weight = np.asarray(weight)
    group = np.asarray(group)
    # Number the trace constraints as rkpm.cwf.boundary_trace does: sorted by
    # (owner, axis, outward sign).
    nodes, trace_owner = np.asarray(nodes), np.asarray(trace_owner)
    first = np.array([np.flatnonzero(group == g)[0] for g in range(len(nodes))])
    nrm = np.asarray(normal)[first]
    axis_of = np.argmax(np.abs(nrm), axis=1)
    sign_of = np.sign(nrm[np.arange(len(nrm)), axis_of])
    order = np.lexsort((sign_of, axis_of, trace_owner))
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    group = rank[group]
    nodes, trace_owner = nodes[order], trace_owner[order]
    return dict(owner=np.asarray(owner), centers=np.asarray(center),
                normals=np.asarray(normal), weights=weight, group=group,
                group_measure=np.bincount(group, weights=weight),
                nodes=np.asarray(nodes), trace_owner=np.asarray(trace_owner))


class FCDarcy:
    """Enriched VC-NSNI pressure equations with a Nitsche boundary on the embedded unit square.

    Parameters
    ----------
    n : int
        Particles per side of the unit square.
    radius_factor : float
        Support radius in lattice spacings.
    mobility : float or callable or ndarray
        Positive scalar mobility at the particles.
    source, bc : callable
        Source density and prescribed boundary pressure.
    eta : float
        Interior jump-penalty coefficient of Eq. ``penalty-scaling``.
    refine : int
        Edge-quadrature subdivisions per boundary cell side.
    theta : float
        Safety factor of the boundary penalty, ``gamma_s = theta * C_s``
        (manuscript Eq. ``nitsche-local-penalty``).
    boundary_correction : bool
        Add the Woodbury boundary correction to the box-inverse preconditioner.
    penalty_constants : ndarray, optional
        Segment constants ``C_s`` to reuse, numbered as ``boundary['group']``;
        computed from boundary-strip sums when omitted.
    range_tolerance : float
        Relative eigenvalue floor of the local eigenproblem defining ``C_s``.
    """

    def __init__(self, n, radius_factor=2.0, mobility=1., source=None, bc=None,
                 eta=4., refine=8, workers=1, theta=DEFAULT_THETA, boundary_correction=True,
                 penalty_constants=None, range_tolerance=RANGE_TOLERANCE):
        if bc is None:
            raise ValueError("prescribed boundary pressure is required")
        t0 = time.perf_counter()
        self.n, self.h, self.eta = n, 1. / n, float(eta)
        self.theta, self.boundary_correction = float(theta), bool(boundary_correction)
        self.range_tolerance = float(range_tolerance)
        self.lattice, self.inside = embedded_unit_box(n, radius_factor, dim=2)
        self.lattice.workers = workers
        lat = self.lattice
        self.box = lat.shape
        self.X = lat.points.reshape(-1, 2)[self.inside]
        self.N = n * n
        self.V = np.full(self.N, self.h**2)
        self.radius = lat.radius
        k = mobility(self.X) if callable(mobility) else mobility
        self.k = np.broadcast_to(np.asarray(k, dtype=float), (self.N,)).copy()
        if np.any(self.k <= 0) or not np.all(np.isfinite(self.k)):
            raise ValueError("mobility must be finite and positive")
        self.kbox = self.to_box(self.k)
        self.moment = self.h**4 / 12.
        # Lattice faces between two physical particles (positive directions).
        chi = lat.chi
        self.face = [chi * np.roll(chi, -1, axis=q) for q in range(2)]
        self.tau = [self.eta * .5 * (self.kbox + np.roll(self.kbox, -1, axis=q)) / self.h
                    * self.face[q] for q in range(2)]
        # Physical-boundary quadrature: direct RK sums at off-lattice points.
        bd = unit_square_boundary(n, refine)
        Sb, Gb = sparse_shapes(bd['centers'], self.X, self.V, self.radius)
        kb = self.k[bd['owner']]
        Fb = diags(kb * bd['normals'][:, 0]) @ Gb[0] + diags(kb * bd['normals'][:, 1]) @ Gb[1]
        Pb = csr_matrix((np.ones(len(bd['owner'])), (np.arange(len(bd['owner'])), bd['owner'])),
                        shape=(len(bd['owner']), self.N))
        Wb = diags(bd['weights'])
        self.boundary_cc = -(Sb.T @ Wb @ Fb + Fb.T @ Wb @ Sb).tocsr()
        self.boundary_co = -(Fb.T @ Wb @ Pb).tocsr()
        self.boundary_oc = -(Pb.T @ Wb @ Fb).tocsr()
        target = np.asarray(Sb.T @ (bd['weights'][:, None] * bd['normals']))
        # Per-segment Nitsche penalty, the patch rule of rkpm.cwf. Direct and
        # implicit gradients are needed only at the particles whose support
        # contains a boundary quadrature point: direct sums over that strip.
        t1 = time.perf_counter()
        strip = np.unique(Fb.indices)
        _, Gs = sparse_shapes(self.X[strip], self.X, self.V, self.radius)
        _, Hs = implicit_gradient(self.X[strip], self.X, self.V, self.radius)
        def embed(m):
            m = m.tocoo()
            return csr_matrix((m.data, (strip[m.row], m.col)), shape=(self.N, self.N))
        h_b = self.V[bd['owner']] / bd['group_measure'][bd['group']]
        # With uniform mobility the lattice symmetry leaves one constant per
        # distance (in cells) of the segment from the nearest corner, and the
        # constant no longer changes beyond the reach of the corner. Only one
        # representative segment per distance is then computed.
        first = np.unique(bd['group'], return_index=True)[1]
        tangent = np.where(np.abs(bd['normals'][first, 0]) > 0, bd['centers'][first, 1], bd['centers'][first, 0])
        cells = np.minimum(np.floor(tangent / self.h).astype(int), n - 1)
        distance = np.minimum(cells, n - 1 - cells)
        reach = int(np.ceil(4 * radius_factor)) + 2
        uniform = bool(np.ptp(self.k) == 0.) and n > 2 * reach
        if uniform:
            key = np.minimum(distance, reach)
            _, representative, inverse = np.unique(key, return_index=True, return_inverse=True)
        else:
            representative, inverse = None, None
        if penalty_constants is None:
            constants = segment_penalty_constants(
                [embed(g) for g in Gs], [[embed(m) for m in row] for row in Hs], self.V,
                np.full((self.N, 2), self.moment), self.k[:, None, None] * np.eye(2)[None, :, :],
                Fb, bd['weights'], bd['group'], h_b, kb, segments=representative,
                range_tolerance=range_tolerance)
            self.penalty_constants = constants[representative][inverse] if uniform else constants
            self.penalty_representatives = None if representative is None else len(representative)
        else:
            self.penalty_constants = np.asarray(penalty_constants, dtype=float)
            self.penalty_representatives = None
        self.penalty_gamma = self.theta * self.penalty_constants
        penalty = self.penalty_gamma[bd['group']] * kb / h_b
        self.penalty_seconds = time.perf_counter() - t1
        Wp = diags(bd['weights'] * penalty)
        self.boundary_cc = (self.boundary_cc + Sb.T @ Wp @ Sb).tocsr()
        self.boundary_co = (self.boundary_co + Sb.T @ Wp @ Pb).tocsr()
        self.boundary_oc = (self.boundary_oc + Pb.T @ Wp @ Sb).tocsr()
        self.boundary_oo = np.asarray((Pb.T @ Wp @ Pb).diagonal())
        self.gauge = np.concatenate([self.V, np.zeros(self.N)])
        # Segment-centroid total trace: used only by the preconditioner's
        # boundary correction, never as a constraint.
        St, _ = sparse_shapes(bd['nodes'], self.X, self.V, self.radius)
        nt = len(bd['nodes'])
        Pt = csr_matrix((np.ones(nt), (np.arange(nt), bd['trace_owner'])), shape=(nt, self.N))
        self.T = hstack([St, Pt], format='csr')
        self.segment_penalty = np.bincount(bd['group'], weights=bd['weights'] * penalty)
        bd.update(S=Sb, flux=Fb, P=Pb, penalty=penalty, h=h_b)
        self.boundary = bd
        # VC correction, Eq. nsni-test-correction, by FFT convolution.
        vol = lat.volume
        column = np.stack([self.from_box(lat.adjoint(gradient=np.stack(
            [vol if q == r else np.zeros_like(vol) for r in range(2)]))) for q in range(2)], axis=1)
        support_volume = self.from_box(lat.support_sum(vol, transpose=True))
        self.delta = (target - column) / support_volume[:, None]
        self.delta_box = np.stack([self.to_box(self.delta[:, q]) for q in range(2)])
        # Loads.
        f = np.zeros(self.N) if source is None else np.asarray(
            source(self.X) if callable(source) else source, dtype=float)
        self.f = np.broadcast_to(f, (self.N,)).copy()
        gf = np.asarray(bc(bd['centers']), dtype=float)
        rhs_c = self.from_box(lat.adjoint(value=self.to_box(self.V * self.f)))
        lifted = bd['weights'] * penalty * gf
        rhs_c += Sb.T @ lifted - Fb.T @ (bd['weights'] * gf)
        self.b = np.concatenate([rhs_c, self.V * self.f + Pb.T @ lifted])
        bd['data'] = gf
        self.rhs = np.concatenate([self.b, [0.]])
        self.setup_seconds = time.perf_counter() - t0
        self.matvecs = 0

    # ------------------------------------------------------------ packing
    def to_box(self, v):
        out = np.zeros(int(np.prod(self.box)))
        out[self.inside] = v
        return out.reshape(self.box)

    def from_box(self, a):
        return np.asarray(a).reshape(-1)[self.inside]

    # ------------------------------------------------------------ operator
    def _face_jump(self, c, q):
        return self.face[q] * (c - np.roll(c, -1, axis=q))

    @staticmethod
    def _jump_adjoint(w, q):
        return w - np.roll(w, 1, axis=q)

    @staticmethod
    def _average_adjoint(w, q):
        return .5 * (w + np.roll(w, 1, axis=q))

    def apply(self, z):
        """Action of the unconstrained enriched matrix ``A`` on ``(p, c)``."""
        self.matvecs += 1
        lat, h = self.lattice, self.h
        p, c = self.to_box(z[:self.N]), self.to_box(z[self.N:])
        out = lat.evaluate(p, which=("gradient", "hessian"))
        grad, hess = out["gradient"], out["hessian"]
        flow = self.kbox * lat.volume * grad                       # V k grad p
        # Interior faces: averaged flux of p and jumps of c.
        avg = [self.face[q] * .5 * (self.kbox * grad[q]
                                    + np.roll(self.kbox * grad[q], -1, axis=q)) for q in range(2)]
        jump = [self._face_jump(c, q) for q in range(2)]
        # Adjoint jump coupling enters through the smooth test gradient.
        test_grad = np.stack([self.kbox * self._average_adjoint(-h * jump[q], q)
                              for q in range(2)])
        rc_box = lat.adjoint(gradient=flow + test_grad,
                             hessian=self.moment * self.kbox * hess * lat.chi)
        rc_box += sum(self.delta_box[q] * lat.support_sum(flow[q], transpose=True)
                      for q in range(2)) * lat.chi
        ro_box = sum(self._jump_adjoint(h * (-avg[q] + self.tau[q] * jump[q]), q)
                     for q in range(2)) * lat.chi
        rc = self.from_box(rc_box) + self.boundary_cc @ z[:self.N] + self.boundary_co @ z[self.N:]
        ro = (self.from_box(ro_box) + self.boundary_oc @ z[:self.N]
              + self.boundary_oo * z[self.N:])
        return np.concatenate([rc, ro])

    def apply_augmented(self, y):
        """Enriched matrix bordered by the mean-pressure row and column."""
        z = y[:2 * self.N]
        return np.concatenate([self.apply(z) + self.gauge * y[-1], [self.gauge @ z]])

    # ------------------------------------------------------------ fluxes
    def interface_fluxes(self, z):
        """Integrated outward flux on positive lattice faces, both directions."""
        lat, h = self.lattice, self.h
        p, c = self.to_box(z[:self.N]), self.to_box(z[self.N:])
        grad = lat.evaluate(p, which=("gradient",))["gradient"]
        return np.stack([h * self.face[q] * (
            -.5 * (self.kbox * grad[q] + np.roll(self.kbox * grad[q], -1, axis=q))
            + self.tau[q] * self._face_jump(c, q)) for q in range(2)])

    def trace_mismatch(self, z):
        """Total pressure minus the data at the boundary quadrature points."""
        bd = self.boundary
        return bd['S'] @ z[:self.N] + z[self.N:][bd['owner']] - bd['data']

    def boundary_fluxes(self, z):
        """Integrated outward Nitsche flux, Eq. ``nitsche-flux``, at the boundary quadrature points."""
        bd = self.boundary
        return (-bd['weights'] * (bd['flux'] @ z[:self.N])
                + bd['weights'] * bd['penalty'] * self.trace_mismatch(z))

    def balance(self, z):
        """Cell residual recomputed from fluxes, Eq. residual, and its scale."""
        F = self.interface_fluxes(z)
        R = self.from_box(sum(F[q] - np.roll(F[q], 1, axis=q) for q in range(2))) - self.V * self.f
        B = self.boundary_fluxes(z)
        np.add.at(R, self.boundary['owner'], B)
        scale = self.from_box(sum(abs(F[q]) + abs(np.roll(F[q], 1, axis=q)) for q in range(2)))
        np.add.at(scale, self.boundary['owner'], abs(B))
        scale += abs(self.V * self.f)
        return R, float(np.max(abs(R) / np.maximum(scale, 1e-300)))

    def pressure(self, z):
        return self.from_box(self.lattice.evaluate(self.to_box(z[:self.N]),
                                                   which=("value",))["value"]) + z[self.N:]

    # ------------------------------------------------------------ solver
    def _box_symbols(self):
        """Constant-mobility Fourier blocks of the periodic box operator.

        On the box with ``chi = 1`` every FC correction is uniform, so the
        operators collapse to translation-invariant stencils. Their transforms
        give a 2x2 block per wave vector, inverted exactly. The zero wave vector
        is removed.
        """
        lat = self.lattice
        from .fcrkpm import FCLattice
        periodic = FCLattice(lat.shape, self.h, lat.radius)
        e = np.zeros(lat.shape)
        e[0, 0] = 1.
        out = periodic.evaluate(e, which=("gradient", "hessian"))
        f2 = lambda a: np.fft.fftn(a, axes=(-2, -1))
        G, H = f2(out["gradient"]), f2(out["hessian"])
        J = [f2(e - np.roll(e, -1, axis=q)) for q in range(2)]
        B = [f2(.5 * (e + np.roll(e, -1, axis=q))) for q in range(2)]
        kref = float(np.exp(np.mean(np.log(self.k))))
        h = self.h
        cc = kref * (sum(h * h * abs(G[q])**2 for q in range(2))
                     + self.moment * sum(abs(H[t, r])**2 for t in range(2) for r in range(2)))
        co = kref * sum(-h * G[q].conj() * B[q].conj() * J[q] for q in range(2))
        oo = kref * sum(self.eta * abs(J[q])**2 for q in range(2))
        det = cc * oo - abs(co)**2
        det[0, 0] = 1.
        return oo / det, -co / det, cc / det

    def box_inverse(self, r):
        """Fictitious-domain preconditioner for ``A``: embed, invert on box, restrict.

        ``r`` may hold several right-hand sides as rows. Real-to-complex FFTs
        are used because the box symbols are Hermitian.
        """
        icc, ico, ioo = self._inverse
        N = self.N
        r = np.atleast_2d(r)
        m = r.shape[0]
        flat = int(np.prod(self.box))
        boxes = np.zeros((2, m, flat))
        boxes[0][:, self.inside] = r[:, :N]
        boxes[1][:, self.inside] = r[:, N:]
        boxes = boxes.reshape((2, m) + self.box)
        rc, ro = (np.fft.rfftn(boxes[i], axes=(-2, -1)) for i in range(2))
        xc, xo = icc * rc + ico * ro, ico.conj() * rc + ioo * ro
        xc[:, 0, 0] = xo[:, 0, 0] = 0.
        xc = np.fft.irfftn(xc, s=self.box, axes=(-2, -1)).reshape(m, flat)[:, self.inside]
        xo = np.fft.irfftn(xo, s=self.box, axes=(-2, -1)).reshape(m, flat)[:, self.inside]
        out = np.concatenate([xc, xo], axis=1)
        return out[0] if m == 1 else out

    def prepare_preconditioner(self, batch=64):
        """Box inverse with the mean row and, optionally, a boundary correction.

        The box inverse ``P`` does not contain the Nitsche penalty. With
        ``boundary_correction`` the penalty is lumped at the segment centroids,
        ``A ~ A_box + T^T D T`` with ``D`` the integrated segment penalty, and
        inverted by the Woodbury identity together with the mean row: the dense
        matrix is ``K P K^T + diag(D^{-1}, 0)`` with ``K = [T; mean row]``, one
        row per boundary segment plus one. Without it ``K`` is the mean row.
        """
        import scipy.linalg as sla
        t0 = time.perf_counter()
        icc, ico, ioo = self._box_symbols()
        half = self.box[-1] // 2 + 1
        self._inverse = (icc[..., :half], ico[..., :half], ioo[..., :half])
        mean = csr_matrix(self.gauge[None, :])
        self.K = vstack([self.T, mean], format='csr') if self.boundary_correction else mean
        KT = self.K.T.tocsc()
        nc = KT.shape[1]
        S = np.empty((nc, nc))
        for start in range(0, nc, batch):
            cols = KT[:, start:start + batch].toarray().T
            S[:, start:start + batch] = (self.K @ np.atleast_2d(self.box_inverse(cols)).T)
        if self.boundary_correction:
            S[np.arange(nc - 1), np.arange(nc - 1)] += 1. / self.segment_penalty
        self._schur = sla.lu_factor(S)
        self.preconditioner_seconds = time.perf_counter() - t0

    def precondition(self, y):
        import scipy.linalg as sla
        n2 = 2 * self.N
        x0 = self.box_inverse(y[:n2])
        rhs = self.K @ x0
        rhs[-1] -= y[-1]
        lam = sla.lu_solve(self._schur, rhs)
        return np.concatenate([x0 - self.box_inverse(np.asarray(self.K.T @ lam).ravel()), lam[-1:]])

    def solve(self, rtol=1.e-12, restart=400, maxiter=4000):
        """Matrix-free GMRES on the bordered enriched system, Eq. ``nitsche-system``."""
        from .krylov import gmres as right_gmres
        if not hasattr(self, '_schur'):
            self.prepare_preconditioner()
        self.matvecs = 0
        t0 = time.perf_counter()
        y, iterations, _ = right_gmres(self.apply_augmented, self.rhs, self.precondition,
                                       rtol=rtol, restart=restart, maxiter=maxiter)
        seconds = time.perf_counter() - t0
        count = [iterations]
        residual = float(np.linalg.norm(self.apply_augmented(y) - self.rhs)
                         / np.linalg.norm(self.rhs))
        z = y[:2 * self.N]
        _, balance = self.balance(z)
        bd = self.boundary
        mismatch = self.trace_mismatch(z)
        reference = float(np.sqrt(np.sum(bd['weights'] * bd['data']**2)))
        trace_l2 = float(np.sqrt(np.sum(bd['weights'] * mismatch**2)))
        return dict(solution=y, z=z, iterations=count[0],
                    operator_applications=self.matvecs, residual=residual,
                    balance=balance, mean_multiplier=float(y[-1]),
                    weak_trace_error_l2=trace_l2 / reference if reference > 0 else trace_l2,
                    weak_trace_error_max=float(np.max(abs(mismatch))),
                    seconds=seconds, pressure=self.pressure(z))
