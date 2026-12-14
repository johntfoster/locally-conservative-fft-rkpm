"""Periodic enriched VC-NSNI Darcy operator in fast-convolving form.

The periodic unit square is the ``chi = 1`` case of Jafarzadeh and Hillman's
FC-RKPM (arXiv:2403.19854, remark after Eq. (63)). The ``fft`` backend
evaluates every RK operator through :class:`rkpm.fcrkpm.FCLattice`: pointwise
corrections ``b`` and ``grad b`` multiply convolutions of the fixed kernels
``P_p phi`` and ``grad(P_p phi)``. The ``direct`` backend assembles sparse
matrices from ordinary RK support sums over the particles and their periodic
images (:mod:`rkpm.kernel`, :mod:`rkpm.nsni`). It shares no stencil, kernel or
Fourier data with the ``fft`` backend, so their agreement is an independent
check of the convolution form.

The periodic gradient columns sum to zero, so the VC correction vanishes and
there is no physical-boundary term. All interior consistency, adjoint and
penalty terms remain. Variable scalar mobility multiplies in physical space.
"""
from __future__ import annotations

import numpy as np
from scipy.sparse import bmat, csr_matrix, diags
from scipy.sparse.linalg import LinearOperator, cg, spsolve

from .fcrkpm import FCLattice
from .nsni import implicit_gradient, sparse_shapes


def periodic_direct_operators(n, radius):
    """Sparse RK operators on the periodic ``n x n`` lattice by direct sums.

    Particles sit at ``(i, j) / n``. Each evaluation point sees the particles
    and their eight periodic images; columns are folded back to the original
    particle. Requires ``radius < 1/2`` so a support never meets two images of
    one particle.
    """
    if not 0 < radius < .5:
        raise ValueError("periodic support radius must be below half the period")
    h = 1. / n
    grid = np.indices((n, n)).reshape(2, -1).T * h
    shifts = np.array([[a, b] for a in (-1, 0, 1) for b in (-1, 0, 1)], dtype=float)
    images = (grid[None, :, :] + shifts[:, None, :]).reshape(-1, 2)
    volume = np.full(len(images), h * h)
    fold = csr_matrix((np.ones(len(images)), (np.arange(len(images)), np.tile(np.arange(n * n), 9))),
                      shape=(len(images), n * n))
    S, G = sparse_shapes(grid, images, volume, radius)
    _, H = implicit_gradient(grid, images, volume, radius)
    S = (S @ fold).tocsr()
    G = [(g @ fold).tocsr() for g in G]
    H = [[(H[t][r] @ fold).tocsr() for r in range(2)] for t in range(2)]
    return S, G, H


