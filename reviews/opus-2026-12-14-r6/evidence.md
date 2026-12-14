# Simulated peer review (round 6): numerical verification and source fidelity

This is a simulated AI peer review. It is not a journal decision.

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman)
Report-ID prefix: E

## Snapshot verification

- `SNAPSHOT_ID` = `ac062f38cc44601d2e741bffe94fdb429a7501881974202872ea6a8f84510454`; `sha256(MANIFEST.json)` gives the same value. **Match.**
- `MANIFEST.json` lists 161 files. I re-hashed all 161 under `snapshot/source/`. **0 mismatches and 0 missing files.** The tree holds exactly 161 files.
- All reading was done in the snapshot. Executions ran on a scratch copy.

## Summary

I traced every macro used in Section 6 and in Appendices A–C (the `\providecommand` values in `paper/generated/*.tex`) back to `validation/*.json`, `validation/failed/*` and `validation/hardware/hamilton-fc-20261214/*`, and to the driver that wrote each one.

- **Re-emitting the macros.** I ran `validation/scripts/emit_paper_macros.py` on a scratch copy. It reproduces all five files in `paper/generated/` byte for byte.
- **Undefined macros.** Every macro the sections use is defined.
- **Artifact provenance.** All 13 required artifacts carry the same revision (`fc61b0a`). Their 38-file numerical-source digests match the snapshot sources.
- **Hamilton record.** `SHA256SUMS` verifies. The archived `run.py` and `impes.py` are identical to `experiments/hamilton_fc/`.
- **Independent recomputation.** I recomputed several key results from scratch, and all match the recorded values bit for bit:
  - the bounded FC Darcy solves at n=16 and 32 (error, iterations, residual, balance);
  - the gate's seed-7 VC–NSNI cloud at n=16, 32 and 64 (including the rise to 1.636e-3 and the 0.127 maximum nodal error);
  - the seed-7 SCNI–Nitsche cloud at n=64.

The paper's interpretation is careful on the points the brief asked me to check:

- **SCNI–Nitsche gate failure.** It is retained and flagged with a dagger. `baseline_passes=False` is recorded, with thresholds unchanged.
- **Inflated VC–NSNI perturbed rate.** The 2.48 rate is explicitly disqualified, with the n=64 rise disclosed.
- **Failed records are used and stated correctly.** I checked all five files in `validation/failed/` against the text:
  - The output-relative FC metric failure is reported. I confirmed that `rkpm/fcrkpm.py`, `kernel.py` and `window.py` are unchanged since that failed run, so "the operator code is unchanged" is true.
  - The old double-precision conservation failure is reported: 4 cases, 1 scalar and 3 tensor, worst 4.79e-9.
  - The absolute balance-bound history is reported: the smoke run at 2.44e-11 against a 1e-12 bound, the partial log, and the replacement bound 2·rtol·‖b‖ applied after the failure.
- **Balance on extended- versus double-precision solutions** is disclosed, including that the direct-solve balance is not an independent check.
- **Timing claims** are labelled as implementation measurements. The 3-of-18 FC-faster cases and the crossover between a/h=6 and 8 match the table.
- **Archived GPU results** from revision 1b1493a are excluded from the paper. Only the `hamilton-fc-20261214` record is emitted, and the emitter checks its source digests.
- **No physical validation is claimed** anywhere.

I found one genuine number-attribution defect.

## REQUIRED changes

**E-01: the GMRES residual bound in the equivalence paragraph comes from the wrong artifact and is false for the equivalence solves.**

- **Where:** `paper/sections/results.tex:252` (Section 6.6, "Equivalence"):
  > "The GMRES solution, with true relative residual at most \num{\FCDarcyMaxResidual} (declared bound …), balances every cell to \num{\FCDarcyFCBalance} here and to \num{\FCDarcyConvergenceBalance} in the refinement study below"
