"""Buckley-Leverett check, ``docs/FORMULATION.md`` Section 7.

One-dimensional waterflood of a column.  The VC-NSNI pressure problem with the
Nitsche boundary (:mod:`rkpm.cwf`) is solved once, its interface fluxes are transferred to transport, and the saturation is
advanced with the first-order upwind fractional-flow scheme.  Two independently
computed quantities are compared:

* the discrete shock speed, from the trajectory of the ``Sw = 0.5`` crossing;
* the Welge tangent speed, from the analytic fractional-flow curve.

Specification note
------------------
Section 7 asks for the front speed as "location of ``Sw = 0.5`` at the final
dimensionless time divided by that time", with final time ``1.0``.  With the
Corey parameters the specification itself fixes (``Swr = Sor = 0.2``,
``nw = no = 2``, unit total velocity) the Welge tangent speed is about ``2.0``
per unit dimensionless time, so the shock **breaks through at t ~= 0.50** and no
``Sw = 0.5`` crossing exists inside the column at ``t = 1``.  The final-time
quotient is therefore undefined for these parameters, and reporting it would
require tuning either the parameters or the final time.

This check reports the quantity that is defined and comparable instead: the
shock speed from the least-squares slope of the crossing trajectory over the
interval where the crossing lies inside the column.  The final-time value and
the breakthrough time are recorded alongside, together with an explicit flag
that the front has left the domain.

Mass balance is tracked as inventory against cumulative boundary flux, not as
conservation of inventory, because the column is open: water enters at the
inlet.  Inventory alone is conserved only in a closed system.

Verification category: analytical (a classical displacement solution, not experimental validation).
"""

from __future__ import annotations

import os
import sys

import numpy as np
from scipy.optimize import brentq

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from validation.scripts.setup_metadata import darcy_setup
from rkpm import artifacts  # noqa: E402
from rkpm.cloud import uniform_1d  # noqa: E402
from rkpm.domains import build_domains  # noqa: E402
from rkpm import cwf  # noqa: E402

GRID_N = 200
FINAL_TIME = 1.0
PROFILE_TIME = 0.4
LENGTH = 1.0
PHI = 0.2
SWR = 0.2
SOR = 0.2
NW = 2.0
NO = 2.0
CFL = 0.5
FRONT_LEVEL = 0.5


def krw(s):
    return np.clip((s - SWR) / (1.0 - SWR - SOR), 0.0, 1.0) ** NW


def kro(s):
    return np.clip((1.0 - s - SOR) / (1.0 - SWR - SOR), 0.0, 1.0) ** NO


def fractional_flow(s):
    w = krw(s)
    o = kro(s)
    return w / np.maximum(w + o, 1.0e-300)


def fractional_flow_slope(s):
    ds = 1.0e-7
    return (fractional_flow(s + ds) - fractional_flow(s - ds)) / (2.0 * ds)


def welge_speed():
    """Shock saturation and speed from the Welge tangent to ``fw``."""
    def g(s):
        return fractional_flow_slope(s) * (s - SWR) - fractional_flow(s)

    s_star = brentq(g, SWR + 1.0e-6, 1.0 - SOR - 1.0e-6)
    return float(s_star), float(fractional_flow_slope(s_star))


