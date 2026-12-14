# Simulated peer review (round 7): exposition, notation and claims

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman).
This is a simulated AI peer review, not a journal acceptance.

## Snapshot verification

- `sha256(MANIFEST.json)` = `b263973e414541196be203c43c79459328598b62a31683136dd03ba192b8f8d4`, which equals `SNAPSHOT_ID`.
- I re-hashed all 310 files listed in MANIFEST.json under `snapshot/source/`. None is missing and none has a mismatched hash.
- I read only the snapshot. Python runs used a scratch copy in `/tmp/xrev7-src`.

## Summary

The narrative runs in a clear order. It starts from the physical need: a transport step conserves fluid only if the pressure fluxes balance every control volume. It then presents the construction (cellwise constants in both the trial and test spaces, VC–NSNI with enriched CWF–II, and reaction fluxes that close the boundary-cell balances). Next come the fast-convolving form and the evidence, and the conclusions state what remains open. Most sections state their purpose before the formalism. Definitions appear close to first use. Each result carries a verification category, and no physical validation is claimed.

Negative results are reported, not buried:
- the perturbed-cloud error that grows under refinement on 1 of 5 clouds (abstract, section 6.2 and conclusions);
- the failed SCNI rate gate;
- the failed output-relative operator metric;
- the failed absolute balance bound;
- the failed earlier double-precision conservation run.

The claims about cost are carefully limited. The paper does not claim the FFT operator product is faster; it says the CSR product is about 10 times faster at a/h = 2. It attributes the bounded-solve gain to avoiding factorization, it compares only against SciPy SuperLU, and it restricts the GPU claim to one device and one problem.

I checked the derivations near the claims against one another and against the code: the cell balance (23)/(50), including the sign of the reaction flux; the transpose and reflection identity (40); the face flux (42) against (18) and (23); the symmetry of the periodic operator; and the relaxation damping (43). They are consistent. The citations to Jafarzadeh and Hillman match the local copy of the source:
- stabilization is left to future work in Section 4.2.4;
- boundary terms may be evaluated directly, per Section 5.4.2 and Appendix A;
- non-uniform FFTs are mentioned and not explored;
- that work uses implicit gradients in its Galerkin operator.

Every result number I sampled in the prose and tables traces to a generated macro and the JSON artifact behind it. Examples: 1.35e-12, 7.02, 7.98, 6.57e-9, 8.80, 4.53e-16 and the Table 1 entries. I found no hand-typed result values. The only literal numbers in the prose are setup labels (n = 32, 64) and method constants (ω = 0.8, h^4/12), and both constants match the code.

I found no defect that meets the required-change criterion. The points below concern clarity and presentation.

## REQUIRED changes

None.

## OPTIONAL notes

- **X-O1 (results.tex, around line 263; Table 4).** The text says the preconditioner setup at n = 256 "takes 7.02 seconds". Table 4 shows "FC setup" 7.98 for the same case, and its caption says this setup "includes the box preconditioner and constraint Schur complement". The artifact resolves the difference: 7.98 = `fc_setup_seconds` 0.96 + `fc_preconditioner_seconds` 7.02. A reader cannot see that split, though. State in the caption that FC setup = operator setup + preconditioner setup, or quote both parts in the text.
- **X-O2 (results.tex, around lines 266–267).** The per-application times (0.0150 s FC versus 0.00149 s CSR) are for n = 128 (`FCDarcyCompareN`), but the sentence does not say so. At n = 256 the recorded FC application is 0.076 s. Name the lattice size.
- **X-O3 (section 6.10, around results.tex line 499).** The thread-settings caveat for the IMPES trajectories appears twice. The first instance sits in the single-solve paragraph, before the trajectories are introduced. Keep one instance in the trajectory paragraph.
  - The caveat can also be made more concrete with recorded evidence. At n = 512 the CPU trajectory spends 1420.6 s over 12344 CG iterations (0.115 s per iteration). The single-thread solve study at the same size records 4.27 s over 39 iterations (0.109 s per iteration). These are consistent with one thread.
