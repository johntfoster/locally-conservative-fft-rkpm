# Perturbed-cloud pressure sensitivity

Status: pending — recipe traced and existing artifact audited; numerical/figure regeneration was not rerun during site setup.

Verification category: **convergence**. No physical validation is claimed.

Both paths use the same seeded perturbed clouds. The uniform FC sequence in the left panel is a separate artifact. Nonmonotone sequences remain visible; neither plot nor table establishes general irregular-cloud convergence.

## Trace

fig:sensitivity, tab:sensitivity → scripts/plot_validation.py → validation/perturbed_sensitivity.json, validation/fc_darcy_convergence.json, validation/formulation_comparison.json → validation/scripts/check_perturbed_sensitivity.py, validation/scripts/check_fc_darcy.py, validation/scripts/check_formulation_comparison.py → rkpm/domains.py, rkpm/kernel.py, rkpm/nsni.py, rkpm/cwf.py, rkpm/fc_darcy.py, rkpm/eg.py

The complete file inventory below includes geometry, windows, artifact helpers, environment, generated table macros and the pinned figure export helper. All numerical parameters, seeds and tolerances live in the listed driver, and all recorded digits remain in its JSON. No ignored input copies are needed.

## Reproduce

Follow the environment setup page linked from the Reproduce index (examples/SETUP.md in the repository). Run from the canonical repository root in a separately authorized numerical reproduction session; these commands write numerical evidence, generated TeX and/or figures and were **not executed as part of the protected site task**.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
export MPLCONFIGDIR="$PWD/.agent-runtime/matplotlib"
mkdir -p "$MPLCONFIGDIR"
python3 tools/run_project_python.py validation/scripts/check_perturbed_sensitivity.py
python3 tools/run_project_python.py validation/scripts/check_fc_darcy.py
python3 tools/run_project_python.py validation/scripts/check_formulation_comparison.py
python3 tools/run_project_python.py -c 'import scripts.plot_validation as p; p.texfig.setup(); p.sensitivity()'
python3 tools/run_project_python.py validation/scripts/emit_paper_macros.py
```

Cost: CPU; multiple seeds and bounded solves up to n=256; substantial runtime.

Outputs: validation/perturbed_sensitivity.json and .csv, validation/fc_darcy_convergence.json and .csv, validation/formulation_comparison.json and .csv; figures/perturbed_sensitivity (.pgf/.pdf and any raster panels); the emitter updates paper/generated/. Existing failed evidence must remain in validation/failed/; preserve any newly failed run before retrying a driver that overwrites its main artifact.

## Evidence and limits

Recorded parent revisions (source digests in each artifact identify the exact numerical inputs):

- perturbed_sensitivity: `fc61b0a724667623278f35ed3fcaf5bb4fb4d87e`.
- fc_darcy_convergence: `fc61b0a724667623278f35ed3fcaf5bb4fb4d87e`.
- formulation_comparison: `fc61b0a724667623278f35ed3fcaf5bb4fb4d87e`.

Infrastructure checked during site setup: the existing artifact inventory, generated table bytes and provenance hashes passed the repository audit. The 134-test suite passed. This does not constitute a fresh full recipe run. Hardware experiments were not rerun.
