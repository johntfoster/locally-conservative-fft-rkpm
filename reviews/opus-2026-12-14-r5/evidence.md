# Simulated peer review, round 5: numerical verification and source fidelity (prefix E)

This is a simulated AI peer review, not a journal decision.

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman).

## Snapshot verification

- `sha256(MANIFEST.json)` = `df50ef03de75b377fff034f208bf0c8c74c0cef455b3805f4f791d2de8bb4295`. This matches `SNAPSHOT_ID`.
- I re-hashed all 161 files listed under `source/`. None differed, none was missing, and no file under `source/` was left out of the manifest.
- `validation/hardware/hamilton-fc-20261214/SHA256SUMS` checks OK for all 5 files.
- Every gated artifact in `validation/*.json` (13 of them) has git revision `fc61b0a` and the same set of 38 numerical-source digests. All of those digests match the snapshot sources.
- The Hamilton `summary.json` and `impes.json` source digests match the snapshot's `rkpm/*`, `validation/scripts/check_pressure_scaling.py` and `experiments/hamilton_fc/{run,impes}.py`.

## Summary

I traced the results-section numbers in Section 6 and the appendices through four steps: macro, then `paper/generated/*.tex`, then `validation/*.json`, then the driver that wrote the JSON. Re-running `emit_paper_macros.py` on a scratch copy gives generated files that are byte-identical to the snapshot.

I spot-checked the quantities that are derived from other values. They are consistent with the artifacts:
- `FCDarcyCompareFCTotal` is 1.3117 + 1.0284.
- The FC-Darcy successive rates are 1.879, 1.934, 1.966 and 1.983.
- The CSR/FC ratios, the 12 of 15 within-one-spacing count, and the seed-7 gate-cloud values all match. The gate cloud is the same cloud as the sensitivity cloud at n = 16 and 32.
- The Hamilton speedups (8.47, 9.28 and 8.80) match.
- The Buckley–Leverett relative front-speed error is 0.003848.

The failed records are retained and reported. These are:
- the output-relative FC metric failure (`fcrkpm.py` is unchanged since that run, as the text claims);
- the SCNI baseline perturbed-rate gate failure (`baseline_passes = false`, with the dagger shown in Table 1);
- the earlier double-precision conservation failure (reported in §3.2);
- the absolute-balance smoke failure, the interrupted CPU log and the bound-history record.

The bound change in §6.9 is disclosed together with its outcome under the original bound. The archived GPU measurements of the earlier implementation are excluded. The emitter reads only `hamilton-fc-20261214`, and the declarations and appendix say so.

Each claim carries a verification category. No physical validation is claimed.

Fidelity to the primary FFT source (arXiv:2403.19854) is good:
- Eqs. (40), (41), (49), (55)–(57), (64)–(66) and (68) are cited for what they actually contain.
- The "left to future work … can easily be extended to … natural stabilization and node-based corrections" remark is in §4.2.4, as cited.

The attribution claim in §6.6 is that the FC advantage comes mainly from avoiding factorization. A split I ran myself supports it: at n = 64, equilibration plus `splu` take 3.29 s of the 3.44 s `cwf.solve`.

Two defects remain in how the evidence is interpreted:
1. A systematic timing crossover is described as a possible fluctuation.
2. Balance and constraint values from extended-precision solutions sit next to double-precision values in a method-comparison table and in the FC/direct equivalence paragraph.

## REQUIRED changes

**E-01: The FC/CSR timing crossover is a systematic trend, not a "timing fluctuation".**
- Location: `paper/sections/results.tex:211–213`. The same idea appears in `conclusions.tex:39`.
- The text says the convolution form is faster only at (a/h, n) = (8,64), (8,128), (8,256), "which may be a timing fluctuation on the shared host".
- The recorded data (`validation/fft_equivalence.json` → `paper/generated/fft_timing_table.tex`) contradict this:
  - The CSR/FC ratio rises with support size at every lattice size: about 0.07–0.08 at a/h = 2, 0.16–0.19 at 3, 0.23–0.33 at 4, 0.66–0.84 at 6, and 1.15, 1.42 and 1.16 at 8.
  - All three a/h = 8 cases exceed 1. These are every lattice size for which a/h = 8 was run.
