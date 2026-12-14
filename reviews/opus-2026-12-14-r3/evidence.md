# Simulated peer review, round 3: numerical verification and source fidelity

This is a simulated AI peer review. It is not a journal decision.

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman)
Snapshot: `.agent-runtime/reviews/opus-r3/snapshot` (round `opus-r3`, parent commit `da80a66`)
Emphasis: numerical verification and source fidelity. Report-ID prefix: E.

## Snapshot verification

- sha256(MANIFEST.json) = `bb251469a14ee36918305e93aba7fb3bcc021e3198affbeabf640edeb16e527b`, which equals SNAPSHOT_ID.
- All 160 files listed in the manifest were re-hashed under `source/`: no mismatches, no missing files, and no unlisted extra files.
- `validation/hardware/hamilton-fc-20261214/SHA256SUMS` checks out (5/5 OK).
- **Result: the snapshot is intact.**

## Summary

I traced every macro used in Section 6 and in Appendices C–E through four steps: from the macro to `paper/generated/*.tex`, then to `validation/*.json`, then to the driver that wrote it. I re-ran the emitter on a scratch copy, and it regenerated all five generated files byte-for-byte.

- All 13 required artifacts share one set of numerical-source digests, and those digests match the snapshot sources.
- The Hamilton CPU/GPU records match the current `rkpm/` sources by SHA-256.
- The retained failures are present and reported with emitted values:
  - the SCNI–Nitsche perturbed rate gate;
  - the output-relative FC metric;
  - the absolute-balance smoke run;
  - the double-precision CWF–II run.
- The older GPU measurements are not emitted.
- The SCNI–Nitsche baseline-gate failure is retained in the right place: `baseline_failures` contains only the perturbed rate, and only the named path gates `passes`.

I reproduced the named-path conservation balances exactly (4.532e-16 worst). I also reproduced the FC Darcy n = 32/64 errors and the direct-solve errors.

The numbers are faithful to their artifacts. The remaining defects concern how three results are interpreted or disclosed:

- **Conservation (E-02):** for the direct solves, the headline balance is the quantity the solver's refinement drives to zero. The paper presents it as an independent check.
- **Cost (E-03):** the direct "assembly" time is dominated by clipped-Voronoi geometry, which the FC route never builds. The cost attribution is therefore skewed.
- **Gates (E-04):** the paper criticizes and replaces a fixed absolute balance bound but never states its value. It also omits the value of the absolute bound still used in the IMPES drivers.

There is also one hand-typed number in the abstract (E-01) and one unsupported "idle host" claim, together with unstated GPU timing scope (E-05). None of these invalidates a reported number. All five can be fixed in the text or with small driver changes.

## REQUIRED changes

**E-01: Hand-typed result in the abstract.**
- **Where:** `paper/main.tex:78`, "on one of five clouds the error grows under refinement".
- **Problem:** both counts are hand-typed. They duplicate the emitted `\NamedNonMonotoneCount` (= 1, currently unused) and `\SensitivitySeedCount` (= 5). The repository rule requires every reported number to come from generated macros.
- **Fix:** use the macros, written as words or `\num`.

**E-02: Direct-solve conservation is presented as an independent check, but it is the refinement target.**
- **What the code does:** `rkpm/cwf.py:135-140` (`solve`) replaces the cell-balance rows of the correction residual with the balance recomputed from the face and reaction fluxes (`residual[n:2*n] = -raw`). It then iterates in `np.longdouble`. The reported balance (`cwf.diagnostics`) is evaluated on that same extended-precision vector.
- **What is already disclosed:** `nodal_integration.tex:201` says this.
- **Where the results are presented differently:**
  - Section 6.3 (`results.tex:158-164`, "These checks establish conservation of the solved equations").
  - Table 1 (Balance column, 4.53e-16).
  - `introduction.tex:76` ("Independently recomputed cell balances check conservation").
  - The abstract (`main.tex:78`).
  - `conclusions.tex:10` (4.53e-16 as the headline).

  All of these present the value as an independent conservation check.
