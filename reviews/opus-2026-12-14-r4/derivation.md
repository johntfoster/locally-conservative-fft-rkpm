# Simulated peer review (round 4): derivation and correctness

This is a simulated AI peer review. It is not a journal acceptance decision.

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman)
Emphasis: the derivations in Sections 2-5 and the appendices, with the fast-convolving derivation checked against Jafarzadeh & Hillman (arXiv:2403.19854) and against the implementation.
Report-ID prefix: D

## Snapshot verification

- `sha256(MANIFEST.json)` = `8634fb24842e46a6755b99ac0dbbc2c4d366f377ac56d6322c8e5b2260ff412f`, which equals `SNAPSHOT_ID`.
- I re-hashed all 161 files listed in `MANIFEST.json` under `snapshot/source/`. There were 0 mismatches and 0 missing files. No file under `source/` is missing from the manifest.
- Manifest metadata: `parent_commit` fc61b0a724667623278f35ed3fcaf5bb4fb4d87e, `round` opus-r4.
- I read only the snapshot, and ran code only in a scratch copy.

## Summary

The mathematics holds up. I followed each step of the enriched formulation, VC-NSNI, CWF-II, the cell balance and the fast-convolving (FC) derivation, and checked them by hand and against the code. None of the following has an error:

- **Moment-matrix derivatives.** ∇b = −M⁻¹(∇M)b and ∂_jβ⁽ⁱ⁾ = −M⁻¹(∂_jM)β⁽ⁱ⁾ are correct.
- **Implicit gradient.** The sign of the implicit gradient (eq:nsni-implicit) is correct: U reproduces affine gradients to about 1e-15.
- **Reflected kernels.** The reflected-kernel identity is correct, including the derivative reflection in eq:fc-adjoint, and so is the conjugate-transform implementation.
- **NSNI stabilization.** The trace ordering tr(Z Hᵀ Λ H), with Z_ii weighting component i of U, matches `rkpm/nsni.py` and the FC code. The claim that the two orderings coincide for exact derivatives and differ otherwise is correct.
- **VC correction.** After the correction, Σ_I V_I G̃_IJ = t_J holds to 6e-17. Without it, the mismatch is 9e-3.
- **Enrichment couplings and the cell balance.** The face flux, the adjoint jump coupling (k·Bᵀ of the jump), the penalty τ = η(k_I+k_J)/(2h), the CWF-II blocks (cc, co, oc), the reaction flux and the cell-indicator equation all have correct signs. In code, the cell rows equal the flux-recomputed residual.
- **Mean multiplier.** The explanation of why μ ≠ 0 is right. Numerically, A(1,−1) = 1e-14, while Aᵀ(1,−1) = 1e-2 because of the VC correction.
- **Symmetry claims.** Without VC the bounded operator is symmetric to 3e-17, and with VC it is nonsymmetric (8e-4 relative). The periodic operator is symmetric.
- **Box padding and preconditioner.** The padding ⌊a/h⌋+1 prevents wraparound. The periodic 2×2 Fourier blocks and the Schur-complement preconditioner are derived and coded consistently.
- **Bound on f_w′.** The bound (m+1)²/(2m) on f_w′ in the transport appendix is a valid upper bound.

**Attribution to Jafarzadeh & Hillman.** I checked every equation and section number cited. All of them point to the stated content:

- Eq. (40) gives χ.
- Eqs. (41) and (49) give the shape function and moment matrix.
- Eqs. (42)–(47) give the implicit gradient with H^∇x = [0, −1, 0]ᵀ.
- Eqs. (55)–(57) give the reflected kernel.
- Eq. (60) gives the load, Eq. (63) the interpolation, and Eq. (91) the kernel-grouped transposed sum.
- Eqs. (64)–(66) give the box extension, and Eq. (68) the kernel adjustment.
- The "future work" remark on stabilization and node-based corrections is in §4.2.4; their ref. [58] is Chen, Hillman & Rüter (2013).
- §5.4.2 allows the direct boundary sums, Appendix A gives boundary convolutions at lattice nodes, and §3 says NUFFT is not explored.

The division between what JH did and what is new here is accurate. JH convolve interpolation, implicit gradients and the DNI Poisson operator. This paper adds:

- the convolution form of the direct gradient;
- the support-wise VC correction;
- the NSNI derivative, including the derivative of the moment correction;
- the enrichment couplings.

The only remaining defects are notation and clarity issues in the derivation sections. Because the paper itself argues that index order matters, they are worth fixing.

## Required changes

**D-01: Two symbols are used without definition.**
Locations: `paper/sections/nodal_integration.tex:128` (eq:penalty-scaling), `nodal_integration.tex:213,236` (eq:local-balance, eq:residual), `transport.tex:13`, `conservation_appendix.tex:14`.

- The penalty coefficient η first appears in τ_e = η n·⟨Λ⟩n/h_e, but the text never says that η is a dimensionless, user-chosen interior-penalty coefficient. Its role only becomes clear from the results and setup appendix (η ∈ {…}, `\SetupEta`).
- The neighbor set 𝒩(I) is never defined. It should say "the cells that share an interior face with cell I". It appears in the central balance (eq:local-balance), in the residual and in the saturation balance.

Both symbols carry the conservation argument, so each should be defined where it first appears.

**D-02: The index order of H^{(ij)} in §5 is the transpose of the matrix convention in §3.**
Locations: `paper/sections/fc_rkpm.tex:133` (eq:fc-implicit) and `:196`, against `nodal_integration.tex:82-83,108`.

- In §3, "Column i of H_IJ is the gradient of component i of U_J". The (j,i) entry of the matrix H_IJ is therefore ∂_j U^{(i)}.
- §5 defines H^{(ij)}_IJ = ∂_j U^{(i)}_J. A reader will take H^{(ij)} as the (i,j) entry of H_IJ, which is the transpose.
- The code (`rkpm/fcrkpm.py:206`, `hessian[t, r] = d_r U^(t)`, and `nsni.py:139`) follows the §3 matrix convention and is correct.
- The numerical results are unaffected, because §5 uses isotropic Z = (h⁴/12)I and scalar k.

The problem is that §3 explicitly warns that the two index orderings give different operators for anisotropic moments or mobility, and that the source's ordering is used. A superscript that silently reverses the matrix indices invites exactly the error that paragraph warns against. Either state "H^{(ij)} = (H_IJ)_{ji}", or rename it, for example H^{(i)}_{IJ,j}.

## Optional notes

**D-O1.** At `fc_rkpm.tex:226-228`, the cell-balance row is described as "Σ_j(F_{I,j} − F_{I−e_j,j}) plus its boundary reaction flux". The boundary term is the full F^D_f of eq:cwf-reaction-flux, which also contains the CWF-II Darcy part −|f| n·Λ∇p^RK. In code, that part enters through `boundary_oc` and `boundary_fluxes`. Suggested wording: "plus its boundary flux F^D_f (Darcy part and reaction)".

**D-O2.** At `fc_rkpm.tex:81-83`, the note on the factor V_J says "the cited form … uses uniform weights". JH Eqs. (41), (48) and (49) use the unit weight χ_J, with no V_J in either the shape function or M. Since V_J = h^dχ_J here, the two shape functions are identical. "Unit weights (χ_J)" would be more precise.

**D-O3.** At `fc_rkpm.tex:189` (eq:fc-flow), the transposed support sum Σ_I Δ_IJ g_I is written as (Δ∗g)_J. This is correct only because Δ is even (Δ̄ = Δ). The paper's convolution is defined in eq:fc-convolution as Σ_J f(x_I − x_J) g_J, so a short clause stating this would help.

**D-O4.** At `fc_rkpm.tex:278-280`, the periodic-symmetry argument says the gradient columns sum to zero. The reason is worth one clause. With χ ≡ 1 on a symmetric lattice, the uniform correction has b = (1/M₁₁, 0, 0), so ∇Ψ is odd and its lattice sum vanishes.

**D-O5.** At `fc_rkpm.tex:160-161`, "the interpolant, both gradients, the implicit gradient and all NSNI derivatives" names the implicit gradient twice if "both gradients" means direct and implicit. If it means both components, say so.

**D-O6.** At `nodal_integration.tex:108`, the ordering argument cites Hillman & Chen (2016), Eq. (32). That source is not in the snapshot, so I could not verify it. The implementation docstring (`rkpm/nsni.py:3`) cites Eqs. 27–30, 37–39, 47–49 and Appendix C.1–C.2 instead. Please confirm the equation number and keep the two consistent.

