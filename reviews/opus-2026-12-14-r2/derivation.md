# Simulated peer review (round 2): derivation and correctness

This is a simulated AI peer review. It is not a journal acceptance.

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman).
Emphasis: derivation and correctness (Sections 2-5 and the appendices).
Report-ID prefix: D.

## Snapshot verification

- `sha256(MANIFEST.json)` = `171a7e28fb068137e8035751ea89a2ccc795a8c1a56518be4a1bdb889a9495f9`, which equals `SNAPSHOT_ID`.
- I re-hashed all 160 files listed in `MANIFEST.json` under `snapshot/source/`. None is missing and none has a mismatch. No file under `source/` is unlisted.
- I read only the snapshot. Python checks ran on a copy in a scratch directory.

## Summary

The fast-convolving derivation in `fc_rkpm.tex` is correct, and the implementation matches it. I checked these items step by step against the paper and the code:

- the corrected-kernel shape function and the moment matrix (`eq:fc-shape`);
- the gradient of the moment correction, `∇b = −M⁻¹(∇M)b`, and the matching identity for `β^(i)`;
- the implicit gradient and the NSNI derivative (`eq:fc-implicit`), including the sign `β^(i) = −M⁻¹∂_iP(0)`;
- the transposed operator with reflected kernels (`eq:fc-adjoint`), including the identity for the reflected derivative kernel `(∂_jK)(−r) = −∂_j K̄(r)`;
- the split of the volume flow into a transposed gradient plus the support-indicator convolution (`eq:fc-flow`). This is valid because Δ is even;
- the NSNI trace and its weight `h⁴/12`;
- the face flux, the penalty `τ = η(k_I+k_J)/(2h)` and the cell balance `Σ_j(F_{I,j} − F_{I−e_j,j})`;
- the boundary reaction flux and its sign. The `+T^Tλ` term in the cell rows equals `+λ_ℓ`, which is spread over the group with weights `|f|/L_ℓ`.

`rkpm/fcrkpm.py`, `rkpm/fc_darcy.py`, `rkpm/periodic_flow.py`, `rkpm/spectral_pressure.py`, `rkpm/nsni.py` and `rkpm/cwf.py` implement these formulas term by term, with the same index and sign conventions. The citations to Jafarzadeh & Hillman (arXiv:2403.19854) are accurate. I checked Eqs. (40), (41), (42)-(47), (49), (55)-(57), (60), (63), (64)-(66), (68), (91), Sections 3, 4.2.4 and 5.4.2, and Appendix A. The paper separates correctly what that work did (DNI Poisson, implicit gradients, interpolation, load) from what is new here (direct gradients, VC correction, NSNI, enrichment, bounded CWF-II).

The defects are not in the algebra. They are in four places:

1. Statements about which terms cannot be convolutions, and why (D-01, D-02).
2. An incorrect explanatory sentence about the ordering of the stabilization indices (D-03).
3. A notation clash on bold `M` (D-04).
4. An understated cost for the constraint and Schur-complement handling (D-05).

There are also two smaller issues: hand-typed numbers in the conclusions (D-06), and an abstract and introduction claim about the enrichment couplings that the paper itself contradicts (D-07).

## REQUIRED changes

**D-01. Off-lattice boundary terms: the "cannot be convolutions" claim is too strong for this geometry.**
`paper/sections/fc_rkpm.tex:239-254`; `paper/sections/conclusions.tex:39` ("Three parts remain direct by necessity").

- **What the paper says.** The Gauss points `x^f` and the side midpoints are not lattice nodes, so the offsets `x^f − x_J` "are not lattice offsets" and `M(x^f)` "is not a lattice convolution".
- **Why that is wrong here.** On the unit square with cell-centred particles and uniform edge subdivisions, every family of boundary points (one side, one subdivision, one Gauss fraction) is a fixed translate of a row of lattice nodes. For example, on the left side, `x^f − x_J = h(−i, k−j) + δ` with a constant offset `δ = (−h/2, (f_g − ½)h)`. So each of the following is a discrete convolution with a shifted kernel `K^δ(r) = K(r+δ)`:
  - `M(x^f) = (K^δ_{αγ} ⊛ V)`;
  - `Ψ_J(x^f)`;
  - `∇Ψ_J(x^f)`;
  - the boundary target `t_J`.

  The midpoint constraints are the same case with one offset per side. The cited Appendix A of Jafarzadeh & Hillman treats only quadrature points that are lattice nodes, but it does not show that other points are impossible.