- **What I measured:** I rounded the stored extended solution to float64, which is what a double-precision transport step would consume. For the 16 named-path conservation cases (n = 8, contrast 1e3, scalar and tensor, all four η), the worst flux-relative balance is **1.35e-12** (uniform, scalar, η = 10). It is still below the 1e-10 gate. The extended-vector value is 4.53e-16.
- **Required fix:**
  - In Section 6.3, state that the direct-solve balance measures convergence of a refinement that targets it, and that it is measured on the extended-precision vector.
  - Record and report the value after rounding to double, as an emitted field.
  - Identify the FC/GMRES balances (`\FCDarcyFCBalance`, `\FCDarcyConvergenceBalance`) and the IMPES balances as the solver-independent recomputations.
  - Adjust `introduction.tex:76`, the abstract and `conclusions.tex:10` to match.

**E-03: Most of the "direct assembly" cost is Voronoi geometry, so the cost attribution is skewed.**
- **What the code does:** `validation/scripts/check_fc_darcy.py:54-58` starts the "assembly" timer before `build_domains(X)`, which builds clipped Voronoi cells. On a uniform lattice these cells are just the squares that the FC route (`rkpm/fc_darcy.py`) uses directly without any geometry step.
- **What I measured** (scratch copy, one thread, other host):

  | n | `build_domains` | `cwf.assemble` | Geometry share of "assembly" |
  |---|---|---|---|
  | 64 | 2.31 s | 0.48 s | about 83% |
  | 128 | 11.6 s | 1.82 s | about 86% |

  The recorded Table 4 value at n = 128 is 14.1 s. A plain `splu` accounts for nearly all of "Direct solve" (2.07 s of 2.18 s at n = 64). So at n = 128 the direct total of 66.4 s is roughly 52 s factorization, about 12 s geometry, and about 2 s actual matrix assembly. The FC route takes 3.43 s.
- **Where the attribution appears:**
  - `results.tex:282`: "The advantage … comes from avoiding assembly, which the convolution form provides, and from avoiding factorization".
  - `main.tex:78` and `conclusions.tex:41`, which make the same claim.
  - The Table 4 caption and the Fig. 2 (right) label "direct: assembly + LU".

  Together these attribute to "assembly" a cost that is mainly general-cloud geometry.
- **Required fix:** time `build_domains` separately, or use the lattice's square cells for the direct path, and re-emit. Alternatively, state the composition in the caption and text and rebalance the attribution: factorization dominates, and matrix assembly proper is comparable to the FC setup. Note that the operator-level setup comparison of Table 3 is unaffected, because `check_fft_equivalence.py` builds no Voronoi cells.

**E-04: The balance-gate values are undisclosed, and the methodology is inconsistent.**
- **The original bound:** `results.tex:485` says a fixed absolute bound was first declared for the scaling and GPU studies, failed by the n = 24 smoke run (2.44e-11), and then replaced by 2·rtol·‖b‖₂. It never states the original value. That value is 1e-12 (`check_pressure_scaling.py:29-30`). Without it, the reader cannot check "the recorded studies would also exceed it" (8.36e-12 > 1e-12). Nor can they judge how much looser the replacement is (1.57e-12 to 2.50e-11).
- **The timing of the change:** the sentence "Before the recorded runs we replaced the bound" should also say plainly that the change was made after, and in response to, the smoke failure. This is a gate change made after a failure, and it should be disclosed as such, even though the new bound is principled.
- **The bound still in use:** the IMPES and refinement drivers still assert a fixed absolute bound, `max_cell_balance < 1e-9` (`check_periodic_flow.py:75`, `check_periodic_transport_refinement.py:51`). `results.tex:399` refers to it only as "the absolute bound the driver asserts".
- **Required fix:** state both values (1e-12 and 1e-9). Either justify keeping a scale-independent bound for the IMPES runs, which is the same practice the paper argues against in Section 6.9, or explain why it is adequate there.

