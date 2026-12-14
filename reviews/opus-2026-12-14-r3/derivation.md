# Simulated peer review (round 3): derivation and correctness

This is a simulated AI peer review, not a journal decision.
Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman).
Report-ID prefix: D.

## Snapshot verification

- `sha256(MANIFEST.json)` = `bb251469a14ee36918305e93aba7fb3bcc021e3198affbeabf640edeb16e527b`, which equals `SNAPSHOT_ID`.
- All 160 files listed in `MANIFEST.json` exist under `snapshot/source/`, and every SHA-256 matches. There are no mismatches and no missing files.
- I read only the snapshot. Scratch work was done in `/tmp/r3deriv-src` (a copy of the snapshot source) and in a session scratch directory.

## Summary

I audited Sections 2–5 (`enriched_formulation.tex`, `nodal_integration.tex`, `transport.tex`, `fc_rkpm.tex`) and the appendices (`conservation_appendix.tex`, `fc_appendix.tex`). I checked them against the primary source (Jafarzadeh & Hillman, arXiv:2403.19854, local PDF) and against `rkpm/fcrkpm.py`, `fc_darcy.py`, `periodic_flow.py`, `spectral_pressure.py`, `nsni.py`, `cwf.py` and `krylov.py`.

The fast-convolving derivation is correct, step by step:
- The corrected-kernel factorization of the shape function, the moment matrix and its derivative (eq:fc-shape, eq:fc-gradient) are correct.
- The derivative of the moment correction, `∇b = −M⁻¹(∇M)b` and `∂_jβ = −M⁻¹(∂_jM)β`, is correct.
- The sign of the implicit-gradient correction, `β^(i) = −M⁻¹∂_iP(0)`, is correct. It is consistent with the local coordinate x−x_J and with JH Eqs. (45)–(47), where `b_x` is "−2nd row of M⁻¹".
- The generic operator (eq:fc-generic) and its transpose (eq:fc-adjoint) are correct, including the reflected-kernel identity `(∂_jK)(−r) = −∂_j K̄(r)`. The code applies the reflection as the conjugate kernel transform, which is valid for real kernels.
- The VC support-sum split (eq:fc-flow), the NSNI trace with diagonal moments h⁴/12, the face flux and penalty (eq:fc-face-flux, from eq:penalty-scaling with h_e = h) and the cell-balance row as a difference of shifted face fluxes are correct.

The implementation matches the text term by term. I assembled the matrix-free FC bounded operator column by column and compared it with the direct sparse assembly (`cwf.assemble`) on an 8×8 lattice with variable mobility. They agree to 3e-16 relative, and the loads agree to 9e-15.

The citations to the primary source are accurate:
- Eq. (40): characteristic function.
- Eqs. (41) and (49): shape function and moment matrix.
- Eqs. (42)–(47): implicit gradient.
- Eqs. (55)–(57): reflected kernel and transposed operator.
- Eq. (60): load.
- Eq. (63): nodal interpolation.
- Eqs. (64)–(66): box extension `(⌊ã⌋+1)Δx`.
- Eq. (68): kernel adjustment.
- Eq. (91): grouped transposed operator.
- Section 4.2.4: the remark that leaves stabilization to future work.
- Section 5.4.2: boundary terms may be computed by direct quadrature.
- Appendix A: boundary integrals become convolutions when their quadrature points are lattice nodes.

The split between what the source did and what is new here is stated fairly. The source did interpolation, implicit gradients and the DNI Poisson operator. New here are the direct gradient, the VC correction, the NSNI derivative, the enrichment couplings and the bounded GMRES/Schur preconditioner.

The enriched balance derivation (eq:local-balance, eq:app-balance-derivation, eq:cwf-reaction-flux) follows from eq:mixed-weak with v_h = 𝟙_I:
- The interior jump test is 1.
- The adjoint coupling and ℓ_∂ vanish because ∇v^RK = 0.
- a_∂ leaves −Σ|f| n·Λ∇p^RK.
- T^Tλ leaves P_∂^Tλ.
- The mean condition drops out because e_V = (V,0).

