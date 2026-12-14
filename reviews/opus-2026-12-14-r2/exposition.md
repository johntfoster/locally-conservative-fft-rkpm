# Simulated peer review (round opus-r2): exposition, notation and claims

This is a simulated AI peer review, not journal acceptance.

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman).
Reviewer emphasis: exposition, notation and claims. Report-ID prefix: X.

## Snapshot verification

- `SNAPSHOT_ID` = `171a7e28fb068137e8035751ea89a2ccc795a8c1a56518be4a1bdb889a9495f9`; `sha256(MANIFEST.json)` equals it.
- MANIFEST: round `opus-r2`, parent commit `3adc0614949e0454c8d100ea8d42e19cbb4a6887`, 160 files.
- Each of the 160 listed files was re-hashed under `snapshot/source/`. There were 0 mismatches, 0 missing files and 0 unlisted files.
- Only the snapshot was read. The compiled PDF has 33 pages.

## Summary

The paper follows a clear path from problem to method to evidence. The introduction states the physical problem before any formalism: transport needs fluxes that balance in every control volume. The enriched construction is motivated well, and most sections say what they are for before they say how it is done. Negative results are not hidden. Examples are the failed SCNI gate, the non-monotone perturbed-cloud error of the enriched method, the failed earlier normalizations and the failed earlier tolerances, and the fact that a single sparse product is faster than a single FFT product. All of these are reported, mostly in the right places. The prose is mostly direct and precise.

Several claims still say more than the evidence or the code supports, or contradict other text in the paper:

- **Conservation "to roundoff".** The abstract and conclusions present the roundoff-level balance of the direct solves as independent evidence. Section 3.2 admits that this balance is the quantity the extended-precision refinement drives to zero.
- **The baseline.** The comparison baseline is in fact an enriched (cell-corrected) SCNI formulation with Nitsche enforcement of the total pressure. The paper never says so. It then states twice that a Nitsche-type enforcement of the total pressure is untested, although its own baseline is one.
- **Speedups.** Solve-time advantages are attributed to the convolution form, but much of them comes from choosing a Krylov solve with an FFT preconditioner over sparse LU. No assembled-matrix Krylov baseline isolates the convolution's contribution.
- **Smaller defects.** There are a few text–table mismatches, one unsupported causal statement about CPU timings, an overloaded symbol M, a clipped figure, and contradictory statements about availability and authorship in the back matter.

None of these needs new theory, and most need only rewording. Together they amount to a minor revision with several required items.

## REQUIRED changes

**X-01: The roundoff-level conservation claim is not independent evidence, but it is presented as if it were.**
Locations: `main.tex:79–81` (abstract: "independently recomputed cell balances … Conservation holds to roundoff in every direct solve"), `sections/introduction.tex:76` ("Independently recomputed cell balances check conservation") and `sections/conclusions.tex:10` ("they hold to roundoff (… 4.53×10⁻¹⁶) in every direct solve").
- Section 3.2 ("Solution", `sections/nodal_integration.tex:~204`) says the refinement evaluates the cell-balance rows "from the recomputed face and reaction fluxes, so the refinement drives exactly the balance residual (25) toward zero … not an independent check of an unrefined solve."
- Without that refinement, plain double precision reached flux-relative residuals of 4.79×10⁻⁹ in the tensor cases.
- Several reported balances are below double-precision unit roundoff: 9.74×10⁻¹⁸ in §6.6, and the trace error of 1.30×10⁻¹⁸ in Table 1. This is a sign of the targeted extended-precision accumulation, not of an independent recomputation.

The abstract and conclusions must say that the roundoff level comes from extended-precision residual correction targeted at the balance rows. They should also give the level reached by a plain double-precision factorization. Otherwise, drop "independently" and "to roundoff" there. The algebraic statement, that conservation holds to the accuracy of the linear solve, is the defensible claim.

**X-02: The SCNI–Nitsche baseline is not defined, and the paper contradicts itself about Nitsche-type total-pressure enforcement.**
- The baseline is introduced in one sentence (`sections/nodal_integration.tex:29–38`) as "a stabilized conforming nodal integration (SCNI) operator, with Nitsche boundary enforcement and an interior penalty."
- The implementation (`rkpm/eg.py` docstring and lines 169–293) is the same enriched space V_h^RK + V_h^P0 with SCNI gradients, interior couplings and penalty. Its Nitsche terms "also couple the constant modes at the boundary", and its conservative boundary fluxes are recomputed for the cell balances. Table 1 accordingly reports a balance for it (4.36×10⁻¹²).
- The paper nevertheless states:
  - "A Nitsche or strong enforcement of the total pressure would need its own consistency and conservation analysis" (`nodal_integration.tex:198`);
  - "candidate remedies, such as a total-pressure treatment of Nitsche type … have not been tested here" (`conclusions.tex:28`).

