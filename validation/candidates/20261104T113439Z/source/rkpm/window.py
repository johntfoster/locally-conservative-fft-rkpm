"""Window (kernel) functions for the reproducing-kernel approximation.

The cubic spline window of Liu, Jun & Zhang (1995) is used throughout.  It is
compactly supported on ``|z| <= 1`` with ``z = r / a`` and ``a`` the window
radius; its value at the origin is ``phi(0) = 2/3``.

The evaluation is total for every ``z``: values outside the support return
zero without a branch-dependent exception, which keeps the vectorised assembly
free of masks.
"""

from __future__ import annotations

import numpy as np

#: Numerical tolerance used to treat ``|z| = 1`` as the support edge.
_EDGE = 1.0 + 1.0e-12


def cubic_spline(z):
    """Cubic spline window value at normalised radius ``z``.

    Parameters
    ----------
    z : array_like
        Normalised radius ``r / a``.

    Returns
    -------
    numpy.ndarray
        Window value, zero outside the support.
    """
    z = np.asarray(z, dtype=float)
    az = np.abs(z)
    out = np.zeros_like(az)

    inner = az <= 0.5
    outer = (az > 0.5) & (az < _EDGE)

    zi = az[inner]
    out[inner] = (2.0 / 3.0) - 4.0 * zi**2 + 4.0 * zi**3

    zo = az[outer]
    out[outer] = (
        (4.0 / 3.0)
        - 4.0 * zo
        + 4.0 * zo**2
        - (4.0 / 3.0) * zo**3
    )
    return out


def cubic_spline_grad(z, a):
    """Radial derivative ``d(phi)/dr`` of the cubic spline window.

    Parameters
    ----------
    z : array_like
        Normalised radius ``r / a``.
    a : float
        Window radius.

    Returns
    -------
    numpy.ndarray
        ``d phi_a(r) / dr``, zero outside the support.

    Notes
    -----
    ``phi_a(r) = phi(r / a)`` so ``d phi_a / dr = phi'(z) / a``, and
    ``phi'(z)`` is odd: ``phi'(z) = sign(z) * dphi_dz(|z|)``.
    """
    z = np.asarray(z, dtype=float)
    az = np.abs(z)
    out = np.zeros_like(az)

    inner = az <= 0.5
    outer = (az > 0.5) & (az < _EDGE)

    zi = az[inner]
    out[inner] = -8.0 * zi + 12.0 * zi**2

    zo = az[outer]
    out[outer] = -4.0 + 8.0 * zo - 4.0 * zo**2

    return np.sign(z) * out / a
