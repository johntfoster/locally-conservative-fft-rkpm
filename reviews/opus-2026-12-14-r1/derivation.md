# Simulated peer review (AI): derivation and correctness

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman).
Reviewer focus: derivation and correctness (Sections 2-5 and the appendices), the fast-convolving derivation, and the code behind it.
This is a simulated AI peer review. It is not a journal acceptance.

## Snapshot verification

- `sha256(MANIFEST.json)` = `88bdf44967742a9cebc3adbbb6238cddf716318899be8b1e1b1fe4f66b7937d2`, which equals `SNAPSHOT_ID`.
- I re-hashed all 149 files listed in `MANIFEST.json` under `snapshot/source/`. There were 0 mismatches, 0 missing files and 0 unlisted files.
- I read only the snapshot (plus a scratch copy for running code). I opened no working-tree files and no other review reports.

## Summary

The fast-convolving (FC) derivation in `sections/fc_rkpm.tex` is correct. I checked each step, and the code matches it:

- the corrected-kernel shape function and moment matrix (eq:fc-shape);
- the direct gradient, including `grad b = -M^{-1}(grad M) b` and `grad M = chi (grad K_pq * V)` (eq:fc-gradient);
- the implicit gradient `beta^(i) = -M^{-1} d_i P(0)`, whose sign follows from P(-r) = D P(r) for odd monomials, and its derivative `H^(ij)` (eq:fc-implicit);
- the generic forward and adjoint forms. The adjoint uses the reflected kernel, implemented as the complex-conjugate transform (eq:fc-generic, eq:fc-adjoint);
- the VC split into G^T g plus delta_J (Delta * g)_J (eq:fc-flow);
- the stabilization adjoint applied to W = (h^4/12) k (H p);
- the face flux and penalty scaling (eq:fc-face-flux against eq:penalty-scaling with h_e = h);
- the cell balance, including the boundary reaction flux (eq:local-balance, eq:cwf-reaction-flux, eq:app-balance-derivation).

I assembled the bounded `FCDarcy.apply` matrix column by column on an 8x8 lattice with heterogeneous mobility and compared it with `rkpm.cwf.assemble`. They agree to 2.1e-16 relative, the loads to 4e-16, and the constraint matrices exactly. The periodic FC operator, the direct image-particle operator and the sparse assembly agree to 6e-18 and are symmetric. Cited Jafarzadeh-Hillman (JH) equation numbers are correct: (40), (41), (49), (42)-(47), (60), (63), (64)-(66), (68), (91), Sec. 3, Sec. 5.4.2 and App. A all say what the manuscript attributes to them. One minor exception is noted in D-O1.

Required changes, most serious first:

1. **NSNI stabilization contracts the wrong indices (D-01).** The NSNI stabilization in eq:nsni-volume, and in its implementation `rkpm/nsni.py`, weights the cell second moments by the component index of the implicit gradient, not by the direction of differentiation. This is not the Taylor-expansion (Hillman-Chen) form. It does not change the FC or lattice results. It does change the stabilization matrix on perturbed clouds by about 3% (Frobenius norm).
2. **GPU results contradict each other (D-02).** The manuscript contradicts itself about whether GPU results are reported.
3. **Attribution to JH is incomplete (D-03).** JH's statement that their method extends easily to NSNI and VC is left out.
4. **Notation clashes (D-04).** The manuscript uses `P` for both a preconditioner and its inverse, and `p` and `a` each for two different things.
5. **Undisclosed refinement detail (D-05).** The extended-precision refinement drives the flux-recomputed cell residual directly, and the manuscript does not say so.

## REQUIRED changes

**D-01. The NSNI stabilization weights moments by the component index, not the derivative direction.**
Locations: `paper/sections/nodal_integration.tex:104-110` (eq:nsni-volume) together with the definition at lines 85-86 ("Column i of H_IJ is the gradient of component i of U_J", so H[j,i] = d_j U^(i)); `rkpm/nsni.py:135-139` (`Ks += H[t][q].T @ diags(M[:, t] * tensor[:, q, r]) @ H[t][r]` with `H[t][q] = d_q U^(t)`).