A reader cannot tell that the baseline is itself locally conservative, or that the comparison isolates the volume integration and boundary treatment rather than conservation. The reader also cannot see that a Nitsche total-pressure enforcement was in fact tested: on the same perturbed clouds it converges steadily (Table 2, Fig. 1). The following changes are required:
- define the baseline space, bilinear form and boundary flux, at least briefly;
- state that it is enriched and conservative;
- correct or qualify the two sentences above. For example, say that Nitsche enforcement combined with VC–NSNI was not tested.

This matters for the main open question of the paper, the boundary errors on perturbed clouds. The paper's own data already contain a Nitsche-type enriched method that does not show them.

**X-03: Solve-time advantages are attributed to the convolution form without the baseline that would isolate it.**
Locations: abstract (`main.tex:78`: "its advantage comes from avoiding assembly and factorization"), §6.6 (`results.tex:286`), §6.8–6.9 and `conclusions.tex:42–44` ("The convolution form gains by avoiding assembly and factorization altogether").
- Avoiding factorization is a property of the Krylov solver and the FFT box preconditioner, not of the convolution form. Both could be applied to the assembled matrix.
- The paper's own data show that an assembled product is about 10 times cheaper than the convolution product: at n=128 it takes 0.00198 s, against 0.0199 s by convolution.
- An assembled-matrix GMRES with the same preconditioner would therefore cost about the direct assembly time (14.1 s) plus 48 cheap products. Against the FC route's 3.43 s, the measurable contribution of the convolution form is the avoided assembly, not the avoided factorization.
- The same applies to Tables 5 and 7, which compare FC–CG with sparse LU.

Either add an assembled-matrix Krylov run with the same preconditioner, or reword the abstract, §6.6 and the conclusions. The reworded text should attribute the factorization saving to the iterative solver and the assembly saving to the convolution form. It should also state that the matrix-free route is competitive only because assembly dominates in this implementation.

**X-04: Unsupported causal statement about CPU timings.**
`results.tex:542`: "The CPU times here are lower than in table 7 because this host was otherwise idle, while the workstation used for table 7 was shared."
- The two hosts have different processors: an Intel i7-5960X (appendix C.3) and an AMD Ryzen AI MAX+ 395.
- The difference cannot be attributed to load alone.
- Appendix C.3 itself says "CPU times from the two hosts are therefore not comparable."

Remove the causal clause, or state both factors without assigning the difference to either.

**X-05: The text understates where the CPU wins.**
`results.tex:530–531`: "The CPU remains faster for CG on the lattices with 64 particles per side." Table 9 shows that at 4096 particles the CPU is also faster for relaxation (ratio 0.471), not only for CG (0.427). The text should say that the CPU is faster for both solvers at n=64. The macro `HamiltonFCCPUFasterGrids` appears to be computed for CG only, so the generator should emit both.

**X-06: The weak-support diagnostic double-counts clouds and applies "constraint points" to a method that has none.**
`results.tex:113–120`: "Some constraint points have as few as 2 particles … such points occur in 30 of all 30 cases, for both methods."
- The diagnostic (`check_perturbed_sensitivity.py::boundary_support`) depends only on the cloud geometry. The 30 cases are therefore the same 15 clouds counted twice.
- The SCNI–Nitsche baseline has no constraint points; it uses Nitsche boundary quadrature.

State "all 15 clouds", and explain why the presence of these points in the baseline's clouds bears on the argument. The baseline evaluates the same weak points only through its boundary quadrature (`min_appreciable_facet` is recorded but not reported). In the same paragraph, "largest nodal error … 0.204" (`results.tex:100`) is an absolute pointwise error, in contrast to the relative e₀,ₕ used everywhere else. Say so. Against pressures of order 1–3 this is an error of several percent at one particle, which a reader should be able to see.

**X-07: The coupled-run cell balance in §6.8 is reported without its bound.**
`results.tex:405–406`: "The largest absolute cell-balance residual over all runs is 5.17×10⁻¹¹."
- No tolerance or scale is given.
- The driver gates this quantity at an absolute 1×10⁻⁹ (`validation/scripts/check_periodic_flow.py:75`).
- §6.9 then explains at length that absolute bounds are not scale-consistent for iterative solves, and replaces its own bound by 2·rtol·‖b‖₂.

State the §6.8 gate, which should be generated rather than hand-typed. Say whether it obeys the same scale argument as §6.9, or explain why a different, absolute bound is appropriate there. As written, the reader is told that one absolute bound was inappropriate, while another absolute bound is used silently.

