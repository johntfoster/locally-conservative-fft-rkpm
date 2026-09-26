# Independent simulated peer review: numerical evidence and source fidelity

Round: fft-gpu-final-01. Publication revision: `7bf2cfa15c36c273188675d39f084b7a3041d87c`. This is simulated AI peer review, not journal acceptance. I reviewed this candidate independently without consulting other reports or historical verdicts.

## Snapshot integrity

The SHA-256 of `SNAPSHOT.sha256` is `31f333bd25b8cbf8938a3c9f9a48ce2edb54940b30f3f968f408b614257a0008`, matching the declared identifier. All 135 listed files passed SHA-256 verification before and after review. No missing files or mismatches occurred. The snapshot was not modified.

## Assessment

The complete stabilized periodic pressure operator, two-dimensional evolving-mobility transport example, and same-host CPU/HIP evidence support the stated implementation claims. The manuscript distinguishes implementation checks from analytical comparisons, convergence studies, and physical validation. It reports the unfavorable GPU-versus-CPU-FFT result rather than extrapolating presumed acceleration. The periodic-domain restriction, setup exclusion, synchronization costs, small grids, and uncontrolled display/host activity are disclosed.

The numerical sources used for the hardware run match revision `1b1493a880621f83b1dac4b8dc2e7d516112ebf1`. The archived wrapper asserts HIP execution; its digest, hardware metadata, warmups, dependency lock, completion record, and original driver outputs are present. The legacy `cuda` option is correctly distinguished from NVIDIA execution. Pressure and transport arrays remain on the selected device, synchronization is included in timed work, and final fields are reconstructed outside the time-stepping interval as described.

At 48 cells per side, the sparse-reference medians are 29.63079608100088 and 29.87113577400305 seconds, CPU FFT--CG is 0.5889354309983901 seconds, GPU FFT--CG is 2.1515432259984664 seconds, CPU relaxation is 3.0718887820039527 seconds, and GPU relaxation is 9.321510567999212 seconds. These values support the orderings claimed in `source/paper/sections/results.tex:443`. All three grids support the CPU-CG advantage and slower relaxation. Single-action GPU/CPU-sparse timing ratios are below one throughout, consistent with the distinct operator-cost statement. The table preserves both sparse batch medians.

The maximum corresponding CPU/HIP saturation difference recomputes to `9.992007221626409e-16`. I independently recomputed every stored saturation and pressure difference against its batch's sparse reference directly from final arrays; all matched exactly. Iteration and transport-step counts agree across devices. The timing comparison therefore uses matched discrete accuracy. Relaxation remains an elliptic pressure solver within IMPES.

## Required changes

None.

## Optional notes

- **EVID-OPT-01** — `source/scripts/check_hamilton_evidence.py:39–55`: Future defensive hardening could recompute stored within-batch sparse-reference field differences and history-derived iteration/mass summaries inside the checker, as it already recomputes cross-device differences and runtime medians. I independently performed those additional checks on this snapshot and all passed. This is not an inconsistency in the present evidence and is not required for acceptance.

## Checks and limitations

- Restored the supplement into independent scratch using its supplied `restore.py`; restoration verified 521 files and the pinned shared workflow. I did not consult historical review material.
- Ran `python3 scripts/check_hamilton_evidence.py`: passed.
- Ran `tests/test_periodic_flow.py`, `tests/test_hamilton_evidence.py`, `tests/test_reproduction_contract.py`, and `tests/test_supplement_package.py` with CPU thread variables set to one: **34 passed**. These exercise heterogeneous operator equivalence, implicit derivatives, manufactured refinement, both iterative solvers, evolving-mobility IMPES, corruption rejection, and reproduction infrastructure.
- Ran `python3 scripts/validate_repository.py`: artifact, generated-output, manuscript, and provenance audits all passed. Generated values agree byte-for-byte with regeneration, and publication provenance binds the hardware archive.
- Independently checked all raw application timing ratios, histories' step counts, summed pressure iterations, final time, maximum inventory error, final-field sparse-reference differences, and the complete 12-case warmup inventory.
- Inspected pressure/transport implementations, unchanged numerical driver, hardware wrapper, generator, checker, protocol, documentation, results, and conclusions for source/claim agreement.
- I did not rerun the full long CPU validation suite or execute on Hamilton hardware. HIP conclusions rely on the archived run and executable/source provenance, supported by independent archive and CPU implementation checks. No experimental physical validation or GPU crossover outside the measured grids is inferred.

ACCEPT
