"""Emit LaTeX macros and tables from the validation artifacts.

Implements the artifact-to-manuscript contract of ``docs/FORMULATION.md``
Section 7.  Every reported number in the manuscript originates here, so this
script never invents, defaults or rounds a value:

* a missing artifact is an error;
* a missing field inside an artifact is an error;
* values are written at full round-trip precision and any rounding is left to
  the manuscript.

Every macro is wrapped in ``\\providecommand`` so the manuscript still builds
before the first validation run, and the macros are regenerated rather than
edited by hand.
"""

from __future__ import annotations

import math
import re
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from rkpm import artifacts  # noqa: E402
import numpy as np  # noqa: E402

REQUIRED_ARTIFACTS = (
    "patch_test",
    "manufactured_convergence",
    "cellwise_conservation",
    "stabilization_spectrum",
    "fft_equivalence",
    "buckley_leverett",
    "formulation_comparison",
    "perturbed_sensitivity",
    "nitsche_penalty",
    "fc_darcy_equivalence",
    "fc_darcy_convergence",
    "periodic_flow_cpu",
    "periodic_transport_refinement",
    "pressure_scaling",
)

#: ``(artifact, dotted field path, macro name)``.
SCALARS = (
    ("patch_test", "results.setup.support_radius_in_spacings", "SetupRadius"),
    ("patch_test", "results.setup.edge_quadrature_subdivisions_per_spacing", "SetupEdgeQuadrature"),
    ("patch_test", "results.setup.baseline_eta", "SetupEta"),
    ("patch_test", "results.setup.baseline_gamma", "SetupGamma"),
    ("patch_test", "results.setup.delta", "SetupDelta"),
    ("patch_test", "results.setup.seed", "SetupSeed"),
    ("patch_test", "results.setup.sizes_1d", "PatchSizesOne"),
    ("patch_test", "results.setup.sizes_2d", "PatchSizesTwo"),
    ("manufactured_convergence", "results.sizes", "ManufacturedSizes"),
    ("cellwise_conservation", "results.grid", "ConservationGrid"),
    ("cellwise_conservation", "results.setup.interface_x", "MaterialInterface"),
    ("stabilization_spectrum", "results.setup.sizes", "SpectrumSizes"),
    ("stabilization_spectrum", "results.setup.alpha", "SpectrumAlpha"),
    ("stabilization_spectrum", "results.tolerance_relative", "SpectrumThreshold"),
    ("stabilization_spectrum", "results.setup.eigenvalue_floor_relative", "SpectrumFloor"),
    ("formulation_comparison", "results.setup.patch_sizes_1d", "ComparisonPatchSizesOne"),
    ("formulation_comparison", "results.setup.patch_sizes_2d", "ComparisonPatchSizesTwo"),
    ("formulation_comparison", "results.setup.conservation_size", "ComparisonConservationGrid"),
    ("formulation_comparison", "results.setup.algebra_size", "ComparisonAlgebraGrid"),
    ("formulation_comparison", "results.setup.svd_relative_threshold", "ComparisonSVDThreshold"),
    ("formulation_comparison", "results.setup.tensor_angle_radians", "TensorAngle"),
    ("fft_equivalence", "results.setup.timing_supports", "TimingRadiusFactors"),
    ("fft_equivalence", "results.setup.timing_sizes", "TimingSizes"),
    ("fft_equivalence", "results.setup.timing_repeats", "TimingRepeats"),
    ("fft_equivalence", "results.setup.dense_n", "FCDenseN"),
    ("fft_equivalence", "results.setup.dense_supports", "FCDenseSupports"),
    ("fft_equivalence", "results.setup.field_n", "FCFieldN"),
    ("fft_equivalence", "results.setup.tolerance", "FCTolerance"),
    ("fft_equivalence", "results.setup.periodic_support", "FCPeriodicSupport"),
    ("fft_equivalence", "results.setup.bounded_support", "FCBoundedSupport"),
    ("formulation_comparison", "results.seed", "ComparisonSeed"),
    ("fft_equivalence", "results.seed", "FFTSeed"),
    ("fft_equivalence", "results.timing_environment.cpu_model", "TimingCPU"),
    ("fft_equivalence", "results.timing_environment.thread_environment.OPENBLAS_NUM_THREADS", "TimingBLASThreads"),
    ("fft_equivalence", "results.timing_environment.thread_environment.OMP_NUM_THREADS", "TimingOMPThreads"),
    ("buckley_leverett", "results.phi", "BLPhi"),
    ("buckley_leverett", "results.swr", "BLSwr"),
    ("buckley_leverett", "results.sor", "BLSor"),
    ("buckley_leverett", "results.nw", "BLNw"),
    ("buckley_leverett", "results.no", "BLNo"),
    ("buckley_leverett", "results.cfl", "BLCFL"),
    ("buckley_leverett", "results.setup.length", "BLLength"),
    ("buckley_leverett", "results.setup.initial_saturation", "BLInitial"),
    ("buckley_leverett", "results.setup.inlet_saturation", "BLInlet"),
    ("buckley_leverett", "results.setup.viscosity_ratio", "BLViscosityRatio"),
    ("buckley_leverett", "results.setup.front_level", "BLFrontLevel"),
    ("buckley_leverett", "results.setup.slope_samples", "BLSlopeSamples"),
    ("buckley_leverett", "results.setup.slope_difference_step", "BLSlopeStep"),
    ("patch_test", "results.patch_direct_interior_error", "PatchTestDirectError"),
    ("patch_test", "results.patch_vci_interior_error", "PatchTestVCIError"),
    ("patch_test", "results.patch_assembled_node_error", "PatchTestAssembledError"),
    ("manufactured_convergence", "results.conv_rate_regular", "ConvRateRegular"),
    ("manufactured_convergence", "results.conv_rate_perturbed", "ConvRatePerturbed"),
    ("manufactured_convergence", "results.conv_error_finest", "ConvErrorFinest"),
    ("cellwise_conservation", "results.contrast", "ConservationContrast"),
    ("cellwise_conservation", "results.conservation_contrast", "ConservationMaxResidual"),
    ("cellwise_conservation", "results.conservation_max_relative_balance_error",
     "ConservationMaxRelativeError"),
    ("cellwise_conservation", "results.eta_values", "ConservationEtaValues"),
    ("stabilization_spectrum", "results.null_modes_direct", "NullModeDirect"),
    ("stabilization_spectrum", "results.null_modes_stabilized", "NullModeStabilized"),
    ("stabilization_spectrum", "results.cond_direct", "CondDirect"),
    ("stabilization_spectrum", "results.cond_stabilized", "CondStabilized"),
    ("stabilization_spectrum", "results.cond_improvement", "CondImprovement"),
    ("fft_equivalence", "results.dense_max_relative_error", "FCDenseError"),
    ("fft_equivalence", "results.field_max_relative_error", "FCFieldError"),
    ("fft_equivalence", "results.periodic_max_relative_error", "FCPeriodicError"),
    ("fft_equivalence", "results.affine_reproduction_max_error", "FCAffineError"),
    ("fft_equivalence", "results.affine_reproduction.interpolation", "FCAffineValueError"),
    ("fft_equivalence", "results.affine_reproduction.direct_gradient", "FCAffineGradientError"),
    ("fft_equivalence", "results.timing_max_relative_difference", "FCTimingDifference"),
    ("fc_darcy_equivalence", "results.max_operator_relative_difference", "FCDarcyOperatorDifference"),
    ("fc_darcy_equivalence", "results.max_pressure_difference", "FCDarcyPressureDifference"),
    ("fc_darcy_equivalence", "results.max_fc_balance", "FCDarcyFCBalance"),
    ("fc_darcy_equivalence", "results.max_direct_balance", "FCDarcyDirectBalance"),
    ("fc_darcy_equivalence", "results.setup.gates.fc_balance", "FCDarcyBalanceGate"),
    ("fc_darcy_equivalence", "results.setup.gates.residual", "FCDarcyResidualGate"),
    ("fc_darcy_equivalence", "results.setup.gates.operator", "FCDarcyOperatorGate"),
    ("fc_darcy_equivalence", "results.setup.gates.penalty", "FCDarcyPenaltyGate"),
    ("fc_darcy_equivalence", "results.setup.gates.pressure", "FCDarcyPressureGate"),
    ("fc_darcy_equivalence", "results.setup.gates.trace_difference", "FCDarcyTraceDifferenceGate"),
    ("fc_darcy_equivalence", "results.max_penalty_constant_relative_difference", "FCDarcyPenaltyDifference"),
    ("fc_darcy_equivalence", "results.max_independent_operator_relative_difference",
     "FCDarcyIndependentOperatorDifference"),
    ("fc_darcy_convergence", "results.weak_trace_rate", "FCDarcyWeakTraceRate"),
    ("fc_darcy_convergence", "results.setup.box_only_max", "FCDarcyBoxOnlyMax"),
    ("nitsche_penalty", "results.setup.theta", "NitscheTheta"),
    ("nitsche_penalty", "results.setup.range_tolerance", "NitscheRangeTolerance"),
    ("nitsche_penalty", "results.setup.range_tolerances", "NitscheRangeFloors"),
    ("nitsche_penalty", "results.setup.gain_limit", "NitscheGainLimit"),
    ("nitsche_penalty", "results.setup.population_n", "NitschePopulationN"),
    ("nitsche_penalty", "results.setup.population_size", "NitschePopulationSize"),
    ("nitsche_penalty", "results.setup.theta_sweep", "NitscheThetaSweep"),
    ("nitsche_penalty", "results.setup.theta_resolution", "NitscheThetaResolution"),
    ("nitsche_penalty", "results.clouds", "NitscheCloudCount"),
    ("nitsche_penalty", "results.perturbed_clouds", "NitschePerturbedCloudCount"),
    ("nitsche_penalty", "results.theta_threshold_max", "NitscheThetaThresholdMax"),
    ("nitsche_penalty", "results.theta_threshold_perturbed_min", "NitschePerturbedThetaMin"),
    ("nitsche_penalty", "results.theta_threshold_perturbed_max", "NitschePerturbedThetaMax"),
    ("nitsche_penalty", "results.theta_margin", "NitscheThetaMargin"),
    ("nitsche_penalty", "results.max_trace_data_gain", "NitscheMaxGain"),
    ("nitsche_penalty", "results.median_trace_data_gain", "NitscheMedianGain"),
    ("fc_darcy_convergence", "results.fitted_rate", "FCDarcyRate"),
    ("fc_darcy_convergence", "results.max_pressure_difference", "FCDarcyConvergencePressureDifference"),
    ("fc_darcy_convergence", "results.max_fc_balance", "FCDarcyConvergenceBalance"),
    ("fc_darcy_convergence", "results.max_fc_residual", "FCDarcyMaxResidual"),
    ("fc_darcy_convergence", "results.setup.sizes", "FCDarcySizes"),
    ("fc_darcy_convergence", "results.setup.direct_max", "FCDarcyDirectMax"),
    ("pressure_scaling", "results.grids", "ScalingGrids"),
    ("pressure_scaling", "results.sparse_max", "ScalingSparseMax"),
    ("pressure_scaling", "results.repeats", "ScalingRepeats"),
    ("pressure_scaling", "results.pressure_rtol", "ScalingTolerance"),
    ("perturbed_sensitivity", "results.seeds", "SensitivitySeeds"),
    ("perturbed_sensitivity", "results.sizes", "SensitivitySizes"),
    ("buckley_leverett", "results.bl_error_front_speed", "BLErrorFrontSpeed"),
    ("buckley_leverett", "results.bl_mass_balance_error", "BLMassBalanceError"),
    ("buckley_leverett", "results.bl_grid_n", "BLGridN"),
    ("buckley_leverett", "results.bl_final_time", "BLFinalTime"),
    ("buckley_leverett", "results.profile_dimensionless_time", "BLProfileTime"),
    ("buckley_leverett", "results.welge_speed", "BLWelgeSpeed"),
    ("buckley_leverett", "results.discrete_front_speed", "BLDiscreteFrontSpeed"),
)


