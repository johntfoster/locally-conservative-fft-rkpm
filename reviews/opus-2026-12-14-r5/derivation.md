# Simulated peer review (round 5): derivation and correctness

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman).
This is a simulated AI peer review, not a journal decision. Report-ID prefix: D.

## Snapshot verification

- `sha256(MANIFEST.json)` = `df50ef03de75b377fff034f208bf0c8c74c0cef455b3805f4f791d2de8bb4295`, which equals `SNAPSHOT_ID`.
- I re-hashed all 161 files listed in `MANIFEST.json` under `snapshot/source/`. None was missing and none mismatched.
- I read only the snapshot. All analyses ran on a scratch copy at `/tmp/drv-r5/src`.

## Summary

I audited Sections 2–5 (formulation, nodal integration/VC–NSNI/CWF–II, transport, fast-convolving form) and Appendices A–C against the primary FFT source, Jafarzadeh & Hillman (arXiv:2403.19854, local PDF), and against `rkpm/fcrkpm.py`, `fc_darcy.py`, `periodic_flow.py`, `spectral_pressure.py`, `nsni.py` and `cwf.py`.

The fast-convolving derivation is correct step by step:
- The corrected-kernel form of the shape function and the moment matrix (eq:fc-shape) is right. Keeping V_J is equivalent to JH's χ_J weights.
- ∇b = −M⁻¹(∇M)b and ∂_jβ⁽ⁱ⁾ = −M⁻¹(∂_jM)β⁽ⁱ⁾ are right, including the derivative of the moment correction inside H.
- The sign of the implicit gradient is right (β = −M⁻¹∂_iP(0) with local coordinate x−x_J).
- The (j,i) index convention for H, and its agreement with the trace form of eq:nsni-volume, are right.
- The reflected-kernel adjoint (eq:fc-adjoint) is right, including the sign identity for reflected derivative kernels.
- The VC support-sum split (eq:fc-flow), the lattice face flux and cell row (eq:fc-face-flux), the adjoint jump coupling, and the transform counts are right.

The code matches the equations term by term:
- The stabilization trace is Σ_t Z_tt ∇U⁽ᵗ⁾·Λ∇U⁽ᵗ⁾.
- The VC correction is applied only to the volume test gradient. Face and boundary couplings use direct gradients, as the text says.
- The CWF–II blocks −(SᵀWF + FᵀWS), −FᵀWP and −PᵀWF have the stated signs.
- The reaction-flux distribution |f|/L_ℓ·λ_ℓ closes the cell balance with the sign of eq:cwf-reaction-flux.
- The geometric-mean (bounded) and arithmetic-mean (periodic) preconditioners and ω = 0.8 k̄/max k match the text.

Every equation, section and appendix number cited from JH matches its content in the source:
- Eqs. (40), (41), (49), (42)–(47), (55)–(57), (60), (63), (64)–(66), (68) and (91).
- §3 for the NUFFT remark, §4.2.4 for the stabilization remark, Appendix A and §5.4.2.

The attribution (what JH did versus what is new here) is accurate.

I found two genuine defects:
1. **The gauge vector changes the solution.** The paper states that the mean condition only splits a uniform pressure between the smooth part and the cell corrections. Because μ ≠ 0, the choice of e_V in fact changes the total pressure.
2. **CG needs positive definiteness, not only symmetry.** The periodic CG solver is justified by symmetry alone, but the operator is indefinite for small admissible η.

Both can be fixed in the text without new simulations. The first is a real gap in the formulation's logic.

## REQUIRED changes

**D-01: The gauge vector e_V affects the total pressure, contradicting the stated role of the mean condition.**
- Where: `paper/sections/enriched_formulation.tex:111-118`, `paper/sections/nodal_integration.tex:168-178` (eq:cwf-quotient).
- What the paper says: §2.3 states that Σ_I V_I p_I = 0 "decides only how a uniform pressure is divided between the two parts. The boundary data still set the physical pressure level." §3.3 then concedes that μ ≠ 0 and that the smooth equations hold only for test vectors orthogonal to e_V. These two statements are incompatible.
- Why it matters: when μ ≠ 0, the gauge vector also selects which smooth test equation is replaced by the multiplier column. A different admissible gauge (any e with eᵀ(1,−1) ≠ 0) therefore gives a different total pressure, not just a different split.
- How I checked: I assembled the bounded VC–NSNI/CWF–II system with `rkpm.cwf.assemble` on 8×8 clouds (a = 2h, η = 4, mobility contrast 10³, q = 1, p₀ = 1−x). I re-solved eq:cwf-quotient with only the gauge row/column changed.
  - Perturbed cloud (seed 3), gauge e = (1, 0) instead of (V, 0): max |p_h − p_h(V)| = 2.7×10⁻².
  - Uniform cloud, gauge e = V(1+random): the total pressure changes by 6.9×10⁻³.
  - Uniform cloud, gauge e = (1, 0): identical solution, since V is constant there.
  - Every variant keeps exact cell balances.
