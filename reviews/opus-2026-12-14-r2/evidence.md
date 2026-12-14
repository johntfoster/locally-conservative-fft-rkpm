# Simulated peer review (round 2): numerical verification and source fidelity

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman).
This is a simulated AI peer review. It is not journal acceptance.
Reviewer focus: numerical verification and source fidelity. Report-ID prefix: E.

## Snapshot verification

- `sha256(MANIFEST.json)` = `171a7e28fb068137e8035751ea89a2ccc795a8c1a56518be4a1bdb889a9495f9`, which equals `SNAPSHOT_ID`.
- The manifest lists 160 files (round `opus-r2`, parent commit `3adc0614949e`). I re-hashed every listed file under `snapshot/source/`: 0 mismatches, 0 missing, 0 files on disk that the manifest does not list.
- Scope note: the archived hardware directories from the earlier implementation (`validation/hardware/hamilton-scaling-20260926`, `hamilton-full-impes-20260928`, revision `1b1493a`) are not in the snapshot. Appendix C says they "remain in `validation/hardware/`", and I could not check that claim from the snapshot. The tests that read them (`tests/test_scaling_evidence.py`, `tests/test_full_impes_evidence.py`) fail in a scratch copy with `FileNotFoundError`. That failure comes from how the snapshot was assembled, not from the manuscript. No manuscript macro reads those directories, so the archived GPU results are excluded from the paper as claimed.

## Summary

The chain from artifact to manuscript works. I re-ran `validation/scripts/emit_paper_macros.py` on a scratch copy. All five generated files (`results_macros.tex` and the four table files) came out byte-identical to the snapshot. Every `numerical_source_sha256` digest in the 13 required artifacts matches the snapshot sources. Every `rkpm/` digest recorded in the Hamilton hardware records also matches, as does `SHA256SUMS`.

I traced every macro in Section 6 and the appendices to its JSON field and driver, and recomputed the derived values by hand. These include:
- the CSR/FC ratio range and the setup-ratio range;
- the flat-FC window at n=256;
- the successive and fitted rates;
- the sensitivity medians, monotone counts, within-one-spacing counts and median distances;
- the FC/direct totals at n=128;
- the GPU ratios.

All of them agree with the text and tables. The retained failures are present and read by the emitter:
- the FC output-relative metric record;
- the double-precision formulation-comparison record;
- the absolute-balance GPU smoke record;
- the partial CPU scaling log.

The emitter refuses to proceed if those records stop being failures. The SCNI baseline gate failure is reported with its recorded outcome and marked with a dagger. A targeted rerun reproduced the recorded FC/direct pressure differences and the seed-7, n=32 VC error to all printed digits.

The remaining problems are about interpretation and disclosure, not arithmetic:

1. The cell-balance and trace values called "roundoff" for the direct solves are computed on an extended-precision (`float128`) solution vector. When I rounded that solution to double precision, the balance rose to as much as 8.3e-13 and the trace error rose from 1.3e-18 to about 2e-15.
2. The abstract and conclusions say conservation holds to roundoff "in every direct solve" and call the balances "independent". Both statements conflict with Section 3.2 and with a retained failed record.
3. The description of that failed record leaves out one failure in each of two categories.
4. The CPU/GPU host-comparison sentence attributes a 3.5x CPU difference to host load alone. The two hosts have different CPUs.
5. The weak-support diagnostic in the sensitivity study is method-independent by construction, so "for both methods" adds no evidence.
6. The size of the localized boundary error at the finest resolution is not reported.
7. Both recorded balance-gate studies would also have failed the original absolute bound, but the text does not say so.

## REQUIRED changes

**E-01: Direct-solve balance and trace values are measured on an extended-precision solution vector; say so, and report the double-precision values.**
- Location: `paper/sections/results.tex:28-31` (`\NamedComparisonTraceError` = 1.30e-18), `:161-164` (`\NamedComparisonBalanceError` = 4.53e-16), `:266-271` (`\FCDarcyDirectBalance` = 9.74e-18), and Table 1 (`tab:formulation`).
- Code: `rkpm/cwf.py:128-151` keeps `y` as `np.longdouble` and returns `c, o` as `float128`. `cwf.diagnostics` / `cwf.balance` then evaluate the balance and trace on that extended-precision vector.
- Why it matters: a trace error of 1.3e-18 at O(1) pressure is below double-precision resolution, which signals the problem. My scratch check used the 8×8 tensor-mobility conservation cases, η ∈ {0.01, 1, 10}, on uniform and seed-7 clouds. Rounding the returned solution to float64 and recomputing with the same `cwf.balance` raised the flux-relative balance from 3e-18–4e-16 to 4e-15–8.3e-13. The trace error rose to 1e-16–2e-15.
- Fix: state that the reported direct-solve values are for the extended-precision iterate. Report, or at least bound, the values after rounding to double, which is what any double-precision transport step would use. The gates still pass (1e-10 and 1e-11), but "roundoff" and the sub-ε trace value are misleading without this qualification.