- **The defect:** `\FCDarcyMaxResidual` (7.48e-13) is emitted from `fc_darcy_convergence.json` (`results.max_fc_residual`; `emit_paper_macros.py:127`). That is the refinement study, not the equivalence study this paragraph describes. In `validation/fc_darcy_equivalence.json` the GMRES true relative residuals reach **9.56e-13** (n=16, a/h=2.5), and n=12, a/h=2.5 reaches 6.65e-13. So "at most 7.48e-13" is false for the solves in this paragraph.
- **Scope:** both values are well inside the declared 1e-11 bound, so no gate outcome changes.
- **Why it is still required:** the number is attributed to an artifact that did not produce it.
- **Fix:** emit the maximum residual over both artifacts, or emit a separate macro for the equivalence study, and quote each with its own study.

## OPTIONAL notes

**E-O1: the Schur-complement setup time also includes other work** (`results.tex:263`, `\FCDarcyFinestPreconditionerSeconds`). The quantity is `fc_preconditioner_seconds` (`rkpm/fc_darcy.py:310-324`). Besides the constraint Schur complement, it includes building the box Fourier symbols and the dense LU factorization. "Preconditioner setup (box symbols and constraint Schur complement)" would be exact. The table caption already describes this correctly.

**E-O2: the constraint and system residuals in Section 6.1 are maxima over all cases** (`results.tex:28`). `\NamedComparisonTraceError` and `\NamedComparisonProjectedResidual` are maxima over every VC–NSNI case: patch, manufactured, and scalar and tensor conservation (`emit_paper_macros.py:318-319`). They are not taken over the patch tests alone. As upper bounds the statements are correct, but saying "over all gated cases" would avoid implying they are patch-only values.

**E-O3: the Buckley–Leverett gate is not stated** (`results.tex:338-340`). The driver gates the front speed at a relative error below 0.05 and the inventory below 1e-10 (`check_buckley_leverett.py:223`). The text reports 0.00385 and 5.56e-15 as analytical and implementation results without the declared tolerances. Other sections state their gates, so stating these would keep the reporting consistent. The tolerances should be emitted as macros.

**E-O4: "the affine patch test passes" in the sensitivity study has no threshold** (`results.tex:106`). `check_perturbed_sensitivity.py` records `affine_patch_error` but applies no gate. "Passes" implicitly refers to the 1e-11 tolerance of Section 6.1. Say so, or say "is reproduced to 6.86e-12".

**E-O5: the largest boundary condition number is on the failing case** (`results.tex:108-112`). The largest trace moment-matrix condition number, 2.34e6, occurs on the gate's cloud at n=64, which is exactly the case where the VC–NSNI error rises. The monotone clouds at n=64 reach 0.85–1.4e6, so this does not overturn the paper's conclusion. Still, a careful reader would want to know where the maximum occurs.

**E-O6: the balance-growth explanation is untested** (`results.tex:252`). "The balance error grows with n … because the residual is normalized by the global load while the balance is normalized by the local flux" is plausible but was not checked. The recorded growth is about 570x from n=16 to 256, faster than either n or n². "Is consistent with" or "likely because" would match the evidence.

**E-O7: the O(N log N) remark is optimistic** (`results.tex:465`). Per 4x increase in N, the CG time ratios are 2.5, 4.7, 5.3 and 5.3. N log N predicts about 4.5 at these sizes. "Barely grows … consistent with O(N log N)" is a little generous. "Roughly proportional to N log N, with some excess at the largest sizes" would be more accurate.

**E-O8: the snapshot omits files that the appendix and tests refer to.** This is a scope note, not a manuscript defect.
- Appendix C.1 (`reproduction_appendix.tex:24-25`) says the resolved environment is under `provenance/`, but the snapshot contains only `provenance/ai_use_statement.tex`.
- Appendix C.3 (line 63) says older CPU/GPU records remain in `validation/hardware/`, but only `hamilton-fc-20261214` is in the snapshot.
- As a result, `tests/test_reproduction_contract.py`, `tests/test_hamilton_evidence.py` and `tests/test_scaling_evidence.py` error with `FileNotFoundError` for `validation/hardware/hamilton-20260926` and `hamilton-scaling-20260926`.

