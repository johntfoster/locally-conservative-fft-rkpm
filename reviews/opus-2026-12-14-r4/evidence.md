# Simulated peer review, round 4: numerical verification and source fidelity (prefix E)

This is a simulated AI peer review, not acceptance by a journal.

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman).
Snapshot: `.agent-runtime/reviews/opus-r4/snapshot` (round `opus-r4`, parent commit `fc61b0a724667623278f35ed3fcaf5bb4fb4d87e`).

## Snapshot verification

- sha256(`MANIFEST.json`) = `8634fb24842e46a6755b99ac0dbbc2c4d366f377ac56d6322c8e5b2260ff412f`, which equals `SNAPSHOT_ID`.
- I re-hashed all 161 listed files under `source/`. None is missing, none has a mismatched hash, and no file under `source/` is unlisted.
- Result: **snapshot verified**.

## Summary

The evidence chain is in good shape. Regenerating the macros from the snapshot artifacts (`emit_paper_macros.py` in a scratch copy) reproduces `paper/generated/*.tex` byte for byte. All 13 required artifacts share one parent revision (`af39494`), and their 38 recorded numerical-source digests match the snapshot sources. I traced every number in Section 6 and Appendix C from macro to JSON to driver. Each one matched, and the derived quantities also check out:
- the front-speed relative difference;
- the FC/direct totals at n=128;
- the successive baseline rates 1.23 and 1.54;
- CSR/FC ratio extremes and the single faster case (8,128);
- setup-ratio extremes;
- monotone counts and boundary-distance counts;
- the GPU speedups;
- the bound limits.

Several numbers also reproduce independently in a scratch copy: the gated perturbed seed-7 errors at n=16 and n=32 (including the n=32 largest nodal error 2.402e-3), and the FC bounded solve at n=16 (error, iterations, balance and residual identical to the artifact).

Retained failures are reported honestly:
- the SCNI–Nitsche perturbed gate failure (dagger, `BaselineGateOutcome`);
- the e3c460b double-precision conservation failures;
- the absolute-balance smoke failure, with the bound history and the partial log;
- the output-relative FC metric failure.

The perturbed-cloud sensitivity text correctly says that the gate's 2.48 rate is inflated. The gate cloud and the sensitivity seed-7 cloud are identical; I verified this against `formulation_comparison.json`. The text also correctly says that the cause of the boundary-localized errors has not been identified. Timing claims are scoped to this implementation, and the conclusions follow the data: the sparse product is faster per application in 17 of 18 cases, and the gain comes from avoiding factorization, which my own timing split confirms dominates the direct cost. The archived 1b1493a GPU results are stated to be excluded.

The remaining required items are three disclosure defects in the FC operator verification and the IMPES cost comparison. In each, the code does something material that the text does not state.

## REQUIRED changes

**E-01. The affine-reproduction check has an undisclosed, looser gate, and its worst component is left out** (`paper/sections/results.tex:204-206`; `validation/scripts/check_fft_equivalence.py:136-145, 254-256`).
- The text says the convolution form "reproduces an affine field and its gradient at every particle ... to 4.44e-15 and 6.82e-13". It sits next to the declared 1e-12 field tolerance, which invites the reader to assume that tolerance applies.
- The driver actually gates affine reproduction at `reproduction_max_error < 1.0e-9`, not 1e-12.
- It checks four components. The worst is the implicit-gradient derivative (the NSNI stabilization operator) at 1.164e-10 (`affine_reproduction.implicit_gradient_derivative`; macro `\FCAffineError` is emitted but unused). The implicit gradient itself is 3.4e-13.
- This matters because `conservation_appendix.tex:29-31` relies on the property that the implicit-gradient derivative of an affine field vanishes ("contributes no stabilization").
- Fix: report all four components, or at least `\FCAffineError` with its operator, and state the declared 1e-9 affine tolerance. Briefly say why 1e-10 is the expected roundoff level for a second-derivative operator, for example scaling with 1/h^2 at n=64.

**E-02. The FC field metric was changed after a failure, and the text does not say so the way it does for the balance bound** (`paper/sections/results.tex:199-204`; `validation/failed/fft_equivalence_output_relative_metric_2026-12-14.json`).
- The failed run used the output-relative metric and exceeded its declared 1e-12 at 1.29e-12. The passing run uses a new product-scale normalization with the same 1e-12 threshold.
- The failed record's digest of `rkpm/fcrkpm.py` equals the current one. The only differences are in transport, spectral and driver files. So the current operator code would still fail the originally declared metric. The change was a change of acceptance criterion, not a code fix.
- The manuscript says, of the scaling balance bound, "we report the change because it followed a failure" (line 483). For the FC metric it says only that an earlier run "normalized by the largest output entry instead ... We retain that run ... and use the product scale."
- Under the repository rule that tolerances must not be weakened to pass, a referee would want the same explicit statement here:
  - the metric was replaced after, and because of, that failure;
  - the unchanged operator still gives 1.29e-12 under the original metric;
  - why the product scale is the appropriate floating-point measure, since cancellation makes the output-relative quantity ill-conditioned for smooth fields.