class PeriodicDarcy:
    """Unit-square periodic enriched VC-NSNI system, scalar positive mobility.

    Unknowns are smooth coefficients ``p`` and cell corrections ``c``. Both
    means are set to zero: one removes the redundant constant, the other fixes
    the physical pressure level. A periodic source must have zero mean. The
    diagonal cell second moments are ``h**4/12``.
    """

    def __init__(self, n, support=2.5, penalty=20., direct=True):
        if not np.isfinite(penalty) or penalty <= 0:
            raise ValueError("penalty must be positive")
        self.n, self.h, self.penalty = n, 1. / n, penalty
        self.support = support
        self.volume = self.h**2
        self.moment = self.h**4 / 12.
        self.lattice = FCLattice((n, n), self.h, support * self.h)
        self._direct = None
        self._symbols = None
        if direct:
            self.direct_operators()

    # ------------------------------------------------------------ helpers
    def direct_operators(self):
        if self._direct is None:
            self._direct = periodic_direct_operators(self.n, self.support * self.h)
        return self._direct

    def mobility(self, k):
        k = np.broadcast_to(np.asarray(k, dtype=float), (self.n, self.n))
        if not np.all(np.isfinite(k)) or np.any(k <= 0):
            raise ValueError("mobility must be finite and positive")
        return k

    @staticmethod
    def _jump(c, q):
        return c - np.roll(c, -1, axis=q)

    @staticmethod
    def _jump_adjoint(w, q):
        return w - np.roll(w, 1, axis=q)

    @staticmethod
    def _average(v, q):
        return .5 * (v + np.roll(v, -1, axis=q))

    @staticmethod
    def _average_adjoint(w, q):
        return .5 * (w + np.roll(w, 1, axis=q))

    def gradient_and_hessian(self, p, backend="fft"):
        p = np.asarray(p).reshape(self.n, self.n)
        if backend == "fft":
            out = self.lattice.evaluate(p, which=("gradient", "hessian"))
            return out["gradient"], out["hessian"]
        if backend == "direct":
            _, G, H = self.direct_operators()
            v = p.ravel()
            return (np.stack([(g @ v).reshape(p.shape) for g in G]),
                    np.stack([[(H[t][r] @ v).reshape(p.shape) for r in range(2)] for t in range(2)]))
        raise ValueError("backend must be fft or direct")

    def gradient(self, p, backend="fft"):
        if backend == "fft":
            return self.lattice.evaluate(np.asarray(p).reshape(self.n, self.n),
                                         which=("gradient",))["gradient"]
        _, G, _ = self.direct_operators()
        v = np.asarray(p).ravel()
        return np.stack([(g @ v).reshape(self.n, self.n) for g in G])

    def adjoint(self, value=None, gradient=None, hessian=None, backend="fft"):
        """Transposed RK operators; ``gradient`` and ``hessian`` exclude weights."""
        if backend == "fft":
            lat = self.lattice
            # FCLattice.adjoint multiplies by the column volume V_J; the
            # quadrature weight of row I is supplied by the caller.
            return lat.adjoint(value=value, gradient=gradient, hessian=hessian)
        S, G, H = self.direct_operators()
        out = np.zeros(self.n * self.n)
        if value is not None:
            out += S.T @ np.asarray(value).ravel()
        if gradient is not None:
            out += sum(G[q].T @ np.asarray(gradient[q]).ravel() for q in range(2))
        if hessian is not None:
            out += sum(H[t][r].T @ np.asarray(hessian[t][r]).ravel()
                       for t in range(2) for r in range(2))
        return out.reshape(self.n, self.n)

    # ------------------------------------------------------------ operator
    def apply(self, z, k=1., backend="fft"):
        """Action of the enriched pressure matrix, Eq. ``fc-periodic-system``."""
        k = self.mobility(k)
        p, c = np.asarray(z).reshape(2, self.n, self.n)
        grad, hess = self.gradient_and_hessian(p, backend)
        jump = [self._jump(c, q) for q in range(2)]
        test_gradient = np.stack([
            self.volume * k * grad[q]
            + k * self._average_adjoint(-self.h * jump[q], q) for q in range(2)])
        rp = self.adjoint(gradient=test_gradient, hessian=self.moment * k * hess,
                          backend=backend)
        rc = sum(self._jump_adjoint(self.h * (-self._average(k * grad[q], q)
                 + self.penalty / self.h * self._average(k, q) * jump[q]), q)
                 for q in range(2))
        return np.stack([rp, rc]).ravel()

    def assemble(self, k=1.):
        """Explicit sparse block assembly from direct RK sums (reference)."""
        k = self.mobility(k)
        n2 = self.n**2
        _, G, H = self.direct_operators()
        weight = diags(k.ravel())
        def shift_matrix(q, sign):
            idx = np.arange(n2).reshape(self.n, self.n)
            cols = np.roll(idx, -sign, axis=q).ravel()
            return csr_matrix((np.ones(n2), (np.arange(n2), cols)), shape=(n2, n2))
        cc = csr_matrix((n2, n2))
        co, oo = cc.copy(), cc.copy()
        identity = diags(np.ones(n2))
        for q in range(2):
            g = G[q]
            j = identity - shift_matrix(q, 1)
            b = .5 * (identity + shift_matrix(q, 1))
            cc += self.volume * g.T @ weight @ g
            co -= self.h * g.T @ weight @ b.T @ j
            tau = self.penalty / self.h * (b @ k.ravel())
            oo += self.h * j.T @ diags(tau) @ j
            for t in range(2):
                hs = H[t][q]
                cc += self.moment * hs.T @ weight @ hs
        return bmat([[cc, co], [co.T, oo]], format='csr')

    def load(self, source, backend="fft"):
        source = np.asarray(source).reshape(self.n, self.n)
        return np.stack([self.adjoint(value=self.volume * source, backend=backend),
                         self.volume * source]).ravel()

    def fluxes(self, z, k=1., backend="fft"):
        """Integrated outward flux on each cell's positive coordinate faces."""
        k = self.mobility(k)
        p, c = np.asarray(z).reshape(2, self.n, self.n)
        grad = self.gradient(p, backend)
        return np.stack([self.h * (-self._average(k * grad[q], q)
                         + self.penalty / self.h * self._average(k, q) * self._jump(c, q))
                         for q in range(2)])

    def balance(self, z, source, k=1., backend="fft"):
        flux = self.fluxes(z, k, backend)
        # Independent face scatter, not the algebraic P0 block application.
        return sum(flux[q] - np.roll(flux[q], 1, axis=q)
                   for q in range(2)) - self.volume * np.asarray(source)

    @staticmethod
    def project(z):
        blocks = np.asarray(z).reshape(2, -1).copy()
        blocks -= blocks.mean(axis=1)[:, None]
        return blocks.ravel()

    # ------------------------------------------------------------ solvers
    def symbols(self):
        """Fourier symbols of the constant-mobility operator (preconditioner).

        With ``chi = 1`` every correction is the same at all particles, so the
        FC operators collapse to single translation-invariant stencils whose
        transforms diagonalize the constant-mobility system. The stencils are
        read off the FC route by applying it to a unit impulse.
        """
        if self._symbols is None:
            e = np.zeros((self.n, self.n))
            e[0, 0] = 1.
            out = self.lattice.evaluate(e)
            fft2 = lambda a: np.fft.fftn(a, axes=(-2, -1))
            g, hs, s = fft2(out["gradient"]), fft2(out["hessian"]), fft2(out["value"])
            jump = [fft2(e - np.roll(e, -1, axis=q)) for q in range(2)]
            avg = [fft2(.5 * (e + np.roll(e, -1, axis=q))) for q in range(2)]
            self._symbols = dict(value=s, gradient=g, hessian=hs, jump=jump, average=avg)
        return self._symbols

    def constant_inverse(self, rhs, mobility=1.):
        """Exact inverse for spatially constant mobility; preconditioner otherwise."""
        if not hasattr(self, '_inverse_symbols'):
            sym = self.symbols()
            cc = np.zeros((self.n, self.n))
            co = np.zeros_like(cc, dtype=complex)
            oo = np.zeros_like(cc)
            for q in range(2):
                g, j, b = sym["gradient"][q], sym["jump"][q], sym["average"][q]
                cc += self.volume * abs(g)**2
                co -= self.h * g.conj() * b.conj() * j
                oo += self.penalty * abs(j)**2
                for t in range(2):
                    cc += self.moment * abs(sym["hessian"][t, q])**2
            determinant = cc * oo - abs(co)**2
            determinant[0, 0] = 1.
            if np.any(determinant <= 0):
                raise ValueError('nonpositive Fourier block: check support and penalty')
            self._inverse_symbols = (oo / determinant, -co / determinant,
                                     cc / determinant)
        icc, ico, ioo = self._inverse_symbols
        rc, ro = np.fft.fftn(np.asarray(rhs).reshape(2, self.n, self.n), axes=(1, 2))
        answer = np.stack([icc * rc + ico * ro, ico.conj() * rc + ioo * ro]) / mobility
        answer[:, 0, 0] = 0.
        return np.fft.ifftn(answer, axes=(1, 2)).real.ravel()

    def solve(self, source, k=1., backend="fft", rtol=1.e-10, maxiter=5000):
        source = np.broadcast_to(np.asarray(source, dtype=float), (self.n, self.n))
        if abs(source.mean()) > 1.e-12 * max(1., np.max(abs(source))):
            raise ValueError("periodic source must have zero mean")
        rhs = self.project(self.load(source, backend))
        count = [0]
        def callback(_):
            count[0] += 1
        operator = LinearOperator((len(rhs), len(rhs)), dtype=float,
            matvec=lambda z: self.project(self.apply(self.project(z), k, backend)))
        preconditioner = LinearOperator(operator.shape, dtype=float,
            matvec=lambda z: self.constant_inverse(z, float(np.mean(k))))
        solution, info = cg(operator, rhs, M=preconditioner,
                            rtol=rtol, atol=0., maxiter=maxiter, callback=callback)
        if info:
            raise RuntimeError(f"pressure CG did not converge: info={info}")
        solution = self.project(solution)
        return dict(solution=solution, iterations=count[0],
            residual=float(np.linalg.norm(self.apply(solution, k, backend) - rhs)
                           / max(np.linalg.norm(rhs), np.finfo(float).tiny)),
            balance_max=float(np.max(abs(self.balance(solution, source, k, backend)))))

    def solve_sparse(self, source, k=1.):
        """Serial sparse LU of the direct assembly, mean-zero output."""
        source = np.broadcast_to(np.asarray(source, dtype=float), (self.n, self.n))
        if abs(source.mean()) > 1.e-12 * max(1., np.max(abs(source))):
            raise ValueError('periodic source must have zero mean')
        matrix = self.assemble(k)
        size = self.n**2
        # Pin one coefficient in each constant null space, solve the principal
        # submatrix, then restore the mean-zero convention of the FFT path.
        # Compatibility supplies the two omitted equations; this avoids dense
        # multiplier columns and their factorization fill.
        keep = np.ones(2 * size, dtype=bool)
        keep[[0, size]] = False
        reduced = matrix[keep][:, keep].tocsc()
        rhs = self.load(source, 'direct')
        solution = np.zeros(2 * size)
        solution[keep] = spsolve(reduced, rhs[keep])
        solution = self.project(solution)
        return dict(solution=solution, iterations=1,
            residual=float(np.linalg.norm(matrix @ solution - rhs)
                           / max(np.linalg.norm(rhs), np.finfo(float).tiny)),
            balance_max=float(np.max(abs(self.balance(solution, source, k, 'direct')))))

    def pressure(self, z, backend="fft"):
        p, c = np.asarray(z).reshape(2, self.n, self.n)
        if backend == "fft":
            return self.lattice.evaluate(p, which=("value",))["value"] + c
        S, _, _ = self.direct_operators()
        return (S @ p.ravel()).reshape(p.shape) + c
