"""Fast-convolving RK operators in the form of Jafarzadeh and Hillman (2024).

This module implements the convolution form of the reproducing-kernel (RK)
approximation used by the fast-convolving RKPM (FC-RKPM) of Jafarzadeh and
Hillman, arXiv:2403.19854, Sections 4-5. The paper's equations are cited as
``JH(n)``. Manuscript equations are cited by label in ``paper/sections/fc_rkpm.tex``.

A uniform lattice fills a periodic box. The physical domain is marked by a
characteristic function ``chi`` (JH(40)); a fully periodic problem is the
special case ``chi = 1`` (JH remark after (63)). Every RK shape function is
written as a pointwise correction multiplying a fixed, translation-invariant
kernel,

    Psi_J(x_I) = chi_I chi_J V_J  sum_p b_p(x_I)  K_p(x_I - x_J),
    K_p(r)     = P_p(r) phi_a(r),

which is JH(41) with the particle volume ``V_J`` kept inside the moment sum, as
in :mod:`rkpm.kernel`. The kernels ``K_p`` and their first derivatives do not
depend on the particle, so every sum over ``J`` is a circular convolution and is
evaluated with FFTs (JH(34)). The corrections ``b`` vary from particle to
particle near a boundary; they are computed once from moment matrices that are
themselves convolutions (JH(49), (80)).

Four families of nodal operators share one set of convolved fields:

* interpolation ``u_I = sum_J Psi_J(x_I) d_J`` (JH(63));
* the directly differentiated gradient ``grad Psi_J(x_I)``, which needs the
  gradient of ``b`` through ``grad b = -M^{-1} (grad M) b``; ``grad M`` is a
  convolution of the derivative kernels;
* the implicit gradient ``U_J`` of Hillman and Chen (2016), which replaces
  ``P(0)`` by ``-grad P(0)`` (JH(15)-(16), (46)-(47));
* the spatial derivative ``H_J = grad U_J`` used by naturally stabilized nodal
  integration (NSNI). JH leaves the convolution form of stabilized integration
  to future work; this module supplies it in the same structure.

One forward FFT of ``chi V d`` and ``s (d + 1)`` inverse FFTs (``s`` basis
terms in ``d`` dimensions) produce every field needed by these four operators.
Their adjoints follow JH(57): multiply pointwise, transform, multiply by the
complex conjugate kernel transform, and sum over basis terms before one
inverse FFT.
"""
from __future__ import annotations

import itertools

import numpy as np
from scipy import fft as spfft

from .kernel import basis, basis_grad
from .window import cubic_spline, cubic_spline_grad

#: Relative tolerance that places lattice offsets on the support boundary inside.
SUPPORT_TOLERANCE = 1.0e-12


