"""Batched FC-RKPM pressure operator on NumPy or optional CuPy arrays.

This is the array-backend implementation of :class:`rkpm.periodic_flow.PeriodicDarcy`
in the fast-convolving form of Jafarzadeh and Hillman (arXiv:2403.19854):

* one forward FFT of ``V p`` and one batched inverse FFT of the ``s (d + 1)``
  kernel products give the convolved fields ``K_p * (V p)`` and
  ``grad K_p * (V p)``;
* pointwise corrections ``b`` and ``grad b`` combine them into the direct
  gradient and the NSNI implicit-gradient derivative (JH(63), extended);
* mobility multiplies in physical space;
* the transposed operators are grouped by kernel, transformed once in a batch,
  multiplied by conjugate kernel transforms and inverted once (JH(57), (91)).

Krylov and relaxation vectors stay on the selected device. Host scalar
convergence checks synchronize; no vector is copied to the host during a
solve. A GPU result needs execution on GPU hardware; passing NumPy tests of this
backend does not verify device execution.
"""
from __future__ import annotations

import numpy as np
from scipy import fft as spfft


class SpectralPressure:
    def __init__(self, host_operator, device='cpu'):
        if device == 'cpu':
            xp = np
        elif device == 'cuda':
            import cupy as xp
            if xp.cuda.runtime.getDeviceCount() < 1:
                raise RuntimeError('no CUDA/HIP device available')
        else:
            raise ValueError('device must be cpu or cuda')
        self.xp, self.device = xp, device
        self.n, self.h = host_operator.n, host_operator.h
        self.volume, self.penalty = host_operator.volume, host_operator.penalty
        self.moment = host_operator.moment
        lat = host_operator.lattice
        self.s_terms = lat.s
        self.kernel = xp.asarray(lat.kernel_hat)                       # (s, n, n)
        self.kernel_grad = xp.asarray(lat.kernel_grad_hat)             # (s, 2, n, n)
        self.b = xp.asarray(lat.correction)                            # (s, 3, n, n)
        self.db = xp.asarray(lat.correction_grad)                      # (s, 3, 2, n, n)
        host_operator.constant_inverse(np.zeros(2 * self.n**2))
        self.inverse = tuple(xp.asarray(v) for v in host_operator._inverse_symbols)

    def fft(self, a):
        if self.device == 'cpu':
            return spfft.fftn(a, axes=(-2, -1), workers=1)
        return self.xp.fft.fftn(a, axes=(-2, -1))

    def ifft(self, a):
        if self.device == 'cpu':
            return spfft.ifftn(a, axes=(-2, -1), workers=1).real
        return self.xp.fft.ifftn(a, axes=(-2, -1)).real

    def project(self, z):
        z = z.reshape(2, self.n, self.n)
        return z - z.mean(axis=(-2, -1), keepdims=True)

    def inverse_apply(self, rhs, kmean):
        rc, ro = self.fft(rhs)
        cc, co, oo = self.inverse
        out = self.xp.stack([cc * rc + co * ro, co.conj() * rc + oo * ro]) / kmean
        out[:, 0, 0] = 0.
        return self.ifft(out)

    # ------------------------------------------------------- FC operators
    def convolved(self, p):
        xp = self.xp
        ph = self.fft(self.volume * p)
        s = self.s_terms
        stacked = xp.concatenate([self.kernel * ph, (self.kernel_grad * ph).reshape(2 * s, self.n, self.n)])
        fields = self.ifft(stacked)
        return fields[:s], fields[s:].reshape(s, 2, self.n, self.n)

    # Pointwise combinations use explicit sums over the s basis terms and d
    # directions (both small); they are cheaper than einsum on large lattices.
    def _gradient(self, C, dC):
        s = self.s_terms
        return self.xp.stack([sum(self.db[p, 0, r] * C[p] + self.b[p, 0] * dC[p, r] for p in range(s))
                              for r in range(2)])

    def _hessian(self, C, dC):
        s = self.s_terms
        return self.xp.stack([self.xp.stack([
            sum(self.db[p, 1 + t, r] * C[p] + self.b[p, 1 + t] * dC[p, r] for p in range(s))
            for r in range(2)]) for t in range(2)])

    def gradient(self, p):
        C, dC = self.convolved(p)
        return self._gradient(C, dC)

    def gradient_and_hessian(self, p):
        C, dC = self.convolved(p)
        return self._gradient(C, dC), self._hessian(C, dC)

    def value(self, p):
        C, _ = self.convolved(p)
        return sum(self.b[q, 0] * C[q] for q in range(self.s_terms))

    def adjoint(self, gradient, hessian):
        xp = self.xp
        s = self.s_terms
        A, B = [], []
        for p in range(s):
            A.append(sum(self.db[p, 0, r] * gradient[r] for r in range(2))
                     + sum(self.db[p, 1 + t, r] * hessian[t, r] for t in range(2) for r in range(2)))
            for r in range(2):
                B.append(self.b[p, 0] * gradient[r]
                         + sum(self.b[p, 1 + t] * hessian[t, r] for t in range(2)))
        transformed = self.fft(xp.stack(A + B))
        total = (xp.sum(transformed[:s] * self.kernel.conj(), axis=0)
                 + xp.sum(transformed[s:].reshape(s, 2, self.n, self.n)
                          * self.kernel_grad.conj(), axis=(0, 1)))
        return self.volume * self.ifft(total)

    def apply(self, z, k):
        xp = self.xp
        p, c = z.reshape(2, self.n, self.n)
        grad, hess = self.gradient_and_hessian(p)
        test, rc = [], xp.zeros_like(c)
        for q in range(2):
            jump = c - xp.roll(c, -1, axis=q)
            kg = k * grad[q]
            average = .5 * (kg + xp.roll(kg, -1, axis=q))
            tau = self.penalty / self.h * .5 * (k + xp.roll(k, -1, axis=q))
            flux = self.h * (-average + tau * jump)
            rc += flux - xp.roll(flux, 1, axis=q)
            test.append(self.volume * kg - self.h * k * .5 * (jump + xp.roll(jump, 1, axis=q)))
        rp = self.adjoint(xp.stack(test), self.moment * k * hess)
        return xp.stack([rp, rc])

    def solve(self, source, mobility=1., method='cg', rtol=1.e-10,
              maxiter=10000, initial=None):
        xp = self.xp
        k = xp.broadcast_to(xp.asarray(mobility, dtype=float), (self.n, self.n))
        source = xp.broadcast_to(xp.asarray(source, dtype=float), k.shape)
        if not bool(xp.all(xp.isfinite(k))) or float(k.min()) <= 0:
            raise ValueError('mobility must be finite and positive')
        if abs(float(source.mean())) > 1.e-12 * max(1., float(xp.max(abs(source)))):
            raise ValueError('periodic source must have zero mean')
        if method not in ('cg', 'relaxation'):
            raise ValueError('method must be cg or relaxation')
        load = self.adjoint_value(self.volume * source)
        rhs = self.project(xp.stack([load, self.volume * source]))
        z = xp.zeros_like(rhs) if initial is None else self.project(xp.asarray(initial).copy())
        norm = float(xp.linalg.norm(rhs))
        if norm == 0:
            return dict(solution=xp.zeros_like(rhs), iterations=0, residual=0.)
        kmean = k.mean()
        # Fixed damped preconditioned Richardson, interpreted as pressure
        # pseudo-time relaxation; never a physical compressibility term.
        damping = .8 * kmean / k.max()
        r = rhs - self.project(self.apply(z, k))
        pre = self.inverse_apply(r, kmean)
        direction = pre.copy()
        rho = xp.sum(r * pre)
        for iteration in range(maxiter + 1):
            residual = float(xp.linalg.norm(r)) / norm
            if residual <= rtol:
                # The true residual, rather than a recursive residual, accepts.
                r = rhs - self.project(self.apply(z, k))
                residual = float(xp.linalg.norm(r)) / norm
                if residual <= rtol:
                    return dict(solution=self.project(z), iterations=iteration, residual=residual)
                pre = self.inverse_apply(r, kmean)
                direction, rho = pre.copy(), xp.sum(r * pre)
            if iteration == maxiter:
                break
            if method == 'relaxation':
                z = self.project(z + damping * self.inverse_apply(r, kmean))
                r = rhs - self.project(self.apply(z, k))
            else:
                action = self.project(self.apply(direction, k))
                denominator = xp.sum(direction * action)
                if float(denominator) <= 0:
                    raise RuntimeError('CG detected nonpositive curvature')
                alpha = rho / denominator
                z += alpha * direction
                r -= alpha * action
                pre = self.inverse_apply(r, kmean)
                rho_next = xp.sum(r * pre)
                direction = pre + rho_next / rho * direction
                rho = rho_next
        raise RuntimeError(f'{method} failed: iterations={maxiter}, residual={residual}')

    def adjoint_value(self, w):
        """``sum_I Psi_J(x_I) w_I`` (JH(60)); ``w`` carries the quadrature weight."""
        xp = self.xp
        transformed = self.fft(self.b[:, 0] * w)
        return self.volume * self.ifft(xp.sum(transformed * self.kernel.conj(), axis=0))

    def fluxes(self, z, mobility=1.):
        xp = self.xp
        k = xp.broadcast_to(xp.asarray(mobility), (self.n, self.n))
        p, c = z.reshape(2, self.n, self.n)
        gradient = self.gradient(p)
        faces = []
        for q in range(2):
            kg = k * gradient[q]
            tau = self.penalty / self.h * .5 * (k + xp.roll(k, -1, axis=q))
            faces.append(self.h * (-.5 * (kg + xp.roll(kg, -1, axis=q))
                         + tau * (c - xp.roll(c, -1, axis=q))))
        return xp.stack(faces)

    def pressure(self, z):
        p, c = z.reshape(2, self.n, self.n)
        return self.value(p) + c

    def synchronize(self):
        if self.device == 'cuda':
            self.xp.cuda.get_current_stream().synchronize()