- **Requested fix.** Present direct evaluation as a choice justified by cost (`O(n^{d−1})` points). State that on general or curved boundaries the points do not form translated lattices, which is where the convolution form genuinely fails. Remove "by necessity" and "cannot" for the square.

**D-02. Irregular particles: the reason given is not the actual obstruction.**
`paper/sections/fc_rkpm.tex:261-266`.

- **What the paper says.** "On a perturbed cloud, `Ψ_J(x_I)` does not depend on `x_I − x_J` alone."
- **Why that is not the reason.** This is also true on the lattice near the boundary, where `b(x_I)` varies, and the paper's own method handles that case. The corrected-kernel factorization `Ψ_J(x_I) = V_J Σ_α b_α(x_I) K_α(x_I − x_J)` holds on any cloud. What fails on an irregular cloud is that the offsets `x_I − x_J` do not lie on a uniform lattice. The sums are then non-equispaced, so the uniform discrete convolution theorem (JH Eqs. (35)-(37)) does not apply. JH Section 3 itself notes that non-uniform FFTs could in principle address this.
- **Requested fix.** State the reason correctly. Optionally, mention the non-uniform FFT route as untested.

**D-03. Incorrect statement about when the two stabilization index orderings differ.**
`paper/sections/nodal_integration.tex:111`: "For exact derivatives the two index orderings coincide; for implicit gradients they differ on non-square cells."

- **The two orderings.** One is `Σ_i M_ii ∇U^(i)·Λ∇U^(i)`, which is used. The other is `Σ_i M_ii Σ_{qr} ∂_iU^(q) Λ_qr ∂_iU^(r)`.
- **Why the statement is wrong.** They also differ on square cells whenever `H` is nonsymmetric and `Λ` is anisotropic.
- **What I measured.** On the bounded 10×10 lattice (a/h = 2), `∂_2U^(1)` and `∂_1U^(2)` differ by 51% of the largest entry in rows next to the boundary. In interior rows they agree to 2e-15. With `Λ = [[2, 0.7], [0.7, 1]]` and equal square-cell moments, the two stabilization matrices differ by 5.4% of the largest entry.
- **Why it matters.** The paper's tensor-mobility cases use square cells, so the sentence misleads exactly where it applies.
- **Requested fix.** Correct the condition: the orderings differ wherever `H_IJ` is nonsymmetric (boundary rows and irregular clouds) and either the cell moments are unequal or Λ is anisotropic.

**D-04. Notation clash on bold `M`.**
`\Mmat` (the s×s RK moment matrix, `eq:moment`, `eq:fc-shape`, `eq:fc-gradient`) and `\mbf M_I` (the d×d diagonal cell second moments, `eq:nsni-moments`, `eq:nsni-volume`, `fc_rkpm.tex:180,196`) both render as `\mathbf{M}` (`defs.tex`).

- In Section 5 both appear evaluated at node I within a few lines: `M_{αγ}(x_I)` and "`M_I = (h⁴/12)I`".
- `M` is also the number of support neighbours (`fc_rkpm.tex:321`, `M_Γ` at line 252, and column `M` of `tab:fft-timing`).

A referee would require distinct symbols, for example `\mbf J_I` or `\boldsymbol\mu_I` for the cell moments and `N_s` for the neighbour count.

**D-05. The cost of the multipliers and the Schur complement is understated.**
`paper/sections/fc_rkpm.tex:256-259` ("They enter the solver as sparse rows and columns"), `:308-309`, `:313-319` ("The cost is `O(N_T log N_T)`"), and `paper/sections/conclusions.tex:39` ("The first two grow ... like `n^{d−1}`").