def wrapped_offsets(shape):
    """Integer lattice offsets wrapped to ``[-N/2, N/2)`` in each direction."""
    axes = [np.where(np.arange(n) < (n + 1) // 2, np.arange(n), np.arange(n) - n)
            for n in shape]
    grids = np.meshgrid(*axes, indexing="ij")
    return np.stack(grids, axis=-1)


class FCLattice:
    """Uniform periodic box carrying an embedded domain and its RK kernels.

    Parameters
    ----------
    shape : tuple of int
        Lattice points per direction in the periodic box.
    h : float
        Lattice spacing, equal in every direction.
    radius : float
        Window radius ``a``.
    chi : array_like, optional
        Characteristic function of the physical domain on the lattice
        (JH(40)); defaults to one everywhere (periodic problem).
    volume : array_like or float, optional
        Nodal integration weights; defaults to ``h**d`` inside the domain.
    origin : array_like, optional
        Coordinates of lattice point zero.
    workers : int
        Threads passed to :mod:`scipy.fft`. Timing studies use one.
    """

    def __init__(self, shape, h, radius, chi=None, volume=None, origin=None,
                 workers=1):
        self.shape = tuple(int(n) for n in shape)
        self.dim = len(self.shape)
        if self.dim not in (1, 2):
            raise ValueError("FC-RKPM lattice supports one or two dimensions")
        self.h, self.radius, self.workers = float(h), float(radius), int(workers)
        if not 0 < self.radius < 0.5 * self.h * min(self.shape):
            raise ValueError("support radius must be positive and below half the box")
        self.chi = (np.ones(self.shape) if chi is None
                    else np.asarray(chi, dtype=float).reshape(self.shape))
        if not np.all((self.chi == 0) | (self.chi == 1)):
            raise ValueError("chi must be a 0/1 characteristic function")
        if volume is None:
            volume = self.h**self.dim
        self.volume = np.broadcast_to(np.asarray(volume, dtype=float),
                                      self.shape) * self.chi
        self.origin = (np.zeros(self.dim) if origin is None
                       else np.asarray(origin, dtype=float))
        index = np.indices(self.shape).reshape(self.dim, -1).T
        self.points = (self.origin + self.h * index).reshape(self.shape + (self.dim,))
        self._build_kernels()
        self._build_corrections()

    # ------------------------------------------------------------------ FFTs
    def fft(self, a):
        return spfft.fftn(a, axes=tuple(range(-self.dim, 0)), workers=self.workers)

    def ifft(self, a):
        return spfft.ifftn(a, axes=tuple(range(-self.dim, 0)),
                           workers=self.workers).real

    # --------------------------------------------------------------- kernels
    def _build_kernels(self):
        """Adjusted kernel arrays on the box (JH(68), (77)-(79))."""
        d = self.dim
        offsets = wrapped_offsets(self.shape)
        r = self.h * offsets                       # x_I - x_J for kernel index I-J
        dist = np.linalg.norm(r, axis=-1)
        z = dist / self.radius
        phi = cubic_spline(z)
        with np.errstate(invalid="ignore", divide="ignore"):
            unit = np.where(dist[..., None] > 0, r / np.maximum(dist, 1e-300)[..., None], 0.)
        dphi = cubic_spline_grad(z, self.radius)[..., None] * unit
        P = basis(r)                               # (..., s)
        dP = basis_grad(1, d)                      # (s, d)
        self.s = P.shape[-1]
        # K_p = P_p phi and its gradient; values only inside the support.
        K = P * phi[..., None]
        dK = dP[None, :, :] * phi[..., None, None] + P[..., :, None] * dphi[..., None, :]
        self.support_indicator = (z <= 1.0 + SUPPORT_TOLERANCE).astype(float)
        self.kernel = np.moveaxis(K, -1, 0)                       # (s, *shape)
        self.kernel_grad = np.moveaxis(dK, (-2, -1), (0, 1))      # (s, d, *shape)
        # Moment kernels P_p P_q phi and their gradients (JH(49)).
        PP = P[..., :, None] * P[..., None, :]
        dPP = (dP[None, :, None, :] * P[..., None, :, None]
               + P[..., :, None, None] * dP[None, None, :, :])
        dPP = dPP * phi[..., None, None, None] + PP[..., None] * dphi[..., None, None, :]
        self.moment_kernel = np.moveaxis(PP * phi[..., None, None], (-2, -1), (0, 1))
        self.moment_kernel_grad = np.moveaxis(dPP, (-3, -2, -1), (0, 1, 2))
        axes = tuple(range(-d, 0))
        self.kernel_hat = spfft.fftn(self.kernel, axes=axes)
        self.kernel_grad_hat = spfft.fftn(self.kernel_grad, axes=axes)
        self.support_hat = spfft.fftn(self.support_indicator, axes=axes)

    def _build_corrections(self):
        """Moment matrices by convolution and the pointwise corrections.

        ``M(x_I) = (1 - chi_I) I + chi_I [K^{pq} * (chi V)]_I`` (JH(80)) and
        ``grad M`` from the derivative kernels. The rows of ``M^{-1}`` supply
        the interpolation correction ``b0`` (JH(83)) and the implicit-gradient
        corrections ``bq = -M^{-1} e_{q+1}`` (JH(84)-(85)). Their gradients use
        ``grad b = -M^{-1} (grad M) b``.
        """
        d, s = self.dim, self.s
        axes = tuple(range(-d, 0))
        vhat = self.fft(self.volume)
        M = self.ifft(spfft.fftn(self.moment_kernel, axes=axes) * vhat)
        dM = self.ifft(spfft.fftn(self.moment_kernel_grad, axes=axes) * vhat)
        chi = self.chi
        eye = np.eye(s).reshape((s, s) + (1,) * d)
        M = chi * M + (1 - chi) * eye
        dM = chi * dM
        # Batched inverse at every lattice point (JH Algorithm 1).
        Mp = np.moveaxis(M.reshape(s, s, -1), -1, 0)
        dMp = np.moveaxis(dM.reshape(s, s, d, -1), -1, 0)
        cond = np.linalg.cond(Mp)
        if np.any(cond[chi.ravel() > 0] > 1.0e12):
            raise ValueError("ill-conditioned moment matrix: support radius too small")
        Minv = np.linalg.inv(Mp)
        # Right-hand sides: P(0) = e_0 for interpolation; -e_{q+1} for implicit gradients.
        rhs = np.zeros((s, d + 1))
        rhs[0, 0] = 1.0
        for q in range(d):
            rhs[q + 1, q + 1] = -1.0
        b = Minv @ rhs                                            # (n, s, d+1)
        db = -np.einsum("nkl,nljr,njc->nkcr", Minv, dMp, b)        # (n, s, d+1, d)
        n = Mp.shape[0]
        mask = chi.reshape(n, 1, 1)
        self.moment = M
        self.correction = np.moveaxis(b * mask, 0, -1).reshape((s, d + 1) + self.shape)
        self.correction_grad = np.moveaxis(db * mask[..., None], 0, -1).reshape(
            (s, d + 1, d) + self.shape)

    # ---------------------------------------------------------- convolutions
    def convolved(self, coefficients):
        """Fields ``(K_p * chi V d)`` and ``(grad K_p * chi V d)`` (JH(63)).

        One forward and ``s (d + 1)`` inverse FFTs. Returns arrays with shapes
        ``(s, *shape)`` and ``(s, d, *shape)``.
        """
        dhat = self.fft(self.volume * np.asarray(coefficients).reshape(self.shape))
        return self.ifft(self.kernel_hat * dhat), self.ifft(self.kernel_grad_hat * dhat)

    def evaluate(self, coefficients, which=("value", "gradient", "implicit", "hessian")):
        """Apply the requested nodal RK operators to one coefficient field.

        ``value``    ``sum_J Psi_J(x_I) d_J``;
        ``gradient`` ``sum_J grad Psi_J(x_I) d_J`` (direct derivative), shape ``(d, ...)``;
        ``implicit`` ``sum_J U_J(x_I) d_J``, shape ``(d, ...)``;
        ``hessian``  ``sum_J H_J(x_I) d_J`` with ``[t, r]`` = ``d_r U^(t)``,
        shape ``(d, d, ...)``.
        """
        C, dC = self.convolved(coefficients)
        b, db = self.correction, self.correction_grad
        s, d, chi = self.s, self.dim, self.chi
        out = {}
        # Explicit sums over the s basis terms; s and d are small.
        if "value" in which:
            out["value"] = chi * sum(b[p, 0] * C[p] for p in range(s))
        if "gradient" in which:
            out["gradient"] = chi * np.stack([
                sum(db[p, 0, r] * C[p] + b[p, 0] * dC[p, r] for p in range(s))
                for r in range(d)])
        if "implicit" in which:
            out["implicit"] = chi * np.stack([
                sum(b[p, 1 + t] * C[p] for p in range(s)) for t in range(d)])
        if "hessian" in which:
            out["hessian"] = chi * np.stack([np.stack([
                sum(db[p, 1 + t, r] * C[p] + b[p, 1 + t] * dC[p, r] for p in range(s))
                for r in range(d)]) for t in range(d)])
        return out

    def adjoint(self, value=None, gradient=None, implicit=None, hessian=None):
        """Sum of transposed operators applied to nodal fields (JH(57), (60)).

        Computes ``sum_I Psi_J(x_I) w_I + sum_I grad Psi_J(x_I) . g_I + ...``
        for each ``J``. Pointwise products with the corrections are grouped by
        kernel, transformed once per kernel, multiplied by the conjugate kernel
        transform (the reflected kernel of JH(55)), summed, and inverted once.
        """
        d, s = self.dim, self.s
        b, db = self.correction, self.correction_grad
        A = np.zeros((s,) + self.shape)          # multiplies K_p
        B = np.zeros((s, d) + self.shape)        # multiplies grad K_p
        chi = self.chi
        g = None if gradient is None else chi * np.asarray(gradient)
        H = None if hessian is None else chi * np.asarray(hessian)
        u = None if implicit is None else chi * np.asarray(implicit)
        for p in range(s):
            if value is not None:
                A[p] += b[p, 0] * (chi * value)
            if g is not None:
                for r in range(d):
                    A[p] += db[p, 0, r] * g[r]
                    B[p, r] += b[p, 0] * g[r]
            if u is not None:
                for t in range(d):
                    A[p] += b[p, 1 + t] * u[t]
            if H is not None:
                for t in range(d):
                    for r in range(d):
                        A[p] += db[p, 1 + t, r] * H[t, r]
                        B[p, r] += b[p, 1 + t] * H[t, r]
        total = (np.sum(self.fft(A) * self.kernel_hat.conj(), axis=0)
                 + np.sum(self.fft(B) * self.kernel_grad_hat.conj(), axis=(0, 1)))
        return self.volume * self.ifft(total)

    def support_sum(self, field, transpose=False):
        """``sum_J Delta_IJ w_J`` with the support indicator of Eq. nsni-support."""
        hat = self.support_hat.conj() if transpose else self.support_hat
        return self.ifft(hat * self.fft(np.asarray(field).reshape(self.shape)))

    # ------------------------------------------------------ dense references
    def dense_operators(self):
        """Dense nodal operator matrices from the FC route (tests only).

        Column ``J`` is the response to a unit coefficient at ``J``. Used to
        compare entrywise with :mod:`rkpm.kernel` and :mod:`rkpm.nsni`.
        """
        n = int(np.prod(self.shape))
        if n > 4096:
            raise ValueError("dense reference limited to small lattices")
        d = self.dim
        S = np.zeros((n, n))
        G = np.zeros((d, n, n))
        U = np.zeros((d, n, n))
        H = np.zeros((d, d, n, n))
        for J in range(n):
            e = np.zeros(n)
            e[J] = 1.0
            out = self.evaluate(e)
            S[:, J] = out["value"].ravel()
            G[:, :, J] = out["gradient"].reshape(d, n)
            U[:, :, J] = out["implicit"].reshape(d, n)
            H[:, :, :, J] = out["hessian"].reshape(d, d, n)
        return dict(S=S, G=G, U=U, H=H)


def embedded_unit_box(n, radius_factor, dim=2, fast_length=True):
    """Unit interval/square of ``n`` cell-centred particles in a periodic box.

    The box is extended on the positive side by at least ``floor(a/h) + 1``
    lattice spacings (JH(64)-(66)), so no support wraps across the gap, and
    optionally rounded up to an FFT-efficient length (JH Section 5.1 remark).
    Returns the lattice and the flat indices of the physical particles in the
    same order as :func:`rkpm.cloud.uniform_1d` / ``uniform_2d``.
    """
    h = 1.0 / n
    pad = int(np.floor(radius_factor * (1 + SUPPORT_TOLERANCE))) + 1
    N = n + pad
    if fast_length:
        N = spfft.next_fast_len(N, real=False)
    shape = (N,) * dim
    chi = np.zeros(shape)
    chi[(slice(0, n),) * dim] = 1.0
    lattice = FCLattice(shape, h, radius_factor * h, chi=chi,
                        origin=np.full(dim, 0.5 * h))
    inside = np.ravel_multi_index(
        tuple(np.moveaxis(np.array(list(itertools.product(range(n), repeat=dim))), 1, 0)),
        shape)
    return lattice, inside
