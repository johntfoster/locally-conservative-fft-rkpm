# Simulated peer review, round 8: derivation and correctness

This is a simulated AI peer review, not journal acceptance.

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman).
Emphasis: derivation and correctness (Sections 2-5 and the appendices; fast-convolving derivation against Jafarzadeh & Hillman, arXiv:2403.19854, and the implementation).
Report-ID prefix: D.

## Snapshot verification

- `sha256(MANIFEST.json)` = `479d6610f987ca96b42be2303d178b8ddad971d4fafd47de57b4f5aa01d9c273`, which equals `SNAPSHOT_ID`.
- I re-hashed all 310 files listed in `MANIFEST.json` under `snapshot/source/`. None is missing, none has a mismatched hash, and no unlisted file is present.
- I read only the snapshot. I ran the analyses below on a writable copy of it in a scratch directory and did not modify the snapshot or the repository. This report is the only file I wrote.

## Summary

I traced the method sections step by step: Section 2 (`enriched_formulation.tex`), Section 3 (`nodal_integration.tex`), Section 4 (`transport.tex`), Section 5 (`fc_rkpm.tex`), and Appendices A and B (`conservation_appendix.tex`, `fc_appendix.tex`). I compared each step with the primary FFT source and with `rkpm/fcrkpm.py`, `fc_darcy.py`, `periodic_flow.py`, `spectral_pressure.py`, `nsni.py`, `cwf.py`, `kernel.py` and `krylov.py`.

The mathematics holds up. Each of the following is correct as written and matches the code term by term:

- the corrected-kernel factorization of the shape functions and the moment matrix (eq:fc-shape), including the retained V_J
- the derivative of the moment correction (grad b = -M^{-1}(grad M) b) and its convolution form (eq:fc-gradient, eq:fc-implicit)
- the index convention of the NSNI derivative ((j,i) entry of H_IJ)
- the transposed operator through reflected kernels (eq:fc-adjoint), including the sign identity for reflected derivative kernels
- the transform counts
- the split of the VC-corrected flow term into a transposed gradient plus a support-indicator convolution (eq:fc-flow)
- the NSNI stabilization trace and its component/derivative ordering, also for tensor mobility in the direct path
- the face flux and penalty on the lattice (eq:fc-face-flux)
- the adjoint jump coupling
- the CWF-II boundary terms and load
- the reaction-flux distribution (eq:cwf-reaction-flux)
- the derivation of the cell balance from the cell-indicator rows (eq:local-balance, eq:app-balance-derivation)
- the role of the mean-condition multiplier

The bounded preconditioner, with the box symbols and the Schur complement of C = [T; e_V^T], is algebraically correct for the saddle-point block. The periodic operator is symmetric. Right-preconditioned GMRES accepts only on an explicitly recomputed true residual.

Every equation and section number cited from Jafarzadeh & Hillman checks against the local PDF: Eqs. (40), (41), (49), (42)-(47), (55)-(57), (60), (63), (64)-(66), (68), (91), Section 3, Section 4.2.4, Section 5.4.2 and Appendix A. The paper's account of what that work did and what is new here is accurate:

- JH did: interpolation, implicit gradients, and a DNI Poisson operator.
- JH left to future work: stabilization and node-based corrections (the Section 4.2.4 remark).
- New here: the direct gradient, the VC correction, the NSNI derivative and the enrichment couplings.

The stated reasons why some terms are not convolutional are correct. Off-lattice Gauss points and side midpoints, sparse multipliers, and offsets on irregular clouds that are not lattice offsets do not admit the convolution theorem directly. The paper also notes correctly that one-dimensional shifted-kernel convolutions are possible on a rectangle and were not used, by choice.

I found no incorrect mathematics, no code/text mismatch, and no hand-typed result in the method sections. All numbers there resolve to generated macros: the mean multipliers, the contrast and anisotropy, the double-precision balance, the failed-revision counts and the periodic penalty. The literal constants that remain (0.8 in eq:fc-relaxation, 10^{-12}, h^4/12, floor(a/h)+1) are algorithm definitions that match the code. I have optional notes only.

## REQUIRED changes

None.

## OPTIONAL notes

- **D-O1** (`fc_rkpm.tex:221-225`, paragraph "Enrichment couplings"): "These operations are shifts by one lattice spacing; they cost O(N) and need no transform" follows directly after the adjoint coupling, which is described as "the transposed gradient of a face-averaged jump field". The transposed gradient is a convolution. As `fc_appendix.tex` step 4 and `fc_darcy.py:211-214` show, it costs no *additional* transform only because the jump field is added to the weighted flux before the grouped transposed transform. Writing "need no additional transform" would prevent a misreading.

- **D-O2** (`fc_rkpm.tex:279`, positive definiteness for CG): the text says definiteness holds "only for a penalty eta above a threshold that depends on the support" and is checked on the constant-mobility Fourier blocks and by the CG curvature. A short per-particle argument gives a support-independent sufficient condition that also covers variable mobility. Distribute each face's consistency, adjoint and penalty terms to its two particles. The energy then becomes a sum over particles of k_I times a local form. In each direction that local form is V g^2 - h g (a+b) + (eta/2)(a^2+b^2), with minimum h^2 g^2 (1 - 1/eta). So eta >= 1 gives positive semidefiniteness for every positive mobility field. My numerical check agrees: for support factors 1.5, 2.5 and 3.5 with log-uniform random mobility over a factor of e^6, the operator is definite on the mean-free subspace at eta = 1 and indefinite at eta = 0.5. Stating this would turn the variable-mobility CG claim from "checked" into "guaranteed" for eta = 20.

