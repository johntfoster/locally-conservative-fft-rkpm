"""Render validation figures from the recorded artifacts as PGF (texfig).

Figures: Buckley--Leverett profile; FC-RKPM operator and bounded-solve cost;
bounded FC convergence; perturbed-cloud seed sensitivity; CPU pressure scaling.
Every plotted value is read from validation/*.json.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / ".agent/shared/tools/figures"))
import texfig  # noqa: E402
from rkpm import artifacts  # noqa: E402

FIG = ROOT / "figures"


def fractional_flow(saturation, swr, sor, nw, no):
    scale = 1.0 - swr - sor
    krw = np.clip((saturation - swr) / scale, 0.0, 1.0) ** nw
    kro = np.clip((1.0 - saturation - sor) / scale, 0.0, 1.0) ** no
    return krw / np.maximum(krw + kro, 1.0e-300)


def fractional_flow_slope(saturation, swr, sor, nw, no):
    ds = 1.0e-7
    return (fractional_flow(saturation + ds, swr, sor, nw, no)
            - fractional_flow(saturation - ds, swr, sor, nw, no)) / (2.0 * ds)


def welge_profile(x, time, swr, sor, nw, no, s_star, speed):
    s_in = 1.0 - sor
    profile = np.full_like(x, swr, dtype=float)
    fan = (x / time > 0.0) & (x / time < speed)
    for index in np.flatnonzero(fan):
        c = x[index] / time
        profile[index] = brentq(lambda s: fractional_flow_slope(s, swr, sor, nw, no) - c, s_star, s_in)
    profile[x == 0.0] = s_in
    return profile


def buckley_leverett():
    r = artifacts.load("buckley_leverett")["results"]
    x = np.asarray(r["profile_x"], dtype=float)
    s = np.asarray(r["profile_sw"], dtype=float)
    analytic = welge_profile(x, float(r["profile_dimensionless_time"]), float(r["swr"]), float(r["sor"]),
                             float(r["nw"]), float(r["no"]), float(r["welge_saturation"]), float(r["welge_speed"]))
    fig, ax = texfig.figure(width=0.7, aspect=0.55)
    ax.plot(x, s, color="C0", lw=1.4, label="computed")
    ax.plot(x, analytic, "--", color="C1", lw=1.2, label="Welge construction")
    ax.set_xlabel(r"dimensionless distance $x/L$")
    ax.set_ylabel(r"water saturation $S_w$")
    ax.set_xlim(float(x.min()), float(x.max()))
    ax.set_ylim(float(r["swr"]) - 0.03, 1.0 - float(r["sor"]) + 0.03)
    ax.grid(True, alpha=0.25)
    ax.legend(loc="upper right")
    texfig.save(fig, FIG / "buckley_leverett")


def fc_cost():
    timing = artifacts.load("fft_equivalence")["results"]["timing"]
    conv = artifacts.load("fc_darcy_convergence")["results"]["cases"]
    fig, axes = texfig.figure(width=1.0, aspect=0.36, ncols=2)
    ax = axes[0]
    sizes = sorted({c["n"] for c in timing})
    for i, n in enumerate(sizes):
        rows = sorted((c for c in timing if c["n"] == n), key=lambda c: c["support_radius_in_spacings"])
        if len(rows) < 2:
            continue
        a = [c["support_radius_in_spacings"] for c in rows]
        ax.plot(a, [c["fc_gradient_seconds"] for c in rows], "o-", color=f"C{i}", ms=3,
                label=rf"$n={n}$, FC")
        ax.plot(a, [c["csr_gradient_seconds"] for c in rows], "s--", color=f"C{i}", ms=3, mfc="none",
                label=rf"$n={n}$, CSR")
    ax.set(yscale="log", xlabel=r"support radius $a/h$", ylabel="gradient application (s)")
    low, high = ax.get_ylim()
    ax.set_ylim(low, high * 300)   # headroom so the legend sits above the data
    ax.grid(True, which="both", alpha=0.2)
    ax.legend(ncols=4, loc="upper left", fontsize=5.5, columnspacing=0.8, handlelength=1.6)
    ax = axes[1]
    unknowns = [c["unknowns"] for c in conv]
    ax.plot(unknowns, [c["fc_setup_seconds"] + c["fc_preconditioner_seconds"] + c["fc_solve_seconds"]
                       for c in conv], "o-", ms=3, label="FC: setup + GMRES")
    direct = [c for c in conv if "direct_solve_seconds" in c]
    ax.plot([c["unknowns"] for c in direct],
            [c["direct_assembly_seconds"] + c["direct_solve_seconds"] for c in direct],
            "s--", ms=3, label="direct: assembly + LU")
    ax.set(xscale="log", yscale="log", xlabel="pressure coefficients", ylabel="bounded Darcy solve (s)")
    low, high = ax.get_ylim()
    ax.set_ylim(low, high * 3)   # keep the largest direct point clear of the frame and legend
    ax.grid(True, which="both", alpha=0.2)
    ax.legend(loc="lower right")
    texfig.save(fig, FIG / "fc_cost")


def sensitivity():
    r = artifacts.load("perturbed_sensitivity")["results"]
    conv = artifacts.load("fc_darcy_convergence")["results"]["cases"]
    fig, axes = texfig.figure(width=1.0, aspect=0.36, ncols=2, sharey=True)
    titles = {"vc_nsni_nitsche": "VC--NSNI, Nitsche boundary", "scni_nitsche": "SCNI--Nitsche baseline"}
    for ax, path in zip(axes, ("vc_nsni_nitsche", "scni_nitsche")):
        for i, seed in enumerate(r["seeds"]):
            rows = sorted((c for c in r["cases"] if c["path"] == path and c["seed"] == seed),
                          key=lambda c: c["n"])
            ax.plot([c["n"] for c in rows], [c["l2_relative_error"] for c in rows], "o-", ms=3,
                    color=f"C{i}", label=f"seed {seed}")
        if path == "vc_nsni_nitsche":
            ax.plot([c["n"] for c in conv], [c["l2_relative_error"] for c in conv], "k--", lw=1,
                    label="uniform (FC)")
        n = np.array([16, 64])
        ax.plot(n, 2.0e-3 * (n / 16.0) ** -2, ":", color="gray", lw=1, label=r"slope $-2$")
        ax.set(xscale="log", yscale="log", xlabel=r"particles per side $n$", title=titles[path])
        ax.set_xticks([16, 32, 64, 128, 256] if path == "vc_nsni_nitsche" else [16, 32, 64])
        ax.set_xticklabels([str(v) for v in ([16, 32, 64, 128, 256] if path == "vc_nsni_nitsche" else [16, 32, 64])])
        ax.minorticks_off()
        ax.grid(True, which="both", alpha=0.2)
    axes[0].set_ylabel(r"relative nodal error $e_{0,h}$")
    axes[0].legend(fontsize=6, loc="lower left", ncols=2)
    texfig.save(fig, FIG / "perturbed_sensitivity")


def pressure_scaling():
    rows = artifacts.load("pressure_scaling")["results"]["rows"]
    fig, ax = texfig.figure(width=0.6, aspect=0.62)
    labels = {"sparse-lu": "sparse LU (direct assembly)", "cg": "FC--CG", "relaxation": "FC relaxation"}
    for i, method in enumerate(("sparse-lu", "cg", "relaxation")):
        sel = sorted((r for r in rows if r["method"] == method), key=lambda r: r["n"])
        x = np.array([r["nodes"] for r in sel])
        v = [np.asarray(r["runtime_samples"]) for r in sel]
        med = np.array([np.median(s) for s in v])
        err = np.array([[m - s.min() for m, s in zip(med, v)], [s.max() - m for m, s in zip(med, v)]])
        ax.errorbar(x, med, yerr=err, marker="o", ms=3, capsize=2, color=f"C{i}", label=labels[method])
    ax.set(xscale="log", yscale="log", xlabel="particles", ylabel="pressure solve (s)")
    ax.grid(True, which="both", alpha=0.2)
    ax.legend(loc="lower right")
    texfig.save(fig, FIG / "pressure_scaling")


def main():
    texfig.setup()
    buckley_leverett()
    fc_cost()
    sensitivity()
    pressure_scaling()


if __name__ == "__main__":
    main()
