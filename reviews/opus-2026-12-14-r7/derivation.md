# Simulated peer review (round 7): derivation and correctness

This is a simulated AI peer review, not a journal decision.

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman).
Emphasis: derivation and correctness (Sections 2-5 and Appendices A-B). Report-ID prefix: D.

## Snapshot verification

- `sha256(MANIFEST.json)` = `b263973e414541196be203c43c79459328598b62a31683136dd03ba192b8f8d4`, which equals `SNAPSHOT_ID`.
- I re-hashed all 310 files listed in `MANIFEST.json` under `snapshot/source/`. None is missing, none has a mismatched hash, and there are no unlisted files. The manifest records parent commit `504ee518f8df70956d4568ae0f3df58b7c8ce67b`, round `opus-r7`.
- I read only the snapshot, plus a scratch copy at `/tmp/r7d-src` that I used for the read-only runs.

## Summary

I re-derived the mathematics of Sections 2-5 and Appendices A-B. I checked it against the primary source (Jafarzadeh & Hillman, arXiv:2403.19854, local copy) and against the implementation in `rkpm/fcrkpm.py`, `fc_darcy.py`, `periodic_flow.py`, `spectral_pressure.py`, `nsni.py` and `cwf.py`. I found no incorrect equation, no code/text mismatch, no misattribution and no hand-typed result.

What I verified:

- **Corrected-kernel shape functions and moment matrix.** In eq:fc-shape, the moment matrix uses the factor (1-chi_I) delta + chi_I (K_ab * V). Keeping V_J in the moment sum rescales b by h^{-d}, and the explicit V_J = h^d chi_J restores it. The shape functions therefore coincide with JH(41), as the paper states.
- **Direct gradient (eq:fc-gradient).** It uses grad b = -M^{-1}(grad M) b, and grad M is a convolution with the derivative kernels.
- **Implicit gradient (eq:fc-implicit).** It uses beta^(i) = -M^{-1} d_i P(0), and its derivative includes the moment-correction term d_j beta = -M^{-1}(d_j M) beta. This agrees with eq:nsni-implicit, including the minus sign, which I re-derived from the reproducing condition with the local coordinate x - x_J. It also agrees with JH(15)-(16) and (42)-(47).
- **Index convention.** H^{(ij)} = d_j U^{(i)} is the (j,i) entry of **H**_IJ. This matches the code's `hessian[t, r] = d_r U^(t)`.
- **NSNI stabilization trace.** tr(Z H^T Lambda H) = sum_i Z_ii grad U^(i) . Lambda grad U^(i). This matches `nsni.operators` (`H[t][q].T diag(M[:,t] Lambda_qr) H[t][r]`) and the stated index ordering. For isotropic Z and Lambda the two orderings coincide. I confirmed numerically that H is nonsymmetric on perturbed clouds and near the boundary on uniform lattices, so the remark about the ordering is substantive.
- **Transposed operator (eq:fc-adjoint).** I re-derived it term by term. The reflected kernel transforms to the complex conjugate for a real kernel. The identity overline(d_j K)(r) = (d_j K)(-r) = -d_j K-bar(r) is correct. The code's `adjoint` uses `kernel_hat.conj()` and `kernel_grad_hat.conj()`.
- **VC correction (eq:nsni-test-correction, eq:fc-flow).** sum_I V_I G~_IJ = t_J follows algebraically. The split into G^T g plus delta . (Delta * g) is exact because Delta is radial. The column sums and support volume match the code (`fc_darcy` lines 159-162, `nsni` lines 127-131).
- **Enrichment couplings and penalty.** eq:fc-face-flux and tau = eta(k_I + k_J)/(2h) follow from eq:penalty-scaling with h_e = h. The adjoint jump coupling, written as the transposed gradient of a face-averaged jump field, matches `_average_adjoint` and `_jump_adjoint` in both `fc_darcy.py` and `periodic_flow.py`.
- **Boundary terms and cell balance.**
  - The CWF-II blocks in `cwf.py` and `fc_darcy.py` (`-(Sb^T W Fb + Fb^T W Sb)`, `-Fb^T W Pb`, `-Pb^T W Fb`, load `-Fb^T W g`) match eq:cwf-boundary, including the owner-cell mobility.
  - Testing with the indicator of cell I reproduces eq:app-balance-derivation. The reaction enters with a + sign as outward flow, and spreading it by |f|/L_ell recovers lambda_ell.
  - eq:residual is exactly the cell row of eq:cwf-quotient. The refinement loop in `cwf.solve` replaces those rows by -R_I, as the text says.
