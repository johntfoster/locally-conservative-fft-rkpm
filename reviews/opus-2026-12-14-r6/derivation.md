# Simulated peer review (round opus-r6): derivation and correctness

This is a simulated AI peer review, not a journal decision.

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman).
Emphasis: derivations and correctness (Sections 2 to 5 and the appendices), the fast-convolving derivation against Jafarzadeh and Hillman (arXiv:2403.19854), and agreement between the text and the code.

## Snapshot verification

- `SNAPSHOT_ID` = `ac062f38cc44601d2e741bffe94fdb429a7501881974202872ea6a8f84510454`. `sha256(MANIFEST.json)` gives the same value, so they **match**.
- MANIFEST: round `opus-r6`, parent commit `855824b1bca0ca74ba41a33b3c72248cbcf867e7`, 161 files.
- I re-hashed all 161 listed files under `snapshot/source/`. There were **0 mismatches** and **0 missing files**, and no files under `source/` are unlisted.
- I read only the snapshot. All execution ran on a copy in `/tmp/r6d/src`.

## Summary

I re-derived each displayed relation in Sections 2 to 5 and Appendices A and B (`sec:appendix:conservation`, `sec:appendix:fc`). I then compared them with the primary FFT source and with the implementation.

**Enriched formulation and balance.** I checked the signs of the Darcy weak form, the CWF-II consistency terms and the load. Each matches `-div(Lambda grad p) = q` with outward normals. I took the cell-indicator test function in the system `eq:cwf-quotient`. It gives exactly `eq:local-balance`, including:
- the flux `|e|[-avg(Lambda grad p)·n + tau(c_I - c_J)]`;
- the CWF Darcy boundary part;
- the reaction `+lambda_ell` from `P_∂^T lambda`;
- no contribution from `mu`, because `e_V = (V, 0)`.

Distributing the reaction by `|f|/L_ell` sums back to `lambda_ell`. Other checks that hold:
- The penalty scaling `h_e = (V_I + V_J)/(2|e|)` reduces to `tau = eta(k_I + k_{I+e})/(2h)` on the lattice, as stated in `eq:fc-face-flux`.
- The argument for why `mu` need not vanish is correct. The corrected test gradients of the constant smooth test function sum to `sum_J Delta_IJ delta_J`, which is not zero.

**VC-NSNI.**
- `eq:nsni-test-correction` enforces `eq:integration-constraint` by construction.
- `eq:nsni-implicit` reproduces linear gradients, and its derivative annihilates affine fields.
- The trace `tr(Z_I H^T Lambda H)` is exactly what `rkpm/nsni.py` assembles (`H[t][q]^T diag(Z_t Lambda_qr) H[t][r]`). Moment `Z_ii` weights component `i` of `U`.
- `H` is not symmetric for implicit gradients. I confirmed this numerically, so the remark about index ordering is substantive and correct.
- `Z_I = (h^4/12) I` is correct for square cells.
- Two-point Gauss quadrature of `(x - X)^3 n / 3` is exact on straight edges.

**Fast-convolving form.** Every step of `eq:fc-shape` through `eq:fc-adjoint` checks out:
- The reflected-kernel identity `(d_j K)(-r) = -d_j(Kbar)(r)` holds.
- `grad b = -M^{-1}(grad M) b`, with `grad M` a convolution of fixed derivative kernels.
- `beta^(i) = -M^{-1} d_i P(0)` agrees with JH Eqs. (15) and (16) and (46) and (47) (`H^{grad x} = [0, -1, 0]`).
- The NSNI derivative includes the derivative of the moment correction.
- The transposed operator in `eq:fc-adjoint` is the exact transpose of `eq:fc-generic`. With `V_J = h^d chi_J`, the shape functions coincide with JH Eq. (41) despite the volume weighting.
- The transform counts are correct and match the code: one forward and `s(d+1)` inverse for the forward operators, `s(d+1)` forward and one inverse for the grouped test side, and `2d` for the VC support sums.