**E-03. The IMPES cost comparison does not disclose that the iterative solvers are warm-started** (`paper/sections/results.tex:391-413`, `tab:periodic-timing` caption at lines 416-420, `sec:results-gpu` at lines 522-531; `rkpm/periodic_transport.py:58-73`).
- In `displacement()`, FC–CG and FC relaxation start every pressure solve from the previous step's solution (`initial = z`). Sparse LU refactorizes from scratch every step.
- The warm start cuts CG to about 23 iterations per step: 552/24 at n=12 and 1289/55 at n=48. The cold solves of Section 6.9, explicitly "from a zero initial guess", need 37 or more.
- "Cost at matched accuracy" therefore compares warm-started Krylov solves against a cold direct factorization. That is a legitimate IMPES practice, but it is part of why FC–CG is 23 times cheaper than sparse LU at n=48. The text and the caption present the difference only as "the cost of solving the same pressure equations".
- The Hamilton IMPES trajectories (`tab:hamilton-impes`) use the same warm start.
- Fix: state the warm start in the setup (Appendix C.6 or the paragraph) and in the Table 5 caption.

## OPTIONAL notes

**E-O1. The explanation for the FC balance growth is stated as a cause but not demonstrated** (`results.tex:263`).
- The FC balance grows from 1.2e-11 to 6.6e-9 for n=16 to 256 while the true residual stays at 4-7e-13. The text attributes this to "the residual is normalized by the global load while the balance is normalized by the local flux".
- The GMRES normalization is actually ||rhs||_2 of the full constrained system, which includes the boundary data g. I measured ||b|| and ||g|| at n=16 to 128: both grow like sqrt(n), and neither is "the global load" alone.
- A simple estimate, ||r||_2 times sqrt(n) over a local flux of order h, gives growth like n^1.5. The observed growth is closer to n^2.3.
- Suggest "is consistent with" plus the correct normalization, or show the per-cell ratio of |R_I| to rtol·||rhs||.

**E-O2. The patch-test paragraph quotes values taken over all cases** (`results.tex:27-31`).
- `\NamedComparisonTraceError` and `\NamedComparisonProjectedResidual` are maxima over all VC–NSNI/CWF–II cases: patch, manufactured and conservation (`emit_paper_macros.py`, `comparison_scalars`). They are not patch-test values only.
- They are valid upper bounds, but the paragraph reads as patch-specific. Say "over all gated cases", or emit patch-only maxima.

**E-O3. Figure 6's caption does not fit the sparse-LU curve** (`results.tex:503-504`).
- The caption says "Symbols are medians and bars span the recorded repetitions", but sparse LU in the scaling study is a single timed run (`check_pressure_scaling.py:78-86`).
- Table 7's caption already says this correctly. Mirror it in the figure caption.

**E-O4. The Hamilton GPU study omits its own gate outcomes, and the IMPES record has no balance gate.**
- `\HamiltonFCMaxResidual` (9.96e-11) and `\HamiltonFCBalanceRatio` (0.334) are emitted but unused. One sentence saying the GPU solves met the same residual and scaled-balance gates as Section 6.9 would complete the implementation claim.
- `experiments/hamilton_fc/impes.py` gates mass, residual and CPU/GPU saturation agreement, but not cell balance, although the values (5.5e-14 to 1.0e-12) are recorded. That is fine as long as no balance claim is made for those trajectories, and none is.

**E-O5. The water-inventory figures are absolute and hold by construction** (`results.tex:397-398, 530`).
- The periodic IMPES discrepancy (1.39e-17) and the Hamilton discrepancy (1.54e-16) are absolute; the initial inventory is 0.01.
- The telescoping upwind update on a periodic domain makes them hold regardless of how well the pressure solve balances.
- Say both things, so these numbers are not read as evidence of pressure-side conservation. The conservation evidence is the cell-balance figure.

**E-O6. The abstract's GPU claim depends on lattice size** (`main.tex:78`).
- "Completes a full displacement several times faster than one CPU thread" holds at 256² (5.1×) and 512² (8.8×), but is 1.9× at 128². Add "on the larger lattices".
- Similarly, "the largest errors sit at particles next to the boundary" holds in 12 of 15 cases. "Usually" would be exact.

**E-O7. The Buckley–Leverett gates are not stated.**
- The driver gates the front-speed error below 0.05 and the inventory error below 1e-10 (`check_buckley_leverett.py:223`). The text gives values but no tolerance, unlike the other gated checks.