The written term is tr(M_I H^T Lambda H) = sum_i M_i (grad U^(i)) . Lambda (grad U^(i)). Here M_i weights component i of the implicit gradient, and Lambda contracts the derivative indices.

The stated motivation (lines 67-71: "sampling the gradient only at the particle misses its variation inside the cell") leads to a different expression. Expand the gradient field in the cell as U(x) ~ U(x_I) + sum_j (x - x_I)_j d_j U. The second-order term of the integral of U_v . Lambda U_u over the cell is then sum_j M_j (d_j U_v) . Lambda (d_j U_u) = tr(M_I H Lambda H^T). This is also the Hillman-Chen (2016) structure, where M_x multiplies the x-derivative of the strain or gradient field and the constitutive tensor contracts its components.

The two forms are equal only if H is symmetric, or if M and Lambda are both isotropic. On the periodic and bounded lattices M = (h^4/12) I and Lambda = k I, so every FC result is unaffected. I checked that the periodic H is exactly symmetric. On perturbed clouds, H is not symmetric and M_x differs from M_y by up to 41%. On a 16x16 cloud with delta = 0.3 and a = 2.5h, the two stabilization matrices differ by 3.2% in the Frobenius norm and 4.3% in the largest entry. The stabilization itself is about 20% of the unstabilized matrix. The rotated-tensor cases are affected as well, through boundary rows where H is not symmetric.

Required action: either correct eq:nsni-volume and `nsni.py` to tr(M H Lambda H^T) and rerun the perturbed-cloud studies (patch, sensitivity and formulation comparison), or justify the transposed contraction explicitly and cite the HC2016 equation that uses it. The conservation results are unaffected, because the cell-indicator rows do not contain the stabilization. The unexplained boundary errors on perturbed clouds (conclusions.tex:22-30) are a further reason to settle this point first.

**D-02. The manuscript says GPU results are both reported and not reported.**
These passages say no GPU results are reported:
- `paper/sections/fc_appendix.tex:57-59`: "only CPU execution is reported here."
- `paper/sections/declarations.tex:9-11` and `paper/sections/reproduction_appendix.tex:63-66`: archived GPU measurements "of an earlier implementation (revision 1b1493a) ... are not reported in this paper."

These passages report GPU results:
- `results.tex:527-589` (sec:results-gpu, tab:hamilton-fc, tab:hamilton-impes);
- the abstract (`main.tex:78`);
- `conclusions.tex:49`.

Their numbers come from `validation/hardware/hamilton-fc-20261214/summary.json`. `emit_paper_macros.py:547-563` requires that record to match the *current* `rkpm/` and `validation/` hashes. So these are current-implementation measurements, and the statements above are stale.

There are two further problems:
- `validation/hardware/` is not part of the released snapshot (it is not in MANIFEST.json), so the GPU macros cannot be audited from the reviewed sources.
- The only retained failed record with an absolute balance gate is `validation/failed/hamilton_fc_smoke_absolute_balance_gate_2026-12-14.json`. That is the same-host GPU/CPU smoke run at n=24 with `passed: false`. Yet `results.tex:500-502` attributes "an earlier run of this study used an absolute bound of 10^{-12} ... that record is retained" to the CPU scaling study. It also types 10^{-12} by hand rather than taking it from the record.

Required action:
- Make fc_appendix, declarations and the reproduction appendix consistent with sec:results-gpu.
- Include the hardware record in the release.
- Attribute the failed smoke record to the study that produced it, and report it in sec:results-gpu.
- Emit the failed gate value from the artifact.

**D-03. The attribution to Jafarzadeh-Hillman leaves out that they anticipated this extension.**
Locations: `paper/sections/fc_rkpm.tex:21-23`, `paper/sections/introduction.tex:57-59`, and the docstring at `rkpm/fcrkpm.py:33-34`.

