# Archived same-host CPU/HIP pressure solves

Status: pending — recipe traced and existing artifact audited; numerical/figure regeneration was not rerun during site setup.

Verification category: **implementation**. No physical validation is claimed.

This table reads validation/hardware/hamilton-fc-20261214/summary.json, with matched operator and pressure tolerances. Setup and transfer time are excluded from these solve timings. The separate CPU development workstation is not a same-host comparator. Legacy device="cuda" denotes the HIP path on this recorded hardware.

## Trace

tab:hamilton-fc → validation/scripts/emit_paper_macros.py → validation/hardware/hamilton-fc-20261214/summary.json → experiments/hamilton_fc/run.py → rkpm/spectral_pressure.py, rkpm/periodic_flow.py, rkpm/fcrkpm.py

The complete file inventory below includes geometry, windows, artifact helpers, environment, generated table macros and the pinned figure export helper. All numerical parameters, seeds and tolerances live in the listed driver, and all recorded digits remain in its JSON. No ignored input copies are needed.

## Reproduce

Follow the environment setup page linked from the Reproduce index (examples/SETUP.md in the repository). Run from the canonical repository root in a separately authorized numerical reproduction session; these commands write numerical evidence, generated TeX and/or figures and were **not executed as part of the protected site task**.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
export MPLCONFIGDIR="$PWD/.agent-runtime/matplotlib"
mkdir -p "$MPLCONFIGDIR"
python experiments/hamilton_fc/run.py .agent-runtime/hamilton-fc-new-hamilton-pressure --grids 64 128 256 512 1024 --repeats 3
python3 tools/run_project_python.py validation/scripts/emit_paper_macros.py
```

Cost: Optional hardware experiment; AMD Radeon 8060S with ROCm/HIP and one CPU thread.

Outputs: a fresh hardware output directory, not an overwrite of the archived evidence; the emitter updates paper/generated/. Existing failed evidence must remain in validation/failed/; preserve any newly failed run before retrying a driver that overwrites its main artifact.

## Evidence and limits

The archive records exact source SHA-256 hashes and HIP/device observations. Compare these before any new hardware run. The emitter reads the fixed archive path; a fresh run does not replace the published archive or automatically change the table.

Infrastructure checked during site setup: the existing artifact inventory, generated table bytes and provenance hashes passed the repository audit. The 134-test suite passed. This does not constitute a fresh full recipe run. Hardware experiments were not rerun.