**Attribution.** I checked every cited JH location against the local PDF:
- Eq. (40): characteristic function.
- Eqs. (41) and (49): shape function and moment matrix.
- Eqs. (42) to (47): implicit gradient.
- Eqs. (55) to (57): reflected kernel and DNI internal force.
- Eq. (60): load.
- Eq. (63): interpolation.
- Eqs. (64) to (66): box extension.
- Eq. (68): kernel adjustment.
- Eq. (91): grouped adjoint.
- Section 3: NUFFT "not explored".
- Section 4.2.4: the remark that the techniques "can easily be extended to purely node-based natural stabilization [11] and node-based corrections for accuracy [58]", where [58] is Chen, Hillman and Rüter (2013) VC.
- Section 5.4.2: boundary terms may be computed directly.
- Appendix A: a boundary integral as a convolution with DNI at lattice nodes.

All are accurate. The division between what JH did (interpolation, implicit gradients, a DNI Poisson operator, and stabilization left to future work) and what is new here (direct gradients, VC, NSNI, enrichment couplings and boundary treatment in FC form) is stated correctly.

**Terms without a convolution form.** The explanations are correct:
- Gauss points are not lattice nodes, so `M(x^f)` is not a lattice convolution.
- Multipliers are sparse rows.
- Irregular offsets are not lattice offsets.

**Code.** The implementation matches the text term by term:
- `fcrkpm.py` (kernel tabulated at `x_I - x_J`; adjoint by the conjugate transform);
- `fc_darcy.py` (VC column sums via the adjoint on `V`; the CWF blocks `cc`, `co` and `oc`; the jump adjoint; the face-averaged adjoint jump field; the Schur-complement right preconditioner);
- `periodic_flow.py` and `spectral_pressure.py`;
- `cwf.py` (constraint groups at length-weighted centroids; the reaction distribution; refinement that drives the cell rows with the recomputed balance, as disclosed).

**Periodic positive-definiteness claim.** The claim is that CG needs the penalty above a support-dependent threshold. I verified it by scanning the constant-mobility Fourier blocks:
- **Fails:** every tested support (`a/h` = 1.5, 2.0, 2.5, 3.0) has negative eigenvalues for `eta <= 0.5`.
- **Holds:** the blocks are positive definite for `eta >= 1`, including the recorded `eta = 20`.

I found no incorrect mathematics, no code/text mismatch, no misattribution and no hand-typed result numbers in the audited sections. The literal numbers that remain are algorithm constants that match the code (the 0.8 relaxation factor, the `1e-12` edge tolerance, the batch size of 64, `h^4/12`), not results.

## REQUIRED changes

None.

## OPTIONAL notes

- **D-O1 (notation reuse).** Several symbols are used for more than one thing. Each is clear from context, but the paper could rename or note them:
  - `phi_a` (window) and `phi_I` (porosity, `transport.tex:8`);
  - `P` for the monomial vector, `P_∂`, `P_alpha`, and the preconditioner `P^{-1}` (`fc_rkpm.tex:280,298`);
  - `e` for an interface, `e_j` for a lattice unit vector and `e_V` for the gauge vector;
  - `K_alpha` (kernels) beside `K_NSNI` (matrix).
- **D-O2 (`fc_rkpm.tex:278`, CG check).** The text says "the implementation checks it, by the sign of every constant-mobility Fourier block and of the CG curvature".
  - The curvature check exists only in `SpectralPressure.solve` (`rkpm/spectral_pressure.py:179`), which is the displacement solver.
  - `PeriodicDarcy.solve` uses SciPy CG without a curvature test. It is used for the periodic manufactured convergence in `validation/scripts/check_periodic_flow.py:64`.
  - That case has constant mobility, where the Fourier-block test is an exact proof, so the claim is not wrong. Saying which solver performs which check would remove any ambiguity.