- This is the behavior the same paragraph predicts: FC time stays flat (0.0208–0.0243 s at n = 256) while CSR time grows with N_s. Figure 2 (left) shows the curves crossing between a/h = 6 and 8 at every n.
- Calling the only cases that favor the method a possible fluctuation misreads the evidence and understates a real result.
- Requested fix: state that for this implementation the single-application crossover lies between a/h = 6 and 8 at all tested n, and keep the implementation-timing caveat. Revise the "all but 3 of 18" sentence in the conclusions the same way. For example, say that the sparse product is faster for a/h ≤ 6 and the convolution form for a/h = 8.

**E-02: Balance and constraint values measured in different precisions are compared side by side without a matched-precision figure.**
- Locations: Table 1 (`results.tex:34–51`, generated by `emit_formulation_comparison_table`), and `results.tex:254–259` (§6.6, "Equivalence").
- Table 1, Balance column:
  - The enriched method's entry is 4.53e-16. It is measured on the extended-precision (`np.longdouble`) solution, because `cwf.solve` refines in long double and `cwf.balance` evaluates in long double.
  - The baseline's entry is 4.36e-12, from a plain double-precision solve.
  - The "Constraint residual" entry, 1.30e-18, lies below double-precision roundoff for the same reason.
  - The matched-precision figure is already recorded: `NamedDoublePrecisionBalance` = 1.35e-12, the largest flux-relative balance after rounding the enriched solution to double. It is the same order as the baseline.
  - So the four-order gap in the column reflects arithmetic precision, not the method. The caption's note ("the enriched method uses the refined solve") does not tell a reader that the comparable value is 1.35e-12.
- §6.6: "The direct solution balances every cell to 9.7e-18 … the direct solve, with extended-precision refinement, reaches roundoff."
  - This is extended-precision roundoff. It is set against the double-precision GMRES balance of 2.1e-11.
  - My scratch recomputation gives about 6e-15 to 1e-14 for the direct solution rounded to double, at n = 8 (a = 2h) and n = 12 (a = 2.5h). This value is not recorded in `fc_darcy_equivalence.json`.
- Requested fix:
  - Add the enriched double-precision balance to Table 1, as a column or a second value, or replace the extended-precision entry with it.
  - Mark the constraint residual as extended-precision.
  - In §6.6, record and report the direct solution's balance after rounding to double. At minimum, say "extended-precision roundoff".
- The disclosure in §3.2 (`nodal_integration.tex:201`) is adequate for the method description. The problem is the comparisons in Section 6, which read as method-to-method.

## OPTIONAL notes

- **E-O1.** In `results.tex:28–30` the patch-test trace residual (1.30e-18) and the projected residual (6.91e-16) are also measured on the extended-precision vector. A short "(extended-precision solution, §3.2)" would stop readers puzzling over a sub-ε value.
- **E-O2.** `results.tex:267` says the "setup of the constraint Schur complement … takes 7.02 seconds". `fc_preconditioner_seconds` (`fc_darcy.py:310–324`) also includes the box Fourier-symbol computation, and Table 4's "FC setup" (7.98 s) adds the constructor. A better label would be "box preconditioner and Schur complement".
- **E-O3.** The abstract (`main.tex:78`) says the GPU "completes a full displacement several times faster than one CPU thread" with no size qualifier. The recorded ratios are 1.88, 5.10 and 8.80 at n = 128, 256 and 512, and for single pressure solves the CPU is faster at n = 64. Suggested wording: "on the larger lattices tested".
- **E-O4.** Several setup numerals are hand-typed rather than taken from macros:
  - n = 32 and n = 64 in `results.tex:40, 74, 92, 97, 98, 106, 134`. The emitter hard-codes these sizes in the macro names, so they are tied in practice.
  - n ≤ 256 in `reproduction_appendix.tex:104`. The macro source is `timing_max_size` in `fft_equivalence.json`.
  - 10^{-12} in `fc_appendix.tex:16`. The source is `SUPPORT_TOLERANCE` in `fcrkpm.py:53`.
  - "64 rows" in `fc_appendix.tex:64`. The source is the `batch=64` default.
  - The repository rule asks that these be emitted too.
