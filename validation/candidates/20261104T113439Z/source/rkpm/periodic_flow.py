"""Periodic enriched Darcy operators with the actual implicit NSNI stabilization.

The uniform square lattice has zero VC gradient correction (the periodic
gradient column sums vanish). There is no physical-boundary CWF term. All
interior consistency, adjoint and penalty terms remain. Variable scalar
mobility is multiplied in physical space between convolution applications;
it does not become a constant Fourier multiplier.
"""
from __future__ import annotations

import numpy as np
from scipy.sparse import bmat, csr_matrix, diags
from scipy.sparse.linalg import LinearOperator, cg, spsolve

from .fft import periodic_operator
from .nsni import implicit_gradient


class Stencil:
    """One circular stencil, with independent sparse and Fourier realizations."""

    def __init__(self, n, offsets, values):
        self.n = n
        self.offsets = np.asarray(offsets, dtype=int)
        self.values = np.asarray(values, dtype=float)
        kernel = np.zeros((n, n))
        np.add.at(kernel, tuple((-self.offsets % n).T), self.values)
        self.symbol = np.fft.fftn(kernel)
        self._matrix = None

    def matrix(self):
        if self._matrix is None:
            grid = np.indices((self.n, self.n)).reshape(2, -1).T
            rows = np.arange(self.n**2)
            cols = (grid[:, None, :] + self.offsets[None, :, :]) % self.n
            cols = cols[:, :, 0] * self.n + cols[:, :, 1]
            self._matrix = csr_matrix(
                (np.broadcast_to(self.values, cols.shape).ravel(),
                 (np.repeat(rows, len(self.values)), cols.ravel())),
                shape=(self.n**2, self.n**2))
            self._matrix.eliminate_zeros()
        return self._matrix

    def apply(self, x, backend="fft", transpose=False):
        x = np.asarray(x).reshape(self.n, self.n)
        if backend == "fft":
            symbol = self.symbol.conj() if transpose else self.symbol
            return np.fft.ifftn(symbol * np.fft.fftn(x)).real
        if backend == "direct":
            matrix = self.matrix().T if transpose else self.matrix()
            return (matrix @ x.ravel()).reshape(x.shape)
        raise ValueError("backend must be fft or direct")


