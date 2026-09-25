"""Render validation figures from the recorded artifacts."""

from __future__ import annotations

import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import brentq

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rkpm import artifacts  # noqa: E402


def fractional_flow(saturation, swr, sor, nw, no):
    """Corey fractional-flow curve used by the Buckley--Leverett check."""
    scale = 1.0 - swr - sor
    krw = np.clip((saturation - swr) / scale, 0.0, 1.0) ** nw
    kro = np.clip((1.0 - saturation - sor) / scale, 0.0, 1.0) ** no
    return krw / np.maximum(krw + kro, 1.0e-300)


def fractional_flow_slope(saturation, swr, sor, nw, no):
    """Match the centered-difference derivative used by the check."""
    ds = 1.0e-7
    return (
        fractional_flow(saturation + ds, swr, sor, nw, no)
        - fractional_flow(saturation - ds, swr, sor, nw, no)
    ) / (2.0 * ds)


def welge_profile(x, time, swr, sor, nw, no, s_star, speed):
    """Entropy solution obtained from the Welge tangent construction."""
    s_in = 1.0 - sor
    profile = np.full_like(x, swr, dtype=float)
    fan = (x / time > 0.0) & (x / time < speed)
    for index in np.flatnonzero(fan):
        characteristic_speed = x[index] / time
        profile[index] = brentq(
            lambda s: fractional_flow_slope(s, swr, sor, nw, no) - characteristic_speed,
            s_star,
            s_in,
        )
    profile[x == 0.0] = s_in
    return profile


def main():
    results = artifacts.load("buckley_leverett")["results"]
    x = np.asarray(results["profile_x"], dtype=float)
    saturation = np.asarray(results["profile_sw"], dtype=float)
    time = float(results["profile_dimensionless_time"])
    swr = float(results["swr"])
    sor = float(results["sor"])
    nw = float(results["nw"])
    no = float(results["no"])
    s_star = float(results["welge_saturation"])
    speed = float(results["welge_speed"])

    analytic = welge_profile(x, time, swr, sor, nw, no, s_star, speed)

    os.makedirs(os.path.join(artifacts.ROOT, "figures"), exist_ok=True)
    fig, ax = plt.subplots(figsize=(6.4, 3.6), constrained_layout=True)
    ax.plot(x, saturation, color="C0", linewidth=1.8, label="computed saturation")
    ax.plot(x, analytic, "--", color="C1", linewidth=1.5,
            label="Welge tangent construction")
    ax.set_xlabel("dimensionless distance")
    ax.set_ylabel("water saturation, $S_w$")
    ax.set_xlim(float(np.min(x)), float(np.max(x)))
    ax.set_ylim(swr - 0.03, 1.0 - sor + 0.03)
    ax.grid(True, alpha=0.25)
    ax.legend(loc="best")
    fig.savefig(os.path.join(artifacts.ROOT, "figures", "buckley_leverett.png"), dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
