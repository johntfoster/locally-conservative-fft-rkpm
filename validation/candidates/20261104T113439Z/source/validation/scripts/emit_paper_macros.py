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
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from rkpm import artifacts  # noqa: E402

REQUIRED_ARTIFACTS = (
    "patch_test",
    "manufactured_convergence",
    "cellwise_conservation",
    "stabilization_spectrum",
    "fft_equivalence",
    "buckley_leverett",
    "formulation_comparison",
    "periodic_flow_cpu",
    "periodic_transport_refinement",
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
    ("fft_equivalence", "results.setup.timing_support_factors", "TimingRadiusFactors"),
    ("fft_equivalence", "results.setup.timing_sizes_2d", "TimingSizes"),
    ("fft_equivalence", "results.setup.timing_repeats", "TimingRepeats"),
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
    ("fft_equivalence", "results.grid_n_per_direction", "FFTGridN"),
    ("fft_equivalence", "results.fft_max_relative_error", "FFTMaxRelError"),
    ("fft_equivalence", "results.derivative_max_relative_error", "FFTDerivativeMaxRelError"),
    ("fft_equivalence", "results.derivative_stencil_vs_rkpm_error", "FFTDerivativeStencilError"),
    ("fft_equivalence", "results.boundary_fraction_within_radius", "FFTBoundaryFraction"),
    ("buckley_leverett", "results.bl_error_front_speed", "BLErrorFrontSpeed"),
    ("buckley_leverett", "results.bl_mass_balance_error", "BLMassBalanceError"),
    ("buckley_leverett", "results.bl_grid_n", "BLGridN"),
    ("buckley_leverett", "results.bl_final_time", "BLFinalTime"),
    ("buckley_leverett", "results.profile_dimensionless_time", "BLProfileTime"),
    ("buckley_leverett", "results.welge_speed", "BLWelgeSpeed"),
    ("buckley_leverett", "results.discrete_front_speed", "BLDiscreteFrontSpeed"),
)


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
    """Measured cached-operator speedups, never claimed as universal."""
    ensure_no_failed_checks(payloads)
    cases = artifacts.fetch(payloads["fft_equivalence"], "results.timing_crossover")
    grouped = {}
    for case in cases:
        key = (case["support_radius_in_spacings"], case["m"])
        grouped.setdefault(key, {})[case["operator"]] = case["speedup"]
    rows = []
    for (radius, m), operators in sorted(grouped.items()):
        rows.append(" & ".join(latex_value(value) for value in
                    (radius, m, operators["interpolation"], operators["gradient_x"])) + r" \\")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("% Generated by validation/scripts/emit_paper_macros.py -- do not edit.\n"
                 + "\\providecommand{\\FFTTimingTableRows}{%\n" + "\n".join(rows) + "\n}\n")
    return len(rows)


def comparison_scalars(payloads):
    """Aggregate recorded comparison quantities, never infer acceptance."""
    ensure_no_failed_checks(payloads)
    result = artifacts.fetch(payloads["formulation_comparison"], "results")
    if result["passes"] is not True:
        raise SystemExit("formulation comparison must explicitly pass before emission")
    for group in ("cases", "convergence", "algebra", "stability"):
        if not result[group] or any(item.get("passes") is not True for item in result[group]):
            raise SystemExit(f"formulation comparison {group} contains missing/failed evidence")
    scalars = {}
    for path, prefix in (("scni_nitsche", "BaselineComparison"),
                         ("vc_nsni_cwf2", "NamedComparison")):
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
        if path == "vc_nsni_cwf2":
            scalars[prefix + "TraceError"] = max(case["trace_error"] for case in cases)
            scalars[prefix + "ProjectedResidual"] = max(case["projected_equation_residual"] for case in cases)
            scalars[prefix + "AnisotropicBalanceError"] = max(
                case["max_relative_balance_error"] for case in cases
                if case["test"] == "anisotropic_conservation")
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
    return scalars