- Fix: correct the §2.3 sentence. State that, with the VC-corrected test gradients, e_V = (V, 0) is part of the discretization: it fixes the split and selects the smooth test space. Either justify the volume weighting (for example, as the quadrature-consistent choice) or report the sensitivity. The consequence is that, for direct solves, local conservation is independent of the gauge choice but accuracy is not.

**D-02: The periodic CG solve needs positive definiteness, which η > 0 does not guarantee.**
- Where: `paper/sections/fc_rkpm.tex:276-279` (periodic solver), with `paper/sections/nodal_integration.tex:125-131` ("a dimensionless, user-chosen interior-penalty coefficient η > 0").
- What the paper says: the periodic operator is symmetric, therefore CG is used.
- Why it matters: CG requires the operator to be symmetric positive definite on the mean-free subspace. The averaged-flux/adjoint couplings are of symmetric-interior-penalty type, so definiteness holds only above a penalty threshold.
- How I checked: I assembled the periodic matrix (`PeriodicDarcy.assemble`, n = 10, a = 2.5h) and computed eigenvalues on the mean-free subspace.
  - Smallest-to-largest eigenvalue ratio is negative for η = 0.5 (−3.5×10⁻²), 0.25 and 0.1, at mobility contrasts 1, 10² and 10⁴.
  - It is positive for η ≥ 1.
- The recorded η = 20 (`\PeriodicPenalty`) is safe, and the code guards the condition (a nonpositive Fourier block raises, and CG raises on nonpositive curvature). The manuscript, however, offers η > 0 as sufficient.
- Fix: state that CG requires the mean-free operator to be positive definite, which holds only for η above a support-dependent threshold. Report that the chosen η = 20 satisfies it, and that the implementation checks the condition (Fourier blocks and curvature). Leave the bounded GMRES/LU path, which does not need it, as is.

## OPTIONAL notes

- **D-O1: Report μ on a scale.** `nodal_integration.tex:178` reports |μ| up to \NamedMaxMeanMultiplier (≈5.1×10³) with no reference scale. Reporting |μ|·ΣV_I relative to the smooth-row load or flux scale would show readers how strongly the constant smooth equation is relaxed (related to D-01).
- **D-O2: Notation clashes.** These are not errors, but they cost the reader time:
  - Overbar means the reflected kernel (f̄), the complex conjugate of a transform, and the mean mobility k̄ (eq:fc-relaxation).
  - N means the particle count, the box points per direction in the "[−N/2, N/2)" of `fc_appendix.tex:151`, and N_𝕋.
  - K means K_α / K_αγ (kernels) and K_NSNI (matrix), next to the scalar mobility k.
  - P means the monomials, P_∂ (selection), P⁻¹ (preconditioner) and P₀.
  - φ means the window φ_a and the porosity φ_I.
  - e means the interface e, the unit vector e_j and the gauge e_V.

  Renaming the mean mobility (for example k_ref) and the box size per direction would remove the most confusing two.
