# Simulated peer review (round opus-r6, full review) — "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration"

Reviewer: Fable (simulated AI peer review; not journal acceptance). Only the immutable snapshot was read.

## 1. Snapshot verification

- `sha256(MANIFEST.json)` = `ac062f38cc44601d2e741bffe94fdb429a7501881974202872ea6a8f84510454`, equal to `SNAPSHOT_ID`.
- All 161 files listed in `MANIFEST.json` were re-hashed under `source/`: 0 mismatches, 0 missing, 0 unlisted files. Manifest `parent_commit` 855824b, `round` opus-r6.
- The compiled PDF (34 pages) contains the current text of the sources (spot-checked eight distinctive phrases from the latest edits); no unresolved references (`??`).

## 2. Summary

The paper adds a cellwise-constant enrichment to an RK pressure approximation, discretizes with VC-NSNI volume terms and CWF-II boundary terms plus total-pressure constraints, shows that the cell-indicator rows are fluid balances once the constraint reaction is counted as boundary flux, and derives a fast-convolving (FFT) form of every volume term following Jafarzadeh and Hillman. Evidence is labeled implementation / analytical / convergence; no physical validation is claimed.

I found the mathematics of Sections 2-5 and the appendices correct and consistent with both the preprint and the code. The numbers regenerate exactly from the artifacts. Failures are retained and reported, and the open limitation (non-monotone errors near the boundary on perturbed clouds) is stated prominently in the abstract, results and conclusions.

I found three required changes, all small and local: one reported number whose stated scope is wrong, one code/text mismatch in the description of the baseline, and one unqualified GPU-versus-CPU statement in the abstract. None affects the method or the main conclusions.

## 3. REQUIRED changes

**E-01 — GMRES residual bound is misattributed (`paper/sections/results.tex:252`, macro `\FCDarcyMaxResidual`).**
The equivalence paragraph says the GMRES solution has "true relative residual at most 7.48e-13" and then gives its balance "here and ... in the refinement study below", so the bound is asserted for both studies. `\FCDarcyMaxResidual` is read only from `fc_darcy_convergence.results.max_fc_residual` (`emit_paper_macros.py`, SCALARS). In the equivalence study itself the recorded residuals are larger: `validation/fc_darcy_equivalence.json` has `fc_residual` = 9.56e-13 for (n=16, a/h=2.5); the others are 3.4e-13 to 6.6e-13. The stated "at most" is therefore violated by a recorded case of the study the sentence describes. Fix: emit the maximum over both artifacts (9.56e-13), or quote the two studies separately. The declared bound 1e-11 is met either way.

**E-02 — The baseline's interior penalty is not "the same" as the method's (`paper/sections/nodal_integration.tex:34`, against `rkpm/eg.py:165` and `rkpm/cwf.py:74-75`).**
The text says the SCNI baseline "uses the same enriched space and interior penalty as the method below". The method's penalty is mobility-weighted, `eta * n.{Lambda}n / h_e` (Eq. `penalty-scaling`; `cwf.py:74-75`). The baseline's is `eta / h_e` with no mobility factor (`eg.py:165`, and the module docstring); its Nitsche term `gamma / h_b` (`eg.py:237`) is likewise unweighted. The two coincide only at unit mobility. The baseline is run with scalar contrast 1000 in the conservation cases (`check_formulation_comparison.py`, `conservation_cases`), and those cases enter the baseline "Balance" entry of Table 1. Fix: state that the baseline penalty is `eta/h_e` without mobility weighting (identical at unit mobility), or weight it. The conservation property of the baseline is not affected.

**X-01 — The abstract's GPU statement omits that the comparison is with one CPU thread (`paper/main.tex:78`; also `paper/sections/conclusions.tex:42`).**
The abstract says the GPU "completes a full displacement on the larger lattices several times faster than the CPU of the same host". The measurement is against one thread (`workers=1` in `rkpm/spectral_pressure.py:51,56`; Tables 8 and 9 say "one CPU thread") of a multi-core processor. The body is explicit, but the abstract stands alone and as written overstates the comparison. Fix: "than one CPU thread of the same host" in the abstract. In the conclusions the phrase "faster than the CPU on the same host" should carry the same qualifier; the paragraph's opening sentence mentions one CPU thread, but the GPU sentence does not.