def emit_formulation_comparison_table(payloads, path):
    values = comparison_scalars(payloads)
    rows = []
    for label, prefix in (("SCNI--Nitsche", "BaselineComparison"),
                          ("VC--NSNI/CWF--II", "NamedComparison")):
        row = [label] + [latex_value(values[prefix + suffix]) for suffix in
                        ("PatchError", "RateUniform", "RatePerturbed", "BalanceError")]
        row.append(latex_value(values[prefix + "TraceError"]) if prefix == "NamedComparison" else "{---}")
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
    labels={'sparse-lu': 'Sparse LU', 'fft-cg': 'FFT--CG', 'fft-relaxation': 'FFT relaxation'}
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



def emit_hamilton_results(path, root=None):
    """Append only validated, archived same-host CPU/HIP observations."""
    from pathlib import Path
    from scripts.check_hamilton_evidence import check, ROOT
    protocol, hardware, rows, difference = check(ROOT if root is None else Path(root))
    all_rows = list(rows['cpu'].values()) + list(rows['cuda'].values())
    values = {
        'HamiltonRepeats': protocol['repeats'],
        'HamiltonWarmupTime': protocol['warmup_final_time'],
        'HamiltonDevice': hardware['device_properties']['name'],
        'HamiltonCuPy': hardware['cupy'],
        'HamiltonCrossDeviceDifference': difference,
        'HamiltonMaxSaturationDifference': max(r['saturation_difference_from_sparse'] for r in all_rows),
        'HamiltonMaxBalance': max(r['max_cell_balance'] for r in all_rows),
        'HamiltonMaxMassError': max(r['max_water_mass_error'] for r in all_rows),
    }
    table=[]
    for n in protocol['grids']:
        # Preserve both independent sparse-reference batches as a range.
        sparse = [rows[d][n,'sparse-lu']['runtime_median'] for d in ('cpu','cuda')]
        fields = [str(n), r'\num{'+repr(min(sparse))+r'}--\num{'+repr(max(sparse))+'}']
        for device, solver in [('cpu','fft-cg'),('cuda','fft-cg'),('cpu','fft-relaxation'),('cuda','fft-relaxation')]:
            fields.append(r'\num{'+repr(rows[device][n,solver]['runtime_median'])+'}')
        table.append(' & '.join(fields)+r' \\')
    with open(path, 'a', encoding='utf-8') as stream:
        stream.write('\n% Same-host CPU/HIP experiment, archived with its execution protocol.\n')
        for name,value in values.items():
            stream.write('\\providecommand{\\'+name+'}{'+latex_value(value)+'}\n')
        stream.write('\\providecommand{\\HamiltonTimingRows}{%\n'+'\n'.join(table)+'\n}\n')
    return len(values)



def emit_scaling_results(path, root=None):
    """Generate all million-node manuscript quantities from validated JSON."""
    from pathlib import Path
    from scripts.check_scaling_evidence import check, ROOT
    protocol, rows = check(ROOT if root is None else Path(root))
    import json
    inventory = json.loads((Path(ROOT if root is None else root)/
        'validation/hardware/hamilton-scaling-20260926/cpu-inventory.json').read_text())
    model = next(item['data'] for item in inventory['lscpu'] if item['field']=='Model name:')
    finest = max(protocol['grids'])
    values = {
        'ScalingCPUModelNumber': model.split('MAX+ ')[1].split()[0],
        'ScalingFinestN': finest, 'ScalingFinestNodes': finest**2,
        'ScalingFinestUnknowns': 2*finest**2, 'ScalingRepeats': protocol['repeats'],
        'ScalingTolerance': protocol['pressure_rtol'],
        'ScalingMaxResidual': max(max(r['residuals']) for r in rows.values()),
        'ScalingMaxBalance': max(r['balance_max'] for r in rows.values()),
        'ScalingPressureDifference': max(r['cpu_gpu_pressure_difference'] for r in rows.values() if r['device']=='cuda'),
        'ScalingGrids': ', '.join(str(n) for n in protocol['grids']),
    }
    for method, label in [('cg','CG'), ('relaxation','Relaxation')]:
        c,g=[rows[finest,d,method] for d in ('cpu','cuda')]
        values['Scaling'+label+'Speedup'] = c['runtime_median']/g['runtime_median']
        values['Scaling'+label+'CPUTime'] = c['runtime_median']
        values['Scaling'+label+'GPUTime'] = g['runtime_median']
        values['Scaling'+label+'Iterations'] = c['iterations'][0]
    table=[]
    for n in protocol['grids']:
        fields=[str(n*n)]
        for method in ('cg','relaxation'):
            fields.extend(r'\num{'+repr(rows[n,d,method]['runtime_median'])+'}' for d in ('cpu','cuda'))
        table.append(' & '.join(fields)+r' \\')
    with open(path,'a',encoding='utf-8') as stream:
        stream.write('\n% Archived million-node CPU/HIP pressure scaling.\n')
        for name,value in values.items():
            stream.write('\\providecommand{\\'+name+'}{'+latex_value(value)+'}\n')
        stream.write('\\providecommand{\\ScalingTimingRows}{%\n'+'\n'.join(table)+'\n}\n')
    return len(values)