The manuscript says JH "left stabilized integration to future work." The full JH remark (end of Sec. 4.2.4, p. 14 of the local copy) says the convolutional form with stabilizers is left for future extension, "but the techniques here can easily be extended to purely node-based natural stabilization [11] and node-based corrections for accuracy [58]". JH's [11] is Hillman and Chen (2016), the NSNI used here. JH's [58] is Chen, Hillman and Rüter (2013), the VC framework. Because the present work implements exactly those two extensions, the attribution must quote or paraphrase the anticipation.

The manuscript should then state what is actually new relative to JH:
- the convolution form of the *direct* gradient, including grad M;
- the NSNI derivative including d_j beta;
- the support-indicator convolution for the VC correction;
- heterogeneous mobility applied between the forward and transposed transforms;
- the enriched face couplings;
- the bounded GMRES / fictitious-domain Schur preconditioner.

**D-04. Notation clashes in the FC and solver sections.**
- **`P`.** In eq:fc-relaxation (`fc_rkpm.tex:294-297`), `P^{-1}` is "the reference inverse", so P approximates A. In the bounded paragraph (`fc_rkpm.tex:313`) and `fc_appendix.tex:64`, `P` is "the box inverse" and appears in C P C^T, so P approximates A^{-1}. The same letter thus denotes opposite operators within one subsection. It also clashes with the bold monomial vector **P** and the selection matrix P_partial.
- **`p`.** In Sec. 5.4 (`fc_rkpm.tex:181`, eq:fc-flow, eq:fc-face-flux) and `fc_appendix.tex:170-180`, `p` is the vector of smooth pressure coefficients. The same section uses `p` as the basis index (K_p, b_p, A_p, s(s+1)/2 kernels K_pq) in the equations it reuses (eq:fc-generic, eq:fc-adjoint).
- **`a`.** `a` is the support radius (eq:nsni-support-indicator, Sec. 5.1) and also the gauge vector a = (V, 0) (`nodal_integration.tex:174-176`, eq:cwf-quotient, C = [T; a^T], `conservation_appendix.tex:26`).

Required action: rename the preconditioner (for example, P_box approximating A), and the basis index or the gauge vector, so that every symbol has one meaning.

**D-05. The refinement procedure is not disclosed, so the direct-solve balance is described as more independent than it is.**
Location: `paper/sections/nodal_integration.tex:204-212` ("Solution"); compare `rkpm/cwf.py:135-138`.

In each refinement sweep, the residual of the cell-indicator rows is replaced by the flux-recomputed balance (`residual[n:2*n] = -raw` with `raw` from `balance()`). The roundoff-level cell balances reported for direct solves (sec:results-conservation, conclusions.tex:10-13) are therefore the quantity the refinement explicitly drives to zero. They are not a by-product of solving with the assembled matrix.

This is legitimate, and the separately recorded assembled residual still ties the two together. But the "Solution" paragraph must state it, because the abstract and introduction (`main.tex:79`, `introduction.tex:79-80`) present the cell balances as an independent conservation check.

## OPTIONAL notes