- **X-O4 (conclusions.tex, GPU sentence).** "about 8.47 times" combines "about" with three significant figures, and it quotes only the CG ratio (relaxation is 9.28). Write "about 8.5 times (CG)" or give both ratios.
- **X-O5 (notation, section 5).** The overbar has three meanings within a few pages: the reflected kernel (f̄), the complex conjugate of F[f], and the arithmetic-mean mobility k̄ in (43). Use a different mark for the mean mobility, for example ⟨k⟩ or k_ref.
- **X-O6 (Figure 5).** The two panels (total IMPES time and pressure-solve time) are nearly indistinguishable because the pressure solve dominates. A single panel, or a stated pressure-time fraction, would convey the same information in less space.
- **X-O7 (section 5.3, after (39)).** "the interpolant, both gradients, the implicit gradient and all NSNI derivatives" is ambiguous: "both gradients" could mean both components or both the direct and the implicit gradient. Write "the interpolant, both components of the direct and implicit gradients, and all NSNI derivatives".
- **X-O8 (section 6.8, Table 6).** The spatial study compares coarse lattices, run with maximum step 0.001 (C.6), against a 96 × 96 reference with maximum step 0.0001. Its errors therefore include some temporal mismatch. Say so, or state that the coarse lattices were rerun with the reference step if that is what was done.
- **X-O9 (section 6.9).** The statement that the near-constant CG iteration count "is consistent with a cost dominated by the O(N log N) transforms" is generous. The recorded time grows about 2.5×, 4.7×, 5.3× and 5.3× per fourfold increase in N, which is more than N log N predicts on this shared host. The iteration-count observation stands on its own. Soften or drop the complexity remark.
- **X-O10 (nodal_integration.tex, around line 34).** The SCNI baseline paragraph uses h_b without defining it, and it compares with (18) before (18) appears. Add a short definition, or move the penalty details to C.4.
- **X-O11 (section 6.9, bound-history paragraph).** The disclosure is complete and honest, but the paragraph is hard to follow: the original bound, the preliminary failure, the reasoning, the replacement and both verdicts are interleaved in long sentences. Consider this order: (i) the declared bound and why it was scale-blind; (ii) its failures (preliminary n = 24 GPU run; recorded runs up to 8.36e-12); (iii) the replacement 2 rtol‖b‖₂ and both verdicts. The project rule that tolerances must not be weakened to pass deserves an explicit sentence here. The replacement is looser everywhere and was adopted after a failure. The paper already reports the outcome under the original bound, so nothing is hidden, but the reader should see plainly that this is a post-failure change.
- **X-O12 (abstract).** "its advantage comes mainly from avoiding factorization" is an inference from the split between assembly and solve time. The body explicitly says the two were not separated with an assembled-matrix Krylov run. A short qualifier in the abstract ("judging from the split of direct cost") would match the body.
- **X-O13 (Table 3 caption).** "N_s is the largest support size" would read better as "the number of particles in a full (interior) support".
- **X-O14 (Acknowledgements and declarations).** The acknowledgement of "agent-workflow infrastructure" and the long AI-use declaration are outside my emphasis. Check them against the target journal's policy before submission.

## Checks executed

1. Recomputed SHA-256 of MANIFEST.json, compared it with SNAPSHOT_ID, and re-hashed all 310 listed files. All match and none is missing.
2. Extracted the compiled PDF with `pdftotext -layout` and read all 34 pages. Rendered pages 16, 18, 21, 23 and 24 at 80 dpi and inspected Figures 1, 2, 4 and 5 and Tables 4–6.
3. Traced macros to artifacts:
   - `FCDarcyFinestPreconditionerSeconds` = 7.022, and the table's FC setup = 0.963 + 7.022, from `validation/fc_darcy_convergence.json`;
   - `NamedDoublePrecisionBalance` = 1.349e-12, the maximum over the VC–NSNI cases in `formulation_comparison.json`, including the scalar-contrast and tensor conservation cases;
   - the Table 1 gate errors and successive rates (1.23, 1.54);
   - the Hamilton IMPES rows (steps 140/277/551; CPU/GPU times; balance) in `validation/hardware/hamilton-fc-20261214/impes.json`.
4. Scanned the section sources for literal numbers outside macros. Only setup labels and method constants appear. Checked ω = 0.8 k̄/max k, the arithmetic mean for CG, the geometric mean for the bounded preconditioner, h^4/12, and the nonpositive-curvature and Fourier-block checks against `rkpm/spectral_pressure.py`, `rkpm/periodic_flow.py` and `rkpm/fc_darcy.py`.
5. Checked the citations to Jafarzadeh and Hillman against the local PDF text (Sections 4.2.4 and 5.4.2, Appendix A, the non-uniform FFT remark, and the use of implicit gradients).
6. Independently checked the Welge front speed (Se* = 1/√2, v* = 2.01). Also checked that (m+1)²/(2m) bounds the maximum of f_w′ for m = 5: the bound is 3.6 and the actual maximum is 2.45.
7. Hand-checked the algebra: the cell balance (23)/(50) from (20)–(22), including the sign of the reaction term; (42) against (18) and (23); the symmetry of the periodic operator; and the consistency of the timing ratios (8.47, 8.80, 2.60–29.1, 2.34 s and 46.5 s).
8. Ran `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py` with `OPENBLAS_NUM_THREADS=1` on the scratch copy: 12 passed in 3.8 s.

ACCEPT