**E-02: Abstract, contribution list and conclusions overstate conservation for direct solves and call the balances "independent".**
- Location: `paper/main.tex` abstract ("Conservation holds to roundoff in every direct solve of the enriched system"); `paper/sections/conclusions.tex:10` ("hold to roundoff … in every direct solve of the enriched system we tested"); `paper/sections/introduction.tex` contribution 4 and the abstract ("Independently recomputed cell balances").
- Conflicts:
  - `paper/sections/nodal_integration.tex:205` itself says the extended-precision refinement drives exactly the balance residual toward zero. The reported direct balance "measures how far this refinement converged, not an independent check of an unrefined solve."
  - The retained record `validation/failed/formulation_comparison_41de66cbdf61.json` is a direct solve of the enriched system with plain double-precision factorization. It reached 4.79e-9.
- Fix: qualify the claim as "with extended-precision residual refinement". Drop "independently" for the direct solves, or restrict it to the iterative solves and the transport inventory checks, where it does hold.

**E-03: The retained double-precision failure is described incompletely.**
- Location: `paper/sections/nodal_integration.tex:205` says the earlier implementation "missed the balance tolerance … in the tensor cases".
- What the record shows (`validation/failed/formulation_comparison_41de66cbdf61.json`):
  - Balance failures in two tensor cases: uniform η=10 at 4.79e-9, and perturbed η=10 at 1.36e-10.
  - A balance failure in one **scalar**-mobility case: `conservation`, uniform, η=10, at 1.08e-10 > 1e-10.
  - One tensor case that failed on the **trace** tolerance: perturbed η=0.1, trace 4.31e-11 > 1e-11, balance 3.2e-12.
- Fix: describe the retained failure accurately. A failed result has to be reported as it was recorded.

**E-04: Unsupported attribution of the CPU-time difference between hosts.**
- Location: `paper/sections/results.tex:542`: "The CPU times here are lower than in \cref{tab:scaling} because this host was otherwise idle, while the workstation used for \cref{tab:scaling} was shared."
- Why it is unsupported: the two hosts have different processors. `\TimingCPU` is an Intel i7-5960X (Haswell-E, 2014). `\HamiltonCPUModel` is an AMD Ryzen AI MAX+ 395 (`validation/hardware/hamilton-fc-20261214/environment.txt:76`). At n=1024, FC-CG takes 74.9 s on the workstation and 21.3 s on the second host. Microarchitecture, memory bandwidth and library builds can explain that ratio as well as load can. Nothing in the hardware record measures load or idleness.
- Fix: say the times differ because the hosts differ in CPU and load, and that the two cannot be compared. Appendix C already says this. Delete the causal "because".

**E-05: The weak-support diagnostic is method-independent, so "for both methods" adds no evidence.**
- Location: `paper/sections/results.tex:113-119`: "such points occur in \SensitivityCasesAtMinAppreciable{} of all \SensitivityAllCases{} cases, for both methods and with or without spikes, so they do not by themselves explain …".
- Driver: `validation/scripts/check_perturbed_sensitivity.py:28-48` computes `min_appreciable_trace` and `max_cond_trace` at the CWF-II constraint points (`cwf.boundary_trace`) of each **cloud**. The SCNI–Nitsche baseline does not use those points. The recorded values are identical for the two methods on each seed and n, so "30 of 30" is "15 clouds × 2" by construction.
- Weakness of the argument: it rests on a global minimum over all constraint points. The driver also records `appreciable_at_trace_nearest_worst`, which is 3–4 for every VC case, including the spikes. That is the more relevant evidence, and it is not reported. The driver also records `min_appreciable_facet` = 1 for most clouds, meaning some quadrature points have a single appreciable particle. That value is not reported either.
- Fix: state the argument in terms of the VC cases only (15 cases, all with the weak point, only some with spikes). Report the nearest-point statistic. Remove "for both methods".

