# Open-column Buckley–Leverett transport

Status: complete — driver, plot and macro emitter rerun on 2026-12-14 after the pressure solve moved to VC–NSNI/CWF-II; rerun on 2026-12-15 with the Nitsche boundary that replaced the CWF-II point constraints.

Verification category: **analytical**. No physical validation is claimed.

The driver uses one VC–NSNI pressure solve with the Nitsche boundary with linear data and the mean face flux as constant velocity. Its upwind update is in the driver. The plot script constructs the Welge rarefaction from the recorded parameters. The benchmark checks transport against an analytical solution; no physical experiment is involved.

## Trace

fig:bl → scripts/plot_validation.py → validation/buckley_leverett.json → validation/scripts/check_buckley_leverett.py → rkpm/cwf.py, rkpm/nsni.py, rkpm/vci.py, rkpm/kernel.py

The complete file inventory below includes geometry, windows, artifact helpers, environment, generated table macros and the pinned figure export helper. All numerical parameters, seeds and tolerances live in the listed driver, and all recorded digits remain in its JSON. No ignored input copies are needed.

## Reproduce

Follow the environment setup page linked from the Reproduce index (examples/SETUP.md in the repository). Run from the canonical repository root. These commands write numerical evidence, generated TeX and figures; they were executed on 2026-12-14.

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

- buckley_leverett: `290e4e9e1d982a6c5c12c71587a732a9e0b18b1d` plus the uncommitted VC–NSNI driver change (rerun 2026-12-14; velocity and front speed agree to 13 significant digits with the earlier SCNI–Nitsche run at `fc61b0a`).

The full recipe was rerun on 2026-12-14. Hardware experiments are not part of this recipe.
