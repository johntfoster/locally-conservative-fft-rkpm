# Simulated peer review, round 5: exposition, notation and claims (prefix X)

This is a simulated AI peer review. It is not journal acceptance.

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman).

## Snapshot verification

- `SNAPSHOT_ID` = `df50ef03de75b377fff034f208bf0c8c74c0cef455b3805f4f791d2de8bb4295`; `sha256(MANIFEST.json)` gives the same value. **Match.**
- I re-hashed all 161 files listed in `MANIFEST.json` under `snapshot/source/`. There were 0 mismatches and 0 missing files. The tree holds exactly 161 files, so nothing is present that the manifest does not list.
- I read only the snapshot. I did not open the working tree, other reports or earlier verdicts.

## Summary

The paper has a clear argument. A two-phase transport step needs fluxes that balance every control volume. Cellwise constants added to an RK pressure supply those balance equations. With VC–NSNI and CWF–II extended to the enriched space, the equations close at prescribed-pressure boundaries through the constraint reactions. On uniform lattices the whole volume operator also has a fast-convolving form. Each section states its purpose before its formalism. The physical point usually comes before the terminology, as the authors intend. Negative results are reported prominently and are not buried:
- the non-monotone perturbed-cloud cases, including in the abstract;
- the baseline that fails its rate gate;
- the failed FFT output metric;
- the replaced balance bound;
- the transport-to-boundary transfer that no coupled example exercises.

The scope statements on the GPU, timing and verification categories are generally careful. Every number I checked comes from a generated macro. I found no hand-typed result numbers in the result prose.

Five defects remain, and a referee would insist on each:
1. The headline conservation number in the conclusions, and the Balance column of Table 1, compare the enriched method on a different footing from the baseline. The number is also self-referential, by the paper's own admission.
2. The paper attributes a monotone timing trend to "timing fluctuation".
3. The "one CPU thread" GPU-trajectory claim states as fact a control that the trajectory record does not contain.
4. The paper reports an unnormalized multiplier, |µ| = 5110, without the context needed to read it.
5. Several result claims lack the verification-category label that the paper promises in Section 1.

All five can be fixed in the text. None requires new simulations; for item 3, the data already in the snapshot support an inferred statement. The mathematics I checked is consistent with the text and the code:
- the cell-balance derivation (23)/(50) and its signs against (19)–(22);
- the VC identity (13)/(51);
- the corrected-kernel forms (35)–(41);
- the face flux (42) against `rkpm/spectral_pressure.py::apply`;
- the relaxation damping (43) against the code;
- ZI = h⁴/12;
- the symmetry of the stabilization term.

## REQUIRED changes

**X-01. The conservation headline and Table 1 balance compare unlike quantities and lead with a self-referential number.**
- Locations: `sections/conclusions.tex:10`; Table 1 (`sections/results.tex:36-40`, rows from `generated/formulation_comparison_table.tex`); abstract (`main.tex:78`, "near roundoff for direct solves refined in extended precision").
- Section 3.2 (`nodal_integration.tex:201`) and Section 6.3 (`results.tex:147`) say that the reported 4.53×10⁻¹⁶ is the residual that the extended-precision refinement itself drives to zero. They also say it is measured on the extended-precision vector, so it is "not an independent check".
- Yet the conclusions use exactly this number as the quantitative evidence for conservation. In Table 1 it also sits beside the baseline's 4.36×10⁻¹² from a plain double-precision solve. A reader comparing the two columns would infer that the enriched method conserves four orders of magnitude better than the baseline.
- The operationally relevant value is the one a transport step would actually use: the solution rounded to double precision. That value is 1.35×10⁻¹² (`\NamedDoublePrecisionBalance`; worst case: uniform cloud, contrast 1000, η = 10). It is the same order as the baseline.
- Requested fix:
  - Report the double-rounded balance in Table 1, either in place of the current entry or as an added column, so that both methods sit on the same footing.
  - Lead the conservation sentence in the conclusions with that value. Keep 4.53×10⁻¹⁶ only as a statement that the refinement converged.
  - Make the abstract say that the direct-solve balances in double precision are at the 10⁻¹² flux-relative level, not "near roundoff".

