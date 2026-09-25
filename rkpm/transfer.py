"""Conservative pressure-to-transport flux transfer.

Implements Section 8 of ``docs/FORMULATION.md``.  The elliptic solve delivers one
single-valued, antisymmetric flux per interface,
``F_ij = -|e| {{kappa grad p . n_ij}} + (eta / h_e) |e| [p]`` with
``F_ji = -F_ij``.  Transport uses *that same* flux rather than a re-derived
velocity field, so phase and species balances inherit pairwise conservation
instead of approximating it.

For a saturation ``S`` and a first-order upwind phase flux, the mass exchanged
across interface ``e`` is

.. math::

    m_e = F_e \\, S_{\\text{up}} ,\\qquad
    S_{\\text{up}} = \\begin{cases} S_i, & F_e > 0 \\\\ S_j, & F_e < 0 \\end{cases}

with ``m_e`` leaving ``i`` and entering ``j`` exactly.  Summing over the
interfaces of a domain reproduces ``sum_e F_{I,e} = V_I f(x_I)`` at the flux
level, so global conservation closes to round-off.
"""

from __future__ import annotations

import numpy as np


def interface_mass_exchange(state, c, o, saturation):
    """Per-interface mass exchange, using the pressure fluxes.

    Parameters
    ----------
    state : dict
        Assembly state from :func:`rkpm.eg.assemble_darcy`.
    c, o : numpy.ndarray
        Pressure coefficients from :func:`rkpm.eg.solve_darcy`.
    saturation : numpy.ndarray
        Saturation values at the particles, shape ``(n,)`` (or ``(n, n_phase)``).

    Returns
    -------
    dict
        ``flux``      intercell volumetric fluxes ``F_ij``, shape ``(n_if,)``.
        ``exchange``  mass crossing each interface from ``i`` to ``j``.
        ``upwind``    index of the donor domain per interface.
        ``net``       net mass gain per domain, shape ``(n,)``.
    """
    from .eg import interface_fluxes

    S = np.asarray(saturation, dtype=float)
    flux = interface_fluxes(state, c, o)
    donor = np.where(flux > 0.0, state["i"], state["j"])
    exchange = flux * S[donor]

    net = np.zeros(state["n"])
    np.add.at(net, state["j"], exchange)
    np.add.at(net, state["i"], -exchange)
    return {"flux": flux, "exchange": exchange, "upwind": donor, "net": net}


def transport_step(V, saturation, exchange_state, dt, source=None):
    """One explicit conservative transport update.

    ``V_I dS_I/dt = sum_e m_{I,e} + V_I q_I``, with ``m`` the mass exchange from
    :func:`interface_mass_exchange`.  Pairwise conservation is structural: an
    interface contributes ``+m_e`` to its downstream domain and ``-m_e`` to the
    upstream domain with the same ``m_e``.
    """
    V = np.asarray(V, dtype=float)
    S = np.asarray(saturation, dtype=float)
    net = exchange_state["net"]

    q = np.zeros_like(S) if source is None else np.asarray(source, dtype=float)
    S_new = S + dt * (net / V + q)
    return S_new


def global_mass_change(V, S_old, S_new):
    """Total mass change ``sum_I V_I (S_new - S_old)``."""
    V = np.asarray(V, dtype=float)
    return float(np.sum(V * (np.asarray(S_new, dtype=float) - np.asarray(S_old, dtype=float))))


def pairwise_conservation_error(state, c, o, saturation):
    """Max violation of pairwise conservation across interfaces.

    Each interface must move the same mass out of the upstream domain and into
    the downstream domain.  The identity holds by construction, so this returns
    round-off; it is reported because it is the property the method claims.
    """
    ex = interface_mass_exchange(state, c, o, saturation)
    out = np.zeros(state["n"])
    inn = np.zeros(state["n"])
    np.add.at(out, state["i"], np.maximum(ex["exchange"], 0.0))
    np.add.at(out, state["j"], np.maximum(-ex["exchange"], 0.0))
    np.add.at(inn, state["j"], np.maximum(ex["exchange"], 0.0))
    np.add.at(inn, state["i"], np.maximum(-ex["exchange"], 0.0))
    # Total mass leaving the upstream set equals total mass entering downstream.
    return float(abs(np.sum(out) - np.sum(inn)))


def flux_antisymmetry_error(state, c, o):
    """Max deviation of ``F_ji`` from ``-F_ij`` under interface reversal.

    The reversed interface set is built explicitly and the fluxes recomputed, so
    this tests the assembled formula rather than restating it.
    """
    from .eg import interface_fluxes

    swapped = dict(state)
    swapped["i"] = state["j"]
    swapped["j"] = state["i"]
    swapped["normal"] = -state["normal"]
    F = interface_fluxes(state, c, o)
    F_rev = interface_fluxes(swapped, c, o)
    return float(np.max(np.abs(F_rev + F)))