def emit_full_impes_results(path, root=None):
    """Append single-run full-trajectory quantities only after archive checks."""
    from pathlib import Path
    from scripts.check_full_impes_evidence import check, ROOT
    protocol, rows, comparisons = check(ROOT if root is None else Path(root))
    values = {
        'FullIMPESNodes': protocol['nodes'],
        'FullIMPESN': protocol['n'],
        'FullIMPESUnknowns': protocol['pressure_coefficients'],
        'FullIMPESFinalTime': protocol['final_time'],
        'FullIMPESRepeats': protocol['repeats'],
        'FullIMPESMaxResidual': max(r['max_pressure_residual'] for r in rows.values()),
        'FullIMPESMaxBalance': max(r['max_cell_balance'] for r in rows.values()),
        'FullIMPESMaxMassError': max(r['max_water_mass_error'] for r in rows.values()),
        'FullIMPESSaturationDifference': max(r['saturation_difference'] for r in comparisons.values()),
        'FullIMPESPressureDifference': max(r['pressure_difference'] for r in comparisons.values()),
    }
    table = []
    for solver, label, macro in [('fft-cg', 'FFT--CG', 'CG'),
                                 ('fft-relaxation', 'FFT relaxation', 'Relaxation')]:
        c, g = [rows[d, solver] for d in ('cpu', 'cuda')]
        values['FullIMPES'+macro+'Speedup'] = c['runtime_seconds']/g['runtime_seconds']
        for device, device_label in [('cpu', 'CPU'), ('cuda', 'GPU')]:
            row = rows[device, solver]
            values['FullIMPES'+macro+device_label+'Time'] = row['runtime_seconds']
            values['FullIMPES'+macro+device_label+'Steps'] = row['steps']
            table.append(' & '.join([label, device_label,
                r'\num{'+repr(row['runtime_seconds'])+'}',
                r'\num{'+repr(row['pressure_seconds'])+'}',
                str(row['steps']), str(row['pressure_iterations'])])+r' \\')
    with open(path, 'a', encoding='utf-8') as stream:
        stream.write('\n% Full million-node IMPES single-run CPU/HIP comparison.\n')
        for name, value in values.items():
            stream.write('\\providecommand{\\'+name+'}{'+latex_value(value)+'}\n')
        stream.write('\\providecommand{\\FullIMPESTimingRows}{%\n'+'\n'.join(table)+'\n}\n')
    return len(values)


def main():
    payloads = load_all()
    out = os.path.join(artifacts.ROOT, "paper", "generated")
    os.makedirs(out, exist_ok=True)

    n_macros = emit_scalars(payloads, os.path.join(out, "results_macros.tex"))
    n_macros += emit_periodic_results(os.path.join(out, "results_macros.tex"), payloads)
    n_macros += emit_hamilton_results(os.path.join(out, "results_macros.tex"))
    n_macros += emit_scaling_results(os.path.join(out, "results_macros.tex"))
    n_macros += emit_full_impes_results(os.path.join(out, "results_macros.tex"))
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
    if len(unique) != 1 or "unknown" in unique:
        print("WARNING: artifacts were not all produced from the same commit")


if __name__ == "__main__":
    main()