**E-O8. The emitter hard-codes the gate seed in two places.**
- `emit_fc_results` takes the `NamedSeedSeven*` and `BaselineSeedSeven*` macros from `c["seed"] == 7`, while the adjacent `GateCloudMaxNodal*` macros use `gate_seed` from the artifact.
- The values agree today, since `SEED=7`. Using `gate_seed` throughout would keep the "gate's cloud" wording true if the seed ever changes.

**E-O9. Some appendix claims cannot be checked from the snapshot** (`reproduction_appendix.tex:24-25, 63`).
- The snapshot's `validation/hardware/` contains only `hamilton-fc-20261214`, and `provenance/` contains only `ai_use_statement.tex`.
- The claims that the older 1b1493a GPU archives "remain in validation/hardware/" and that the resolved environment is stored under `provenance/` therefore cannot be checked here.
- Repository scripts (`scripts/check_hamilton_evidence.py`, `tests/test_reproduction_contract.py`) reference `validation/hardware/hamilton-20260926` and related directories, so the snapshot probably omitted them on purpose. Confirm that the release package includes them.
- `scripts/update_validation_provenance.py:122-125` and `README.md:67-70` still say the Hamilton archives are "not reported by the manuscript". That is now true only of the 1b1493a archives; `hamilton-fc-20261214` is reported.

**E-O10. Minor attribution in the FC setup timing** (`results.tex:274`).
- `fc_preconditioner_seconds` includes building the constant-mobility box symbols as well as the Schur complement. At n=128 I measured about 0.13 s of 1.0 s for the symbols.
- "Setup of the constraint Schur complement" is therefore approximately, not exactly, what the 10.05 s measures. Table 4's caption is accurate.

## Checks actually executed

1. Verified `SNAPSHOT_ID` against sha256(`MANIFEST.json`), re-hashed all 161 files, and checked for unlisted files.
2. Read `results.tex`, the three appendices, the conclusions, the abstract and the contributions in the introduction. Extracted `build/main.pdf` with `pdftotext -layout` and compared the rendered Section 6 text and tables with the macros.
3. Read `emit_paper_macros.py` in full. Re-ran it in a scratch copy (`OPENBLAS_NUM_THREADS=1`): it wrote 259 macros and the 4 tables, reported a single revision, gave no source warning, and its output matched the snapshot's `paper/generated/` exactly (`diff -r`).
4. Checked that the 38 `numerical_source_sha256` digests in `fc_darcy_convergence.json` match the snapshot sources (no mismatches). Compared the failed FC-metric record's digests with the current ones: `rkpm/fcrkpm.py` is identical.
5. Inspected these JSONs and checked each manuscript statement against them:
   - `formulation_comparison`, `perturbed_sensitivity` (all 30 cases), `fc_darcy_equivalence`, `fc_darcy_convergence`, `fft_equivalence`;
   - `periodic_flow_cpu`, `pressure_scaling`;
   - the Hamilton `summary.json` and `impes.json`;
   - `validation/failed/*`.

   This included hand-recomputing successive rates, ratios, the counts within one spacing, the medians and the setup ratios.
6. Read these drivers and the relevant code for gate and metric fidelity:
   - drivers: `check_formulation_comparison.py`, `check_perturbed_sensitivity.py`, `check_fc_darcy.py`, `check_fft_equivalence.py`, `check_pressure_scaling.py`, `check_periodic_flow.py`, `check_periodic_transport_refinement.py`, `experiments/hamilton_fc/impes.py`;
   - code: `rkpm/fc_darcy.py` (setup, preconditioner and solve timing; balance scale), `rkpm/fcrkpm.py` (eager setup, support tolerance, box padding), `rkpm/krylov.py`, `rkpm/spectral_pressure.py` (residual normalization, damping 0.8, one-worker FFT), `rkpm/periodic_transport.py` (warm start, mass error), `rkpm/cwf.py` (refinement), `scripts/plot_validation.py` (figure captions against the plotting code).
7. Ran `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py`: 12 passed in 2.3 s.
8. Independent recomputation (`q1.py`):
   - FC bounded Darcy at n=16: error 0.0012186192851117905, 23 iterations, balance 1.157e-11, residual 3.91e-13, identical to the artifact;
   - the gated perturbed seed-7 VC–NSNI/CWF–II errors at n=16 (2.4320e-3) and n=32 (2.3078e-4, largest nodal error 2.4020e-3), identical to both the gate and the sensitivity artifacts.
9. Diagnostics:
   - `q2.py`: ||b||, ||g|| and ||rhs|| of the FC constrained system at n=16 to 128 (all grow like sqrt(n)); the split of box symbols against the Schur complement in the preconditioner setup at n=128.
   - `q3.py`: the direct solve split at n=64 and n=96. The factorization takes about 95-100% of `cwf.solve` time, which confirms "the factorization dominates the direct cost".

MINOR REVISION