**X-02. The paper attributes a monotone crossover trend to "timing fluctuation".**
- Locations: `sections/results.tex:211-213`, and the echo in `sections/conclusions.tex:39`.
- The CSR/FC ratio in Table 3 rises steadily with support size at every lattice size: about 0.07–0.08 at a/h = 2, then 0.16–0.19 at a/h = 3, 0.23–0.33 at a/h = 4, 0.67–0.84 at a/h = 6, and 1.15–1.42 at a/h = 8. This is the expected behaviour: the FC cost is independent of Ns, while the CSR cost grows with Ns.
- The three cases where FC is faster are all at a/h = 8, at every n tested. That is a consistent crossover between a/h = 6 and 8 for this implementation. A random fluctuation is not a plausible explanation.
- Saying they "may be a timing fluctuation on the shared host" contradicts the table and undersells a real, if implementation-specific, result.
- Requested fix: remove the fluctuation hedge. State that the sparse/FC ratio grows monotonically with support size and passes 1 between a/h = 6 and 8 in this NumPy/SciPy implementation on this CPU. Keep the existing caveat that this is not an algorithm-independent crossover.

**X-03. The "one CPU thread" GPU-trajectory speedup states as fact a control that was not recorded.**
- Locations: abstract (`main.tex:78`, "several times faster than one CPU thread"); `sections/results.tex:506`, `results.tex:519`, Table 8 caption (`results.tex:526`); `sections/conclusions.tex:42` ("completes a full displacement 8.80 times ... faster than one CPU thread").
- Section 6.10 itself admits that the trajectory record does not contain the thread settings. I confirmed this in the snapshot: `validation/hardware/hamilton-fc-20261214/impes.json` and `impes.py` record no `OPENBLAS_NUM_THREADS` or `OMP_NUM_THREADS`, whereas `summary.json` for the single solves records both as `1`.
- So the 8.80× figure in the abstract, the caption and the conclusions rests on an unrecorded control.
- The snapshot does contain indirect evidence:
  - The CPU trajectory at n = 512 spends 1420.6 s in 12 344 CG iterations, which is 0.115 s per iteration.
  - The recorded one-thread solve on the same host takes 4.27 s for 39 iterations, which is 0.110 s per iteration.
  - The GPU per-iteration costs agree in the same way: 0.0130 s per iteration in the trajectory against 0.0126 s per iteration in the solve study.
- Requested fix: qualify the trajectory claim wherever it appears, for example "one CPU thread (inferred: the per-iteration cost matches the recorded one-thread solves)". Emit this per-iteration cross-check as a generated macro so that the inference is itself traceable. Otherwise, drop "one CPU thread" from the trajectory claim in the abstract and the conclusions.

**X-04. The reported magnitude of the mean-condition multiplier, |µ| = 5110, cannot be interpreted.**
- Location: `sections/nodal_integration.tex:178` ("In the recorded cases |µ| reaches 5110").
- The paper reports a raw multiplier with no scale, no case and no meaning. A referee will read a multiplier of 5×10³ as a sign of an inconsistency and ask how large it is relative to the equations.
- Per `validation/formulation_comparison.json`, µ falls into four groups:
  - 10⁻¹⁶ to 10⁻¹³ for the affine patch tests;
  - about 10⁻² for the manufactured problem;
  - about 2–5 for the scalar-contrast cases;
  - 167–5108 only for the rotated-tensor cases with mobility up to 10³·10², reaching its maximum at perturbed, η = 0.1.
