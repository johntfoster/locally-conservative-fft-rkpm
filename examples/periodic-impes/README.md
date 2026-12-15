# Periodic displacement and solver comparison

Status: pending — recipe traced and existing artifact audited; numerical/figure regeneration was not rerun during site setup.

Verification category: **implementation**. No physical validation is claimed.

Evolving mobility is recomputed at each time step. Sparse LU, FC–CG and FC relaxation share the same conservative phase update. The displayed fields use the largest FC–CG case. All three table/figure timings are read from the same JSON.

## Trace

fig:periodic-displacement, fig:periodic-timing, tab:periodic-timing → scripts/plot_periodic_flow.py → validation/periodic_flow_cpu.json → validation/scripts/check_periodic_flow.py → rkpm/periodic_transport.py, rkpm/periodic_flow.py, rkpm/spectral_pressure.py, rkpm/fcrkpm.py

The complete file inventory below includes geometry, windows, artifact helpers, environment, generated table macros and the pinned figure export helper. All numerical parameters, seeds and tolerances live in the listed driver, and all recorded digits remain in its JSON. No ignored input copies are needed.

## Reproduce

Follow the environment setup page linked from the Reproduce index (examples/SETUP.md in the repository). Run from the canonical repository root in a separately authorized numerical reproduction session; these commands write numerical evidence, generated TeX and/or figures and were **not executed as part of the protected site task**.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
export MPLCONFIGDIR="$PWD/.agent-runtime/matplotlib"
mkdir -p "$MPLCONFIGDIR"
python3 tools/run_project_python.py validation/scripts/check_periodic_flow.py --device cpu --grids 12 24 48 --repeats 3 --final-time .02
python3 tools/run_project_python.py scripts/plot_periodic_flow.py
python3 tools/run_project_python.py validation/scripts/emit_paper_macros.py
```

Cost: CPU; three warmed trajectories per solver/grid, default n=12,24,48.

Outputs: validation/periodic_flow_cpu.json and .csv; figures/periodic_displacement, figures/periodic_solver_timing (.pgf/.pdf and any raster panels); the emitter updates paper/generated/. Existing failed evidence must remain in validation/failed/; preserve any newly failed run before retrying a driver that overwrites its main artifact.

## Evidence and limits

Recorded parent revisions (source digests in each artifact identify the exact numerical inputs):

- periodic_flow_cpu: `fc61b0a724667623278f35ed3fcaf5bb4fb4d87e`.

Infrastructure checked during site setup: the existing artifact inventory, generated table bytes and provenance hashes passed the repository audit. The 134-test suite passed. This does not constitute a fresh full recipe run. Hardware experiments were not rerun.