## 4. OPTIONAL notes

Derivation (D-)

- **D-O1** `fc_rkpm.tex`, Eq. `fc-face-flux`: the prefactor `h` is the face measure in two dimensions only (`|e| = h^{d-1}`). The subsection is implicitly 2D (`Z_I = (h^4/12) I` is qualified "in two dimensions"); saying so for the face flux would avoid a wrong reading in 1D.
- **D-O2** `fc_rkpm.tex:55` cites the preprint's Eqs. (55)-(57) for the statement that the reflected kernel's transform is the complex conjugate. Those equations define the reflection and the convolutional form; the conjugate property is a standard DFT fact the preprint does not state.
- **D-O3** `enriched_formulation.tex:84` says boundary integrals use "a fixed number of subdivisions of each boundary edge"; Appendix C.4 gives `ceil(8 L / sqrt(|Omega|/N))`, which depends on the edge length. The two agree on a uniform lattice (8 per cell side).
- **D-O4** The mean multiplier decays on the uniform manufactured sequence (0.021, 0.0081, 0.0022 for n = 8, 16, 32) but not on the perturbed one (0.031, 0.011, 0.018). Since it measures the smooth test equation that is not enforced, this may be worth a sentence next to the boundary-error discussion.
- **D-O5** `fc_rkpm.tex:278` says positive definiteness needs a penalty above a support-dependent threshold. In my check the constant-mobility Fourier blocks were positive for every penalty tried (1, 2, 4, 8, 20) at a/h = 2.5, n = 16, so the threshold, if any, is below 1 there. The statement is not contradicted, but no failing case is shown.

Numerical evidence (E-)

- **E-O1** The GMRES stopping tolerance is 1e-12 (`rkpm/fc_darcy.py:333`); the paper gives only the gate 1e-11 ("must reach"). Stating the stopping tolerance would explain why all residuals are below 1e-12.
- **E-O2** In Section 6.1 the constraint residual (1.30e-18) and system residual (6.91e-16) are maxima over all VC-NSNI cases (patch, manufactured, conservation), not the patch tests alone. The quoted values are upper bounds for the patch tests, so the claim holds.
- **E-O3** Two acceptance criteria were changed after a failure: the FFT field metric (output-relative to product-relative) and the scaling/GPU balance bound (1e-12 absolute to `2 rtol ||b||`, which the text says is looser everywhere). Both are disclosed, both failed records are present in `validation/failed/`, and the text states that the recorded runs fail the original bound. This is a literal departure from "tolerances must not be weakened to pass", but it is reported in full and does not mislead; the authors should confirm it is acceptable under their own rule.
- **E-O4** Hand-typed constants that are not macros, all of which match the code or artifacts: relaxation factor 0.8 (`fc_rkpm.tex:283`; `spectral_pressure.py:156`), support tolerance 1e-12 (`fc_appendix.tex:16`), batch of 64 rows (`fc_appendix.tex:64`), `n <= 256` (`reproduction_appendix.tex:104`; artifact `timing_max_size`), `n = 32`, `n = 64` and "n = 16 to 64" in `results.tex` and the Figure 1 caption, revision `1b1493a` (`reproduction_appendix.tex:63`). These are setup parameters, not results, but they would go stale silently.
- **E-O5** Not verifiable from the snapshot: the older GPU archives of revision `1b1493a` said to "remain in `validation/hardware/`" (only `hamilton-fc-20261214` is present), and the resolved environment "stored under `provenance/`" (only `ai_use_statement.tex` is present).
- **E-O6** `rkpm/kernel.py:148-160` silently falls back to a pseudo-inverse for ill-conditioned moment matrices and returns a `pinv` flag that no driver checks. The recorded condition numbers at boundary points (at most 4.4e6) are far below the 1e12 trigger, so it was almost certainly not used, but an assertion would make that a recorded fact.
- **E-O7** `reproduction_appendix.tex:40` says the validation drivers set one thread; the Makefile sets the thread variables and the drivers record them.
- **E-O8** The artifacts record `git_revision` fc61b0a, older than the snapshot's parent 855824b. Their numerical-source digests match the snapshot sources, so the evidence is current.

Exposition (X-)