**E-06: The size of the localized boundary error at the finest resolution is not reported.**
- Location: `paper/sections/results.tex:95-103`; `paper/sections/conclusions.tex:21-24` ("sporadic errors"); abstract ("on some perturbed clouds the error grows at a few particles").
- What is reported: the worst nodal error, 0.204, at n=16 only. A reader could take that as a coarse-grid effect.
- What the artifact shows (`validation/perturbed_sensitivity.json`): on the gate's cloud (seed 7) at **n=64**, the VC–NSNI/CWF–II largest nodal error is **0.127** at 0.79 spacings from the boundary. At n=32 it was 0.0024. The SCNI–Nitsche baseline on the same cloud and n has a largest nodal error of 0.0041. At n=64 the pointwise error therefore grows 50-fold under refinement and is about 30 times the baseline's.
- Fix: report this value through a generated macro. It is the clearest measure of the open limitation the paper acknowledges. Also note that the non-monotone sequence occurs on one cloud of five; "some" in the abstract overstates the frequency.

**E-07: The balance bound was replaced after a failure, and both recorded studies would also have failed the original bound. The text does not say so.**
- Location: `paper/sections/results.tex:492`.
- What the text says: the original absolute bound of 10^-12 was replaced "before the recorded runs", and only the GPU smoke failure is mentioned.
- What the artifacts show:
  - Recorded CPU study (`validation/pressure_scaling.json`): balances of 8.36e-12 (n=64 CG), 3.55e-12 (n=64 relaxation) and 1.04e-12 (n=128 CG).
  - Recorded GPU study (`hardware/hamilton-fc-20261214/summary.json`): the same values on both devices.
  - All of these exceed 10^-12.
  - The partial CPU run under the absolute gate (`validation/failed/pressure_scaling_absolute_balance_gate_partial_2026-12-14.log`) is retained but not mentioned.
- Why it matters: the new bound `2 rtol ‖b‖₂` is well motivated. Still, the repository rule forbids weakening tolerances to pass, so the manuscript must show plainly that the recorded results pass only under the replacement bound.
- Fix:
  - State that the recorded results pass only under the replacement bound.
  - Mention the partial CPU log.
  - Emit the original bound (hand-typed as `10^{-12}`; the failed smoke record stores no gate field) through a macro from a recorded field, as is done for every other tolerance.

**E-08: The conclusion on single-application cost overclaims beyond the tested range.**
- Location: `paper/sections/conclusions.tex:42`: "the transform cost does not depend on support size, so the comparison shifts only for supports larger than those tested."
- Why it overclaims:
  - The measured FC time at n=256 rises from 0.032 s to 0.048 s between a/h=6 and 8, because the box padding grows. Results Section 6.5 correctly says it "changes little".
  - The full enriched operator at n=128 and a/h=2 is 10 times slower by convolution than by CSR (`\FCDarcyCompareFCApply` vs `\FCDarcyCompareCSRApply`).
  - Whether, and for which operator, the comparison "shifts" at larger supports is untested.
- Fix: present this as an expectation from the O(N_T log N_T) cost model, not a finding. Note that the measured FC cost grows mildly with support through the box size.

## OPTIONAL notes

- **E-O1:** The affine-reproduction check gates at `reproduction_max < 1e-9` (`check_fft_equivalence.py:225`), not at the declared 1e-12. Its largest component, the NSNI derivative of an affine field at 1.16e-10 (`\FCAffineError`, which is unused), goes unreported. Section 6.5 reports only the value and gradient components (4.4e-15 and 6.8e-13). Stating the separate tolerance and the omitted component would complete the record.
- **E-O2:** Some gates are enforced by `assert` in `check_periodic_flow.py` and appear nowhere in the manuscript: mass error < 1e-11, cell balance < 1e-9, pressure residual < 2e-10 (twice the stated stopping tolerance), saturation difference < 1e-8 and pressure difference < 1e-7. The Buckley–Leverett gate (front error < 0.05, mass < 1e-10) and the FC-Darcy GMRES `rtol=1e-12` versus the declared 1e-11 are also undeclared. Consider listing them in Appendix C.4.
- **E-O3:** In the coupled refinement study (Table 6), each reference is only twice as fine as the finest level: n=96 against 48, and Δt=5e-5 against 1e-4. Errors at the finest level are therefore underestimated, and apparent rates are inflated (temporal L1 rates of 1.24 and 1.59 for a first-order step). The text claims only that the errors decrease, which is correct. A sentence noting this would stop readers from fitting rates.
- **E-O4:** The retained double-precision record (`e3c460b`) has the SCNI–Nitsche perturbed gate *passing* (rate 1.574, n=8 error 0.0157). The current run fails it (rate 1.388, n=8 error 0.0115). The baseline outcome is therefore sensitive to revision, which supports the paper's "pre-asymptotic" reading but is not mentioned.
- **E-O5:** All artifacts record `git_revision` af39494, but the sources they hash correspond to later, uncommitted changes (committed in 8d5d8e3). Provenance rests on the SHA-256 digests, which match. Appendix C's "parent Git revision" wording is accurate, but a reader could misread it.
- **E-O6:** Section 6.10 says the CPU "remains faster for CG" at n=64. Relaxation is also faster on the CPU there (ratio 0.471). The abstract's "several times faster" for the full displacement holds only at the largest lattice (1.88× at n=128).
- **E-O7:** Some method constants are hand-typed rather than emitted: the relaxation factor 0.8 (`fc_rkpm.tex:293`), the support-edge tolerance 10^-12 (`fc_appendix.tex:16`), and "n=16 to 64" in the Figure 1 caption. They are setup constants, not results, but emitting them would match the stated convention.
- **E-O8:** In Table 3, the last entry renders as "3.1 × 10^1" (30.97 under `round-pad=false`), while the other entries show three significant figures.