- **D-O3: Use p_h and v_h in eq:cwf-boundary.** `nodal_integration.tex:136-138` writes a_∂(p, v) with p as the total discrete pressure, but the form is later used as a_∂(p_h, v_h) and p also denotes the exact pressure and the coefficient vector. Writing p_h, v_h in eq:cwf-boundary would match eq:mixed-weak.
- **D-O4: Mention the boundary load in the FC "Load" paragraph.** `fc_rkpm.tex:228-232` lists only the volume and cell loads. Adding that ℓ_∂ (the CWF–II load, −⟨n·Λ∇v^RK, p₀⟩) is a direct sparse term (as in §4.5) would make the paragraph complete.
- **D-O5: Citation for the conjugate-transform property.** `fc_rkpm.tex:52-55` cites JH Eqs. (55)–(57) for "whose transform is the complex conjugate". JH define the reflected kernel there, but the conjugate-transform property is a standard DFT identity that JH do not state at those equations. Consider attributing only the reflected kernel to JH.
- **D-O6: Two citations I could not check.** No local copies exist for Hillman & Chen (2016) Eq. (32), cited for the stabilization index ordering, or for the Hillman & Lin (2021) CWF–II terms. Their mathematics is internally consistent (see the checks below), but the equation numbers are unverified by me.
- **D-O7: Minor wording in Appendix A.** In `conservation_appendix.tex:226`, "the set of boundary-cell and physical-side groups owned by cell I" could simply be "the constraint groups ℓ owned by cell I".

## Checks actually executed

1. **Snapshot integrity:** SNAPSHOT_ID versus sha256(MANIFEST.json), and re-hashing of all 161 listed files. All matched.
2. **Primary source:** extracted the JH PDF with `pdftotext -layout` and compared every cited equation, section and appendix against eq:fc-chi, fc-shape, fc-interpolation, fc-implicit, fc-convolution/adjoint, the load, the box extension and kernel adjustment, the §3 NUFFT remark, the §4.2.4 stabilization remark, Appendix A (A.1–A.4) and §5.4.2. All consistent.
3. **Derivation by hand:**
   - Sign of the implicit gradient: the reproducing conditions Σ U⁽ⁱ⁾ = 0 and Σ U⁽ⁱ⁾(x_J−x)_k = δ_ik.
   - ∂b and ∂β formulas.
   - The H index convention and the equivalence of the trace form.
   - Transposed and reflected derivative kernels.
   - The eq:fc-flow split.
   - Face flux, τ_{I,j} and h_e = h.
   - Cell row Σ_j(F_{I,j} − F_{I−e_j,j}).
   - Signs of the cell-indicator equation, and the reaction-flux sum Σ_f |f|/L_ℓ = 1.
   - Box gap (⌊a/h⌋+2)h > a.
   - Transform counts s(d+1) and 2d.
   - Z_I = h⁴/12.
   - The fractional-flow derivative bound (m+1)²/(2m) (numerically an upper bound: tight at m = 1, conservative otherwise).
4. **Code against equations:** line-by-line reading of `fcrkpm.py` (kernels, db einsum, evaluate/adjoint), `fc_darcy.py` (apply, VC δ, CWF blocks, loads, balance, box symbols, Schur preconditioner), `periodic_flow.py`, `spectral_pressure.py`, `nsni.py` and `cwf.py`.
5. **`pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py`:** 12 passed.
6. **Independent finite-difference check** on a perturbed 8×8 cloud (a = 2.5h), at off-node points:
   - H against central differences of U: relative error ≤ 5×10⁻¹⁰.
   - G against differences of Ψ: relative error ≤ 3×10⁻¹⁰.
   - Implicit-gradient reproduction errors ≤ 10⁻¹⁵.
7. **VC identity Σ_I V_I G̃_IJ = t_J** on a perturbed cloud: 6×10⁻¹⁷. The cell moments on a uniform cloud equal h⁴/12.
8. **Bounded solve** on a perturbed cloud with random lognormal mobility:
   - The smooth-row residual equals −Vμ to 2×10⁻¹⁵ (μ = −2.0×10⁻²).
   - Cell rows to 6×10⁻¹⁵.
   - Relative cell balance 1.5×10⁻¹⁸; global balance 7×10⁻¹⁷.
9. **Symmetry:** the bounded A without VC is symmetric to 3×10⁻¹⁷ (uniform and perturbed), and asymmetric with VC (10⁻³ to 10⁻²). This supports "the CWF–II terms themselves are symmetric". The periodic matrix is symmetric to 10⁻¹⁷.
10. **Gauge sensitivity (D-01):** gauge e ∈ {V, 1, V(1+rand)} on uniform and perturbed 8×8 clouds.
11. **Periodic definiteness (D-02):** eigenvalues on the mean-free subspace for η ∈ {20, 4, 1, 0.5, 0.25, 0.1} and contrasts {1, 10², 10⁴}.
12. **Compiled PDF:** no unresolved references ("??"); the generated macros for η, μ and the double-precision balance are present.

MINOR REVISION
