# Independent numerical evidence review — scaling-01

This is simulated AI peer review, not journal acceptance. The review concerns candidate `7b932fa635c3def25b6f69c05f60fe4960d76b4b`, with emphasis on the new million-node pressure-solve evidence and its relationship to the complete manuscript. No other review reports or verdicts were consulted.

## Identity and integrity

The SHA-256 of `SNAPSHOT.sha256` is exactly `8564de2ecbc817f6d260a0d88ec4d6fe31eff9504ec1e0dd9836d9081bd3dd22`. All 220 listed entries passed `sha256sum -c` before and after review. The immutable snapshot was not modified.

The supplement restored into a separate scratch directory without contacting a repository server. Its restoration script verified 612 files, including raw fields, source history needed for provenance, the pinned workflow, and the built manuscript. Dependency binaries are explicitly outside the offline package, as documented; this is not presented as a bundled execution environment.

## Required findings

None.

## Evidence and checks

- **EVID-01 — supported timing scope.** `paper/sections/results.tex:464–533`, `paper/main.tex:76`, and `paper/sections/conclusions.tex:38–42` accurately distinguish individual initial-state pressure solves from complete IMPES trajectories. The timing wrapper in `experiments/hamilton_scaling/run.py` starts from zero, synchronizes the device before and after measured calls, includes scalar convergence checks, and excludes setup and final field reconstruction/transfer. The manuscript reports one CPU thread, sequential batches, the small-solve and transform warm-up procedure, three repetitions, retained host/display activity, and the absence of large-grid sparse factorization. These limitations make the comparison interpretable without implying a universal GPU or whole-trajectory speedup.
- **EVID-02 — supported numerical fidelity.** `scripts/check_scaling_evidence.py` passed with raw-field verification enabled. It checks all 20 device/method/grid cases, source and artifact hashes, timing medians, convergence gates, matching iteration counts, and saved-field comparisons. The small-grid Hamilton evidence audit also passed. I independently reconstructed the problem and applied the separate unbatched `PeriodicDarcy` CPU operator to every archived coefficient array, including all four million-node cases. All 20 recomputed true residuals satisfy `1e-10`, all independently scattered flux balances satisfy `1e-9`, and saved pressure reconstruction agrees within `2.220446049250313e-15`. The largest residual in my independent arithmetic was approximately `9.960693e-11`; its slight difference from the archived backend value is consistent with floating-point operator evaluation and does not cross the fixed tolerance. No tolerance was changed.
- **EVID-03 — supported reported quantities.** `validation/scripts/emit_paper_macros.py:400–437` derives scaling macros and table rows from the audited archived records. `experiments/hamilton_scaling/report.py` derives the plot, ranges, CSV and report from the same records. Ratios are CPU median divided by GPU median for the same grid and solver, not ratios involving a different host or legacy baseline. The manuscript correctly retains the nonmonotone benefit and faster CG behavior. Raw NPZ pressure and coefficient arrays are actually present in the supplement.
- **EVID-04 — verification categories and reproducibility.** The scaling result is correctly classified as implementation evidence and performance measurement, not physical validation or new transport-convergence evidence. The unchanged numerical solver contains the stabilized gradient/curvature terms, both enrichment couplings and penalty, and retains variable mobility in physical space. In the restored checkout, the Hamilton audit, scaling audit and all four repository audits passed. The focused test selection passed 21 tests; the complete suite subsequently passed all 94 tests. The repository audit checked artifacts, generated quantities, manuscript build records and provenance.

## Optional notes

- **EVID-O1 — future benchmarking scope, not a publication condition.** `paper/sections/results.tex:479–485`: for a later performance-focused study, include a multithreaded CPU baseline and randomized/interleaved device order or repeated sessions to characterize shared-host drift. The present one-thread, sequential protocol is disclosed and the claims remain restricted to its observations, so this does not require revision.

## Limits of this review

I did not rerun the remote HIP timing experiment, install the Hamilton GPU stack, or claim independent replication of elapsed times. I inspected its executable boundaries, raw records, environment/source identity and saved outputs, and recomputed the numerical checks locally. I did not rerun all nine expensive scientific drivers or independently rederive every equation; the complete test suite and repository checks passed, and derivation review is a separate complementary responsibility. All reviewer execution and generated scratch outputs remained outside the immutable snapshot.

ACCEPT
