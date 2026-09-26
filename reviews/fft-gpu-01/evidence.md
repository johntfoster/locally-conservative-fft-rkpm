# Independent simulated AI peer review: numerical evidence

Round: fft-gpu-01. This is simulated peer review, not journal acceptance.
Snapshot manifest SHA-256: `c2b4b09adfa9e2f58355fe0c602c93ef3afc13125ef0763ec8e6f2237bbb06f5`.
Publication revision: `9d418a08a33626abe62482b5db6202af8ab48c82`.

I verified the declared manifest digest and every one of its 135 file hashes before and after review. No files were missing or mismatched. I read REVIEW_SCOPE.md and reviewed only this candidate's evidence, without consulting previous reports or verdicts. All execution occurred in an independent writable supplement restoration; the snapshot was unchanged.

## Assessment

The new hardware evidence supports the manuscript's limited claims. The archived runtime configuration identifies AMD HIP/ROCm and gfx1151/Radeon 8060S, despite the retained `cuda` backend option. The wrapper asserts HIP, preserves separate CPU and GPU batches, warms both iterative methods on every grid, and records actual dependencies and source identity. Source digests match the numerical files used by the candidate. Initial setup failures and successful retries are retained separately from the measured experiment.

The measured scope agrees with the implementation: fixed symbols and host/device initialization belong to setup; synchronized pressure and saturation updates belong to time stepping; final pressure reconstruction and host field copies occur afterward. Scalar checks synchronize during device execution. The full stabilized operator retains heterogeneous physical-space mobility, the h^4/12 stabilization contribution, both consistency couplings, and the jump penalty. Both iterative methods stop using a recomputed residual and deliver their fluxes to the same IMPES update. Thus the comparison changes the pressure solver and execution device, not the flow model.

The timing interpretation is appropriately restrained. At 48 cells per side the two sparse-reference medians are 29.63079608100088 and 29.87113577400305 s; CPU FFT-CG is 0.5889354309983901 s and GPU FFT-CG is 2.1515432259984664 s. CPU and GPU relaxation require 3.0718887820039527 and 9.321510567999212 s. These data support faster GPU FFT than sparse LU at that resolution, but also the stated faster CPU FFT than GPU FFT. Both independent sparse batches are retained. Sequential execution, three samples, desktop/system activity, and exclusion of setup are disclosed. No unsupported universal crossover or physical-validation claim is made.

The cross-device saturation maximum is 9.992007221626409e-16, and corresponding transport-step and pressure-iteration counts match. Independent recomputation of within-batch saturation differences, history lengths, summed iteration counts, and inventory maxima agrees with the stored summaries. GPU action/direct-stencil ratios are below one on all three grids, supporting the statement that single GPU actions are slower in these measurements. Generated values trace directly to the archived records.

## Checks performed

- Offline supplement restoration succeeded and verified 498 files at the stated publication revision, including the pinned workflow.
- `python3 scripts/check_hamilton_evidence.py`: passed.
- `python3 scripts/validate_repository.py`: all four artifact, generated-content, manuscript, and provenance audits passed.
- `python3 -m pytest -q tests/test_hamilton_evidence.py tests/test_periodic_flow.py tests/test_reproduction_contract.py tests/test_supplement_package.py`: 34 passed in 4.84 s. This includes numerical periodic-operator/solver tests and rejection of deliberately corrupted archive records.
- Independently recomputed runtime medians, within-batch saturation differences, history lengths, accumulated pressure iterations, and history inventory maxima from raw JSON.
- Inspected the archived wrapper, numerical driver, device operator and time-stepping code, generated macros, hardware metadata, reproduction instructions, results, FFT method, and conclusions.
- This review audited archived GPU execution; it did not perform a new GPU experiment or rerun the entire long CPU timing/refinement campaign. The executed tests are implementation/infrastructure checks; manufactured and refinement evidence retains its separately stated analytical/convergence category.

## Required changes

None.

## Optional comments

**GPU-EVID-01 — optional robustness improvement.** `scripts/check_hamilton_evidence.py:39-55`. The checker validates key scalar gates, medians, and cross-device fields, but currently trusts the stored within-batch sparse-reference difference and history-derived summaries. Consider recomputing those summaries and the application timing ratios in this checker, as done independently during this review. The current archive is internally consistent, the original driver enforces its gates, and publication hashes protect the recorded bytes; this is additional future corruption detection rather than a defect in the present scientific evidence.

ACCEPT