- So µ scales with the mobility and vanishes to roundoff when the corrected test gradients are exact on affine fields.
- The explanation in the paper is also too terse. The one smooth equation replaced by the mean condition is, in effect, the equation for the test pair (1, −1). Its total test function is identically zero, but its VC-corrected test gradient, Σ_J ∆_IJ δ_J, is not. A nonzero µ therefore measures how far the corrected test gradients fail to vanish on the constant. Saying this tells the reader why µ ≠ 0 is harmless for the cell balances and what it does imply.
- Requested fix:
  - Report µ normalized by a stated scale, for example the largest mobility, or ‖b*‖ or the load.
  - Identify the case.
  - Note that µ vanishes to roundoff on the patch tests.
  - Give the one-sentence interpretation above.

**X-05. Some result claims lack the promised verification-category label.**
- Section 1 (`introduction.tex`, "Each reported result is labeled as an implementation, analytical or convergence check") and Section 6 (`results.tex:11`, "Each result carries one of the verification categories") promise a label on every result. The repository rule requires the same.
- The following claims carry none:
  - the timing and Schur-complement cost statements in the "Convergence and cost" paragraph of Section 6.6 (`results.tex:267-273`). The label "(convergence)" there attaches only to the error.
  - the Buckley–Leverett inventory discrepancy (`results.tex:344-345`). It is an implementation check, while "(analytical)" covers only the front speed.
  - the entire IMPES-trajectory paragraph of Section 6.10 (`results.tex:513-522`). Its own record says `verification_category: implementation`.
- Requested fix: add the labels.

## OPTIONAL notes

- **X-O1. Abstract length.** The abstract has about 400 words and carries implementation detail: extended-precision refinement, which pressure solver the Buckley–Leverett test uses, solver-tolerance caveats. Most computational mechanics journals expect about 250 words. Moving those details to the body would make the problem → method → evidence line clearer.
- **X-O2. Repeated caveats.** "The benchmark tests transport, not the VC–NSNI pressure operator" appears in Section 4, Section 6.7, appendix C.4 and the abstract. The caveat about extended precision and the self-referential balance appears in Section 3.2, Section 6.3 and the conclusions. State each once where it matters, and cross-reference it elsewhere.
- **X-O3. Section 6.3, lines 147-152.** One long sentence carries the definition of the residual, a parenthetical about extended precision and the double-precision value, and ends with a comma that leads into (46). Define ε_bal first, then give the caveats in a separate sentence.
- **X-O4. Internal workflow vocabulary in the main text.** Examples: "gate", "the gate's cloud", "recorded outcome: failed", "revision e3c460b, retained in validation/failed/", "a preliminary n = 24 run on the GPU host". "Acceptance criterion" and "the seed-7 cloud" read better. Revision hashes and folder paths belong in appendix C.
- **X-O5. Overloaded notation.**
  - **I:** particle index, identity matrix (Λ = kI) and cell indicator I_I.
  - **Overline:** reflected kernel, complex conjugate F[f] (Section 5.1) and arithmetic mean k̄ (Section 5.6).
  - **f:** integrand in (11), boundary segment index, and fractional flow f_w.
  - **V:** particle volumes, the volume vector in e_V, and the spaces V_h.
  - **m:** phase mobilities m_w, m_o, and the viscosity ratio m in C.6.
  None of these is ambiguous in context, but each costs the reader a moment.