**E-05: Unsupported "otherwise idle" host claim, and unstated GPU timing scope.**
- **Unsupported claim:** `results.tex:514` and `reproduction_appendix.tex:63` call the Hamilton machine "otherwise idle". The same appendix sentence says "their load was not measured", and no artifact records host load. Remove "otherwise idle" or provide a load record.
- **Timing scope:**
  - The Hamilton pressure record (`hamilton-fc-20261214/summary.json`, field `scope`) states "setup and transfers excluded". Operands are already resident on the device (`run.py:66-78`), but neither Section 6.10 nor the Table 9 caption says that host–device transfers and setup are excluded from the GPU times. This matters for the 8.47× and 9.28× speedups.
  - Table 8 is captioned "one CPU thread", but `impes.json` records no thread environment (`impes.py` stores none). The FFT `workers=1` setting in `rkpm/spectral_pressure.py` makes this likely true for the FFT path, so the paper should cite that control instead.
- **Required fix:** state the timing scope in Section 6.10 and both table captions.

## OPTIONAL notes

- **E-O1 (affine reproduction):** `results.tex:205-207` reports affine reproduction only for interpolation (4.4e-15) and the direct gradient (6.8e-13). The artifact also has the implicit gradient (3.4e-13) and the NSNI derivative (1.16e-10; emitted as `\FCAffineError` but unused). The driver gates affine reproduction at 1e-9 (`check_fft_equivalence.py:256`), not at the declared 1e-12. Report all four values and that gate.
- **E-O2 (condition number "there"):** `results.tex:114-116` says weakly supported constraint points have "as few as 2 particles … and the moment matrices there reach condition number 2.34e6". The driver computes the minimum count and the maximum condition number independently over all trace points (`check_perturbed_sensitivity.py:41-47`), so "there" is not established. Say "at boundary constraint points", or record the condition number at the minimum-count point.
- **E-O3 (Buckley–Leverett gates):** the BL acceptance gates (front-speed error < 5%, inventory < 1e-10; `check_buckley_leverett.py:223`) are not stated in Section 6.7. The FC GMRES stopping tolerance (1e-12, the `FCDarcy.solve` default) is also not stated; only the 1e-11 gate appears.
- **E-O4 (legacy artifacts):** four artifacts required by the emitter (`patch_test`, `manufactured_convergence`, `cellwise_conservation`, `stabilization_spectrum`) exercise the legacy `eg` path and supply no macro used in the paper. Their tables (`ConvergenceTableRows`, `ConservationTableRows`) and about 25 macros are unused. Either drop them from `REQUIRED_ARTIFACTS` or describe their role in Appendix C, so that a reader does not mistake unreported gated evidence for hidden results.
- **E-O5 (hand-typed values):** several setup values are hand-typed:
  - n = 32/64 in `results.tex:41,75,93,98-99,138`;
  - ω = 0.8 (`fc_rkpm.tex:287`);
  - the 1e-12 edge tolerance and the 64-row batch (`fc_appendix.tex:16,64`);
  - revision `1b1493a` (`reproduction_appendix.tex:63`).

  They match the code, but macros would remove drift risk.
- **E-O6 (recorded revision):** every artifact records `git_revision` af39494, the commit before the FC rewrite. The digests show the evidence came from the current, then-uncommitted sources. The appendix's "parent Git revision" is accurate, but a reader may assume that af39494 reproduces the results. Say explicitly that the digests, not the revision, identify the source.
- **E-O7 (older hardware records missing):** the snapshot does not contain the older hardware directories (`hamilton-20260926`, `hamilton-scaling-20260926`, `hamilton-full-impes-20260928`) that `reproduction_appendix.tex:63` and `declarations.tex:7` say "remain in validation/hardware/". In the scratch copy, `tests/test_full_impes_evidence.py`, `test_scaling_evidence.py` and `test_hamilton_evidence.py` error on these missing paths. If the omission is only a snapshot-scope choice, ignore this; otherwise the claim and the tests are out of step with the repository.
- **E-O8 (variability of single runs):** sparse-LU times in Table 7 are single samples. The retained partial log records 732 s at n = 256 against the reported 549 s. Mention this spread next to the "549 s versus 3.46 s" comparison. The (8,128) CSR outlier is already hedged.
- **E-O9 (presentation):**
  - The Fig. 1 caption does not say that there are two panels (VC–NSNI left, baseline right), or that the uniform FC line appears only in the left panel.
  - Table 3, last row: "3.1 × 10¹" loses the trailing zero of 3.10.
  - The periodic operator difference (5.68e-14, `results.tex:402`) is absolute; say so, since the neighboring FC values are relative.