- **D-O1.** `fc_rkpm.tex:55-57`: JH Eqs. (55)-(57) define the reflected kernel and use it in the internal force. They do not state that its DFT is the complex conjugate. That fact is a standard DFT identity for real kernels; cite it as such.
- **D-O2.** `fc_rkpm.tex:84-86`: you say keeping V_J is "the only difference from the cited form". On the uniform lattice, V_J = h^d chi_J is a constant factor that cancels between M^{-1} and Psi, so the shape functions coincide with JH's. Saying so strengthens the claim. The window also differs: radial cubic here, tensor-product B-spline with rectangular support in JH Eqs. (6)-(7).
- **D-O3.** `fc_rkpm.tex:182-184`: M_I = (h^4/12) I holds for d = 2 only, while Sec. 5.1 is written for general d and `FCLattice` supports d = 1 (where M_I = h^3/12). State the dimension.
- **D-O4.** `fc_rkpm.tex:227-230`: "these operations are shifts ... need no transform" follows directly after "the adjoint coupling ... is the transposed gradient of a face-averaged jump field". The transposed gradient does use transforms; it is folded into the existing grouped adjoint batch at no *additional* cost. Say this. Likewise, the abstract's statement that the enrichment couplings "are evaluated with FFTs" is only partly accurate.
- **D-O5.** `nodal_integration.tex:207-208`: "about 19 significant digits on the recorded platform" is a hand-typed, platform-dependent figure. Either state it structurally (x87 80-bit extended, 64-bit significand) or emit `np.finfo(np.longdouble)` from the recorded run. On platforms where `longdouble` is `double`, the stated benefit disappears silently.
- **D-O6.** eq:cwf-boundary: the code evaluates Lambda at the owner cell's value at each boundary quadrature point, in both CWF terms (`cwf.py:88`, `fc_darcy.py:140`). eq:cwf-reaction-flux writes Lambda_I, but eq:cwf-boundary writes only Lambda. Make them consistent.
- **D-O7.** transport.tex, eq:saturation-balance and eq:phase-flux: the upwind rule is given for interior faces only. For physical boundary segments with inflow (F^t_f < 0, as in the Buckley-Leverett benchmark), F^w_f needs a prescribed inflow saturation. State it.
- **D-O8.** eq:nsni-implicit: a short note that the minus sign and the replacement of P(0) by -d_i P(0) match JH Eq. (16) (H^{grad x} = [0, -1, 0, ...]) would close the loop with Sec. 5.3. That equivalence is correct.

## Checks executed

1. **Snapshot integrity.** I computed the SHA-256 of MANIFEST.json and compared it with SNAPSHOT_ID, re-hashed all 149 files, and checked for unlisted files.
2. **Primary source.** I extracted the JH PDF with `pdftotext -layout` and read Secs. 2-5 and Appendix A against every citation in fc_rkpm.tex, fc_appendix.tex and the code docstrings, including the remark on stabilization in Sec. 4.2.4 and references [11] and [58].
3. **Derivation by hand.**
   - Reproducing-condition sign of the implicit gradient.
   - grad b and d_j beta formulas.
   - Adjoint by kernel reflection.
   - VC identity sum_I V_I G~_IJ = t_J.
   - SIPG signs of eq:mixed-weak and the cell-indicator reduction to eq:local-balance and eq:app-balance-derivation, including the P_partial^T lambda transfer and the zero mean-multiplier contribution.
   - Penalty scaling on square cells, with h_e = h.
   - Periodic symmetry argument.
   - Schur-complement preconditioner algebra.
   - Box-padding sufficiency, (floor(a/h)+1) h > a.
   - Transform counts.
   - NSNI Taylor expansion (D-01).
4. **Code reading.** `rkpm/fcrkpm.py`, `fc_darcy.py`, `periodic_flow.py`, `spectral_pressure.py`, `nsni.py`, `cwf.py`, plus parts of `kernel.py`, `domains.py` and `emit_paper_macros.py`.
5. **Tests.** I ran `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py` in a scratch copy: 12 passed.
6. **Bounded operator equivalence (my own script).** On an 8x8 lattice, a = 2.5h, k = exp(sin 2 pi x cos 2 pi y), eta = 4, I compared FCDarcy and cwf.assemble:
   - matrix difference 2.1e-16 relative;
   - load difference 4.1e-16;
   - constraint matrix T identical;
   - after a dense solve of the augmented system: cell balance 4.5e-14 relative and mu = 1.2e-5 (nonzero, as the manuscript states).
7. **Periodic operator (my own script).** On an 8x8 lattice with random log-normal k: the FC, direct image-particle and sparse-assembly matrices agree to 5.6e-18 and are symmetric. The periodic H is exactly symmetric.
8. **NSNI contraction ordering (my own script).** On a perturbed 16x16 cloud (delta = 0.3, a = 2.5h), the implemented and Taylor-form stabilization matrices differ by 3.2% (Frobenius) and 4.3% (largest entry). M anisotropy is up to 41%. On the uniform 16x16 cloud the difference is 0.
9. **Manuscript cross-checks.** The rendered PDF text has no unresolved references. I grepped the paper for GPU and "not reported" statements and compared them with the emitter and the `validation/failed/` contents.

MAJOR REVISION
