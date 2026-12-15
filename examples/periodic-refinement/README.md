# Spatial and temporal saturation refinement

Status: pending — recipe traced and existing artifact audited; numerical/figure regeneration was not rerun during site setup.

Verification category: **convergence**. No physical validation is claimed.

Spatial sequences n=12,24,48 compare with n=96 at coincident nodes using a common time-step cap. Temporal sequences use n=24. The reference is a finer numerical solution; it is not an exact continuum or experimental solution.

## Trace

tab:periodic-refinement → validation/scripts/emit_paper_macros.py → validation/periodic_transport_refinement.json → validation/scripts/check_periodic_transport_refinement.py → rkpm/periodic_transport.py, rkpm/periodic_flow.py, rkpm/spectral_pressure.py, rkpm/fcrkpm.py

The complete file inventory below includes geometry, windows, artifact helpers, environment, generated table macros and the pinned figure export helper. All numerical parameters, seeds and tolerances live in the listed driver, and all recorded digits remain in its JSON. No ignored input copies are needed.

## Reproduce

Follow the environment setup page linked from the Reproduce index (examples/SETUP.md in the repository). Run from the canonical repository root in a separately authorized numerical reproduction session; these commands write numerical evidence, generated TeX and/or figures and were **not executed as part of the protected site task**.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
export MPLCONFIGDIR="$PWD/.agent-runtime/matplotlib"
mkdir -p "$MPLCONFIGDIR"
python3 tools/run_project_python.py validation/scripts/check_periodic_transport_refinement.py
python3 tools/run_project_python.py validation/scripts/emit_paper_macros.py
```

Cost: CPU; spatial reference n=96, time reference dt_max=0.00005.

Outputs: validation/periodic_transport_refinement.json and .csv; the emitter updates paper/generated/. Existing failed evidence must remain in validation/failed/; preserve any newly failed run before retrying a driver that overwrites its main artifact.

## Evidence and limits

Recorded parent revisions (source digests in each artifact identify the exact numerical inputs):

- periodic_transport_refinement: `fc61b0a724667623278f35ed3fcaf5bb4fb4d87e`.

Infrastructure checked during site setup: the existing artifact inventory, generated table bytes and provenance hashes passed the repository audit. The 134-test suite passed. This does not constitute a fresh full recipe run. Hardware experiments were not rerun.
