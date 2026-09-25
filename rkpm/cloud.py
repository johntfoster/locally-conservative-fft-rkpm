"""Particle clouds.

Implements Section 3 of ``docs/FORMULATION.md``.  Every cloud returns particle
coordinates ``X`` with shape ``(n, d)`` and volumes ``V`` with shape ``(n,)``.
Perturbed clouds are deterministic: the displacement is generated from a
``numpy.random.default_rng`` seeded with the recorded ``seed`` argument, and
the volumes are recomputed from the nodal domains by the caller.
"""

from __future__ import annotations

import numpy as np

#: Default window radius in units of the lattice spacing.
DEFAULT_RADIUS_FACTOR = 2.0


def uniform_1d(n, radius_factor=DEFAULT_RADIUS_FACTOR):
    """Uniform one-dimensional cloud on ``[0, 1]``.

    Returns ``X`` of shape ``(n, 1)``, ``V`` of shape ``(n,)`` and the window
    radius ``a``.
    """
    h = 1.0 / n
    x = (np.arange(n) + 0.5) * h
    X = x[:, None]
    V = np.full(n, h)
    return X, V, radius_factor * h


def uniform_2d(nx, ny, radius_factor=DEFAULT_RADIUS_FACTOR):
    """Uniform two-dimensional lattice on ``[0, 1]^2``."""
    hx = 1.0 / nx
    hy = 1.0 / ny
    gx = (np.arange(nx) + 0.5) * hx
    gy = (np.arange(ny) + 0.5) * hy
    Xg, Yg = np.meshgrid(gx, gy, indexing="ij")
    X = np.column_stack([Xg.ravel(), Yg.ravel()])
    V = np.full(X.shape[0], hx * hy)
    return X, V, radius_factor * min(hx, hy)


def perturbed_1d(n, delta=0.3, seed=20260924, radius_factor=DEFAULT_RADIUS_FACTOR):
    """One-dimensional cloud with uniform random particle displacement."""
    h = 1.0 / n
    base = (np.arange(n) + 0.5) * h
    rng = np.random.default_rng(seed)
    dx = (2.0 * rng.random(n) - 1.0) * delta * h
    x = np.clip(base + dx, 0.0, 1.0)
    order = np.argsort(x)
    x = x[order]
    X = x[:, None]
    V = _segment_volumes(x, 0.0, 1.0)
    return X, V, radius_factor * h


def perturbed_2d(nx, ny, delta=0.3, seed=20260924, radius_factor=DEFAULT_RADIUS_FACTOR):
    """Two-dimensional lattice with uniform random particle displacement.

    Volumes are *not* recomputed here; the caller replaces them with the areas
    of the nodal representative domains returned by :func:`rkpm.domains.build_domains`.
    """
    hx = 1.0 / nx
    hy = 1.0 / ny
    gx = (np.arange(nx) + 0.5) * hx
    gy = (np.arange(ny) + 0.5) * hy
    Xg, Yg = np.meshgrid(gx, gy, indexing="ij")
    X = np.column_stack([Xg.ravel(), Yg.ravel()])
    rng = np.random.default_rng(seed)
    shift = (2.0 * rng.random(X.shape) - 1.0) * delta * np.array([hx, hy])
    X = np.clip(X + shift, 0.0, 1.0)
    V = np.full(X.shape[0], hx * hy)
    return X, V, radius_factor * min(hx, hy)


def _segment_volumes(x, lo, hi):
    """Lengths of the one-dimensional nodal domains, used only for sorting."""
    edges = np.empty(x.size + 1)
    edges[1:-1] = 0.5 * (x[:-1] + x[1:])
    edges[0] = lo
    edges[-1] = hi
    return np.diff(edges)
