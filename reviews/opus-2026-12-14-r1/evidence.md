# Simulated peer review (round opus-r1): numerical verification and source fidelity

This is a simulated AI peer review, not a journal acceptance decision.
Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman).
Reviewer focus: numerical verification and source fidelity. Report-ID prefix: E.

## Snapshot verification

- `sha256(MANIFEST.json)` = `88bdf44967742a9cebc3adbbb6238cddf716318899be8b1e1b1fe4f66b7937d2`, which equals `SNAPSHOT_ID`.
- MANIFEST lists 149 files (parent commit `8d5d8e3`, round `opus-r1`). I re-hashed every file under `snapshot/source/`. None is missing, none has a mismatched digest, and no unlisted file is present.
- Scope limitation, not a hash failure: the snapshot has no `validation/hardware/` and no `experiments/` directory. The Section 6.10 GPU macros are emitted from `validation/hardware/hamilton-fc-20261214/{summary,impes}.json`, and the retained failed GPU smoke record names the driver `experiments/hamilton_fc/run.py`. Neither the artifacts nor the driver can be checked from this snapshot (see E-01).

## Summary

Outside the GPU section, the evidence chain holds up well:

- **Macros regenerate exactly.** I ran `emit_paper_macros.py` on a scratch copy (excluding the Hamilton emitter, which cannot run without `validation/hardware/`). It reproduces `results_macros.tex` and all four generated tables byte for byte.
- **Artifacts match the current source.** All 13 required artifacts record the same `numerical_source_sha256` set (38 files), and every digest matches the snapshot source.
- **Spot reruns agree exactly.** Rerunning the entrywise FC operator check, two bounded FC-Darcy equivalence cases and the seed-7 cloud-sensitivity cases gave the recorded numbers to every printed digit.
- **The FFT source is represented faithfully.** I checked the cited Jafarzadeh–Hillman equation numbers against the local PDF: (40) χ, (41)–(49) the shape function and moment matrix, (55)–(57) the reflected kernel, (60), (63) and (64)–(68). The statement that stabilized integration was left to future work is also supported (JH p. 13: "The convolutional form for RKPM with stabilizers is also left for future…").
- **Failures are mostly reported.** The SCNI baseline gate failure and the FC output-relative-metric failure are retained and reported honestly.

The defects are in what is reported and how it is interpreted, not in the arithmetic:

1. **GPU evidence.** The GPU section, abstract and conclusions report CPU/GPU measurements. Three other parts of the manuscript (declarations, Appendix C, Appendix B) say GPU measurements are not reported or that only CPU execution is reported. The underlying artifacts are not in the reviewed evidence.
2. **An unreported failed run.** A retained failed record shows the enriched method failing its own conservation gate (up to 4.8e-9 against 1e-10). The paper does not report it, and it bears directly on the claim that conservation holds "to roundoff in every direct solve".
3. **The "independent" balance check is not independent for the direct path.** The direct solver's extended-precision refinement drives exactly the flux-recomputed balance that is then reported as an independent check.
4. **Iterative conservation is overstated.** The bounded FC solves reach a flux-relative balance of 6.6e-9 at n=256, about 10^4 times the residual. Only the 2.1e-11 value from the small equivalence cases is reported. The stated GMRES stopping tolerance (1e-11) also differs from the code (1e-12).
5. **Timing conclusions** overstate the evidence in two places, and the sparse-direct baseline is not described.

## REQUIRED changes

**E-01. GPU results: the manuscript contradicts itself, and the evidence is absent from the reviewed artifacts.**

- *Where:* `paper/sections/results.tex:527-587` (Section 6.10, Tables 8–9); `paper/main.tex:78` (abstract: "On one integrated GPU … several times faster"); `paper/sections/conclusions.tex:49`.
- *What contradicts it:*
  - `paper/sections/reproduction_appendix.tex:63-66`: "Archived same-host CPU/GPU measurements … remain in `validation/hardware/` … and are not reported in this paper."
  - `paper/sections/declarations.tex:9-11`: "The default verification target regenerates all reported data and figures on a CPU. Archived GPU measurements … are not reported in this paper."
  - `paper/sections/fc_appendix.tex:59`: "only CPU execution is reported here."