- **Mean multiplier.** Because e_V = (V, 0), mu does not enter the cell rows. Numerically (n=10, manufactured problem), the smooth rows satisfy A z + T^T lambda - b = -V mu to 7e-16 with mu = -1.7e-2. The cell rows close to 7e-15, and the corrected test gradients have nonzero row sums (about 0.09). This confirms the explanation in Section 3.2.
- **Attribution.** Every citation to the primary source is accurate: Eq. (40), (41), (49), (42)-(47), (55)-(57), (60), (63), (64)-(66), (68), (91), Section 3 (NUFFT remark), Section 4.2.4 (stabilization and node-based corrections left to future work, refs [11] Hillman-Chen 2016 and [58] Chen-Hillman-Ruter 2013), Section 5.4.2 (direct boundary quadrature allowed), and Appendix A (boundary integral as a convolution when the quadrature points are nodes). Several things are correctly presented as new here rather than taken from JH: the direct-gradient convolution form, the NSNI derivative, the VC support sum, the enrichment couplings, the bounded constrained solver, and the variable-mobility pointwise product.
- **Terms without a convolution form.** The reasons given in Section 5.5 are correct. The Gauss points lie half a spacing outside the outermost particles, so M(x^f) is not a lattice convolution. Irregular offsets are not lattice offsets. The upwind selection is pointwise.
- **Cost counts.** I checked the counts against `fc_darcy.apply`: 1 + s(d+1) forward-side transforms, s(d+1) + 1 test-side transforms, and 2d for the VC support sums.
- **Periodic positive definiteness.** I verified the claim. For a/h = 2.5 the constant-mobility Fourier blocks are positive for eta >= 1 and indefinite for eta <= 0.5, so the recorded eta = 20 is above the threshold. With a random mobility field of contrast 1e3 (n=12), the assembled periodic matrix is symmetric to 1.4e-14 and has exactly two zero eigenvalues (the two constants); the next eigenvalue is 6.5e-2.

All numbers in the audited sections come from generated macros. The literal constants are method parameters: omega factor 0.8, the 1e-12 support tolerance, the batch size of 64, and h^4/12.

I have only optional notes. None of them changes a result, a verification category or a stated limit.

## REQUIRED changes

None.

## OPTIONAL notes

- **D-O1** (`paper/sections/nodal_integration.tex:178`). The phrase "for the zero-weighted-mean test space" is correct as an algebraic statement (orthogonality of the smooth coefficient vector to e_V). It could be read, however, as saying that the test function itself has zero mean, which is not the same as sum_I V_I w_I = 0. Consider "for every smooth test function whose coefficient vector has zero V-weighted sum".
- **D-O2** (`enriched_formulation.tex:123`, eq:jump-average; `nodal_integration.tex:125`; eq:local-balance). {{.}} is defined from traces on the two sides of the face, but the couplings and the flux average the direct gradients at the two particles. Section 3.2 states this once. Repeating it at eq:local-balance (or defining {{.}}_IJ for nodal quantities) would keep a reader from evaluating the flux at the face.
- **D-O3** (notation reuse, Sections 3 and 5). Several symbols are reused:
  - e is a face, e_j is a lattice unit vector, and e_V is the gauge vector.
  - ell indexes constraint groups, while ell_h and ell_partial are load functionals.
  - g is a generic lattice field in eq:fc-convolution and eq:fc-adjoint, a bold weighted flux field in eq:fc-flow, and constraint data in g_partial.
  - A_alpha and B_alpha_j are coefficient arrays, while A and A_* are system matrices.
  - K_alpha is a kernel, while K_NSNI is a matrix.
  - In eq:cwf-boundary p denotes the total pressure; in eq:mixed-weak, p also denotes the smooth coefficient vector.

  Each use is clear from context, but distinct symbols would help a careful reader.