I also checked the argument for why μ can be nonzero. The equation for the zero function (1,−1) gives |Ω|μ = −Σ_I V_I(Σ_J Δ_IJ δ_J)·Λ_I(∇p)_I, so μ is nonzero exactly as the text says. It reaches −1.1e−2 in my 8×8 run.

The CFL bound (eq:cfl) is the correct positive-coefficient condition once the discrete total balance is used, including the production-well term. The claim about NSNI index ordering is also correct:
- The two orderings coincide for a symmetric exact Hessian.
- They differ for the nonsymmetric implicit-gradient derivative. I measured |∂_yU^(x) − ∂_xU^(y)| up to about 21 against entries of about 39.
- They coincide for isotropic moments with scalar mobility, which covers every FC case.

Three genuine defects remain:
1. One incorrect statement about the source of nonsymmetry.
2. A notation clash in the symbols used for the central derivation.
3. One overstated limitation that the cited source itself qualifies.

None of them affects any computed result.

## REQUIRED changes

**D-01. The statement that the CWF–II terms make the bounded matrix nonsymmetric is incorrect.**
`paper/sections/fc_rkpm.tex:298` (§5.6 "Bounded domain") reads: "With a physical boundary, the test-gradient correction and the CWF–II terms make the matrix nonsymmetric".

- The CWF–II form in eq:cwf-boundary is symmetric: a_∂(p,v) = a_∂(v,p).
- The implementations are symmetric too. In `cwf.py:93–95` and `fc_darcy.py:145–147`, `Acc −= SᵀWF + FᵀWS`, and `Aco = −FᵀWP` is the transpose of `Aoc = −PᵀWF`.
- The interior couplings and the penalty are also symmetric.
- I assembled the enriched system with variable mobility and `correction=False`, on the uniform 8×8 lattice and on a perturbed cloud. The relative asymmetry of both A and the augmented saddle matrix is 9e−18 (uniform) and 4e−17 (perturbed). With the VC correction it is 1.4e−3.
- The nonsymmetry therefore comes only from the corrected test gradient G̃. The paper says this itself in `nodal_integration.tex:112–113` and in the periodic argument at `fc_rkpm.tex:280–281`.

Change the sentence so that it attributes the nonsymmetry to the test-gradient correction alone; the constraints still add a saddle-point block. As written, the sentence contradicts eq:cwf-boundary and could mislead a reader choosing a Krylov method for a VC-free variant.

**D-02. Notation clashes in the derivation symbols.**

(a) The main clash: bold **M** is used for two different objects.
- It is the RK moment matrix `\Mmat(\mbf x)` in eq:correction, eq:moment, eq:nsni-implicit, eq:fc-shape, eq:fc-gradient and eq:fc-implicit.
- It is also the cell second-moment tensor `\mbf M_I` in eq:nsni-moments and eq:nsni-volume, and at `fc_rkpm.tex:180`: "M_I = (h⁴/12)I".
- Both render as **M**. In §5 they appear a few lines apart: "M_{αγ}(x_I)" in eq:fc-shape and "M_I" at line 180. In §3, eq:nsni-implicit (M(x)⁻¹) sits directly above eq:nsni-moments (M_I).
- A reader cannot tell from the typography that **M**(x_I) and **M**_I are unrelated.
- Rename one of them, for example J_I or 𝕄_I for the cell moments.

(b) λ has two meanings.
- It denotes the reaction multipliers λ_ℓ (eq:cwf-quotient, eq:cwf-reaction-flux, eq:app-balance-derivation).
- It also denotes the phase mobilities λ_w, λ_o (`transport.tex:154–156`; `\Klam` with λ_t in `defs.tex`).
- The reaction λ_ℓ feeds the transport fluxes directly, so the clash sits exactly where the two meanings meet.