- *Provenance:* the emitter (`validation/scripts/emit_paper_macros.py:547-621`) reads the Hamilton records outside `REQUIRED_ARTIFACTS`. It checks their digests only against `rkpm/` (plus `validation/` for the summary record). The IMPES record does not hash its own driver, and the provenance statement in Appendix C ("all artifacts share one set of digests") does not cover these records.
- *Snapshot:* `validation/hardware/hamilton-fc-20261214/` and `experiments/hamilton_fc/run.py` are not in the snapshot. I could not check that the GPU driver measures what Section 6.10 says, including the warm-up, the "unchanged operator" claim and the CPU/GPU operator-difference metric. I could not trace any `\HamiltonFC*` or `\HamiltonIMPES*` number to JSON. In a scratch copy, `tests/test_hamilton_evidence.py`, `tests/test_reproduction_contract.py` and `tests/test_scaling_evidence.py` error out because `validation/hardware/hamilton-*-20260926` is missing.
- *Required:* either remove Section 6.10 and the GPU claims in the abstract and conclusions, or:
  - (a) rewrite Appendix C, the declarations and Appendix B to describe the new same-host record separately from the excluded `1b1493a` archive;
  - (b) name its artifacts, driver and source digests, and state that `make reproduce` does not regenerate it;
  - (c) include those files in the reviewed evidence.

**E-02. A retained failed run of the enriched method's conservation gate is not reported.**

- *Where:* `validation/failed/formulation_comparison_41de66cbdf61.json` (revision `e3c460b`).
- *What it shows:* `passes: false`, with the `vc_nsni_cwf2` conservation gate (1e-10) failing in four cases: uniform η=10 at 1.08e-10, uniform anisotropic η=10 at 4.79e-9, perturbed anisotropic η=0.1 and η=10. The current pass (4.5e-16) depends on the extended-precision refinement described at `paper/sections/nodal_integration.tex:204-212`.
- *Why it matters:* the repository rule requires failed results to be preserved *and reported*. The record also bears directly on "Conservation holds to roundoff in every direct solve" (`main.tex:81`) and the corresponding sentence at `conclusions.tex:11`. With an ordinary double-precision direct solve, the flux-relative balance at contrast 1e3 and anisotropy 100 was about 5e-9.
- *Required:* report this record in Section 6.3 or Appendix C, as done for the FC output-relative failure. Qualify the roundoff claim as holding for the extended-precision refined direct solve.

**E-03. For the direct path, the "independently recomputed" cell balance is the quantity the solver drives to zero.**

- *Where:* `rkpm/cwf.py:135-142`. In each refinement step, the residual entries of the P0 (cell) rows are replaced by `-balance(...)`, the flux-recomputed cell residual evaluated in long double. Refinement repeats until the correction stalls.
- *What the paper claims:* `results.tex:155` ("We recompute the residual … from the interior and boundary-reaction fluxes"), the abstract (`main.tex:79`, "independently recomputed cell balances") and the introduction (`introduction.tex:79`) all present this as an independent check of conservation.
- *Why it matters:* for the direct VC–NSNI/CWF–II solves (Table 1 "Balance" 4.53e-16, Section 6.3, sensitivity cases at about 1e-17, direct balance 9.7e-18 in Section 6.6), the reported quantity is the target of the iterative refinement. It is not an a-posteriori check. The check is independent only for the FC/GMRES and periodic paths.
- *Required:* state this in Section 3 ("Solution") and Section 6.3, and drop or qualify "independent" for the direct path.
- *Related, in Table 1:* the SCNI–Nitsche baseline is solved with plain double-precision `spsolve` (`rkpm/eg.py:333`), with no refinement. The side-by-side Balance column (4.36e-12 against 4.53e-16) therefore reflects the solver as much as the discretization. Say so in the caption of `tab:formulation`.