**X-08: The symbol M is overloaded where its meanings collide.**
M denotes all of the following:
- the RK moment matrix M(x), eq. (4), and M_αγ(x_I), eq. (35);
- the diagonal cell second moments M_I, eq. (16);
- the number of support neighbors in the cost estimate O(NM²) (§5.6, `fc_rkpm.tex:321`) and "the largest support size" in Table 3;
- the water inventory M(t) (§6.7, `results.tex:354`).

In §5.4 (`fc_rkpm.tex:180`), "M_I = (h⁴/12)I" appears beside the lattice moment matrix M(x_I) at the same node. Here I is both the identity and the particle index, and a reader cannot tell which object is meant. Rename the cell moments (e.g. 𝒥_I or S_I), the neighbor count and the inventory.

**X-09: The statement about index ordering in the NSNI term is incomplete.**
`nodal_integration.tex:111`: "For exact derivatives the two index orderings coincide; for implicit gradients they differ on non-square cells."
- Write the two orderings as tr(M Hᵀ Λ H) and tr(M H Λ Hᵀ). With M = mI they differ whenever H is nonsymmetric and Λ is anisotropic, so they can also differ on square cells.
- H is nonsymmetric near boundaries even on a uniform lattice.
- The paper uses rotated tensor mobility on uniform lattices (§6.3).

Correct the statement, for example to "they differ when H is nonsymmetric and either the cell moments or the mobility are anisotropic."

**X-10: Figure 2 (right) clips a data point.**
Page 20: the dashed "direct: assembly + LU" curve leaves the top of the axes. Its n=128 value, 66.4 s at about 3.3×10⁴ coefficients, is not visible. That is the very point that §6.6 quotes. Extend the y-limits.

**X-11: The availability statements contradict each other.**
- The Data availability section (`declarations.tex:3–`) says the sources, implementation and recorded outputs "are released together in the companion repository".
- Appendix C.1 (`reproduction_appendix.tex:14`) says the URL "identifies the project; it is not a claim that every local revision has been published there."

A referee or editor will insist on one definitive statement: which revision or archive holds the reported results, and whether it is public at submission.

**X-12: The AI-use declaration is inconsistent with a two-author paper and repeats itself.**
Location: PDF p. 27, from `provenance/ai_use_statement.tex`.
- It refers throughout to "the author" (singular) although the paper has two authors.
- It says "(workflow orchestration; model identities recorded above)", but nothing above records them.
- It repeats the responsibility sentence almost verbatim in the first paragraph and in "Verification record".

State which author or authors used the tools and approved the result, remove the dangling reference, and merge the duplicated sentences.

**X-13: The abstract omits limits that the introduction states.**
- The abstract (`main.tex:66–69`) says that the cell balances include "the reaction flux on prescribed-pressure boundaries, and their shared face fluxes drive a conservative upwind saturation update directly."
- It then lists a Buckley–Leverett solution as transport evidence.
- In fact, the boundary-reaction transfer to transport is never exercised (§6.8; contribution 1). The Buckley–Leverett pressure comes from the SCNI–Nitsche baseline, not from the proposed operator (§6.7).
- The only coupled run of the proposed operator is periodic.

Add one clause to the abstract stating that coupled transport with the enriched operator is demonstrated only on a periodic domain.

## OPTIONAL notes

- **X-O1.** The jump and average definitions in §2.4, eq. (10), use the generic symbol q, which is already the source density. Use a neutral letter.
- **X-O2.** λ denotes both the reaction multipliers (§3.2) and the phase mobilities λ_w, λ_o (§4), and Λ is the mobility tensor. Consider ϑ, or another letter, for the multipliers.
- **X-O3.** In §6.5, "Building the operators by convolution is 2.26–25.3 times cheaper than assembling…" is inaccurate: the FC route never builds the operators. It sets up moments and corrections. Say "FC setup".
- **X-O4.** The two panels of Figure 5 are almost identical, because pressure solves dominate. One panel, or a pressure-fraction annotation, would carry the same information.
- **X-O5.** Report the observed rates for Table 6 (spatial rates are roughly 0.95 and 1.3).
  - The finest temporal error (Δt = 1×10⁻⁴) is measured against a reference only twice as fine (5×10⁻⁵), so it is biased low. Say so.
  - The spatial runs and the 96×96 reference use different maximum steps (0.001 and 0.0001), so the spatial errors contain some temporal error.