- **E-O5.** The Buckley–Leverett driver gates the front error below 0.05 and the inventory error below 1e-10 (`check_buckley_leverett.py:223`), but §6.7 does not state these declared bounds. Other sections state theirs.
- **E-O6.** §6.9: the replacement bound 2·rtol·‖b‖₂ follows from the stopping test whenever the recomputed balance equals a residual component. The text says this ("what the solver tolerance guarantees"). It could add that the gate therefore checks that the flux recomputation agrees with the system rows, not a conservation level independent of the solver.
- **E-O7.** §6.10 and Table 8: the IMPES trajectory record does not store thread settings, and the text admits this. The "one CPU thread" claim is still supported by `spectral_pressure.py:51,56`, which hard-codes `workers=1` for the FFTs. Citing that would close the gap.
- **E-O8.** The `max_cond_trace` diagnostic grows steadily with n on every seed, from about 3e4–1.5e5 at n = 16 to about 0.8–2.3e6 at n = 64. This might be worth a sentence in the open-limitation paragraph (`results.tex:108–113`). It is not a defect.
- **E-O9.** `emit_paper_macros.py` only prints a WARNING when artifacts come from different sources; it does not refuse. The appendix assigns the refusal to the separate provenance check, so this is consistent, but the emitter could also refuse. In this snapshot all sources agree.

## Checks I actually executed

1. Snapshot integrity:
   - `sha256sum MANIFEST.json` compared with `SNAPSHOT_ID`.
   - Re-hashed all 161 manifest entries and scanned for files not in the manifest.
   - `sha256sum -c` on the Hamilton `SHA256SUMS`.
2. Provenance: compared `numerical_source_sha256` in every validation artifact with the current snapshot sources and across artifacts (1 distinct set, 0 mismatches). Checked the Hamilton record digests against the sources.
3. Macro regeneration: copied the source to `/tmp/r5ev-src`, ran `validation/scripts/emit_paper_macros.py`, and diffed `paper/generated/` against the snapshot. The result was byte-identical.
4. Read and checked the drivers against the text: `check_fc_darcy.py`, `check_fft_equivalence.py`, `check_formulation_comparison.py`, `check_perturbed_sensitivity.py`, `check_pressure_scaling.py`, `check_periodic_flow.py`, `check_periodic_transport_refinement.py`, `experiments/hamilton_fc/{run,impes}.py`, `rkpm/fc_darcy.py` and `rkpm/cwf.py` (solve, balance, diagnostics). For each I checked gates, tolerances, metrics and timing scope.
5. Inspected all JSON records under `validation/failed/` and the Hamilton `summary.json` and `impes.json`. The fixed-bound failure and the bound replacement are documented. `fcrkpm.py` is unchanged since the failed output-relative run.
6. Recomputed the derived values (rates, totals, ratios, counts, medians, boundary distances) from the artifacts and compared them with the macros and tables.
7. Tests: `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py` with `OPENBLAS_NUM_THREADS=1` gave 12 passed.
8. Discriminating timing split for the §6.6 attribution claim, at unit mobility and a = 2h:
   - n = 32: domains 1.15 s, assembly 0.31 s, equilibration + `splu` 0.18 s, full `cwf.solve` 0.22 s.
   - n = 64: domains 4.68 s, assembly 0.86 s, equilibration + `splu` 3.29 s, full `cwf.solve` 3.44 s.
   - So factorization dominates the direct solve, and Voronoi geometry dominates the direct "assembly".
9. Independent FC/direct equivalence at (n, a/h) = (8, 2.0) and (12, 2.5):
   - Operator difference 1.7e-16 and 4.9e-16; pressure difference 1.6e-12 and 9.4e-13.
   - FC balance 1.8e-12 and 7.1e-12.
   - Direct balance 2.4e-18 and 5.9e-18 in extended precision, and 6.3e-15 and 1.1e-14 after rounding to double (basis of E-02).
10. Source fidelity: ran `pdftotext` on `jafarzadeh2024fastconvolving.pdf` and checked every equation and section number cited in `fc_rkpm.tex` and `fc_appendix.tex`, including the §4.2.4 future-work remark and Eqs. (64)–(66) and (68).
11. Rendered PDF pages 16, 17, 20 and 21 at 80 dpi and inspected Tables 1, 2 and 4 and Figures 1 and 2 against the generated rows.

MINOR REVISION
