# Bounded FC Darcy solves and cost

Status: pending — recipe traced and existing artifact audited; numerical/figure regeneration was not rerun during site setup.

Verification category: **implementation, convergence**. No physical validation is claimed.

The figure combines the operator timing artifact with bounded solve timings. The table is generated from FC convergence cases, including setup, dense constraint preconditioner, GMRES and direct LU where available. Only variable scalar mobility on a uniform embedded square is covered by the bounded FC implementation.

## Trace

fig:fc-cost, tab:fc-darcy → scripts/plot_validation.py → validation/fft_equivalence.json, validation/fc_darcy_equivalence.json, validation/fc_darcy_convergence.json → validation/scripts/check_fft_equivalence.py, validation/scripts/check_fc_darcy.py → rkpm/fcrkpm.py, rkpm/fc_darcy.py, rkpm/cwf.py, rkpm/nsni.py, rkpm/krylov.py

The complete file inventory below includes geometry, windows, artifact helpers, environment, generated table macros and the pinned figure export helper. All numerical parameters, seeds and tolerances live in the listed driver, and all recorded digits remain in its JSON. No ignored input copies are needed.

## Reproduce

Follow the environment setup page linked from the Reproduce index (examples/SETUP.md in the repository). Run from the canonical repository root in a separately authorized numerical reproduction session; these commands write numerical evidence, generated TeX and/or figures and were **not executed as part of the protected site task**.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
export MPLCONFIGDIR="$PWD/.agent-runtime/matplotlib"
mkdir -p "$MPLCONFIGDIR"
python3 tools/run_project_python.py validation/scripts/check_fft_equivalence.py
python3 tools/run_project_python.py validation/scripts/check_fc_darcy.py
python3 tools/run_project_python.py -c 'import scripts.plot_validation as p; p.texfig.setup(); p.fc_cost()'
python3 tools/run_project_python.py validation/scripts/emit_paper_macros.py
```

Cost: CPU; direct reference through n=128 and FC sequence through n=256.

Outputs: validation/fft_equivalence.json and .csv, validation/fc_darcy_equivalence.json and .csv, validation/fc_darcy_convergence.json and .csv; figures/fc_cost (.pgf/.pdf and any raster panels); the emitter updates paper/generated/. Existing failed evidence must remain in validation/failed/; preserve any newly failed run before retrying a driver that overwrites its main artifact.

## Evidence and limits

Recorded parent revisions (source digests in each artifact identify the exact numerical inputs):

- fft_equivalence: `fc61b0a724667623278f35ed3fcaf5bb4fb4d87e`.
- fc_darcy_equivalence: `fc61b0a724667623278f35ed3fcaf5bb4fb4d87e`.
- fc_darcy_convergence: `fc61b0a724667623278f35ed3fcaf5bb4fb4d87e`.

Infrastructure checked during site setup: the existing artifact inventory, generated table bytes and provenance hashes passed the repository audit. The 134-test suite passed. This does not constitute a fresh full recipe run. Hardware experiments were not rerun.