- **D-O4** (`fc_rkpm.tex:244-248`). The stated O(N_Gamma N_s) cost covers sampling the boundary shape functions and gradients. The stored CWF-II blocks are products such as S_b^T W F_b, which couple pairs of particles near a common boundary point. Forming them costs about O(N_Gamma N_s^2), and applying them scales with the number of particles in the boundary band times the 2a stencil. Both quantities still grow like n^{d-1}, so the conclusion holds; only the stated complexity is incomplete.
- **D-O5** (`fc_rkpm.tex:278`). "the implementation checks it ... by the sign of every constant-mobility Fourier block and of the CG curvature" holds fully for the batched solver (`SpectralPressure.solve` raises on nonpositive curvature). The SciPy-CG path `PeriodicDarcy.solve`, used in `validation/scripts/check_periodic_flow.py`, checks only the Fourier blocks. Two possible improvements:
  - Qualify the statement, or add the curvature check to that path.
  - With the arithmetic-mean penalty, a Young-inequality argument applied particle by particle gives coercivity for any positive mobility field once eta exceeds a contrast-independent constant. My numerical check agrees (see Summary). Saying so would explain why a constant-mobility check is enough for the variable-mobility displacements.
- **D-O6** (`nodal_integration.tex:126`). "large enough for stability, see sec:fc-solvers": that section establishes the threshold only for the periodic, symmetric case. The bounded conservation sweep uses eta values (from \ComparisonEtaSweep) below that periodic threshold. Sections 4.3 and 4.4 already state that these tests establish neither accuracy nor a minimum stable penalty. A half-sentence here saying that no threshold is established for the bounded, nonsymmetric system would make that limit visible where eta is introduced.

## Checks executed

1. Snapshot integrity: recomputed sha256 of MANIFEST.json against SNAPSHOT_ID, re-hashed all 310 listed files, and checked for unlisted files. Clean.
2. Extracted the primary source with `pdftotext -layout`. Read Sections 2-5.4 and Appendix A, and compared every equation, section and appendix number cited in `fc_rkpm.tex` and `fc_appendix.tex`.
3. Re-derived by hand eq:rkpm-approx through eq:reproducing, eq:nsni-test-correction, eq:nsni-implicit (sign), eq:nsni-volume (trace and index order), eq:cwf-boundary, eq:mixed-weak, eq:cwf-quotient (role of mu), eq:cwf-reaction-flux, eq:local-balance, eq:app-balance-derivation, eq:fc-shape through eq:fc-adjoint, eq:fc-flow, eq:fc-face-flux, the affine patch argument (lambda = 0, mu = 0) and eq:cfl monotonicity.
4. Line-by-line code comparison of `fcrkpm.py` (kernels, wrapped offsets, corrections, `evaluate` and `adjoint`), `fc_darcy.py` (`apply`, boundary blocks, VC delta, fluxes and balance, preconditioner at the geometric mean), `periodic_flow.py` and `spectral_pressure.py` (arithmetic-mean preconditioner, relaxation damping 0.8 k-bar/k_max, curvature check), `nsni.py` (Gtest, Ks, cell moments) and `cwf.py` (blocks, trace groups, extended-precision refinement with balance rows).
5. `OPENBLAS_NUM_THREADS=1 pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py`: 12 passed (2.6 s). This includes the entrywise FC-versus-direct operator comparison, bounded FC versus sparse assembly with matched solutions, and the affine patch through the FC solver.
6. Scratch scripts (`/tmp/r7d-scripts/check1.py`, `check2.py`, `check3.py`):
   - VC identity sum V G~ = t to 3e-16.
   - Nonzero row sums of G~ (about 0.09) against direct G (about 4e-15).
   - H_xx differs from the finite-difference Hessian (13.8 against a scale of 131).
   - Asymmetry of H: about 39/68 on a perturbed cloud and 26/52 on a uniform lattice near the boundary.
   - Manufactured problem: mu = -1.68e-2, smooth rows equal -V mu to 7e-16, cell rows close to 7e-15, balance 2.7e-18 (extended precision).
   - Affine patch: error 3e-15, mu 6e-15, reactions 6e-14.
   - Periodic Fourier-block threshold: between eta = 0.5 and 1 for a/h = 2.5.
   - Variable mobility (contrast 1e3) at eta = 20 is SPD apart from the two constants.
7. Rendered page 13 of `main.pdf` (eqs. 39-41) to confirm that the reflected-kernel overlines typeset correctly. `pdftotext` of the full PDF shows no unresolved references.

ACCEPT
