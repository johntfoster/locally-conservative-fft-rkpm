# Named formulation and baseline checks

Status: pending — recipe traced and existing artifact audited; numerical/figure regeneration was not rerun during site setup.

Verification category: **analytical, implementation, convergence**. No physical validation is claimed.

The table summarizes affine patch checks, total-trace/gauge equations, conservation and manufactured convergence for the two named paths. The baseline perturbed convergence gate is retained as a failed component, not relabeled as passing.

## Trace

tab:formulation → validation/scripts/emit_paper_macros.py → validation/formulation_comparison.json → validation/scripts/check_formulation_comparison.py → rkpm/nsni.py, rkpm/cwf.py, rkpm/eg.py

The complete file inventory below includes geometry, windows, artifact helpers, environment, generated table macros and the pinned figure export helper. All numerical parameters, seeds and tolerances live in the listed driver, and all recorded digits remain in its JSON. No ignored input copies are needed.

## Reproduce

Follow the environment setup page linked from the Reproduce index (examples/SETUP.md in the repository). Run from the canonical repository root in a separately authorized numerical reproduction session; these commands write numerical evidence, generated TeX and/or figures and were **not executed as part of the protected site task**.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
export MPLCONFIGDIR="$PWD/.agent-runtime/matplotlib"
mkdir -p "$MPLCONFIGDIR"
python3 tools/run_project_python.py validation/scripts/check_formulation_comparison.py
python3 tools/run_project_python.py validation/scripts/emit_paper_macros.py
```

Cost: CPU; full direct cloud sweep can take many minutes.

Outputs: validation/formulation_comparison.json and .csv; the emitter updates paper/generated/. Existing failed evidence must remain in validation/failed/; preserve any newly failed run before retrying a driver that overwrites its main artifact.

## Evidence and limits

Recorded parent revisions (source digests in each artifact identify the exact numerical inputs):

- formulation_comparison: `fc61b0a724667623278f35ed3fcaf5bb4fb4d87e`.

Infrastructure checked during site setup: the existing artifact inventory, generated table bytes and provenance hashes passed the repository audit. The 134-test suite passed. This does not constitute a fresh full recipe run. Hardware experiments were not rerun.