- **The actual scaling.** The bounded preconditioner forms the dense complement `CP⁻¹C^T` from one box solve per constraint row. That is `O(n^{d−1})` solves, each costing `O(N_T log N_T)`. It is then factored densely, at `O(n^{3(d−1)})` work and `O(n^{2(d−1)})` storage.
- **The recorded data.** `validation/fc_darcy_convergence.csv` shows `fc_preconditioner_seconds` = 0.011, 0.040, 0.243, 1.417 and 10.05 for n = 16, 32, 64, 128 and 256. That is about ×7 per doubling of n, against ×4 for N. At n = 256 this setup exceeds the GMRES solve (6.95 s).
- **Scope of the problem.** The total is disclosed in the setup column of `tab:fc-darcy`. The derivation and conclusions text, however, implies that only the number of multipliers grows like `n^{d−1}` and that the per-application cost is the whole story.
- **Requested fix.** State the setup complexity of the Schur complement. Note that it is superlinear in N and dominates at the largest tested lattice.

**D-06. Hand-typed result numbers in the conclusions.**
`paper/sections/conclusions.tex:42`: "in all but one of the tested cases, up to `a/h=8`".

The count (1 of 18) and the largest tested support (8) are results recorded in `validation/` and emitted as `\FCTimingFasterCount`, `\FCTimingCaseCount` and `\FCTimingFasterCases`. Under the repository rule, they must come from generated macros. The largest support also needs a macro.

**D-07. The abstract and introduction say the enrichment couplings are evaluated with FFTs; Section 5 says they need no transform.**
`main.tex:73-74` says the enrichment couplings "are evaluated with FFTs". The introduction (`introduction.tex:58-62`) calls the couplings "volume terms" that receive the convolution form. `fc_rkpm.tex:224-226` says the face terms "are shifts by one lattice spacing; they cost `O(N)` and need no transform".

Only the adjoint coupling's smooth-test side passes through the transposed-gradient transform. The jump, average and penalty terms are face terms, not volume terms. Make the claims consistent with Section 5.

## OPTIONAL notes

- **D-O1.** `fc_rkpm.tex:52-55`: the citation [Eqs. (55)-(57)] is attached to "whose transform is the complex conjugate `F[f]`". Jafarzadeh & Hillman define the reflection (55) and transform the reflected array directly (Eqs. (78), (86)). They do not state the conjugate identity. The identity is standard for real kernels; move the citation so it covers only the reflection.
- **D-O2.** `fc_rkpm.tex:133` defines `H^(ij) = ∂_jU^(i)`. Under the matrix convention of `nodal_integration.tex:31,86` (column i of `H_IJ` is `∇U^(i)`), this is `(H_IJ)_{ji}`. State this explicitly to avoid a silent transpose. The code (`evaluate`: `[t, r] = d_r U^(t)`) follows `H^(ij)`.
- **D-O3.** Further symbol reuse:
  - `λ`: the reaction multipliers and the phase mobilities `λ_w`, `λ_o`;
  - `q`: the source density, and also the generic quantity in `eq:jump-average`;
  - `g`: the weighted flux field `g_I`, the boundary data `g_∂` and the generic adjoint field in `eq:fc-adjoint`;
  - `N`: the particle count, and also the box points per direction (`fc_appendix.tex:13`, "[−N/2, N/2)");
  - `η`: never stated to be a dimensionless penalty coefficient.
- **D-O4.** `nodal_integration.tex:181` reports `|μ|` up to 5107.6 (macro) with no scale. Report it relative to `‖b_*‖` or to the flux scale so the reader can judge its size.
- **D-O5.** `fc_rkpm.tex:125-127` justifies the direct-gradient convolution only by "our test-gradient correction and interface fluxes". The main reason is that the VC-NSNI volume flow itself uses `G` on both the trial and test sides.
- **D-O6.** `fc_rkpm.tex:42-43` and `fc_appendix.tex:6`: with cell-centred particles, a padding of `⌊a/h⌋` spacings already gives a gap of `(⌊a/h⌋+1)h > a`. The `+1` is conservative, which is fine. JH Eqs. (64)-(66) were stated for a tensor-product B-spline with nodes on the boundary. It would help to note that the rule carries over to the radial window used here.
- **D-O7.** I could not verify the equation numbers cited from Hillman & Chen (2016) (Eq. (32), ordering of the NSNI expansion) and Hillman & Lin (2021) (Eqs. 37/39/49 in the code docstrings), because the snapshot contains no local copies. The implemented `tr(M Hᵀ Λ H)` matches the paper's description of that ordering.
- **D-O8.** `conclusions.tex:42`, "the transform cost does not depend on support size": the box padding, and so `N_T`, grows with `a/h`. The statement is approximately true. "Depends only weakly, through the padding" would be exact.