- **X-O1** `results.tex:147`: the sentence introducing Eq. (46) carries two long parentheticals before the display and is hard to parse.
- **X-O2** Table 5 shows sparse LU faster than FC-CG at n = 12 (0.40 s against 0.62 s). The text discusses only the finest lattice; one clause noting the crossover would match the candor shown elsewhere.

## 5. Checks actually executed

- Hashed `MANIFEST.json` and all 161 listed files; searched for unlisted files.
- Read all of `paper/main.tex`, every file in `paper/sections/`, `paper/defs.tex`, `paper/generated/*.tex`, and the AI-use statement. Read the compiled PDF as text; rendered and viewed pages 18, 21, 22, 23, 24, 25 and 26 (Figures 1-6; Tables 5-9); Tables 1-4 were read as text only.
- Read in full: `rkpm/fcrkpm.py`, `nsni.py`, `cwf.py`, `fc_darcy.py`, `spectral_pressure.py`, `periodic_flow.py`, `periodic_transport.py`, `krylov.py`, `window.py`, `kernel.py`; parts of `eg.py`, `domains.py`, `cloud.py`. Not read: `vci.py`, `transfer.py`, `fft.py`, `artifacts.py`.
- Read the drivers `check_fc_darcy.py`, `check_formulation_comparison.py`, `check_perturbed_sensitivity.py`, `check_fft_equivalence.py`, `check_pressure_scaling.py`, `check_periodic_flow.py`, `check_periodic_transport_refinement.py`, `check_buckley_leverett.py`, `emit_paper_macros.py`, and the GPU-host `impes.py` and part of `run.py`. Not read: the patch-test, manufactured-convergence, cellwise-conservation and stabilization-spectrum drivers (their macros are emitted but not used in the text I checked) and the plotting scripts.
- Checked against the preprint text (extracted with pdftotext): Eqs. (40), (41)-(49), (55)-(57), (58)-(60), (63), (64)-(66), (68), (90)-(91); Sections 3, 4.2.4 (the stabilization remark), 5.4.2; Appendix A. All citations in `fc_rkpm.tex` and `fc_appendix.tex` point to the stated content, except the attribution in D-O2.
- Derivations checked by hand: reproducing conditions and implicit-gradient sign convention; `grad b = -M^{-1}(grad M) b`; moment-matrix convolution and its derivative; the transposed operator and reflected derivative kernel; transform counts; `Z_I = h^4/12`; the trace form of the stabilization against `nsni.py`; the cell-indicator row and reaction flux against `cwf.py`; the flow split of Eq. `fc-flow`; the face-flux and adjoint-coupling shifts against `fc_darcy.py`; the Welge condition; the CFL bound.
- In a scratch copy with `OPENBLAS_NUM_THREADS=1`:
  - re-ran `emit_paper_macros.py`; the output is byte-identical to `paper/generated/` (268 macros, four tables);
  - compared the source digests recorded in every artifact with the snapshot sources: all 13 required artifacts and both GPU-host records match; the GPU-host `SHA256SUMS` verifies;
  - `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py tests/test_named_formulation.py tests/test_fft.py`: 33 passed;
  - independent script: periodic FC operator against direct assembly with random variable mobility (2.2e-16), its symmetry (2.2e-16) and positive spectrum on the mean-free subspace; bounded FC operator against `cwf.assemble` for (12, 2.5) and (16, 2.0) with variable mobility (relative difference below 1e-15, right-hand sides to 4e-14); FC affine patch test at unit mobility (errors 2.4e-12 and 9.8e-13); FC-GMRES against sparse-LU pressure (below 2.5e-12) and agreement of the mean multiplier;
  - numerical check of the fractional-flow slope bound `(m+1)^2/(2m)` for m = 5 (actual maximum 2.45, bound 3.6).
- Tabulated from the artifacts: all VC-NSNI comparison cases (balance, double-precision balance, constraint residual, mean multiplier), the retained failed comparison record (4 failed cases: 1 scalar, 3 tensor; worst 4.79e-9; revision e3c460b), all 30 sensitivity cases (VC-NSNI more accurate in 13 of 15; 4 of 5 monotone), the FC Darcy equivalence and convergence cases, the periodic IMPES rows, and the retained balance-bound and smoke-run records.
- Not done: no validation driver was re-run end to end (timings and the larger studies were taken from the recorded artifacts); the bibliography was not checked against external sources; GPU results cannot be reproduced here.

MINOR REVISION