## Checks I executed

1. **Snapshot integrity.** I computed `sha256(MANIFEST.json)`, compared it with `SNAPSHOT_ID`, re-hashed all 160 listed files and walked the directory for unlisted files. Result: no mismatches, nothing missing, nothing extra.
2. **Emitter reproduction.** I copied the snapshot source to scratch and ran `emit_paper_macros.py` with `OPENBLAS_NUM_THREADS=1`. All five generated `.tex` files were byte-identical to the snapshot (`cmp`). The emitter printed no warning about a mixed source.
3. **Provenance.** I checked that every `numerical_source_sha256` entry in `validation/*.json` matches the snapshot sources. I ran `sha256sum -c` on `hardware/hamilton-fc-20261214/SHA256SUMS`, and checked that `experiments/hamilton_fc/{run,impes}.py` match the archived copies and the recorded hashes.
4. **Macro usage audit.** I listed every generated macro and grepped the manuscript for each. I then traced each Section 6 and appendix macro to its JSON field and driver (`check_fc_darcy.py`, `check_fft_equivalence.py`, `check_formulation_comparison.py`, `check_perturbed_sensitivity.py`, `check_pressure_scaling.py`, `check_periodic_flow.py`, `check_buckley_leverett.py`, `experiments/hamilton_fc/run.py`).
5. **Recomputation by hand.** I recomputed:
   - from the timing rows: the CSR/FC ratio extremes, the setup-ratio extremes (2.26 and 25.3) and the FC window at n=256;
   - the FC-Darcy successive rates (1.879, 1.934, 1.966, 1.983);
   - the sensitivity counts (12 of 15 within one spacing; medians 0.706 and 13.4);
   - the FC and direct totals at n=128;
   - the Welge speed (S* = 0.624, v* = 2.0118);
   - the GPU and IMPES ratios.
   All agree.
6. **Failed records.** I inspected every file in `validation/failed/`. This found the scalar-case and trace-case failures in the double-precision record (E-03). It also confirmed that the GPU smoke failure is on both devices (CPU 2.44e-11 as well), and that the recorded CPU and GPU balances exceed the original 10^-12 bound (E-07).
7. **Extended-precision experiment** (E-01). For the 8×8 tensor conservation cases, uniform and seed 7, η ∈ {0.01, 1, 10}, I compared `cwf.balance` on the returned `float128` solution with the same balance on that solution rounded to float64.

   | Case | Balance on float128 solution | Balance after rounding to float64 |
   |---|---|---|
   | All six cases | 3e-18 to 4.2e-16 | 4.2e-15 to 8.3e-13 |

   The trace error after rounding is 1.1e-16 to 2.2e-15.
8. **Targeted reruns.**
   - FC-Darcy equivalence cases (8, 2.0) and (12, 2.5): FC/direct pressure differences of 1.5604e-12 and 9.3824e-13, and GMRES iterations of 31 and 42, identical to the recorded values.
   - Seed-7, n=32 VC–NSNI/CWF–II manufactured error: 0.00023078061936964694, identical to `\NamedSeedSevenThirtyTwo`.
9. **Tests.** `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py tests/test_named_formulation.py tests/test_cwf_constraint_elimination.py`: 28 passed. `tests/test_scaling_evidence.py` and `tests/test_full_impes_evidence.py` error out only because the archived hardware directories are absent from the snapshot.
10. **Compiled PDF.** I read Section 6 and Tables 1–9 in the `pdftotext -layout` output of `paper/build/main.pdf` (33 pages) and found no unresolved references.

MINOR REVISION
