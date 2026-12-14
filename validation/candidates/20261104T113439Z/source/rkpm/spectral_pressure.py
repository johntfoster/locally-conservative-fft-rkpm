"""Batched FFT pressure assembly/application on NumPy or optional CuPy arrays.

The stored Fourier symbols assemble the fixed RK and stabilization operators.
Heterogeneous mobility is applied in physical space. Krylov and relaxation
vectors stay on the selected device. Host scalar convergence checks synchronize;
no vector is copied to the host during a solve. GPU execution requires separate
hardware verification, not merely passing the NumPy tests of this backend.
"""
from __future__ import annotations

import numpy as np


class SpectralPressure:
    def __init__(self, host_operator, device='cpu'):
        if device == 'cpu':
            xp = np
        elif device == 'cuda':
            import cupy as xp
            if xp.cuda.runtime.getDeviceCount() < 1:
                raise RuntimeError('no CUDA device available')
        else:
            raise ValueError('device must be cpu or cuda')
        self.xp, self.device = xp, device
        self.n, self.h = host_operator.n, host_operator.h
        self.volume, self.penalty = host_operator.volume, host_operator.penalty
        self.g = xp.asarray(np.stack([s.symbol for s in host_operator.G]))
        self.hs = xp.asarray(np.array([[s.symbol for s in row] for row in host_operator.H]))
        self.s = xp.asarray(host_operator.S.symbol)
        host_operator.constant_inverse(np.zeros(2 * self.n**2))
        self.inverse = tuple(xp.asarray(v) for v in host_operator._inverse_symbols)

    def fft(self, a):
        return self.xp.fft.fftn(a, axes=(-2, -1))

    def ifft(self, a):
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

    def apply(self, z, k):
        xp = self.xp
        c, o = z.reshape(2, self.n, self.n)
        ch = self.fft(c)
        gradient = self.ifft(self.g * ch)
        curvature = self.ifft(self.hs * ch)
        rc = self.volume * xp.sum(self.g.conj() * self.fft(k * gradient), axis=0)
        rc += self.h**4 / 12 * xp.sum(self.hs.conj() * self.fft(k * curvature), axis=(0, 1))
        ro = xp.zeros_like(o)
        adjoint_load = []
        for q in range(2):
            jump = o - xp.roll(o, -1, axis=q)
            kg = k * gradient[q]
            average = .5 * (kg + xp.roll(kg, -1, axis=q))
            tau = self.penalty / self.h * .5 * (k + xp.roll(k, -1, axis=q))
            flux = self.h * (-average + tau * jump)
            ro += flux - xp.roll(flux, 1, axis=q)
            adjoint_load.append(k * .5 * (jump + xp.roll(jump, 1, axis=q)))
        rc -= self.h * xp.sum(self.g.conj() * self.fft(xp.stack(adjoint_load)), axis=0)
        return xp.stack([self.ifft(rc), ro])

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
        rhs = self.project(self.volume * xp.stack([self.ifft(self.s.conj() * self.fft(source)), source]))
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

    def fluxes(self, z, mobility=1.):
        xp = self.xp
        k = xp.broadcast_to(xp.asarray(mobility), (self.n, self.n))
        c, o = z.reshape(2, self.n, self.n)
        gradient = self.ifft(self.g * self.fft(c))
        faces = []
        for q in range(2):
            kg = k * gradient[q]
            tau = self.penalty / self.h * .5 * (k + xp.roll(k, -1, axis=q))
            faces.append(self.h * (-.5 * (kg + xp.roll(kg, -1, axis=q))
                         + tau * (o - xp.roll(o, -1, axis=q))))
        return xp.stack(faces)

    def synchronize(self):
        if self.device == 'cuda':
            self.xp.cuda.get_current_stream().synchronize()