- **D-O3** (`fc_rkpm.tex:82`): "This is the only difference from the cited form" is true of the algebraic form of Eqs. (41)/(49). JH, however, use a tensor-product cubic B-spline with rectangular support (their Eqs. (6)-(7)), whereas this paper uses a radial cubic spline. Adding "apart from the choice of window" would avoid an over-reading.

- **D-O4** (`fc_rkpm.tex:52-55`): the complex-conjugate transform of the reflected kernel is cited to JH Eqs. (55)-(57). Those equations define and use the reflected kernel but do not state the conjugate identity, which is a standard DFT property. Consider moving the citation to the reflected-kernel clause only.

- **D-O5** (`fc_rkpm.tex:159-161`): "the interpolant, both gradients, the implicit gradient and all NSNI derivatives" names the implicit gradient twice ("both gradients" already includes it). Suggest "the interpolant, the direct and implicit gradients and all NSNI derivatives".

- **D-O6** (notation): several symbols are reused, though context always disambiguates:
  - alpha: the uniform shift in Section 2 (`enriched_formulation.tex:114`) and the monomial index in Section 5
  - K: K_alpha, K_{alpha gamma} and K_NSNI
  - T: the constraint matrix, the box (blackboard T) and the tessellation T_N
  - e: an interface, the lattice unit vector e_j, and e_V
  - g: boundary data g_partial, the weighted flux field g_I, and the generic field in eq:fc-adjoint
  - delta_J (VC vector) and delta_{alpha gamma} (Kronecker)
  - C (constraint matrix) and calligraphic C (RK correction)

  Renaming the Section-2 shift and the eq:fc-flow field would remove the two clashes that sit closest together.

- **D-O7** (citations I could not verify from the snapshot): the snapshot has no copies of Hillman & Chen (2016) or Hillman & Lin (2021). I therefore could not confirm "Eq. (32)" for the NSNI expansion (`nodal_integration.tex:108`) or the CWF-II form. The implemented ordering, the moment weighting component i of U with the mobility contracting the derivatives, agrees with the paper's own statement of the expansion (partial_i grad p ≈ grad p̃_{,i}). Note that the `rkpm/nsni.py` docstring cites Hillman-Chen Eqs. 27-30, 37-39 and 47-49, not Eq. (32). The authors may want to confirm that the numbers are consistent.

## Checks I actually executed

1. **Snapshot integrity.** Recomputed the SHA-256 of `MANIFEST.json` against `SNAPSHOT_ID`, re-hashed all 310 listed files, and checked for unlisted files. Result: all match, none missing, none extra.

2. **Primary-source comparison.** Ran `pdftotext -layout` on `references/jafarzadeh2024/jafarzadeh2024fastconvolving.pdf` and read Sections 2-5 and Appendix A. Every cited equation and section number was checked against the claim it supports (listed in the Summary).

3. **Hand derivations.**
   - Verified each step of eq:fc-shape through eq:fc-adjoint, eq:fc-flow, eq:fc-face-flux, the cell-balance row and the transform counts.
   - Verified the cell-indicator equation from eq:mixed-weak plus T^T lambda, including the signs of a_partial and of the reaction term.
   - Verified the affine patch consistency of the enriched form: lambda = 0, and the smooth rows cancel through the integration constraint.
   - Verified the mean-multiplier argument: the null vector (1,-1) of [A; T] and smooth rows orthogonal to e_V.
   - Verified the 2x2 Fourier block inverse and the Schur-complement right preconditioner in `fc_darcy.py`.

4. **Targeted tests.** `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py` with `OPENBLAS_NUM_THREADS=1`: 12 passed. These include the entrywise FC-versus-direct operators with cut supports, the bounded FC-versus-sparse operator action and solution with heterogeneous mobility, and the affine patch through the FC solver.

5. **Independent script on `cwf.assemble`** (8x8 uniform and perturbed clouds, rotated tensor mobility with eigenvalue ratio 10 times a random scalar factor):
   - Cell rows of the augmented system, with random (z, lambda, mu), against the balance recomputed from the face and reaction fluxes (eq:residual): relative difference 2e-16.
   - VC integration constraint sum_I V_I G̃_IJ = t_J: error 1e-16.
   - VC target identical to the CWF-II boundary quadrature: difference 0.
   - NSNI stabilization entry recomputed as sum_I tr(Z_I H_IJ^T Lambda_I H_IL) against the assembled `K_stabilization`: agreement to 1 ulp.
   - Solve: balance about 1e-18 (extended precision); mean multiplier nonzero (-0.057 uniform, -0.35 perturbed), consistent with the text.

6. **Periodic operator** (`PeriodicDarcy`, n = 10, support factors 1.5, 2.5, 3.5, random mobility):
   - Symmetric to 7e-15.
   - FFT and direct actions agree to 5e-14.
   - Smallest eigenvalue on the mean-free subspace is positive for eta in {1, 20} and negative for eta in {0.05, 0.2, 0.5} (basis of D-O2).

7. **Macro and reference resolution.** Every macro used in Sections 2-5 and Appendices A-B resolves in `paper/generated/`. The compiled PDF has no unresolved references ("??"). The rotated-tensor statement (largest eigenvalue = contrast times anisotropy) matches `validation/scripts/check_formulation_comparison.py:131-137`.

ACCEPT