- **X-O6.** The abstract's GPU claim compares one integrated GPU with one thread of a 16-core CPU. That is honest as stated, but a reviewer will see it as a weak comparison for an abstract. Consider moving it to the body, or adding a multithreaded CPU number. In the conclusions, "about 8.47 times" gives false precision; write "about 8.5 times".
- **X-O7.** The host string "AMD RYZEN AI MAX+ 395 w/ Radeon 8060S with an integrated AMD Radeon 8060S Graphics GPU" (§6.10, C.3) reads awkwardly because of the repetition. Format the device name once. "The GPU solves CG 8.47 times … faster" should read "CG solves run 8.47 times faster on the GPU".
- **X-O8.** §2.3 says that boundary integrals use "a fixed number of subdivisions of each boundary edge". Appendix C.4 gives ⌈8L/√(|Ω|/N)⌉, which scales with the particle spacing. Harmonize the two.
- **X-O9.** The "Trace error" column of Table 1 is not defined in the caption; it is the error at the constraint points. Table 1 also floats onto the last page of §5, ahead of §6.
- **X-O10.** "|μ| reaches 5110" (§3.2) has no scale. Relate it to the load norm, or explain why its size is unimportant.
- **X-O11.** In §6.9, "Every solution agrees with the CG pressure to 1.08×10⁻¹⁰" does not say whether the difference is absolute or relative.
- **X-O12.** Eq. (5) uses P(x_I − x), while eqs. (3)–(4) use P(x − x_I). The two are equivalent because P(0) has only its constant entry nonzero, but using one convention would avoid a pause.
- **X-O13.** The §3.2 heading "Enriched CWF–II boundary treatment" also introduces the interior couplings and the interior penalty, eq. (18). A short lead sentence or a split heading would help.
- **X-O14.** Retitle the §6.8 paragraph "Cost at matched accuracy" as "Cost at matched solution". The solvers match each other, not a prescribed accuracy.
- **X-O15.** §4, eq. (31): say what the restriction is sufficient for, for example bounded saturations or monotonicity of the upwind update.
- **X-O16.** The title does not mention the second major contribution, the fast-convolving form, which takes up half the paper and most of the evidence.
- **X-O17.** The Acknowledgements credit an "agent-workflow infrastructure" repository, and the AI statement lists a Codex session UUID. Both are unusual in a journal; consider moving them to the repository.
- **X-O18.** The §6.5 change of normalization after a failed run, and the §6.9 tolerance change after a failed preliminary run, are disclosed and justified on scale grounds. That is appropriate. A one-line note in each that the new bound is looser would make the disclosure symmetric; §6.9 already says so, and §6.5 does not.

## Checks executed

1. Computed `sha256sum MANIFEST.json` and compared it with `SNAPSHOT_ID`: they match. Re-hashed all 160 manifest files under `snapshot/source/` with Python hashlib: 0 mismatched, 0 missing, 0 unlisted.
2. `pdftotext -layout` of `source/paper/build/main.pdf` (33 pages), read end to end.
3. Rendered pages 15, 17, 20, 22 and 23 at 80 dpi and inspected Tables 1–6 and Figures 1, 2, 4 and 5. This is where the clipping in Fig. 2 (right) and the duplicated panels in Fig. 5 were found.
4. Grepped `paper/sections/*.tex` for numeric literals outside macros. The reported results come from `generated/results_macros.tex`. Hand-typed values that remain are setup parameters (10⁻¹², 64-row batches, ω = 0.8, a/h = 8 in the conclusions).
5. Read `rkpm/eg.py` and `rkpm/vci.py` to determine what the baseline is (X-02). Read `rkpm/periodic_flow.py` (`assemble`, `solve_sparse`) to see what the sparse-LU route does (X-03).
6. Read `validation/scripts/check_perturbed_sensitivity.py` for the weak-support diagnostic (X-06), and `check_periodic_flow.py` and `check_pressure_scaling.py` for the balance gates (X-07).
7. Extracted the cited FC-RKPM preprint (`jafarzadeh2024fastconvolving.pdf`) with pdftotext and checked two citations. The future-work remark on stabilization and node-based corrections sits within its §4.2.4. Its §5.4.2 permits direct quadrature of boundary terms. Both citations are accurate.
8. Checked by hand eq. (40) (transposed operator), eq. (41) (support-sum split), eq. (42) together with τ from (18), M_I = h⁴/12 for square cells, the sign of the implicit gradient in (15), and the cell-row reduction (50) from (19)–(22). Each is consistent. The index-ordering claim was checked analytically (X-09).
9. Copied the snapshot source to `/tmp/xrev-src` and ran `OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py` with `/home/jfoster/miniconda3/envs/locally-conservative-fft-rkpm/bin/python`: 12 passed in 2.26 s.

MINOR REVISION