- **E-O10 (categories for timing):** the timing paragraphs (Sections 6.5 "Cost per application", 6.6 "Convergence and cost", 6.8 "Cost at matched accuracy") carry no verification-category label. Section 6 opens by saying every result carries one. Label them as implementation measurements.

## Checks actually executed

1. **Snapshot integrity:** SHA-256 of MANIFEST.json against SNAPSHOT_ID; a re-hash of all 160 listed files; a scan for extra files; `sha256sum -c` on the Hamilton SHA256SUMS.
2. **Provenance:** for all 13 required `validation/*.json` artifacts, I compared `numerical_source_sha256` with the snapshot sources. There is one digest set and zero mismatches. The Hamilton `source_sha256` digests (summary and IMPES) also match the snapshot sources.
3. **Emitter:** re-ran `emit_paper_macros.py` on a scratch copy. All five generated files are byte-identical to the snapshot. Listed every emitted macro not used in `main.tex` or the sections (about 48, mostly legacy).
4. **Hand-checks of interpretation against JSON:**
   - Formulation comparison (`passes`, `baseline_passes`, `baseline_failures`, rates, successive baseline rates 1.235 and 1.541).
   - Perturbed sensitivity (all 30 cases): monotone counts, within-one-spacing count 12/15, median distance 0.706, seed-7 values.
   - FFT equivalence and the failed output-relative record (1.29e-12 > 1e-12).
   - FC Darcy convergence and equivalence.
   - Pressure scaling rows and balance limits.
   - Smoke failure record and partial log.
   - Old double-precision failure (4 failed cases, worst 4.79e-9).
   - Periodic IMPES rows.
   - Hamilton summary and IMPES rows, ratios and CPU-faster grids.
5. **Driver reading:** read the drivers against the paper's gates: `check_formulation_comparison`, `check_fc_darcy`, `check_fft_equivalence`, `check_pressure_scaling`, `check_periodic_flow`, `check_periodic_transport_refinement`, `check_perturbed_sensitivity`, `experiments/hamilton_fc/{run,impes}.py`, `rkpm/cwf.solve`, `rkpm/fc_darcy`, `rkpm/krylov`, `rkpm/periodic_transport`.
6. **Targeted tests** (scratch copy, `OPENBLAS_NUM_THREADS=1`): `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py` gave 12 passed. The evidence tests (`test_hamilton_evidence`, `test_scaling_evidence`, `test_reproduction_contract`, `test_full_impes_evidence`) gave 8 passed, 2 failed and 38 errors. Every failure and error was a `FileNotFoundError` for older hardware directories absent from the snapshot (see E-O7).
7. **Reproductions:**
   - Re-solved the 16 named-path conservation cases. The extended-precision balances match the artifact exactly. The balance after rounding to float64 is at most 1.35e-12 (E-02).
   - Timed `build_domains`, `cwf.assemble`, plain `splu` and the full `cwf.solve` at n = 16, 32, 64 and 128 (E-03). The direct errors at n = 32/64 match Table 4 (3.31e-4, 8.67e-5).
8. **PDF:** extracted text with `pdftotext -layout` and rendered pages 16, 17, 19, 20, 23 and 25 at 80 dpi. I compared Tables 1–4 and Figs. 1–2 with the macros.

MINOR REVISION