def driver_constant(script, pattern):
    """Read a gate constant from a driver's source, so the text never retypes it."""
    with open(os.path.join(artifacts.ROOT, "validation", "scripts", script), encoding="utf-8") as fh:
        match = re.search(pattern, fh.read())
    if not match:
        raise SystemExit(f"gate constant not found in {script}: {pattern}")
    return float(match.group(1))


def latex_value(value):
    """Render a value for LaTeX without rounding or reformatting it."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int,)):
        return str(value)
    if isinstance(value, float):
        return repr(value)
    if isinstance(value, (list, tuple)):
        return ", ".join(latex_value(v) for v in value)
    return str(value)


def load_all():
    payloads = {}
    missing = []
    for name in REQUIRED_ARTIFACTS:
        try:
            payloads[name] = artifacts.load(name)
        except FileNotFoundError:
            missing.append(name)
    if missing:
        raise SystemExit(
            "missing validation artifacts: "
            + ", ".join(missing)
            + "\nrun validation/scripts/check_*.py first; refusing to emit partial macros"
        )
    ensure_no_failed_checks(payloads)
    return payloads


def ensure_no_failed_checks(payloads):
    """Keep failed checks from leaking through direct emitter API calls."""
    failed = [name for name, payload in payloads.items()
              if payload.get("results", {}).get("passes") is False
              or payload.get("results", {}).get("passed") is False]
    if failed:
        raise SystemExit("failed validation artifacts: " + ", ".join(failed)
                         + "; refusing to emit manuscript values from failed checks")


def emit_scalars(payloads, path):
    ensure_no_failed_checks(payloads)
    lines = [
        "% Generated by validation/scripts/emit_paper_macros.py -- do not edit.",
        "% Every value is read from validation/*.json; no value is invented or rounded.",
    ]
    for artifact_name, field, macro in SCALARS:
        value = artifacts.fetch(payloads[artifact_name], field)
        if macro == "TimingCPU":
            value = "".join({"_": r"\_", "&": r"\&", "%": r"\%", "#": r"\#", "$": r"\$", "{": r"\{", "}": r"\}"}.get(ch, ch) for ch in value)
        lines.append(f"\\providecommand{{\\{macro}}}{{{latex_value(value)}}}")
    derived = comparison_scalars(payloads)
    for macro, value in derived.items():
        lines.append(f"\\providecommand{{\\{macro}}}{{{latex_value(value)}}}")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return len(SCALARS) + len(derived)


def emit_convergence_table(payloads, path):
    """Emit cloud, N, h, L2 error and the observed rate between refinements.

    The rate is ``log2`` of the ratio of the L2 errors of successive
    refinements of the same cloud, so it is computed here rather than quoted
    from a macro.  The first refinement of each cloud has no predecessor and
    is emitted as a table-format placeholder.
    """
    ensure_no_failed_checks(payloads)
    cases = artifacts.fetch(payloads["manufactured_convergence"], "results.cases")
    previous = {}
    rows = []
    for case in cases:
        cloud = case["cloud"]
        error = case["l2_relative_error"]
        prior = previous.get(cloud)
        rate = "{---}" if prior is None else latex_value(math.log2(prior / error))
        rows.append(
            "{} & {} & {} & {} & {} \\\\".format(
                cloud, case["n"], latex_value(case["h"]), latex_value(error), rate,
            )
        )
        previous[cloud] = error
    body = "\n".join(rows)
    text = (
        "% Generated by validation/scripts/emit_paper_macros.py -- do not edit.\n"
        "\\providecommand{\\ConvergenceTableRows}{%\n" + body + "\n}\n"
    )
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return len(rows)


def emit_conservation_table(payloads, path):
    ensure_no_failed_checks(payloads)
    cases = artifacts.fetch(payloads["cellwise_conservation"], "results.cases")
    rows = [
        "{} & {} & {} & {} \\\\".format(
            case["cloud"], latex_value(case["eta"]),
            latex_value(case["max_abs_residual"]),
            latex_value(case["max_relative_balance_error"]),
        )
        for case in cases
    ]
    body = "\n".join(rows)
    text = (
        "% Generated by validation/scripts/emit_paper_macros.py -- do not edit.\n"
        "\\providecommand{\\ConservationTableRows}{%\n" + body + "\n}\n"
    )
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return len(rows)


def emit_fft_timing_table(payloads, path):
    """FC gradient application versus compiled CSR products, as measured."""
    ensure_no_failed_checks(payloads)
    cases = artifacts.fetch(payloads["fft_equivalence"], "results.timing")
    rows = []
    for case in sorted(cases, key=lambda c: (c["support_radius_in_spacings"], c["n"])):
        rows.append(" & ".join([latex_value(case["support_radius_in_spacings"]), str(case["n"]),
                                str(case["support_neighbors"]),
                                latex_value(case["fc_gradient_seconds"]),
                                latex_value(case["csr_gradient_seconds"]),
                                latex_value(case["csr_to_fc_ratio"]),
                                latex_value(case["fc_setup_seconds"]),
                                latex_value(case["direct_setup_seconds"])]) + r" \\")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("% Generated by validation/scripts/emit_paper_macros.py -- do not edit.\n"
                 + "\\providecommand{\\FFTTimingTableRows}{%\n" + "\n".join(rows) + "\n}\n")
    return len(rows)


def comparison_scalars(payloads):
    """Aggregate recorded comparison quantities, never infer acceptance.

    The manuscript method (vc_nsni_nitsche) and the shared algebra/solvability
    checks must pass. The SCNI/Nitsche baseline is reported with its recorded
    gate outcome, including failures.
    """
    ensure_no_failed_checks(payloads)
    result = artifacts.fetch(payloads["formulation_comparison"], "results")
    if result["passes"] is not True:
        raise SystemExit("formulation comparison must explicitly pass before emission")
    for group in ("cases", "convergence", "algebra", "stability"):
        named = [item for item in result[group] if item.get("path", "vc_nsni_nitsche") == "vc_nsni_nitsche"]
        if not named or any(item.get("passes") is not True for item in named):
            raise SystemExit(f"formulation comparison {group} contains missing/failed named-path evidence")
    scalars = {}
    for path, prefix in (("scni_nitsche", "BaselineComparison"),
                         ("vc_nsni_nitsche", "NamedComparison")):
        cases = [case for case in result["cases"] if case["path"] == path]
        patch = [case["patch_error"] for case in cases if case["test"] == "patch"]
        scalars[prefix + "PatchError"] = max(patch)
        scalars[prefix + "BalanceError"] = max(case["max_relative_balance_error"] for case in cases)
        for cloud, suffix in (("uniform", "Uniform"), ("perturbed", "Perturbed")):
            matches = [case for case in result["convergence"]
                       if case["path"] == path and case["cloud"] == cloud]
            if len(matches) != 1:
                raise ValueError(f"expected one {path}/{cloud} convergence result")
            scalars[prefix + "Rate" + suffix] = matches[0]["rate"]
            scalars[prefix + "Gate" + suffix] = "passed" if matches[0]["passes"] else "failed"
        if path == "vc_nsni_nitsche":
            # Weakly imposed data: the trace is gated where the solution is
            # reproduced (patch tests) and measured on the manufactured cases.
            scalars[prefix + "TraceError"] = max(case["trace_error"] for case in cases if case["test"] == "patch")
            manufactured = [case for case in cases if case["test"] == "manufactured"]
            scalars[prefix + "ManufacturedTraceMax"] = max(case["weak_trace_error_max"] for case in manufactured)
            for cloud, suffix in (("uniform", "Uniform"), ("perturbed", "Perturbed")):
                seq = [case for case in result["convergence"] if case["path"] == path and case["cloud"] == cloud][0]
                scalars[prefix + "WeakTraceRate" + suffix] = seq["weak_trace_rate"]
                scalars[prefix + "WeakTraceFinest" + suffix] = seq["weak_trace_errors"][-1]
            scalars[prefix + "ConstantMin"] = min(case["penalty_constant_min"] for case in cases)
            scalars[prefix + "ConstantMax"] = max(case["penalty_constant_max"] for case in cases)
            scalars[prefix + "ProjectedResidual"] = max(case["projected_equation_residual"] for case in cases)
            scalars[prefix + "AnisotropicBalanceError"] = max(
                case["max_relative_balance_error"] for case in cases
                if case["test"] == "anisotropic_conservation")
    scalars["BaselineGateOutcome"] = "passed" if result["baseline_passes"] else "failed"
    mus = [abs(c["gauge_multiplier"]) for c in result["cases"]
           if c["path"] == "vc_nsni_nitsche" and c.get("gauge_multiplier") is not None]
    scalars["NamedMaxMeanMultiplier"] = max(mus)
    by_test = {}
    for c in result["cases"]:
        if c["path"] == "vc_nsni_nitsche" and c.get("gauge_multiplier") is not None:
            by_test[c["test"]] = max(by_test.get(c["test"], 0.0), abs(c["gauge_multiplier"]))
    scalars["NamedPatchMeanMultiplier"] = by_test["patch"]
    scalars["NamedManufacturedMeanMultiplier"] = by_test["manufactured"]
    scalars["NamedScalarConservationMeanMultiplier"] = by_test["conservation"]
    double = [c["double_precision_balance"] for c in result["cases"]
              if c["path"] == "vc_nsni_nitsche" and c.get("double_precision_balance") is not None]
    scalars["NamedDoublePrecisionBalance"] = max(double)
    import json as _json
    with open(os.path.join(artifacts.VALIDATION_DIR, "failed", "formulation_comparison_41de66cbdf61.json"),
              encoding="utf-8") as fh:
        old = _json.load(fh)
    if old["results"]["passes"] is not False:
        raise SystemExit("expected the retained double-precision record to be a failed run")
    scalars["OldBalanceRevision"] = old["git_revision"][:7]
    scalars["OldBalanceWorst"] = max(c["max_relative_balance_error"] for c in old["results"]["cases"]
                                     if c["path"] == "vc_nsni_cwf2")
    failed = [c for c in old["results"]["cases"] if c["path"] == "vc_nsni_cwf2" and not c["passes"]]
    scalars["OldFailedCases"] = len(failed)
    scalars["OldFailedScalarCases"] = sum(c["test"] == "conservation" for c in failed)
    scalars["OldFailedTensorCases"] = sum(c["test"] == "anisotropic_conservation" for c in failed)
    import math
    seq = [c for c in result["convergence"] if c["path"] == "scni_nitsche" and c["cloud"] == "perturbed"][0]
    e, n = seq["errors"], seq["sizes"]
    scalars["BaselinePerturbedFirstRate"] = math.log(e[0] / e[1]) / math.log(n[1] / n[0])
    scalars["BaselinePerturbedSecondRate"] = math.log(e[1] / e[2]) / math.log(n[2] / n[1])
    sequences = {tuple(case["sizes"]) for case in result["convergence"]}
    rates = {case["minimum_rate"] for case in result["convergence"]}
    if len(sequences) != 1 or len(rates) != 1:
        raise ValueError("comparison cases disagree on declared convergence gate")
    scalars["ComparisonSizes"] = list(sequences.pop())
    scalars["ComparisonMinRate"] = rates.pop()
    scalars["ComparisonPatchTolerance"] = result["patch_tolerance"]
    scalars["ComparisonBalanceTolerance"] = result["balance_tolerance"]
    anisotropic = [case for case in result["cases"] if case["test"] == "anisotropic_conservation"]
    scalars["NamedComparisonAnisotropy"] = max(case["anisotropy"] for case in anisotropic)
    scalars["NamedComparisonContrast"] = max(case["contrast"] for case in anisotropic)
    scalars["NamedComparisonNullity"] = max(case["nullity"] for case in result["stability"])
    scalars["NamedComparisonConditionNumber"] = max(case["condition_number"] for case in result["stability"])
    eta = {case["eta"] for case in result["cases"] if case.get("eta") is not None}
    scalars["ComparisonEtaSweep"] = sorted(eta)
    return scalars


def emit_formulation_comparison_table(payloads, path):
    values = comparison_scalars(payloads)
    rows = []
    for label, prefix in (("SCNI--Nitsche", "BaselineComparison"),
                          ("VC--NSNI, Nitsche boundary", "NamedComparison")):
        row = [label] + [r"\num{" + latex_value(values[prefix + suffix]) + "}" for suffix in
                        ("PatchError", "RateUniform", "RatePerturbed", "BalanceError")]
        if prefix == "NamedComparison":
            # Comparable with the baseline's double-precision solve.
            row[4] = r"\num{" + latex_value(values["NamedDoublePrecisionBalance"]) + "}"
        if values[prefix + "GatePerturbed"] != "passed":
            row[3] += r"\textsuperscript{$\dagger$}"
        sens = payloads.get("perturbed_sensitivity", {}).get("results", {}).get("summary", {})
        seed = payloads["formulation_comparison"]["results"]["seed"]
        method = "vc_nsni_nitsche" if prefix == "NamedComparison" else "scni_nitsche"
        if sens.get(f"{method}_seed{seed}_monotone") is False:
            row[3] += r"\textsuperscript{$\ddagger$}"
        row.append(r"\num{" + latex_value(values[prefix + "TraceError"]) + "}"
                   if prefix == "NamedComparison" else "{---}")
        rows.append(" & ".join(row) + r" \\")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("% Generated by validation/scripts/emit_paper_macros.py -- do not edit.\n"
                 + "\\providecommand{\\FormulationComparisonTableRows}{%\n" + "\n".join(rows) + "\n}\n")
    return len(rows)



def emit_periodic_results(path, payloads=None):
    """Append recorded full-pressure/transport values; missing or failed is fatal."""
    flow = artifacts.load('periodic_flow_cpu') if payloads is None else payloads['periodic_flow_cpu']
    refinement = artifacts.load('periodic_transport_refinement') if payloads is None else payloads['periodic_transport_refinement']
    for payload in (flow, refinement):
        if payload['results'].get('passed') is not True:
            raise SystemExit('periodic flow/refinement must pass before manuscript emission')
    rows = flow['results']['comparisons']
    finest = max(row['n'] for row in rows)
    selected = {row['solver']: row for row in rows if row['n'] == finest}
    values = {
        'PeriodicFinestN': finest,
        'PeriodicFinalTime': flow['final_time'],
        'PeriodicTimingRepeats': flow['repeats'],
        'PeriodicPressureTolerance': flow['pressure_tolerance'],
        'PeriodicMaxBalance': max(row['max_cell_balance'] for row in rows),
        'PeriodicMaxMassError': max(row['max_water_mass_error'] for row in rows),
        'PeriodicMaxSaturationDifference': max(row['saturation_difference_from_sparse'] for row in rows),
        'PeriodicMaxOperatorDifference': max(row['max_error'] for row in flow['results']['applications']),
        'PeriodicMinimumPressureRate': min(flow['results']['pressure_rates']),
        'PeriodicMaximumPressureRate': max(flow['results']['pressure_rates']),
        'PeriodicSparseTime': selected['sparse-lu']['runtime_median'],
        'PeriodicCGTime': selected['fft-cg']['runtime_median'],
        'PeriodicRelaxationTime': selected['fft-relaxation']['runtime_median'],
        'PeriodicSpatialDtMax': refinement['spatial_dt_max'],
        'PeriodicTemporalN': refinement['temporal_n'],
        'PeriodicPressureGrids': ', '.join(str(row['n']) for row in flow['results']['manufactured_convergence']),
        'PeriodicSpatialReferenceN': refinement['results']['spatial'][0]['reference_n'],
        'PeriodicTemporalReferenceDt': refinement['results']['temporal'][0]['reference_dt'],
    }
    parameters = selected['fft-cg']['parameters']
    for field, macro in [('porosity','PeriodicPorosity'), ('viscosity_ratio','PeriodicViscosityRatio'),
                         ('initial_saturation','PeriodicInitialSaturation'),
                         ('permeability_amplitude','PeriodicPermeabilityAmplitude'),
                         ('well_width','PeriodicWellWidth'), ('support_radius_in_spacings','PeriodicSupport'),
                         ('penalty','PeriodicPenalty'), ('cfl','PeriodicCFL'), ('dt_max','PeriodicDtMax')]:
        values[macro] = parameters[field]
    values['PeriodicInjectionCenter'] = parameters['injection_center']
    values['PeriodicProductionCenter'] = parameters['production_center']
    labels={'sparse-lu': 'Sparse LU', 'fft-cg': 'FC--CG', 'fft-relaxation': 'FC relaxation'}
    timing=[]
    for row in rows:
        timing.append(' & '.join([str(row['n']), labels[row['solver']],
            r'\num{'+repr(row['runtime_median'])+'}', str(row['steps']),
            str(row['pressure_iterations'])])+r' \\')
    refinement_rows=[]
    for kind, key in [('spatial', 'n'), ('temporal', 'dt_max')]:
        for row in refinement['results'][kind]:
            refinement_rows.append(' & '.join([kind.capitalize(),
                r'\num{'+latex_value(row[key])+'}',
                r'\num{'+repr(row['saturation_l1'])+'}',
                r'\num{'+repr(row['saturation_l2'])+'}'])+r' \\')
    with open(path, 'a', encoding='utf-8') as stream:
        stream.write('\n% Full periodic pressure and coupled transport artifacts.\n')
        for name, value in values.items():
            stream.write('\\providecommand{\\'+name+'}{'+latex_value(value)+'}\n')
        for name, table_rows in [('PeriodicTimingRows',timing), ('PeriodicRefinementRows',refinement_rows)]:
            stream.write('\\providecommand{\\'+name+'}{%\n'+'\n'.join(table_rows)+'\n}\n')
    return len(values)



def _num(value):
    return r"\num{" + latex_value(value) + "}"


THETA_WORDS = {2.0: "Two", 3.0: "Three", 4.0: "Four", 6.0: "Six", 8.0: "Eight"}
FLOOR_WORDS = {1.e-8: "Loose", 1.e-12: "Tight"}


def nitsche_scalars(payloads):
    """Computed boundary penalty: constants, definiteness thresholds, sweep and floor study."""
    result = artifacts.fetch(payloads["nitsche_penalty"], "results")
    if result["passes"] is not True:
        raise SystemExit("Nitsche penalty check must explicitly pass before emission")
    values = {}
    theta = result["setup"]["theta"]
    for study, prefix in (("population_first", "NitschePopulationFirst"), ("population_second", "NitschePopulationSecond"),
                          ("sensitivity", "NitscheSensitivity"), ("lattice", "NitscheLattice"),
                          ("one_dimensional", "NitscheOneD")):
        item = result["studies"][study]
        values[prefix + "Clouds"] = item["clouds"]
        values[prefix + "ThetaMin"] = item["theta_threshold_min"]
        values[prefix + "ThetaMedian"] = item["theta_threshold_median"]
        values[prefix + "ThetaMax"] = item["theta_threshold_max"]
        values[prefix + "ConstantMin"] = item["penalty_constant_min"]
        values[prefix + "ConstantMedian"] = item["penalty_constant_median_of_medians"]
        values[prefix + "ConstantNinety"] = item["penalty_constant_p90_median"]
        values[prefix + "ConstantMax"] = item["penalty_constant_max"]
        # gamma_s = theta C_s at the default theta.
        values[prefix + "GammaMin"] = theta * item["penalty_constant_min"]
        values[prefix + "GammaMedian"] = theta * item["penalty_constant_median_of_medians"]
        values[prefix + "GammaNinety"] = theta * item["penalty_constant_p90_median"]
        values[prefix + "GammaMax"] = theta * item["penalty_constant_max"]
    finest = max(result["setup"]["sensitivity_sizes"])
    rows = [r for r in result["thresholds"] if r["study"] == "sensitivity" and r["n"] == finest]
    values["NitscheFinestN"] = finest
    values["NitscheFinestClouds"] = len(rows)
    values["NitscheFinestThetaMin"] = min(r["theta_threshold"] for r in rows)
    values["NitscheFinestThetaMax"] = max(r["theta_threshold"] for r in rows)
    for value, word in THETA_WORDS.items():
        item = result["sweep_summary"][f"theta_{value:g}"]
        if item["theta"] != value:
            raise ValueError("theta sweep summary disagrees with its key")
        prefix = "NitscheSweep" + word
        values[prefix + "DefiniteCases"] = item["positive_definite_cases"]
        values[prefix + "MonotoneSeeds"] = item["monotone_seeds"]
        values[prefix + "MaxNodal"] = item["max_nodal_error"]
        values[prefix + "MaxPatch"] = item["max_affine_patch_error"]
        values[prefix + "MaxBalance"] = item["max_relative_balance_error"]
        for n, size in ((16, "Sixteen"), (32, "ThirtyTwo"), (64, "SixtyFour")):
            values[prefix + "Median" + size] = item[f"median_l2_{n}"]
            values[prefix + "TraceMedian" + size] = item[f"median_weak_trace_l2_{n}"]
    values["NitscheSweepCases"] = result["sweep_summary"][f"theta_{theta:g}"]["cases"]
    for value, word in FLOOR_WORDS.items():
        item = result["range_tolerance_summary"][f"{value:g}"]
        if item["range_tolerance"] != value:
            raise ValueError("range-tolerance summary disagrees with its key")
        prefix = "NitscheFloor" + word
        values[prefix] = value
        values[prefix + "Cases"] = item["cases"]
        values[prefix + "ConstantChange"] = item["max_relative_change"]
        values[prefix + "ConstantChangeSmallest"] = item["min_of_case_max_relative_change"]
        values[prefix + "LargestConstantChange"] = item["largest_constant_relative_change"]
        values[prefix + "LTwoChange"] = item["l2_error_relative_change"]
        values[prefix + "MaxNodalChange"] = item["max_nodal_error_relative_change"]
        values[prefix + "ChangedSegments"] = item["segments_changed_by_one_percent"]
        values[prefix + "Segments"] = item["segments"]
        values[prefix + "ThetaMin"] = item["theta_threshold_min"]
        values[prefix + "ThetaMax"] = item["theta_threshold_max"]
    return values


def emit_fc_results(path, payloads):
    """Bounded FC Darcy, perturbed-cloud sensitivity and pressure-scaling values."""
    ensure_no_failed_checks(payloads)
    lines = ["", "% FC-RKPM bounded Darcy, seed sensitivity and CPU pressure scaling."]
    values = {}
    conv = artifacts.fetch(payloads["fc_darcy_convergence"], "results")
    rows = []
    for case in conv["cases"]:
        direct = ("direct_solve_seconds" in case)
        rows.append(" & ".join([str(case["n"]), _num(case["l2_relative_error"]), str(case["fc_iterations"]),
                                _num(case["fc_setup_seconds"] + case["fc_preconditioner_seconds"]),
                                _num(case["fc_solve_seconds"]),
                                _num(case["direct_assembly_seconds"]) if direct else "{---}",
                                _num(case["direct_solve_seconds"]) if direct else "{---}"]) + r" \\")
    values["FCDarcyFinestN"] = conv["cases"][-1]["n"]
    values["FCDarcyFinestError"] = conv["cases"][-1]["l2_relative_error"]
    values["FCDarcyFinestIterations"] = conv["cases"][-1]["fc_iterations"]
    values["FCDarcyFirstIterations"] = conv["cases"][0]["fc_iterations"]
    values["FCDarcyMinSuccessiveRate"] = min(conv["successive_rates"])
    values["FCDarcyMaxSuccessiveRate"] = max(conv["successive_rates"])
    largest_direct = [c for c in conv["cases"] if "direct_solve_seconds" in c][-1]
    values["FCDarcyCompareN"] = largest_direct["n"]
    values["FCDarcyCompareFCTotal"] = (largest_direct["fc_setup_seconds"] + largest_direct["fc_preconditioner_seconds"]
                                       + largest_direct["fc_solve_seconds"])
    values["FCDarcyCompareDirectTotal"] = largest_direct["direct_assembly_seconds"] + largest_direct["direct_solve_seconds"]
    values["FCDarcyCompareFCApply"] = largest_direct["fc_apply_seconds"]
    values["FCDarcyCompareCSRApply"] = largest_direct["csr_apply_seconds"]
    values["FCDarcyFinestPreconditionerSeconds"] = conv["cases"][-1]["fc_preconditioner_seconds"]
    values["FCDarcyFinestSolveSeconds"] = conv["cases"][-1]["fc_solve_seconds"]
    eq = artifacts.fetch(payloads["fc_darcy_equivalence"], "results")
    values["FCDarcyEquivalenceSizes"] = sorted({c["n"] for c in eq["cases"]})
    values["FCDarcyEquivalenceSupports"] = sorted({c["support_radius_in_spacings"] for c in eq["cases"]})
    values["FCDarcyMaxIterationsEquivalence"] = max(c["fc_iterations"] for c in eq["cases"])
    values["FCDarcyEquivalenceMaxResidual"] = max(c["fc_residual"] for c in eq["cases"])
    values["FCDarcyEquivalenceCount"] = len(eq["cases"])
    values["FCDarcyIterations"] = [c["fc_iterations"] for c in conv["cases"]]
    box_only = [c for c in conv["cases"] if "fc_iterations_box_only" in c]
    values["FCDarcyBoxOnlySizes"] = [c["n"] for c in box_only]
    values["FCDarcyBoxOnlyIterations"] = [c["fc_iterations_box_only"] for c in box_only]
    values["FCDarcyCorrectedIterationsAtBoxOnlySizes"] = [c["fc_iterations"] for c in box_only]
    values["FCDarcyFirstWeakTrace"] = conv["cases"][0]["fc_weak_trace_error_l2"]
    values["FCDarcyFinestWeakTrace"] = conv["cases"][-1]["fc_weak_trace_error_l2"]
    values["FCDarcyFinestPenaltySeconds"] = conv["cases"][-1]["fc_penalty_seconds"]
    values["FCDarcyFinestPreconditionerRank"] = conv["cases"][-1]["preconditioner_rank"]
    values["FCDarcyLatticeConstantMin"] = min(c["penalty_constant_min"] for c in conv["cases"])
    values["FCDarcyLatticeConstantMax"] = max(c["penalty_constant_max"] for c in conv["cases"])
    values["FCDarcyConvergencePenaltyDifference"] = max(
        c["penalty_constant_relative_difference"] for c in conv["cases"] if "penalty_constant_relative_difference" in c)
    values["FCDarcyTimingStatus"] = "reference host" if conv["setup"]["timing_reference_host"] else "local-host provisional"
    values.update(nitsche_scalars(payloads))
    sens = artifacts.fetch(payloads["perturbed_sensitivity"], "results")
    sens_rows = []
    labels = {"scni_nitsche": "SCNI--Nitsche", "vc_nsni_nitsche": "VC--NSNI, Nitsche boundary"}
    for method in ("vc_nsni_nitsche", "scni_nitsche"):
        for n in sens["sizes"]:
            item = sens["summary"][f"{method}_{n}"]
            sens_rows.append(" & ".join([labels[method], str(n), _num(item["median"]), _num(item["minimum"]),
                                         _num(item["maximum"])]) + r" \\")
    for method, prefix in (("vc_nsni_nitsche", "Named"), ("scni_nitsche", "Baseline")):
        monotone = [seed for seed in sens["seeds"] if sens["summary"][f"{method}_seed{seed}_monotone"]]
        values[prefix + "SensitivityMonotoneCount"] = len(monotone)
        worst = max((c for c in sens["cases"] if c["path"] == method), key=lambda c: c["max_nodal_error"])
        values[prefix + "SensitivityWorstNodal"] = worst["max_nodal_error"]
        values[prefix + "SensitivityWorstSeed"] = worst["seed"]
        values[prefix + "SensitivityWorstN"] = worst["n"]
        values[prefix + "SensitivityWorstDistance"] = worst["max_error_boundary_distance_in_spacings"]
        distances = [c["max_error_boundary_distance_in_spacings"] for c in sens["cases"] if c["path"] == method]
        values[prefix + "WorstDistanceMedian"] = float(np.median(distances))
        values[prefix + "WorstWithinOneSpacing"] = sum(d < 1.0 for d in distances)
    values["SensitivityCaseCount"] = len([c for c in sens["cases"] if c["path"] == "vc_nsni_nitsche"])
    clouds = {(c["seed"], c["n"]) for c in sens["cases"]}
    values["SensitivityAllCases"] = len(clouds)
    values["SensitivityMaxPatchError"] = max(c["affine_patch_error"] for c in sens["cases"])
    values["NamedGateCloudPatchSixtyFour"] = [c for c in sens["cases"] if c["path"] == "vc_nsni_nitsche"
                                              and c["seed"] == payloads["formulation_comparison"]["results"]["seed"]
                                              and c["n"] == 64][0]["affine_patch_error"]
    values["AffineReproductionGate"] = driver_constant("check_fft_equivalence.py", r"reproduction_max < ([0-9.eE+-]+)")
    values["IMPESBalanceGateDriver"] = driver_constant("check_periodic_flow.py", r"max_cell_balance'\] < ([0-9.eE+-]+)")
    gate_seed = payloads["formulation_comparison"]["results"]["seed"]
    for method, prefix in (("vc_nsni_nitsche", "Named"), ("scni_nitsche", "Baseline")):
        for n, word in ((32, "ThirtyTwo"), (64, "SixtyFour")):
            case = [c for c in sens["cases"] if c["path"] == method and c["seed"] == gate_seed and c["n"] == n][0]
            values[prefix + "GateCloudMaxNodal" + word] = case["max_nodal_error"]
    values["NamedNonMonotoneCount"] = len(sens["seeds"]) - values["NamedSensitivityMonotoneCount"]
    values["SensitivitySeedCount"] = len(sens["seeds"])
    named_cases = [c for c in sens["cases"] if c["path"] == "vc_nsni_nitsche"]
    values["SensitivityMaxGain"] = sens["summary"]["max_trace_data_gain"]
    values["SensitivityConstantMin"] = min(c["penalty_constant_min"] for c in named_cases)
    values["SensitivityConstantMedianMin"] = min(c["penalty_constant_median"] for c in named_cases)
    values["SensitivityConstantMedianMax"] = max(c["penalty_constant_median"] for c in named_cases)
    values["SensitivityConstantMax"] = max(c["penalty_constant_max"] for c in named_cases)
    values["SensitivityLargeConstant"] = sens["large_constant"]
    values["SensitivityLargeConstantFractionMax"] = max(c["penalty_constant_fraction_large"] for c in named_cases)
    trace_medians = []
    for n, word in ((16, "Sixteen"), (32, "ThirtyTwo"), (64, "SixtyFour")):
        values["SensitivityWeakTraceMedian" + word] = sens["summary"][f"weak_trace_error_l2_median_{n}"]
        values["SensitivityWeakTraceMaxMedian" + word] = sens["summary"][f"weak_trace_error_max_median_{n}"]
        values["NamedSensitivityMedian" + word] = sens["summary"][f"vc_nsni_nitsche_{n}"]["median"]
        values["BaselineSensitivityMedian" + word] = sens["summary"][f"scni_nitsche_{n}"]["median"]
        trace_medians.append(sens["summary"][f"weak_trace_error_l2_median_{n}"])
    values["SensitivityWeakTraceRate"] = float(np.polyfit(np.log(1 / np.asarray([16., 32., 64.])),
                                                          np.log(trace_medians), 1)[0])
    values["SensitivityWeakTraceWorst"] = max(c["weak_trace_error_l2"] for c in named_cases)
    values["SensitivityMaxBalance"] = max(c["max_relative_balance_error"] for c in named_cases)
    seven = {(c["path"], c["n"]): c for c in sens["cases"] if c["seed"] == 7}
    values["NamedSeedSevenSixteen"] = seven[("vc_nsni_nitsche", 16)]["l2_relative_error"]
    values["NamedSeedSevenGainSixtyFour"] = seven[("vc_nsni_nitsche", 64)]["trace_data_gain"]
    values["NamedSeedSevenThirtyTwo"] = seven[("vc_nsni_nitsche", 32)]["l2_relative_error"]
    values["NamedSeedSevenSixtyFour"] = seven[("vc_nsni_nitsche", 64)]["l2_relative_error"]
    values["BaselineSeedSevenThirtyTwo"] = seven[("scni_nitsche", 32)]["l2_relative_error"]
    values["BaselineSeedSevenSixtyFour"] = seven[("scni_nitsche", 64)]["l2_relative_error"]
    import json
    # Superseded CWF-II point-constraint record (validation/superseded/), read
    # verbatim so that the manuscript can state what the Nitsche boundary replaced.
    old_dir = os.path.join(artifacts.VALIDATION_DIR, "superseded", "cwf2_point_constraints_2026-12-15")
    with open(os.path.join(old_dir, "perturbed_sensitivity.json"), encoding="utf-8") as stream:
        old = json.load(stream)["results"]
    old_cases = [c for c in old["cases"] if c["path"] == "vc_nsni_cwf2"]
    old_seven = {c["n"]: c for c in old_cases if c["seed"] == 7}
    values["SupersededSeedSevenThirtyTwo"] = old_seven[32]["l2_relative_error"]
    values["SupersededSeedSevenSixtyFour"] = old_seven[64]["l2_relative_error"]
    values["SupersededWorstNodal"] = max(c["max_nodal_error"] for c in old_cases)
    old_monotone = 0
    for seed in sorted({c["seed"] for c in old_cases}):
        errs = [c["l2_relative_error"] for c in sorted((c for c in old_cases if c["seed"] == seed), key=lambda c: c["n"])]
        old_monotone += all(b < a for a, b in zip(errs, errs[1:]))
    values["SupersededMonotoneCount"] = old_monotone
    with open(os.path.join(old_dir, "fc_darcy_convergence.json"), encoding="utf-8") as stream:
        old_fc = json.load(stream)["results"]["cases"]
    values["SupersededFCFirstIterations"] = old_fc[0]["fc_iterations"]
    values["SupersededFCFinestIterations"] = old_fc[-1]["fc_iterations"]
    failed = os.path.join(artifacts.VALIDATION_DIR, "failed",
                          "fft_equivalence_output_relative_metric_2026-12-14.json")
    with open(failed, encoding="utf-8") as stream:
        record = json.load(stream)
    if record["results"]["passes"] is not False:
        raise SystemExit("expected the retained output-relative FC record to be a failed run")
    values["FCFailedOutputRelative"] = record["results"]["bounded_fields"]["smooth"]["implicit_gradient_derivative"]
    values["FCFailedOutputTolerance"] = record["results"]["setup"]["tolerance"]
    timing = artifacts.fetch(payloads["fft_equivalence"], "results.timing")
    supports = sorted({c["support_radius_in_spacings"] for c in timing})
    faster = sorted((c["support_radius_in_spacings"], c["n"]) for c in timing if c["csr_to_fc_ratio"] > 1)
    values["FCTimingFasterCases"] = (", ".join(f"$({a:g},{n})$" for a, n in faster) if faster else "none")
    values["FCTimingFasterCount"] = len(faster)
    values["FCTimingCaseCount"] = len(timing)
    values["FCTimingMaxSupport"] = max(c["support_radius_in_spacings"] for c in timing)
    values["FCTimingMinRatio"] = min(c["csr_to_fc_ratio"] for c in timing)
    values["FCTimingMaxRatio"] = max(c["csr_to_fc_ratio"] for c in timing)
    setup = [c["direct_setup_seconds"] / c["fc_setup_seconds"] for c in timing]
    values["FCSetupRatioMin"] = min(setup)
    values["FCSetupRatioMax"] = max(setup)
    fc_times = [c["fc_gradient_seconds"] for c in timing if c["n"] == max(c2["n"] for c2 in timing if c2["support_radius_in_spacings"] == supports[-1])]
    values["FCTimingCompareN"] = max(c["n"] for c in timing if c["support_radius_in_spacings"] == supports[-1])
    values["FCTimingFlatMin"] = min(fc_times)
    values["FCTimingFlatMax"] = max(fc_times)
    scaling = artifacts.fetch(payloads["pressure_scaling"], "results")
    table = {}
    for row in scaling["rows"]:
        table.setdefault(row["n"], {})[row["method"]] = row
    scale_rows = []
    for n in sorted(table):
        entry = table[n]
        cells = [str(n * n)]
        for method in ("sparse-lu", "cg", "relaxation"):
            cells.append(_num(entry[method]["runtime_median"]) if method in entry else "{---}")
        cells += [str(entry["cg"]["iterations"]), str(entry["relaxation"]["iterations"])]
        scale_rows.append(" & ".join(cells) + r" \\")
    finest = max(table)
    values["ScalingFinestN"] = finest
    values["ScalingFinestNodes"] = finest * finest
    values["ScalingFinestUnknowns"] = 2 * finest * finest
    values["ScalingCGTime"] = table[finest]["cg"]["runtime_median"]
    values["ScalingRelaxationTime"] = table[finest]["relaxation"]["runtime_median"]
    values["ScalingCGIterations"] = table[finest]["cg"]["iterations"]
    values["ScalingRelaxationIterations"] = table[finest]["relaxation"]["iterations"]
    largest_lu = max(n for n in table if "sparse-lu" in table[n])
    values["ScalingLUN"] = largest_lu
    values["ScalingLUTime"] = table[largest_lu]["sparse-lu"]["runtime_median"]
    values["ScalingLUCGTime"] = table[largest_lu]["cg"]["runtime_median"]
    values["ScalingMaxResidual"] = max(r["residual"] for r in scaling["rows"])
    values["ScalingMaxBalance"] = max(r["balance"] for r in scaling["rows"])
    values["ScalingBalanceRatio"] = max(r["balance"] / r["balance_limit"] for r in scaling["rows"])
    values["ScalingBalanceFactor"] = scaling["gates"]["balance_factor"]
    values["ScalingBalanceLimitMin"] = min(r["balance_limit"] for r in scaling["rows"])
    values["ScalingBalanceLimitMax"] = max(r["balance_limit"] for r in scaling["rows"])
    with open(os.path.join(artifacts.VALIDATION_DIR, "failed",
                           "hamilton_fc_smoke_absolute_balance_gate_2026-12-14.json"), encoding="utf-8") as fh:
        smoke = json.load(fh)
    if smoke["passed"] is not False:
        raise SystemExit("expected the retained absolute-balance smoke record to be a failed run")
    values["SmokeBalance"] = max(r["balance"] for r in smoke["rows"])
    with open(os.path.join(artifacts.VALIDATION_DIR, "failed", "balance_bound_history_2026-12-14.json"),
              encoding="utf-8") as fh:
        history = json.load(fh)
    values["OriginalBalanceBound"] = history["original_absolute_balance_bound"]
    values["IMPESBalanceBound"] = history["impes_absolute_balance_bound"]
    values["SmokeN"] = max(r["n"] for r in smoke["rows"])
    values["ScalingPressureDifference"] = max(r["pressure_difference_from_cg"] for r in scaling["rows"])
    with open(path, "a", encoding="utf-8") as stream:
        stream.write("\n".join(lines) + "\n")
        for name, value in values.items():
            stream.write("\\providecommand{\\" + name + "}{" + latex_value(value) + "}\n")
        for name, table_rows in (("FCDarcyTableRows", rows), ("SensitivityTableRows", sens_rows),
                                 ("ScalingTimingRows", scale_rows)):
            stream.write("\\providecommand{\\" + name + "}{%\n" + "\n".join(table_rows) + "\n}\n")
    return len(values)


HAMILTON_FC = os.path.join(artifacts.VALIDATION_DIR, "hardware", "hamilton-fc-20261214", "summary.json")


def emit_hamilton_fc(path):
    """Same-host CPU/HIP FC pressure solves (archived hardware evidence)."""
    import json
    import hashlib
    with open(HAMILTON_FC, encoding="utf-8") as stream:
        record = json.load(stream)
    if record.get("passed") is not True or record.get("hip") is not True:
        raise SystemExit("Hamilton FC hardware record missing, not HIP, or failed")
    sources = record["source_sha256"]
    for name, digest in sources.items():
        if name.startswith("rkpm/") or name.startswith("validation/"):
            with open(os.path.join(artifacts.ROOT, name), "rb") as fh:
                if hashlib.sha256(fh.read()).hexdigest() != digest:
                    raise SystemExit(f"Hamilton FC record was produced from a different {name}")
    rows = record["rows"]
    table = {}
    for r in rows:
        table.setdefault(r["n"], {})[(r["device"], r["method"])] = r
    lines, values = [], {}
    for n in sorted(table):
        e = table[n]
        cells = [str(n * n)] + [_num(e[(d, m)]["runtime_median"]) for m in ("cg", "relaxation") for d in ("cpu", "cuda")]
        cells += [_num(e[("cpu", m)]["runtime_median"] / e[("cuda", m)]["runtime_median"]) for m in ("cg", "relaxation")]
        lines.append(" & ".join(cells) + r" \\")
    finest = max(table)
    values["HamiltonFCDevice"] = record["device"]
    with open(os.path.join(os.path.dirname(HAMILTON_FC), "environment.txt"), encoding="utf-8") as fh:
        model = [l.split(":", 1)[1].strip() for l in fh if l.startswith("Model name")]
    values["HamiltonCPUModel"] = (model[0].split(" w/")[0] if model else "unrecorded")
    values["HamiltonFCCuPy"] = record["cupy"]
    values["HamiltonFCRepeats"] = record["repeats"]
    values["HamiltonFCGrids"] = ", ".join(str(n) for n in sorted(table))
    values["HamiltonFCFinestN"] = finest
    values["HamiltonFCCGSpeedup"] = table[finest][("cpu", "cg")]["runtime_median"] / table[finest][("cuda", "cg")]["runtime_median"]
    values["HamiltonFCRelaxationSpeedup"] = (table[finest][("cpu", "relaxation")]["runtime_median"]
                                            / table[finest][("cuda", "relaxation")]["runtime_median"])
    values["HamiltonFCCGGPUTime"] = table[finest][("cuda", "cg")]["runtime_median"]
    values["HamiltonFCCGCPUTime"] = table[finest][("cpu", "cg")]["runtime_median"]
    values["HamiltonFCPressureDifference"] = max(r["cpu_gpu_pressure_difference"] for r in rows)
    values["HamiltonFCOperatorDifference"] = max(r["cpu_gpu_operator_relative_difference"] for r in rows)
    values["HamiltonFCMaxResidual"] = max(r["residual"] for r in rows)
    values["HamiltonFCBalanceRatio"] = max(r["balance"] / r["balance_limit"] for r in rows)
    smaller = [n for n in sorted(table) if table[n][("cuda", "cg")]["runtime_median"] > table[n][("cpu", "cg")]["runtime_median"]]
    values["HamiltonFCCPUFasterGrids"] = ", ".join(str(n) for n in smaller) if smaller else "none"
    smaller_r = [n for n in sorted(table) if table[n][("cuda", "relaxation")]["runtime_median"] > table[n][("cpu", "relaxation")]["runtime_median"]]
    values["HamiltonFCCPUFasterGridsRelaxation"] = ", ".join(str(n) for n in smaller_r) if smaller_r else "none"
    if smaller == smaller_r:
        values["HamiltonFCCPUFasterSentence"] = (f"One CPU thread remains faster for both solvers on the lattice with {values['HamiltonFCCPUFasterGrids']} particles per side."
                                                 if smaller else "The GPU is faster on every lattice.")
    else:
        values["HamiltonFCCPUFasterSentence"] = (f"One CPU thread remains faster on the lattices with {values['HamiltonFCCPUFasterGrids']} (CG) and "
                                                 f"{values['HamiltonFCCPUFasterGridsRelaxation']} (relaxation) particles per side.")
    impes_path = os.path.join(os.path.dirname(HAMILTON_FC), "impes.json")
    with open(impes_path, encoding="utf-8") as stream:
        impes = json.load(stream)
    if impes.get("passed") is not True or impes.get("hip") is not True:
        raise SystemExit("Hamilton FC IMPES record missing, not HIP, or failed")
    for name, digest in impes["source_sha256"].items():
        if name.startswith("rkpm/"):
            with open(os.path.join(artifacts.ROOT, name), "rb") as fh:
                if hashlib.sha256(fh.read()).hexdigest() != digest:
                    raise SystemExit(f"Hamilton IMPES record was produced from a different {name}")
    run = {(r["n"], r["device"]): r for r in impes["rows"]}
    grids = sorted({r["n"] for r in impes["rows"]})
    impes_lines = []
    for n in grids:
        c, g = run[(n, "cpu")], run[(n, "cuda")]
        impes_lines.append(" & ".join([str(n * n), str(c["steps"]), _num(c["runtime_seconds"]),
                                       _num(g["runtime_seconds"]), _num(c["runtime_seconds"] / g["runtime_seconds"]),
                                       _num(c["cpu_gpu_saturation_difference"])]) + r" \\")
    values["HamiltonIMPESGrids"] = ", ".join(str(n) for n in grids)
    values["HamiltonIMPESFinalTime"] = impes["final_time"]
    values["HamiltonIMPESFinestN"] = grids[-1]
    values["HamiltonIMPESSpeedup"] = run[(grids[-1], "cpu")]["runtime_seconds"] / run[(grids[-1], "cuda")]["runtime_seconds"]
    values["HamiltonIMPESSaturationDifference"] = max(r["cpu_gpu_saturation_difference"] for r in impes["rows"])
    values["HamiltonIMPESMassError"] = max(r["max_water_mass_error"] for r in impes["rows"])
    with open(path, "a", encoding="utf-8") as stream:
        stream.write("\\providecommand{\\HamiltonIMPESRows}{%\n" + "\n".join(impes_lines) + "\n}\n")
        stream.write("\n% Hamilton same-host CPU/HIP FC pressure solves.\n")
        for name, value in values.items():
            stream.write("\\providecommand{\\" + name + "}{" + latex_value(value) + "}\n")
        stream.write("\\providecommand{\\HamiltonFCRows}{%\n" + "\n".join(lines) + "\n}\n")
    return len(values)


def main():
    payloads = load_all()
    out = os.path.join(artifacts.ROOT, "paper", "generated")
    os.makedirs(out, exist_ok=True)

    n_macros = emit_scalars(payloads, os.path.join(out, "results_macros.tex"))
    n_macros += emit_periodic_results(os.path.join(out, "results_macros.tex"), payloads)
    n_macros += emit_fc_results(os.path.join(out, "results_macros.tex"), payloads)
    n_macros += emit_hamilton_fc(os.path.join(out, "results_macros.tex"))
    n_conv = emit_convergence_table(payloads, os.path.join(out, "convergence_table.tex"))
    n_cons = emit_conservation_table(payloads, os.path.join(out, "conservation_table.tex"))
    n_fft = emit_fft_timing_table(payloads, os.path.join(out, "fft_timing_table.tex"))
    n_comparison = emit_formulation_comparison_table(payloads, os.path.join(out, "formulation_comparison_table.tex"))

    revisions = {name: payloads[name]["git_revision"] for name in REQUIRED_ARTIFACTS}
    unique = set(revisions.values())
    print(f"wrote {n_macros} macros to paper/generated/results_macros.tex")
    print(f"wrote {n_conv} convergence rows to paper/generated/convergence_table.tex")
    print(f"wrote {n_cons} conservation rows to paper/generated/conservation_table.tex")
    print(f"wrote {n_fft} timing rows to paper/generated/fft_timing_table.tex")
    print(f"wrote {n_comparison} formulation rows to paper/generated/formulation_comparison_table.tex")
    print(f"artifact revisions: {sorted(unique)}")
    sources = {str(sorted(payloads[name].get("numerical_source_sha256", {}).items())) for name in REQUIRED_ARTIFACTS}
    if len(unique) != 1 or "unknown" in unique or len(sources) != 1:
        print("WARNING: artifacts were not all produced from the same numerical source")


if __name__ == "__main__":
    main()
