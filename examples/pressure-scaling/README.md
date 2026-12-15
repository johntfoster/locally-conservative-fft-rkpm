# Periodic pressure solver scaling

Status: pending — recipe traced and existing artifact audited; numerical/figure regeneration was not rerun during site setup.

Verification category: **implementation**. No physical validation is claimed.

The initial displacement mobility and balanced Gaussian wells are held fixed. Every solve starts from zero and must meet the recorded residual, balance and solution-agreement gates. Earlier failed absolute-balance gates remain archived. Timing alone is not accuracy or physical validation.

## Trace

fig:pressure-scaling, tab:scaling → scripts/plot_validation.py → validation/pressure_scaling.json → validation/scripts/check_pressure_scaling.py → rkpm/periodic_flow.py, rkpm/spectral_pressure.py, rkpm/fcrkpm.py

The complete file inventory below includes geometry, windows, artifact helpers, environment, generated table macros and the pinned figure export helper. All numerical parameters, seeds and tolerances live in the listed driver, and all recorded digits remain in its JSON. No ignored input copies are needed.

## Reproduce

Follow the environment setup page linked from the Reproduce index (examples/SETUP.md in the repository). Run from the canonical repository root in a separately authorized numerical reproduction session; these commands write numerical evidence, generated TeX and/or figures and were **not executed as part of the protected site task**.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
export MPLCONFIGDIR="$PWD/.agent-runtime/matplotlib"
mkdir -p "$MPLCONFIGDIR"
python3 tools/run_project_python.py validation/scripts/check_pressure_scaling.py
python3 tools/run_project_python.py -c 'import scripts.plot_validation as p; p.texfig.setup(); p.pressure_scaling()'
python3 tools/run_project_python.py validation/scripts/emit_paper_macros.py
```

Cost: CPU; grids through 1024², sparse LU only through 256²; expensive.

Outputs: validation/pressure_scaling.json and .csv; figures/pressure_scaling (.pgf/.pdf and any raster panels); the emitter updates paper/generated/. Existing failed evidence must remain in validation/failed/; preserve any newly failed run before retrying a driver that overwrites its main artifact.

## Evidence and limits

Recorded parent revisions (source digests in each artifact identify the exact numerical inputs):

- pressure_scaling: `fc61b0a724667623278f35ed3fcaf5bb4fb4d87e`.

Infrastructure checked during site setup: the existing artifact inventory, generated table bytes and provenance hashes passed the repository audit. The 134-test suite passed. This does not constitute a fresh full recipe run. Hardware experiments were not rerun.