- **D-O3 (`fc_rkpm.tex:82`).** "This is the only difference from the cited form" is correct for the formula. However, the window also differs: here a radial cubic spline, while JH Eqs. (6) and (7) use a tensor-product cubic B-spline with rectangular support. One clause would stop readers assuming the same kernel.
- **D-O4 (`fc_rkpm.tex:52-55`).** JH Eqs. (55) to (57) define and use the reflected kernel. The statement that its transform is the complex conjugate is a standard DFT property for real kernels rather than something JH state. The citation could sit after "reflected kernel" so it is not read as covering the conjugate.
- **D-O5 (`nodal_integration.tex:108`).** The index-ordering statement attributed to Hillman and Chen (2016), Eq. (32), could not be checked against the source, because no local copy is in the snapshot. The implementation follows the ordering the text describes.
- **D-O6 (`fc_rkpm.tex:278`).** Positive definiteness of the variable-mobility periodic operator is not implied by the constant-mobility Fourier test. The CG curvature check is what guards it. A half-sentence saying so would make the logic explicit.

## Checks executed

1. **Snapshot integrity.** I compared `sha256(MANIFEST.json)` with `SNAPSHOT_ID` and re-hashed all 161 files: all match, none missing, none unlisted.
2. **Primary-source comparison.** I extracted JH arXiv:2403.19854 with `pdftotext -layout` and compared every cited equation, section and appendix number in `fc_rkpm.tex`, `fc_appendix.tex` and `introduction.tex` against it.
3. **Hand derivations.** I re-derived:
   - the cell-indicator equation, giving `eq:local-balance` and `eq:app-balance-derivation`;
   - the sign of the CWF-II terms and load;
   - the implicit-gradient sign convention;
   - `grad b`;
   - `eq:fc-flow` and `eq:fc-adjoint`, including the reflection of derivative kernels;
   - the lattice penalty;
   - the transform counts;
   - the periodic symmetry argument;
   - the Schur-complement block solve in `FCDarcy.precondition`.
4. **Targeted tests.** `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py`: 12 passed. `tests/test_named_formulation.py tests/test_cwf_constraint_elimination.py`: 16 passed.
5. **Independent script** (`/tmp/r6d/scripts/check1.py`), run on an 8×8 uniform cloud and an 8×8 interior-perturbed cloud:
   - **VC constraint:** `sum_I V_I Gtilde_IJ - t_J` is 5.6e-17 with the correction, and 7.1e-3 (uniform) and 2.0e-2 (perturbed) without it.
   - **Implicit gradient:** it reproduces linear gradients to 7e-15, and `H` applied to an affine field is at most 3e-13.
   - **`H` asymmetry:** `H^(01) p` differs from `H^(10) p` at O(1) relative size.
   - **Stabilization matrix:** symmetric to 1e-16.
   - **Cell rows:** the cell rows of `rhs - augmented·y` equal `-R` (the recomputed flux balance) to 2e-14 for random `y`. The balance is therefore algebraically the cell-indicator equation.
   - **Solved systems:** relative balance 5e-18, and the global balance `sum Q - sum F^D` is 7e-16. The mean multiplier is about -0.02, which is nonzero as the text states.
   - **FC adjoint:** equals the transpose of the dense FC operators (value, gradient and `H` together) to 8e-16 relative. The support-sum kernel is symmetric.
   - **Periodic operator:** `apply` equals `assemble` to 1e-17, the matrix is symmetric to 1e-16, and the variable-mobility operator is positive definite on the mean-free subspace (smallest nonzero eigenvalue about 8e-4).
6. **Penalty-threshold scan** (`/tmp/r6d/scripts/check2.py`). Smallest eigenvalue of the constant-mobility 2×2 Fourier blocks, for `n` = 16 and 32, `a/h` in {1.5, 2, 2.5, 3}, and `eta` from 1e-3 to 20:
   - indefinite for `eta <= 0.5`;
   - positive definite for `eta >= 1`, including `eta = 20`.

   This confirms the threshold statement.
7. **Code reading.** I read the following in full against the equations: `rkpm/fcrkpm.py`, `fc_darcy.py`, `periodic_flow.py`, `spectral_pressure.py`, `nsni.py`, `cwf.py`, `kernel.py`, `krylov.py` and `domains.py` (the quadrature and boundary-facet parts). I also checked the wrapped offsets `[-N/2, N/2)` and the box padding `floor(a/h) + 1`.
8. **Hand-typed numbers.** I grepped the audited sections for literal numerals. Only algorithm constants that match the code and citation numbers were found. Results are given through macros.

ACCEPT