def main():
    X, V, a = uniform_1d(GRID_N)
    dom = build_domains(X, limits=((0.0, 1.0),))

    # Unit total velocity from the pressure solve: unit mobility with linear
    # Dirichlet data gives a unit Darcy flux, which transport then reuses.
    state = cwf.assemble(
        X, dom, a, source=None, bc=lambda x: 1.0 - np.atleast_2d(x)[:, 0],
        kappa=1.0,
    )
    c, o, _ = cwf.solve(state)
    velocity = float(np.mean(cwf.interface_fluxes(state, c, o)))

    n = X.shape[0]
    s_in = 1.0 - SOR

    # CFL uses the fastest fractional-flow characteristic and physical cell
    # lengths V, not dimensionless cell fractions or the shock speed.
    slope_max = float(np.max(np.abs(fractional_flow_slope(np.linspace(SWR, 1.0 - SOR, 2001)))))
    dt = CFL * PHI * float(np.min(V)) / (abs(velocity) * slope_max)

    def crossing(profile):
        """First interior crossing of ``Sw = 0.5``, linearly interpolated."""
        for k in range(n - 1):
            hi, lo = profile[k], profile[k + 1]
            if hi >= FRONT_LEVEL > lo:
                frac = (hi - FRONT_LEVEL) / (hi - lo)
                return float(X[k, 0] + frac * (X[k + 1, 0] - X[k, 0]))
        return None

    saturation = np.full(n, SWR)
    inventory = [float(np.sum(PHI * V * saturation))]
    cumulative = [0.0]
    times = [0.0]
    front_t, front_x = [], []
    breakthrough = None
    was_inside = False
    profile = None

    # Time is accumulated in the dimensionless unit the specification uses --
    # pore volumes injected, ``t_D = u t / (phi L)``.  The front speed is only
    # comparable with the Welge tangent in this unit: in physical time the front
    # moves at ``u fw' / phi``, a factor ``1 / phi`` faster.
    t_d = 0.0
    while t_d < FINAL_TIME - 1.0e-12:
        step_limits = [dt, (FINAL_TIME - t_d) * PHI * LENGTH / abs(velocity)]
        if profile is None:
            # Land exactly at the pre-breakthrough profile time rather than
            # sampling the nearest CFL step.
            step_limits.append((PROFILE_TIME - t_d) * PHI * LENGTH / abs(velocity))
        step = min(step_limits)
        flux_w = np.empty(n + 1)
        flux_w[0] = velocity * fractional_flow(s_in)
        flux_w[1:n] = velocity * fractional_flow(saturation[:-1])
        flux_w[n] = velocity * fractional_flow(saturation[-1])

        saturation = saturation - step / (PHI * V) * (flux_w[1:] - flux_w[:-1])
        t_d += abs(velocity) * step / (PHI * LENGTH)

        if profile is None and t_d >= PROFILE_TIME - 1.0e-12:
            profile = saturation.copy()

        inventory.append(float(np.sum(PHI * V * saturation)))
        cumulative.append(cumulative[-1] + step * (flux_w[0] - flux_w[n]))
        times.append(t_d)

        # The first step only starts filling the inlet cell, so a crossing is
        # recorded only once the front has actually formed; breakthrough is
        # likewise counted only after the front has been inside the column.
        x_cross = crossing(saturation)
        if x_cross is None:
            if was_inside and breakthrough is None:
                breakthrough = t_d
        else:
            was_inside = True
            front_t.append(t_d)
            front_x.append(x_cross)

    inventory = np.asarray(inventory)
    cumulative = np.asarray(cumulative)

    if len(front_t) >= 2:
        speed_fit = float(np.polyfit(front_t, front_x, 1)[0])
    else:
        speed_fit = float("nan")

    x_final = crossing(saturation)
    s_star, welge = welge_speed()
    front_error = abs(speed_fit - welge) / welge if np.isfinite(speed_fit) else float("nan")

    drift = inventory - inventory[0] - cumulative
    scale = max(float(np.max(np.abs(inventory))), 1.0e-30)
    mass_error = float(np.max(np.abs(drift)) / scale)

    if profile is None:
        raise RuntimeError("failed to record the requested saturation profile")

    results = {
        "grid_n": GRID_N,
        "setup": darcy_setup(length=LENGTH, initial_saturation=SWR, inlet_saturation=s_in, viscosity_ratio=1.0, front_level=FRONT_LEVEL, slope_samples=2001, slope_difference_step=1.0e-7, pressure_source=0.0, pressure_mobility=1.0, pressure_operator="vc_nsni_nitsche", pressure_eta=4.0, pressure_boundary="p=1-x", outflow="upwind fractional flow of last cell", crossing_fit="ordinary least squares with intercept using every available interior crossing", inventory_scale=scale, inventory_scale_definition="max_t abs(sum_I phi*V_I*S_I), floored at 1e-30"),
        "final_time": FINAL_TIME,
        "phi": PHI,
        "swr": SWR,
        "sor": SOR,
        "nw": NW,
        "no": NO,
        "cfl": CFL,
        "timestep": dt,
        "steps": len(times) - 1,
        "time_units": "pore volumes injected, t_D = u t / (phi L)",
        "unit_velocity": velocity,
        "pressure_diagnostics": cwf.diagnostics(state, c, o),
        "welge_saturation": s_star,
        "welge_speed": welge,
        "discrete_front_speed": speed_fit,
        "front_speed_samples": len(front_t),
        "front_inside_at_final_time": x_final is not None,
        "front_position_final_time": x_final,
        "breakthrough_time": breakthrough,
        "profile_dimensionless_time": PROFILE_TIME,
        "profile_x": X[:, 0],
        "profile_sw": profile,
        "bl_error_front_speed": float(front_error),
        "bl_mass_balance_error": mass_error,
        "bl_grid_n": GRID_N,
        "bl_final_time": FINAL_TIME,
        "spec_note": (
            "The final-time quotient of Section 7 is undefined with the specified "
            "Corey parameters: the Welge speed is about 2, so the front breaks "
            "through near t = 0.5 and no Sw = 0.5 crossing remains at t = 1. The "
            "reported front speed is the slope of the crossing trajectory."
        ),
        "passes": bool(np.isfinite(front_error) and front_error < 0.05 and mass_error < 1.0e-10),
    }

    path = artifacts.write_artifact("buckley_leverett", "analytical", results)
    step_out = max(1, len(times) // 25)
    artifacts.write_csv(
        "buckley_leverett",
        ["time", "inventory", "cumulative_boundary_flux", "drift"],
        [[times[k], float(inventory[k]), float(cumulative[k]), float(drift[k])]
         for k in range(0, len(times), step_out)],
    )

    print(f"wrote {path}")
    print(f"  unit Darcy velocity        = {velocity:.6f}")
    print(f"  timestep / steps           = {dt:.3e} / {results['steps']}")
    print(f"  Welge saturation / speed   = {s_star:.6f} / {welge:.6f}")
    print(f"  discrete front speed       = {speed_fit:.6f}  ({len(front_t)} samples)")
    print(f"  relative front error       = {front_error:.6e}")
    print(f"  front inside at t=1        = {x_final is not None}")
    print(f"  breakthrough time          = {breakthrough}")
    print(f"  mass balance error         = {mass_error:.6e}")

    if not results["passes"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