(c) q is used for the source density (eq:darcy, eq:mixed-weak) and also as the generic quantity in the jump/average definition (eq:jump-average, `enriched_formulation.tex:123–127`).

Items (b) and (c) are minor individually, but the brief requires no clashes. Please resolve all three.

**D-03. The limitation for irregular clouds is overstated relative to the cited source.**
- `fc_rkpm.tex:258–260` says the convolution theorem "does not apply [JH, Section 3]".
- `conclusions.tex:37` says irregular clouds are evaluated directly "by necessity, since its offsets are not on a lattice".
- The cited Section 3 states, in its remark after Eq. (37), that non-equispaced convolution sums "can be carried out by non-uniform FFT … at the cost of O(N log N)", and that this is unexplored. The remark after Eq. (63) repeats this.
- The corrected-kernel factorization still holds on a perturbed cloud, as the paper notes. The neighbor sums Σ_J K_α(x_I−x_J)V_J w_J are therefore nonuniform (type-3) convolution sums, not something structurally excluded from fast evaluation.
- What is true is that the uniform-lattice DFT convolution theorem does not apply and that this paper does not implement an NUFFT route.
- Revise "by necessity" (or qualify it as "with the uniform FFT") and mention the NUFFT alternative that the cited source names. Otherwise the citation appears to support a stronger claim than it makes.

## OPTIONAL notes

- **D-O1. H^(ij) versus the matrix H_IJ.** eq:fc-implicit defines H^(ij)_IJ = ∂_jU^(i)_J, while §3 defines the matrix H_IJ with column i equal to ∇U^(i). So H^(ij) is the (j,i) entry of H_IJ, not the (i,j) entry. The trace in eq:nsni-volume and the code (`hessian[t,r] = ∂_r U^(t)`) are consistent with each other. A one-line remark would prevent a transposition error by a reader who reimplements the method.
- **D-O2. "only difference from the cited form".** `fc_rkpm.tex:81–83` says the retained V_J is "the only difference from the cited form, which uses uniform weights". On the lattice V_J = h^dχ_J, so the scalar h^d cancels between Ψ and M⁻¹ and the two forms are identical. Saying so would make clear that nothing in the FC shape functions departs from JH Eq. (41) on lattices.
- **D-O3. Cost wording in §5.4.** `fc_rkpm.tex:196–200` says both volume terms "use the same convolved fields as (fc-generic)", and `fc_rkpm.tex:224–226` says the enrichment couplings "need no transform".
  - The VC support sum needs its own Δ-convolution, as the Cost paragraph correctly states (2d transforms).
  - The adjoint jump coupling enters through Gᵀ, which shares the transposed-operator batch but is still a transform.
  - Rephrase both as "adds no transform beyond the shared transposed batch" and similar.
- **D-O4. "both gradients".** `fc_rkpm.tex:160–161`: "the interpolant, both gradients, the implicit gradient and all NSNI derivatives" lists the implicit gradient twice if "both gradients" means direct and implicit. Say "both components of the direct gradient" or "the direct and implicit gradients".
- **D-O5. Hillman & Chen (2016), Eq. (32).** The primary NSNI source is not in the snapshot, so I could not check the citation "[Eq. (32)]" (`nodal_integration.tex:108`) or the ordering it is said to fix. `rkpm/nsni.py:3` cites that source's "Equations 27–30, 37–39, 47–49 and Appendix C.1–C.2" and does not mention Eq. (32). Please confirm the equation number.
- **D-O6. Particle-sampled averages.** The average in eq:jump-average is defined as a face trace (q|_{Ω_I}), but the fluxes use particle values Λ_I∇p(x_I) (`nodal_integration.tex:125`). Restating this in eq:local-balance, for example `avg{Λ∇p^RK}_IJ := ½(Λ_I∇p_h^RK(x_I) + Λ_J∇p_h^RK(x_J))`, would remove the ambiguity.
- **D-O7. e_V used before it is defined.** `nodal_integration.tex:169` uses e_V = (V,0) in a "Because" clause before the sentence that defines it (line 171). The definition is also repeated. Merge the two.
- **D-O8. Scalar mobility in the FC path.** §5 and the FC code support scalar mobility only (k_I). The direct path supports SPD tensors. The phrase "every volume term of the … heterogeneous pressure operator" in contribution 3 and in the conclusions could add "scalar". The derivation would carry over to Λ_I unchanged, since the mobility multiplies pointwise, but tensor mobility is not implemented or verified in FC form.