**E-04. The iterative-conservation claim rests on the smallest cases; the larger bounded FC solves are omitted.**

- *The data:* in `validation/fc_darcy_convergence.json`, the FC/GMRES flux-relative balance grows steadily with n while the true residual stays below 7.5e-13. The values are 1.16e-11 (n=16), 4.55e-11, 4.78e-10, 1.54e-9 and 6.57e-9 (n=256). The macro `\FCDarcyConvergenceBalance` (6.565e-9) is emitted but never used.
- *What the paper reports:* only the equivalence-case value 2.13e-11 for n≤16 (`results.tex:270-275`), then the conclusion "an iterative solve satisfies it to the accuracy of its residual". The abstract (`main.tex:81-82`) and `conclusions.tex:12-13` say "to the solver tolerance in the iterative ones."
- *Why it matters:* a flux-relative balance 10^4 times the relative residual is consistent with a global-residual stop and a shrinking local flux scale (the same mechanism the authors handle with the `2 rtol ||b||` bound in Section 6.9). The paper neither reports nor explains it.
- *Required:*
  - Report `\FCDarcyConvergenceBalance` in Section 6.6.
  - Explain the scaling, or apply the same absolute `rtol·||b||` bound used in Section 6.9.
  - Make the abstract and conclusion wording consistent with the metric actually reported.

**E-05. The stated GMRES stopping tolerance does not match the code.**

- *What the paper says:* `results.tex:270-271` ("The GMRES solution, stopped at true relative residual \num{\FCDarcyResidualGate}") and `reproduction_appendix.tex:114` ("Restarted GMRES stops at true relative residual \num{\FCDarcyResidualGate}"). Both print 1e-11.
- *What the code does:* `FCDarcy.solve` is called without arguments (`validation/scripts/check_fc_darcy.py:73,111`), so `rtol=1.e-12` (`rkpm/fc_darcy.py:333`). The value 1e-11 is the acceptance gate (`GATES['residual']`), not the stopping tolerance. The recorded residuals are at most 7.5e-13.
- *Required:* state the actual stopping tolerance and emit it from the artifact (it is not currently recorded in `setup`). State the 1e-11 separately as the gate.

**E-06. The "earlier failed run" described in Section 6.9 does not match the retained record, and its bound is hand-typed.**

- *What the paper says:* `results.tex:500-502`: "An earlier run of this study used an absolute bound of $10^{-12}$ … that record is retained."
- *What the record is:* the only matching file is `validation/failed/hamilton_fc_smoke_absolute_balance_gate_2026-12-14.json`. It is a one-repeat, n=24 CPU+HIP smoke run produced by `experiments/hamilton_fc/run.py` (not in the snapshot). It is not the CPU pressure-scaling study, and it contains neither the 1e-12 bound nor any gate field; only `passed: false` and balances of 1.5e-11 and 2.4e-11.
- *Hand-typed numbers:* the `10^{-12}` and the factor `2` in `2\,\mathrm{rtol}\,\|b\|_2` (`results.tex:499`; `GATES['balance_factor']` in `check_pressure_scaling.py:31`) are typed by hand, contrary to the macro rule.
- *Required:* describe the record accurately (what was run, where, by which driver). Emit the failed bound and the balance factor from recorded artifacts, recording the bound in the failed record if necessary.

**E-07. A timing conclusion is not supported by Table 3.**

- *What the paper says:* `conclusions.tex:43-45`: "For one operator application at small supports, a compiled sparse product remains faster than the transforms."
- *What Table 3 shows:* the CSR product is faster in 17 of 18 cases (`\FCTimingFasterCount`=1). That includes every tested support up to a/h=8 at n=64 and n=256.
- *Why the one exception is suspect:* the single FC-faster point, (8,128), has a CSR time 8.7 times its n=64 value but only 2.2 times smaller than its n=256 value. Expected scaling is about 4× per refinement. The point looks like a timing outlier on a host that `reproduction_appendix.tex:43-46` says was shared with unrelated jobs.
- *Required:*
  - Change "at small supports" to match the data (sparse faster at every tested support except one point).
  - In Section 6.5 (`results.tex:224-226`), flag the (8,128) case as a likely outlier rather than present it as the one case where FC wins.
  - Moderate "changes little with support size" (`results.tex:217-219`): at n=256 the FC time rises 50%, from 0.032 to 0.048 s, at a/h=8.

