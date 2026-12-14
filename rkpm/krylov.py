"""Right-preconditioned restarted GMRES for matrix-free FC-RKPM systems.

Right preconditioning makes the monitored residual the true residual
``||b - A x|| / ||b||`` of the unpreconditioned system. Orthogonalization is
classical Gram-Schmidt with one reorthogonalization pass (CGS2), applied as
matrix-vector products with the stored basis.
"""
from __future__ import annotations

import numpy as np


def gmres(apply, b, precondition=None, rtol=1.e-12, restart=300, maxiter=4000, x0=None):
    """Solve ``A x = b``; returns ``(x, iterations, history)``.

    ``iterations`` counts Krylov steps (one operator and one preconditioner
    application each). ``history`` holds the estimated relative residuals.
    Raises ``RuntimeError`` if ``rtol`` is not met within ``maxiter`` steps.
    """
    M = precondition if precondition is not None else (lambda v: v)
    b = np.asarray(b, dtype=float)
    norm_b = np.linalg.norm(b)
    if norm_b == 0:
        return np.zeros_like(b), 0, [0.]
    x = np.zeros_like(b) if x0 is None else np.asarray(x0, dtype=float).copy()
    history, total = [], 0
    while total < maxiter:
        r = b - apply(x)
        beta = np.linalg.norm(r)
        history.append(beta / norm_b)
        if beta / norm_b <= rtol:
            return x, total, history
        m = min(restart, maxiter - total)
        V = np.zeros((m + 1, len(b)))
        Z = np.zeros((m, len(b)))
        Hm = np.zeros((m + 1, m))
        V[0] = r / beta
        cs, sn = np.zeros(m), np.zeros(m)
        g = np.zeros(m + 1)
        g[0] = beta
        k_used = 0
        for k in range(m):
            Z[k] = M(V[k])
            w = apply(Z[k])
            h = V[:k + 1] @ w
            w -= h @ V[:k + 1]
            h2 = V[:k + 1] @ w
            w -= h2 @ V[:k + 1]
            h += h2
            Hm[:k + 1, k] = h
            Hm[k + 1, k] = np.linalg.norm(w)
            if Hm[k + 1, k] > 0:
                V[k + 1] = w / Hm[k + 1, k]
            for i in range(k):
                t = cs[i] * Hm[i, k] + sn[i] * Hm[i + 1, k]
                Hm[i + 1, k] = -sn[i] * Hm[i, k] + cs[i] * Hm[i + 1, k]
                Hm[i, k] = t
            denom = np.hypot(Hm[k, k], Hm[k + 1, k])
            cs[k], sn[k] = Hm[k, k] / denom, Hm[k + 1, k] / denom
            Hm[k, k] = denom
            Hm[k + 1, k] = 0.
            g[k + 1] = -sn[k] * g[k]
            g[k] = cs[k] * g[k]
            total += 1
            k_used = k + 1
            history.append(abs(g[k + 1]) / norm_b)
            if history[-1] <= rtol or total >= maxiter:
                break
        y = np.linalg.solve(np.triu(Hm[:k_used, :k_used]), g[:k_used])
        x = x + y @ Z[:k_used]
    r = b - apply(x)
    if np.linalg.norm(r) / norm_b <= rtol:
        return x, total, history
    raise RuntimeError(f'GMRES did not reach rtol={rtol} in {maxiter} steps')