## Checks actually executed

1. **Snapshot integrity.** I hashed MANIFEST.json and compared the result with SNAPSHOT_ID, then re-hashed all 160 listed files. All matched.
2. **Primary source.** I extracted `jafarzadeh2024fastconvolving.pdf` with `pdftotext -layout` and read §3, §4.1–4.2.4, §5.1–5.4.2 and Appendix A. I checked each cited equation or section number against the claim it supports: Eqs. (40), (41), (42)–(47), (49), (55)–(57), (60), (63), (64)–(66), (68), (91), Section 3, Section 4.2.4, Section 5.4.2 and Appendix A. All are accurate.
3. **Hand derivations.** I worked through the following by hand:
   - eq:fc-shape, fc-interpolation, fc-gradient, fc-implicit, fc-generic and fc-adjoint, including reflection and transpose;
   - eq:fc-flow;
   - eq:fc-face-flux, including the penalty reduction;
   - the cell-row shift difference;
   - eq:local-balance from eq:mixed-weak;
   - the μ identity;
   - the patch-test argument in the conservation appendix;
   - eq:cfl as a positive-coefficient condition;
   - the NSNI ordering claim;
   - the reproducing-condition sign;
   - the implicit-gradient sign;
   - the Schur-complement preconditioner algebra in `fc_darcy.precondition`;
   - the 2×2 Fourier-block inverses in `fc_darcy._box_symbols` and `periodic_flow.constant_inverse`.
4. **Line-by-line code reading.** I read `fcrkpm.py`, `fc_darcy.py`, `periodic_flow.py`, `spectral_pressure.py`, `nsni.py`, `cwf.py` and `krylov.py` against the equations.
5. **Targeted tests.** `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py`: 12 passed.
6. **Independent numerical checks** (my own script, uniform 8×8 lattice, a/h = 2, k = 1+3x², η = 4):
   - FC bounded operator versus `cwf.assemble`: relative difference 3.3e−16. Load difference 8.9e−15.
   - VC integration constraint Σ_I V_I G̃_IJ = t_J: error 5.6e−17.
   - The analytic NSNI derivative H against a central finite difference of U, at three points including near-boundary points: agreement to about 1e−8 against entries of order 1e2.
   - Implicit-gradient reproduction of an affine field: exact.
   - Asymmetry of H: |∂_yU^(x) − ∂_xU^(y)| ≈ 21 against entries of about 39.
   - Direct solve: μ = −1.1e−2. Augmented residual 6.9e−15. Flux-relative balance 2e−18.
   - Symmetry check behind D-01: with the VC correction the relative asymmetry is 1.4e−3. Without it, it is 9e−18 on the uniform lattice and 4e−17 on a perturbed cloud.
   - δ_J vanishes in the interior of the uniform lattice (1.6e−17) and is nonzero only near the boundary (up to 7.6e−2).
7. **Text against PDF and hand-typed numbers.** I confirmed with `pdftotext` on `paper/build/main.pdf` that the compiled text matches the sources for the D-01 and D-03 passages. A scan of Sections 2–5 and the appendices for hand-typed numbers found only algorithmic parameters (0.8, 10⁻¹², h⁴/12, batch size 64). It found no reported results.

MINOR REVISION