**E-08. The sparse-direct baseline behind the largest cost ratios is not specified.**

- *Where the ratios appear:* `results.tex:423-427` and Table 5 (127 s against 5.6 s), `results.tex:488-490` and Table 7 (549 s against 3.46 s at n=256), and the claims in `conclusions.tex:45-47`.
- *What "Sparse LU" actually is:* SciPy `spsolve` (SuperLU, default COLAMD ordering) on a 74-nonzeros-per-row matrix (`rkpm/periodic_flow.py:277-297`).
- *Where the time goes:* my scratch measurement (n=64 and n=96) shows that assembly costs under 2% of the solve time and factorization dominates. The comparison therefore measures SuperLU/COLAMD fill-in on a wide stencil, not sparse-direct methods in general.
- *Required:* name the package and ordering in the text or the captions of Tables 5 and 7. Limit the cost conclusions to that baseline.

**E-09. The gate's passing perturbed rate is reported without qualification at the point where it is reported.**

- *Where:* `results.tex:75-76` ("on the perturbed cloud of the gate at 2.48; both pass") and Table 1, where the rate has no marker.
- *Why it matters:* the fitted rate of 2.48 exceeds the nominal order. It depends on an n=32 error on seed 7 (2.31e-4) that is the smallest of all five clouds at n=32 (Table 2 minimum). Refining that same cloud raises the error sevenfold, to 1.64e-3 at n=64 (`perturbed_sensitivity.json`; reproduced exactly in my rerun).
- *The asymmetry:* the baseline's failed gate is explained at length as pre-asymptotic. The enriched method's pass is not qualified until a later paragraph.
- *Required:* qualify the pass where it is reported, in the sentence and in the caption of `tab:formulation`. State that the same cloud is non-monotone beyond the gate sequence.

## OPTIONAL notes

- **E-O1. Report all four affine-reproduction values.** `results.tex:209-211` reports the interpolation (4.4e-15) and direct-gradient (6.8e-13) values, but not the implicit gradient (3.4e-13) or the NSNI derivative of an affine field (1.16e-10; `\FCAffineError`, unused). The driver gates affine reproduction at 1e-9 (`check_fft_equivalence.py:256`), 1000 times looser than the declared 1e-12 tolerance; the paper does not say so.
- **E-O2. Counting in the cloud-diagnostic sentence.** The weak-boundary-point diagnostic depends only on the cloud, not the method. "30 of all 30 cases, for both methods" (`results.tex:116-120`) therefore counts 15 clouds twice. Say "all 15 clouds".
- **E-O3. Prefer the specific macro in Section 6.2.** `\BaselineGateOutcome` (`results.tex:79`) is the aggregate `baseline_passes` flag. The sentence is about the perturbed sequence, for which `\BaselineComparisonGatePerturbed` exists.
- **E-O4. Hand-typed sizes.** Sizes appear by hand in the caption of `fig:sensitivity` ("n=16 to 64", `results.tex:142`) and as "n=32"/"n=64" at `results.tex:94,99`. Use `\SensitivitySizes` or emitted values. The emitter itself hard-codes the 32/64 keys (`emit_paper_macros.py:480-484`).
- **E-O5. State the Buckley–Leverett gate.** The front-speed gate (5%) and the inventory gate (1e-10) in `check_buckley_leverett.py:223` are not stated in Section 6.7. State them, as is done for the other gated checks.
- **E-O6. Mention warm starts in the IMPES counts.** The IMPES pressure-iteration counts in Table 5 come from warm-started solves (`rkpm/periodic_transport.py:71`, `initial=`), while the scaling study starts from zero. A one-line note would avoid readers comparing the counts directly.
- **E-O7. Table 3 formatting.** In the last row, `direct setup` prints as "3.1  ×10^1" with misaligned spacing (`table-format=1.2e-1` with 30.97).
- **E-O8. Disclose the metric change in the Section 6.5 field check.** The switch from output-relative to product-scale normalization after the failed run is disclosed and defensible. Since it was introduced after a failure, also report the output-relative values of the current run (the smooth-field NSNI derivative), so readers can see that the operator did not change and only the metric did.
- **E-O9. Stability sample size.** The singular-value check in Section 6.4 uses 6×6 clouds (36 particles). Give the size in the text, not only in Appendix C.