- **X-O6. Section 5.6, `fc_rkpm.tex:275`.** "Diagonal in Fourier space, with one 2×2 block per frequency" should say "block diagonal".
- **X-O7. Section 6.6.** "At n = 256 it takes 7.02 seconds" for the Schur complement, while Table 4 lists the FC setup at 7.98 s. Say that 7.02 s is the Schur-complement part of the 7.98 s setup.
- **X-O8. Conclusions, line 42.** "About 8.47 times" pairs an approximation with three significant figures. Either drop "about" or round the figure, for example "about 8.5".
- **X-O9. Figure 5.** The left and right panels are nearly identical, because the pressure solve dominates the step cost. Either use a single panel with a note, or plot the pressure share of the step time.
- **X-O10. Section 6.2.** "Its largest nodal error rises from 0.00240 to 0.127": state that this is the absolute pressure error and that p ranges from about 1 to 2. Otherwise the reader cannot tell whether 0.127 is a 6 % or a 13 % local error.
- **X-O11. Table 6, temporal study.** The reference step, 5×10⁻⁵, is only half the finest step. For first-order forward Euler, a reference-biased error e ∝ (Δt − Δt_ref) predicts successive ratios of 2.33 and 3.0. The observed ratios, 2.37 and 3.02, match this almost exactly. Saying so would turn "both decrease" into evidence of first-order temporal convergence. It would also stop a reader from misreading the 3.02 ratio as superlinear.
- **X-O12. Section 6.9, the replaced balance bound.** The disclosure is complete: the original bound, the failure, the replacement and the outcome under both. Because the bound was loosened after a failure, the paragraph sits close to the "tolerances must not be weakened" rule. The text should keep stating plainly that the recorded runs fail the original criterion. It does so now; preserve that in any rewrite. The narrative history (preliminary run, interrupted log) could move to appendix C, leaving the main text with the criterion, its justification from the solver tolerance, and both outcomes.
- **X-O13. Section 5.5.** "Their section 5.4.2 allows this choice" should be written as "[9, Section 5.4.2]". I checked against the local copy that the cited sections hold the attributed statements: J&H Section 4.2.4 for "readily extended" stabilization, Section 3 for the non-uniform FFT remark, Section 5.4.2 for direct boundary quadrature, and Appendix A for boundary convolutions. They do.
- **X-O14. Back matter.**
  - The Data availability statement says the reviewed revision "may not yet be published". A submission normally needs a definite archive, such as a tagged release or a DOI.
  - The Acknowledgements credit TACC computational support, but appendix C names only a workstation and one other host.
  - The AI-use declaration reads as a log, with session UUIDs and internal model codenames. It also attributes the derivation of the fast-convolving form to the AI-assisted revision, which the authors may wish to word deliberately.
  These are editorial points for the authors.

## Checks I actually executed

1. Recomputed `sha256(MANIFEST.json)` and compared it with `SNAPSHOT_ID` (match). Re-hashed all 161 listed files under `source/`: 0 mismatches, 0 missing, and no unlisted files.
2. Ran `pdftotext -layout` on `source/paper/build/main.pdf` (34 pages) and read it end to end. Rendered pages 17 and 21–25 at 80 dpi and inspected them: Figures 1–5 and Tables 2 and 5–6.
3. Read the LaTeX for the results, conclusions and abstract. I confirmed that every result number is a `\num{\Macro}` or a generated table row. The only literal I found was the method parameter ω = 0.8 in (43), which I checked against `rkpm/spectral_pressure.py` (`damping = .8 * kmean / k.max()`).
4. Traced `\NamedMaxMeanMultiplier` and `\NamedDoublePrecisionBalance` through `emit_paper_macros.py` to `validation/formulation_comparison.json`. Tabulated µ by case and identified the worst double-precision balance case.
5. Inspected the Hamilton hardware records (`summary.json`, `impes.json`, `impes.py`, `impes.log`). Confirmed that the solve study records the thread settings and the trajectory record does not. Computed the per-iteration CPU and GPU costs given in X-03.
6. Checked by hand: the signs of the cell-balance derivation, (19)–(23) and (50); the VC identity (13); the corrected-kernel forms (35)–(41) against Eq. (15); ZI = h⁴/12; the symmetry of the stabilization term; and (42) against `SpectralPressure.apply`.
7. Extracted the text of the local Jafarzadeh & Hillman PDF (as data only) and verified the cited section locations and the description of their method (DNI with implicit gradients; stabilization left as future work).
8. Copied the snapshot to `/tmp/xrev5-src` and ran `OPENBLAS_NUM_THREADS=1 pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py`: 12 passed in 4.3 s.

MINOR REVISION