class PeriodicDarcy:
    """Unit-square periodic VC-NSNI/P0 extension, scalar positive mobility.

    Unknowns are smooth coefficients c and cell corrections o. Both means are
    fixed to zero: one removes representation freedom, the other fixes the
    physical pressure level. Source must have zero mean on a periodic domain.
    The cell second moments are exactly h**4/12 in both directions.
    """

    def __init__(self, n, support=2.5, penalty=20.):
        if not np.isfinite(penalty) or penalty <= 0:
            raise ValueError("penalty must be positive")
        self.n, self.h, self.penalty = n, 1. / n, penalty
        self.support = support
        self.volume = self.h**2
        op = periodic_operator(n, support / n, dim=2)
        offsets = op['offsets']
        self.S = Stencil(n, offsets, op['values'])
        self.G = [Stencil(n, offsets, periodic_operator(
            n, support / n, dim=2, derivative=q)['values']) for q in range(2)]
        _, implicit_h = implicit_gradient(
            np.zeros((1, 2)), offsets * self.h,
            np.full(len(offsets), self.volume), support / n)
        self.H = [[Stencil(n, offsets, implicit_h[t][q].toarray()[0])
                   for q in range(2)] for t in range(2)]
        self.J = [Stencil(n, [[0, 0], np.eye(2, dtype=int)[q]], [1., -1.])
                  for q in range(2)]
        self.B = [Stencil(n, [[0, 0], np.eye(2, dtype=int)[q]], [.5, .5])
                  for q in range(2)]

    def mobility(self, k):
        k = np.broadcast_to(np.asarray(k, dtype=float), (self.n, self.n))
        if not np.all(np.isfinite(k)) or np.any(k <= 0):
            raise ValueError("mobility must be finite and positive")
        return k

    def apply(self, z, k=1., backend="fft"):
        k = self.mobility(k)
        c, o = np.asarray(z).reshape(2, self.n, self.n)
        rc, ro = np.zeros_like(c), np.zeros_like(o)
        for q in range(2):
            grad = self.G[q].apply(c, backend)
            jump = self.J[q].apply(o, backend)
            avg_flux = self.B[q].apply(k * grad, backend)
            tau = self.penalty / self.h * self.B[q].apply(k, backend)
            rc += self.volume * self.G[q].apply(k * grad, backend, True)
            rc -= self.h * self.G[q].apply(
                k * self.B[q].apply(jump, backend, True), backend, True)
            ro += self.h * self.J[q].apply(-avg_flux + tau * jump, backend, True)
            for t in range(2):
                curvature = self.H[t][q].apply(c, backend)
                rc += self.h**4 / 12 * self.H[t][q].apply(k * curvature, backend, True)
        return np.stack([rc, ro]).ravel()

    def assemble(self, k=1.):
        """Explicit sparse block assembly, used as an independent reference."""
        k = self.mobility(k)
        weight = diags(k.ravel())
        cc = csr_matrix((self.n**2, self.n**2))
        co, oo = cc.copy(), cc.copy()
        for q in range(2):
            g, j, b = self.G[q].matrix(), self.J[q].matrix(), self.B[q].matrix()
            cc += self.volume * g.T @ weight @ g
            co -= self.h * g.T @ weight @ b.T @ j
            tau = self.penalty / self.h * (b @ k.ravel())
            oo += self.h * j.T @ diags(tau) @ j
            for t in range(2):
                hs = self.H[t][q].matrix()
                cc += self.h**4 / 12 * hs.T @ weight @ hs
        return bmat([[cc, co], [co.T, oo]], format='csr')

    def fluxes(self, z, k=1., backend="fft"):
        """Integrated outward flux on each cell's positive coordinate faces."""
        k = self.mobility(k)
        c, o = np.asarray(z).reshape(2, self.n, self.n)
        return np.stack([
            self.h * (-self.B[q].apply(k * self.G[q].apply(c, backend), backend)
            + self.penalty / self.h * self.B[q].apply(k, backend)
            * self.J[q].apply(o, backend)) for q in range(2)])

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

    def solve(self, source, k=1., backend="fft", rtol=1.e-10, maxiter=5000):
        source = np.broadcast_to(np.asarray(source, dtype=float), (self.n, self.n))
        if abs(source.mean()) > 1.e-12 * max(1., np.max(abs(source))):
            raise ValueError("periodic source must have zero mean")
        rhs = self.volume * np.stack([self.S.apply(source, backend, True), source]).ravel()
        rhs = self.project(rhs)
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

    def constant_inverse(self, rhs, mobility=1.):
        """Exact constant-mobility block inverse; variable-mobility preconditioner."""
        if not hasattr(self, '_inverse_symbols'):
            cc = np.zeros((self.n, self.n))
            co = np.zeros_like(cc, dtype=complex)
            oo = np.zeros_like(cc)
            for q in range(2):
                g, j, b = self.G[q].symbol, self.J[q].symbol, self.B[q].symbol
                cc += self.volume * abs(g)**2
                co -= self.h * g.conj() * b.conj() * j
                oo += self.penalty * abs(j)**2
                for t in range(2):
                    cc += self.h**4 / 12 * abs(self.H[t][q].symbol)**2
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

    def solve_sparse(self, source, k=1.):
        """Serial sparse LU with sparse datum elimination and mean-zero output."""
        source = np.broadcast_to(np.asarray(source, dtype=float), (self.n, self.n))
        if abs(source.mean()) > 1.e-12 * max(1., np.max(abs(source))):
            raise ValueError('periodic source must have zero mean')
        matrix = self.assemble(k)
        size = self.n**2
        # Pin one coefficient in each constant nullspace, solve the principal
        # submatrix, then restore the same mean-zero convention as the FFT path.
        # Compatibility supplies the two omitted equations. This avoids dense
        # multiplier columns and their unnecessary sparse-factorization fill.
        keep = np.ones(2 * size, dtype=bool)
        keep[[0, size]] = False
        reduced = matrix[keep][:, keep].tocsc()
        rhs = self.volume * np.stack([self.S.apply(source, 'direct', True), source]).ravel()
        solution = np.zeros(2 * size)
        solution[keep] = spsolve(reduced, rhs[keep])
        solution = self.project(solution)
        return dict(solution=solution, iterations=1,
            residual=float(np.linalg.norm(matrix @ solution - rhs)
                           / max(np.linalg.norm(rhs), np.finfo(float).tiny)),
            balance_max=float(np.max(abs(self.balance(solution, source, k, 'direct')))))

    def pressure(self, z, backend="fft"):
        c, o = np.asarray(z).reshape(2, self.n, self.n)
        return self.S.apply(c, backend) + o