## Checks actually executed

1. **Snapshot integrity.** I confirmed SNAPSHOT_ID equals SHA-256 of MANIFEST.json, re-hashed all 149 manifest entries under `source/` and walked the tree for unlisted files. Result: 0 missing, 0 mismatched, 0 extra.
2. **Artifact provenance.** I checked the `numerical_source_sha256` of all 13 required `validation/*.json` against the snapshot sources (all match) and compared `git_revision` (`af39494`) across artifacts (uniform).
3. **Emitter reproduction.** I ran `emit_scalars`, `emit_periodic_results`, `emit_fc_results` and the four table emitters into `/tmp/r1ev-gen` and diffed against `paper/generated/*`. All are identical except the Hamilton block, which raises `FileNotFoundError` for `validation/hardware/...`.
4. **Unused macros.** Listing the emitted macros not referenced in any `.tex` or `.pgf` found `\FCDarcyConvergenceBalance`, `\FCAffineError`, `\FCDarcyMaxResidual` and others (relevant to E-04 and E-O1).
5. **Targeted tests.** `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py` gave 12 passed. `tests/test_hamilton_evidence.py`, `tests/test_reproduction_contract.py` and `tests/test_scaling_evidence.py` error because `validation/hardware/` is missing from the snapshot (E-01).
6. **Reruns, all matching the recorded values to every printed digit:**
   - `dense_bounded` for 1D/2D at a/h=2.0 and 2.5: max 1.812366502424169e-14, leakage 0.
   - FC-Darcy equivalence at (8,2.0) and (12,2.5): pressure differences 1.5604e-12 and 9.382e-13, balances 1.822e-12 and 7.138e-12.
   - Perturbed seed 7, n=32/64, both paths: VC errors 2.3078e-4 and 1.63634e-3, SCNI errors 1.68184e-3 and 4.01632e-4. The n=64 VC maximum nodal error is 0.127, at (0.9485, 0.0123).
7. **Timing decomposition (scratch machine, one thread):**
   - Periodic `assemble` against `solve_sparse` at n=64 and 96: 0.08 s / 5.7 s and 0.17 s / 23.6 s.
   - Bounded `cwf.solve`, LU only against the full refinement, at n=32 and 64: 0.11 s / 0.12 s and 1.92 s / 2.09 s. Factorization dominates in both cases.
8. **Hand recomputation from JSON:**
   - Fig. 1 / Table 2 statistics: medians, monotone counts, within-one-spacing count 12, median distance 0.706.
   - Table 3 ratios and the setup-ratio range 2.26–25.3.
   - Table 4 totals: 3.43 s and 66.4 s.
   - FC-Darcy balance and residual per n (E-04).
   - The Welge speed (S_e*=1/√2 gives v*=2.0118).
9. **Failed records inspected.** Contents and source digests of all three files in `validation/failed/` (E-02, E-06; FC metric record consistent with `\FCFailedOutputRelative`).
10. **Source fidelity.** I extracted `jafarzadeh2024fastconvolving.pdf` with `pdftotext` and compared the cited equation numbers and the claim that stabilization was left to future work against the PDF.
11. **Rendered pages.** I viewed pages 15, 16, 18, 19, 22 and 24 of `main.pdf` (Tables 1–4, 6, 8, 9; Figs. 1, 2, 5) at 80 dpi.

MAJOR REVISION