## Checks actually executed

1. **Snapshot integrity.** I recomputed the SHA-256 of `MANIFEST.json` against `SNAPSHOT_ID`, re-hashed all 160 listed files, and scanned for unlisted files. Result: no mismatches.
2. **Primary source.** I ran `pdftotext -layout` on `references/jafarzadeh2024/jafarzadeh2024fastconvolving.pdf`. I read Sections 2.1, 3 (remark on non-uniform data), 4.1-4.2.4 (Eqs. 40-63 and the remarks), 5.1-5.3 (Eqs. 64-92), 5.4.2-5.4.3 and Appendix A (A.1-A.5). I compared every citation in `fc_rkpm.tex`, `fc_appendix.tex` and `introduction.tex`, and in the docstrings of `fcrkpm.py`, `fc_darcy.py` and `periodic_flow.py`.
3. **Hand derivations.** I re-derived:
   - `eq:fc-shape`, `eq:fc-interpolation`, `eq:fc-gradient` and `eq:fc-implicit`, including the sign of `β` from the implicit-gradient reproducing conditions;
   - `eq:fc-adjoint`, including the reflected-derivative identity;
   - `eq:fc-flow`, using the evenness of Δ;
   - `eq:fc-face-flux` from `eq:mixed-weak` and `eq:penalty-scaling` (`h_e = h`);
   - the cell-indicator equation (`eq:app-balance-derivation`) from `eq:mixed-weak` and `eq:cwf-quotient`, including the signs of the boundary and reaction terms;
   - the symmetry of the NSNI trace (`tr(M Aᵀ Λ B) = tr(M Bᵀ Λ A)`);
   - the CFL bound from the monotonicity of the upwind update;
   - the block Schur preconditioner algebra in `fc_darcy.precondition`.
4. **Code read line by line.** `fcrkpm.py`, `fc_darcy.py`, `periodic_flow.py`, `spectral_pressure.py`, `nsni.py`, `cwf.py` and `krylov.py`. I confirmed that the GMRES stop uses a recomputed true residual, that the periodic preconditioner uses the arithmetic mean and the bounded one the geometric mean, and that `ω = 0.8 k̄ / max k`.
5. **Tests.** `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py` (with `OPENBLAS_NUM_THREADS=1`): 12 passed.
6. **My own numerical checks** (scratch scripts):
   - Central finite differences of the direct implicit gradient `U` against the analytic `H`, all rows of the bounded 9×9 lattice including boundary rows: relative error 2.9e-10.
   - Dot-product test of `FCLattice.adjoint` against `evaluate` (value, gradient and Hessian together) on the bounded box: relative difference 2.4e-15.
   - Cell second moments against `h⁴/12`: relative error 2.5e-15.
   - Affine reproduction on the truncated supports: value 3.6e-15, direct gradient 9.9e-14, implicit gradient 4.3e-14, `max|H|` 1.8e-12.
   - Asymmetry of the bounded FC operator: relative 1.3e-3, nonzero as the paper states.
   - Asymmetry of `H` in boundary rows (0.51) and in interior rows (2e-15). Effect of the index ordering with anisotropic Λ on square cells: 5.4% (basis for D-03).
7. **Data inspection.** I inspected `validation/fc_darcy_convergence.csv` for the scaling of the preconditioner and setup (basis for D-05), and `generated/results_macros.tex` together with `emit_paper_macros.py` for the macro provenance of the numbers in D-06.

MINOR REVISION