**D-O7.** Several symbols are overloaded. None is wrong, but each costs the reader some effort:

- ℓ is both the load functional (ℓ_h, ℓ_∂) and the constraint-group index.
- g is the boundary data g_∂, the weighted flux field in eq:fc-flow, and the generic field in eq:fc-adjoint.
- e is a face, a lattice unit vector e_j, and the gauge vector e_V.
- V_h is the approximation space, while V_I and V are volumes.
- C is the constraint matrix, while 𝒞 is the RK correction.
- P^{−1} is the preconditioner, while P_∂ and **P** are the trace selector and the monomials.

**D-O8.** In the code documentation only: the `rkpm/domains.py` docstring describes `face_*` as "boundary quadrature points". They actually include both sides of every interior Voronoi edge, which `cell_second_moments` needs. The behavior is correct; only the docstring is misleading.

**D-O9.** The bounded FC/direct equivalence is recorded for a/h ∈ {2.0, 2.5}. In my run it held to about 1e-15 at a/h = 3.0 as well. At a/h = 1.5, which the paper does not use, the operator agreed only to 6e-11 and the load to 3e-9, presumably because moment matrices near the corners are poorly conditioned. If smaller supports are ever reported, state this limit.

## Checks executed

1. Snapshot integrity: SHA-256 of `MANIFEST.json` against `SNAPSHOT_ID`, all 161 file hashes recomputed, and a search for unlisted files.
2. `pdftotext -layout` of the JH reference. I checked every cited equation and section number (40, 41, 42–47, 49, 55–57, 60, 63, 64–66, 68, 91, §3, §4.2.4, §5.4.2, Appendix A) and the content of their ref. [58].
3. Line-by-line reading of `enriched_formulation.tex`, `nodal_integration.tex`, `transport.tex`, `fc_rkpm.tex`, `conservation_appendix.tex` and `fc_appendix.tex`. I re-derived by hand:
   - the cell-indicator equation and its signs;
   - the implicit-gradient sign and its affine reproduction;
   - the NSNI index ordering;
   - the adjoint and reflection identities;
   - the transform counts;
   - the periodic 2×2 block inverse;
   - the Schur preconditioner algebra;
   - the CFL monotonicity bound.
4. Code audit of `rkpm/fcrkpm.py`, `fc_darcy.py`, `periodic_flow.py`, `spectral_pressure.py`, `nsni.py`, `cwf.py`, `kernel.py`, `krylov.py` and the relevant parts of `domains.py` against the equations.
5. `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py` in a scratch copy, with `OPENBLAS_NUM_THREADS=1`: 12 passed in 2.5 s.
6. My own script (scratch copy), with these results:
   - Central-difference check of H = ∇U and G = ∇Ψ at boundary-adjacent points, where M varies: relative errors 1.5e-9 and 2.6e-10.
   - Affine reproduction of U: 4e-15.
   - VC identity Σ V G̃ = t: 6e-17, against 9e-3 uncorrected.
   - Symmetry of K_stab: 1e-17.
   - FC GMRES solve on n = 8, a/h = 2.5, with variable mobility: cell balance 1.1e-12 relative, global balance (eq:global-balance) 3e-13, μ = 4.3e-3 ≠ 0.
   - Dense bounded operator: nonsymmetric with VC (8e-4), symmetric without it (3e-17). A(1,−1) ≈ 1e-14, Aᵀ(1,−1) ≈ 1e-2.
7. FC against direct sparse assembly of the bounded enriched operator, load and constraint matrix: about 1e-15 at (n, a/h) = (9, 2.5) and (11, 3.0); about 6e-11 for the operator and 3e-9 for the load at (7, 1.5).
8. Numerical check that (m+1)²/(2m) bounds max f_w′ for the quadratic mobilities, for m from 0.1 to 50.
9. Search of Sections 2-5 and the appendices for hand-typed numbers. The only literals are method parameters that match the code: h⁴/12, 0.8, 10⁻¹², two-point Gauss and the batch size 64. Every reported result there uses a generated macro.

MINOR REVISION
