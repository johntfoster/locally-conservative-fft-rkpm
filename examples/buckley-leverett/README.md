# Open-column Buckley–Leverett transport

Status: pending — recipe traced and existing artifact audited; numerical/figure regeneration was not rerun during site setup.

Verification category: **analytical**. No physical validation is claimed.

The driver uses one SCNI–Nitsche pressure solve and the mean face flux as constant velocity. Its upwind update is in the driver. The plot script constructs the Welge rarefaction from the recorded parameters. It does not test the VC–NSNI pressure operator or physical experiments.

## Trace

fig:bl → scripts/plot_validation.py → validation/buckley_leverett.json → validation/scripts/check_buckley_leverett.py → rkpm/eg.py, rkpm/vci.py, rkpm/kernel.py

The complete file inventory below includes geometry, windows, artifact helpers, environment, generated table macros and the pinned figure export helper. All numerical parameters, seeds and tolerances live in the listed driver, and all recorded digits remain in its JSON. No ignored input copies are needed.

## Reproduce

Follow the environment setup page linked from the Reproduce index (examples/SETUP.md in the repository). Run from the canonical repository root in a separately authorized numerical reproduction session; these commands write numerical evidence, generated TeX and/or figures and were **not executed as part of the protected site task**.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
export MPLCONFIGDIR="$PWD/.agent-runtime/matplotlib"
mkdir -p "$MPLCONFIGDIR"
python3 tools/run_project_python.py validation/scripts/check_buckley_leverett.py
python3 tools/run_project_python.py -c 'import scripts.plot_validation as p; p.texfig.setup(); p.buckley_leverett()'
python3 tools/run_project_python.py validation/scripts/emit_paper_macros.py
```

Cost: CPU; 200-cell one-dimensional transport benchmark.

Outputs: validation/buckley_leverett.json and .csv; figures/buckley_leverett (.pgf/.pdf and any raster panels); the emitter updates paper/generated/. Existing failed evidence must remain in validation/failed/; preserve any newly failed run before retrying a driver that overwrites its main artifact.

## Evidence and limits

Recorded parent revisions (source digests in each artifact identify the exact numerical inputs):

- buckley_leverett: `fc61b0a724667623278f35ed3fcaf5bb4fb4d87e`.

Infrastructure checked during site setup: the existing artifact inventory, generated table bytes and provenance hashes passed the repository audit. The 134-test suite passed. This does not constitute a fresh full recipe run. Hardware experiments were not rerun.
