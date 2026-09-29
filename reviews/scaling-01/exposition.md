# Independent simulated peer review: exposition, notation, and claims

Round: scaling-01. This is simulated AI peer review, not journal acceptance.

Snapshot: `.agent-runtime/reviews/scaling-01/snapshot`.
Declared and observed SHA-256 of `SNAPSHOT.sha256`:
`8564de2ecbc817f6d260a0d88ec4d6fe31eff9504ec1e0dd9836d9081bd3dd22`.
All 220 manifest entries passed `sha256sum -c` before and after this review.
No snapshot file was modified. No other review or prior verdict was consulted.

## Assessment

The engineering argument is clear: a smooth pressure reconstruction does not by itself provide the separate fluid balances needed by transport; the enrichment supplies those equations and a shared conservative flux. The explanation of the redundant constant distinguishes representation freedom from the useful neighboring correction differences. The boundary-smoothed baseline, the separate conditioning diagnostic, and the VC--NSNI extension are identified throughout, so their evidence is not conflated.

The million-node addition is appropriately integrated into the broader argument. Section 6.8.1 explicitly states that saturation is held at its initial value, each pressure solve starts at zero, and the larger-grid study does not advance a displacement or include sparse factorization. It distinguishes one million nodes from two million pressure coefficients. The abstract and conclusions retain this scope; neither converts the pressure timings into a full IMPES speedup.

The comparison reports one CPU thread, actual AMD HIP execution, warmup, three repetitions, timing exclusions, synchronization, and continuing display activity. Table 9 and Figure 4 agree with the generated quantities and archived report. The discussion retains the nonmonotone speedup and identifies the checks as implementation evidence. Pressure agreement is not presented as a new continuum-accuracy result, and the transport convergence evidence remains separate.

## Required changes

None identified within this review's scope.

## Optional note

- **EXP-01 — Optional, reproduction navigation.** `source/paper/sections/reproduction_appendix.tex`, subsection “Running the verification suite,” and `source/paper/sections/results.tex:464–534`. Consider adding a short pointer in the reproducibility appendix to the optional hardware-experiment documentation or scaling experiment directory. The present text correctly describes the default validation pipeline, the data-availability statement distinguishes archived GPU audits from hardware re-execution, and the supplied supplement contains the detailed protocol; a direct appendix pointer would merely shorten the reader's route to that protocol. This does not affect the scientific claims or acceptance.

## Checks and limits

Read the manuscript root, all substantive formulation/results/conclusion sections, and the conservation, FFT, and reproduction appendices. Inspected the complete 29-page extracted PDF text, generated Hamilton/scaling macros, and the archived scaling report. Visually inspected rendered pages 1, 12, and 19–23, including the full stabilized block equation, original displacement timing displays, new scaling table, scaling plot, and conclusions. These inspected pages have readable labels, no clipped content, and consistent captions. The supplied build log contains no overfull, undefined-reference, or warning matches from the diagnostic scan.

The physical motivation precedes the major constructions, and the principal symbols and solver distinctions are explained before the results use them. The table and plot formatting permits comparison of CPU CG, GPU CG, CPU relaxation, and GPU relaxation without implying a universal hardware advantage. The figure retains the measured range and its caption defines the ratio.

This review assesses exposition, internal claim scope, rendered presentation, and the stated evidence categories. It did not re-execute GPU timing, independently reproduce the full numerical suite, or re-audit external citation full texts. Numerical execution and derivation verification require their complementary reviews. The initial extraction command used a mistaken root-relative `paper/` path; it was corrected to the documented `source/paper/` path before reading or rendering, with no snapshot mutation.

ACCEPT