The release or supplement package should include these files, or the appendix wording should not depend on them.

**E-O9: provenance enforcement sits outside the emitter.** `emit_paper_macros.py:731-733` only prints a WARNING when artifacts come from mixed revisions or sources. Enforcement is in `scripts/update_validation_provenance.py`, which matches the appendix's description of "the provenance check". Making the emitter fail as well would close the gap.

**E-O10: the double-dagger rule is more general than its caption.** The emitter adds the ‡ in Table 1 whenever the seed's 16–32–64 sequence is non-monotone (`emit_paper_macros.py:388`). The caption describes the narrower case where the error rises at n=64. The two agree for the current data, but either the rule or the caption should be aligned.

## Checks executed

1. **Snapshot integrity.** I checked `sha256(MANIFEST.json)` against `SNAPSHOT_ID` and re-hashed all 161 manifest entries: everything matched.
2. **Macro regeneration.** I copied the snapshot to scratch and ran `emit_paper_macros.py` (`OPENBLAS_NUM_THREADS=1`). `diff -r` against the snapshot's `paper/generated/` was identical. I also confirmed that every macro used in `sections/*.tex` is defined.
3. **Artifact provenance.** All 13 required JSON artifacts: same revision `fc61b0a`, and all 38 `numerical_source_sha256` entries match the snapshot files. Failed records: I diffed their source digests against the current sources. For the FC record, the operator files are unchanged; the changes are in `spectral_pressure.py`, `periodic_transport.py` and some drivers, which the bounded field check does not import.
4. **Hamilton record.** `sha256sum -c SHA256SUMS` passed. The archived `run.py` and `impes.py` hash-match `experiments/hamilton_fc/`. I checked the balance ratios (max 0.334), that GPU timings synchronize before and after each solve, and that IMPES runs warm-start.
5. **Driver gates.** I read the gates in these drivers against the paper's description:
   - `check_formulation_comparison.py`: 1e-11 patch, trace and system; 1e-10 balance; rate ≥ 1.5 with decreasing errors; `baseline_passes` separated from the main gate.
   - `check_fft_equivalence.py`: 1e-12 tolerance; affine reproduction < 1e-9; leakage check.
   - `check_fc_darcy.py`: residual 1e-11, FC balance 1e-7, direct balance 1e-10.
   - `check_pressure_scaling.py`: bound 2·rtol·‖b‖.
   - `check_periodic_flow.py`: absolute balance 1e-9.
   - `check_perturbed_sensitivity.py`: no gate.
6. **Data-level cross-checks.** I recomputed the formulation-table entries, the baseline successive rates (1.235, 1.541), the timing ratios, the 3-of-18 faster cases, the 2.60–29.1 setup ratios, the FC Darcy totals (2.34 and 46.5 s), the mean-multiplier attribution by test, the old-failure counts, the sensitivity medians, monotonicity and boundary distances, the Hamilton speedups, and the CPU-faster-at-n=64 sentence. All agree with the text, apart from E-01.
7. **Targeted tests.** `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py`: 19 passed. The contract, Hamilton and scaling evidence tests error only because the archived hardware directories are missing from the snapshot (E-O8). `tests/test_fft.py` and `tests/test_scni_consistency.py` were run in the same batch.
8. **Independent recomputation.** I ran `FCDarcy` at n=16 and 32 and got error, iterations, residual and balance identical to `fc_darcy_convergence.json`. I ran `execute('vc_nsni_cwf2')` on seed 7 at n=16, 32 and 64, and `execute('scni_nitsche')` on seed 7 at n=64. The errors 2.432e-3, 2.308e-4 and 1.636e-3 (VC–NSNI) and 4.016e-4 (SCNI–Nitsche) are identical to the artifacts. The largest nodal error of 0.127 against a median of 2.0e-4 confirms the "few particles near the boundary" statement.
9. **PDF rendering.** I checked the text of Sections 6.1–6.10 and Appendix C with `pdftotext -layout` (no `??`), and viewed Figure 1 (page 18) as a PNG to confirm it matches its caption.

MINOR REVISION
