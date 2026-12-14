# Simulated peer review (round 3): exposition, notation and claims

This is a simulated AI peer review. It is not a journal decision.

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman)
Reviewer focus: exposition, notation and claims (ID prefix X)
Snapshot: `.agent-runtime/reviews/opus-r3/snapshot`

## Snapshot verification

- sha256(MANIFEST.json) = `bb251469a14ee36918305e93aba7fb3bcc021e3198affbeabf640edeb16e527b`, which equals `SNAPSHOT_ID`.
- MANIFEST lists 160 files. I re-hashed all 160 under `source/`: 0 mismatches, 0 missing. `source/` holds exactly 160 files.
- I read only the snapshot. I copied it to `/tmp/xrev-src` to run the tests.

## Summary

The paper argues in a clear order. It starts from a physical need: a transport step conserves fluid only if the pressure fluxes balance every control volume. It then adds the cell-constant enrichment, the VC–NSNI/CWF–II operator, the transfer of boundary reactions, and the fast-convolving (FC) form. Most sections state their purpose before their formalism. Sections 3 and 5 explain why the construction works before giving equations, which matches the intended style. The limits are stated openly:

- the error growth on one perturbed cloud;
- the failed SCNI gate and the failed earlier runs;
- the Buckley–Leverett check, which uses the baseline pressure;
- boundary reactions that no coupled example exercises;
- the single-product cost disadvantage of the FC form.

These limits appear in the abstract and conclusions, not only in the results. Every reported quantity I traced comes from `generated/results_macros.tex`. I found no hand-typed result. The only hand-typed method constant is the relaxation factor 0.8 (see X-O11).

The remaining defects are about how claims and tolerances are presented:

- Two cell-balance acceptance bounds in sections 6.8–6.9 are used but never stated. One of them was loosened after a failure. That loosening is disclosed, but the paper does not give the original value.
- The abstract and conclusions say the iterative balances hold "to the solver tolerance". The recorded flux-relative balance is about 650 times that tolerance.
- The scope of the FC and GPU claims is wider than what was implemented: the FC path supports only scalar mobility, and the GPU runs used only the periodic operator.
- One sentence counts 15 "clouds" where the study has 5.
- The timing results carry no verification category.
- The symbol λ has three unrelated meanings.

All of these can be fixed in the text without new computation.

## REQUIRED changes

**X-01. State the original absolute balance bound in section 6.9, and present its replacement as a declared change in the gate.**
`sections/results.tex:485`.
- The paragraph says the recorded studies "would also exceed" a "fixed absolute bound". It never gives that bound's value. A reader therefore cannot check the statement, or the later claim that the new bound is "looser than the original bound".
- The driver comment gives the value: `validation/scripts/check_pressure_scaling.py:26–30` says "An earlier absolute gate of 1e-12".
- The new bound `2 rtol ||b||_2` ranges from 1.57e-12 to 2.50e-11. Every value is looser than 1e-12. Under the repository rule that tolerances must not be weakened to pass, this has to be fully transparent.
- Required: give the old value as a macro, and say plainly that the bound was loosened after a failure. Keep the scale argument for why the new bound follows from the solver's stopping criterion and was not fitted to the data. Also state whether the new bound was fixed before the recorded runs. The text implies this ("Before the recorded runs") but gives no evidence for it.

**X-02. State the cell-balance bound used in section 6.8 and reconcile it with the argument in section 6.9.**
`sections/results.tex:399`.
- The text says the largest absolute cell residual, 5.17e-11, is "within the absolute bound the driver asserts", but never gives the bound.
- The driver uses a fixed absolute 1e-9 (`validation/scripts/check_periodic_flow.py:75`).
- Section 6.9 argues that a fixed absolute bound is the wrong criterion for an iterative solve, because it ignores the load scale. Section 6.8 still uses one, 1000 times looser than the bound abandoned in 6.9.
- Required: state the 6.8 bound (as a macro) and its basis. Either justify the fixed absolute bound for this problem, for example from `rtol ||b||` on these lattices, or adopt the same scale-aware criterion.

**X-03. The abstract and conclusions overstate how tightly iterative solves balance the cells.**
Abstract, `main.tex:78` ("and to the solver tolerance for iterative ones"); `sections/conclusions.tex:12` ("and to the solver tolerance in the iterative solves").
- In section 6.6 the GMRES true relative residual is at most 7.48e-13 against rtol 1e-11. The flux-relative cell balance reaches 6.57e-9, about 650 times the tolerance. The text itself explains that the two use different normalizations.
- "To the solver tolerance" is therefore misleading in the only normalization the paper uses for balance (46).
- Required: replace it with an accurate statement. For example: "to a level set by the solver tolerance: the absolute residual is bounded by about rtol·‖b‖, and the flux-relative balance reached 6.57e-9 for rtol = 1e-11." Or report the bound in the same normalization as (46).

**X-04. "15 of the 15 clouds" contradicts "5 random clouds".**
`sections/results.tex:116` (macros `\SensitivityCasesAtMinAppreciable`, `\SensitivityAllCases`).
- Section 6.2 studies 5 clouds at 3 resolutions. The diagnostic count is over 15 cloud–resolution cases. The parenthesis "(the diagnostic depends only on the cloud)" makes it worse, because it suggests 15 distinct clouds.
- Required: write "in all 15 cloud–resolution cases (5 clouds at 3 resolutions)", or report the count per cloud.
- This sentence carries the key negative inference: weak boundary support is not sufficient to explain the errors. It must be unambiguous.

**X-05. The claimed scope of the FC form ("heterogeneous") is broader than what was implemented and verified.**
`sections/introduction.tex:74` (contribution 3), `sections/conclusions.tex:31`, abstract `main.tex:78`.
- Section 5.4 restricts the derivation to a scalar mobility k_I (`sections/fc_rkpm.tex:179`). The implementation accepts only a positive scalar (`rkpm/fc_darcy.py:102–103`). The stabilization uses the square-cell moment (h^4/12) I.
- The rotated tensor mobility of section 6.3 is tested only on the direct path.
- The contribution and conclusions say "every volume term of the enriched, stabilized, heterogeneous pressure operator".
- Required: qualify both statements as "with heterogeneous scalar mobility on square lattice cells". Then do one of two things: add tensor mobility to the section 5.5 list of what is not covered, or say explicitly that a tensor Λ_I would enter pointwise in the same way but has not been implemented or verified.

**X-06. The GPU claims do not say that only the periodic operator was run.**
Abstract `main.tex:78` ("On one integrated GPU the unchanged operator completes a full displacement..."); `sections/conclusions.tex:44` ("the same operator runs unchanged"); `sections/results.tex:513`.
- The abstract sentence comes directly after the sentence about the bounded matrix-free GMRES solve. A reader will naturally take "the unchanged operator" to be the bounded enriched operator.
- Section 6.10 and appendix B show that only the periodic batched operator (`rkpm/spectral_pressure.py`) runs on CuPy. The bounded solver (sparse boundary and constraint terms, Schur complement) was not run on a GPU.
- Required: say "the periodic operator" in the abstract, section 6.10 and the conclusions. State that the bounded solver was not run on the GPU.

**X-07. Several timing results carry no verification category, though section 1 says every result does.**
`sections/introduction.tex` (the sentence "Each reported result is labeled ..."); `sections/results.tex:209` (Cost per application), `:270` (Convergence and cost, timing part), `:408` (Cost at matched accuracy).
- Sections 6.9 and 6.10 label their timings "implementation". Sections 6.5, 6.6 and 6.8 give their timing comparisons no label.
- Section 6.2 uses "measurement only", which is not one of the three declared categories.
- Required: either label every timing and measurement-only result with a declared category, or add an explicit "performance measurement (not a verification)" category in section 1 and section 6 and use it consistently.

**X-08. The symbol λ has three unrelated meanings across the coupled method.**
`sections/nodal_integration.tex:168,182–191` (reaction multipliers λ, λ_ℓ in (21), (22)); `sections/transport.tex:46–48` and `sections/reproduction_appendix.tex:146` (phase mobilities λ_w, λ_o). Λ is also the mobility tensor.
- In section 4 the reaction flux F_f^D, which contains λ_ℓ, is the quantity meant to feed the boundary terms of the transport update (27). Section 4 then redefines λ as phase mobility.
- A referee would insist on separate symbols. For example, use r_ℓ for reactions, or keep λ for reactions and write the phase mobilities as k_rw/μ_w.
- Other overloaded symbols are less serious, but should be fixed in the same pass:
  - M: moment matrix (4), cell second moments M_I (16), and water inventory M(t) in 6.7.
  - T: constraint matrix in (21), and the periodic box in 5.1.
  - C: the RK correction (3), and the constraint matrix C = [T; e_V^T] in 5.6.

## OPTIONAL notes

- **X-O1.** Section 6.10 (`results.tex:523`): "faster on the lattices with 64 (CG) and 64 (relaxation) particles per side" reads as template output. Write "on the 64 × 64 lattice, for both solvers". The host string "AMD RYZEN AI MAX+ 395 w/ Radeon 8060S with an integrated AMD Radeon 8060S Graphics GPU" names the GPU twice (`results.tex:514`, appendix C.3). Emit a cleaned model name.
- **X-O2.** `nodal_integration.tex:178`: "|µ| reaches 5110" has no scale. Normalize it, for example by ‖b_*‖ or by the largest flux, so the reader can tell whether µ is large.
- **X-O3.** Figure 1: the two panels have different x-ranges (16–256 against 16–64), so the same slope looks different in the two panels. The slope −2 guide looks shallower on the left. Use a common x-range, or say so in the caption.
- **X-O4.** Figure 5: the two panels (total IMPES and pressure solves only) are nearly identical, and the right panel's values appear in no table. Use one panel and state the pressure share in the text. Figure 2 (left): the legend forces the y-axis up to 10^1 and leaves an empty band. The dashed direct curve on the right touches the top frame.
- **X-O5.** Several points are repeated:
  - "The Buckley–Leverett check uses the SCNI–Nitsche pressure and tests transport, not VC–NSNI" appears five times: abstract, section 4, twice in 6.7, and C.4.
  - "Conservation is algebraic, separate from accuracy" appears in sections 3.3, 4 and 6.6.
  - One statement each in the main text is enough.
- **X-O6.** Section 3.2 defines e_V = (V, 0) twice in two consecutive sentences (`nodal_integration.tex:169,171`). Section 5.3 writes H^(ij) = ∂_j U^(i), while section 3.1 says "column i of H_IJ is the gradient of component i". The superscript order (i, j) is the reverse of the (row j, column i) matrix position. Add one sentence to tie the two together.
- **X-O7.** The "Solution" paragraph of section 3.2 carries provenance details: revision hash, `validation/failed/`, and the x87 format. These belong in appendix C. In section 6.6, "9.74e-18 relative to the local flux" is below double-precision epsilon. Repeat there the reminder from section 3.2 that the value comes from the extended-precision vector.
- **X-O8.** Conclusions (`conclusions.tex:44`): "about 8.47 times" is spurious precision. Write "about 8.5 times", or drop "about".
- **X-O9.** The abstract has about 370 words, which is long for most computational mechanics journals. The GPU sentence compares against a single CPU thread, which is a weak baseline. Consider leaving it out of the abstract or qualifying it as a same-host single-thread comparison.
- **X-O10.** Declarations:
  - The sentence that simulated or automated review does not replace author approval appears three times.
  - A Codex session UUID is unusual in a journal disclosure.
  - Data availability says "the reviewed revision may not yet be published there". Referees will expect the code to be accessible at review time.
- **X-O11.** The relaxation factor 0.8 in (43) (`fc_rkpm.tex:287`) is a hand-typed method constant. It is not a result, but emitting it as a macro would match the paper's own provenance rule.
- **X-O12.** Section 6.8 (`results.tex:380`): "along the more permeable paths toward the production region" is a visual interpretation of figure 4. The injector sits in the low-permeability trough (κ = 1/3), and the plume grows in both periodic x-directions. "Spreads toward the producer in both periodic directions" is safer.

## Checks actually executed

1. SHA-256 of MANIFEST.json against SNAPSHOT_ID: match. Re-hashed all 160 manifest files: 0 mismatches, 0 missing.
2. Read the compiled PDF end to end with `pdftotext -layout` (33 pages).
3. Rendered pages 17, 20, 21, 22 and 23 at 80 dpi and inspected tables 2, 4 and 5 and figures 1–5.
4. Grepped the section sources for numeric literals in result statements. Results are macro-driven. Traced `\NamedMaxMeanMultiplier` (5107.6 → "5110"), `\SensitivityCasesAtMinAppreciable` and `\SensitivityAllCases` (both 15), and `\HamiltonFCCPUFasterGrids` (64).
5. Read `validation/scripts/check_pressure_scaling.py` (old absolute gate 1e-12, new gate `2.0*RTOL*||b||`) and `check_periodic_flow.py:75` (`assert max_cell_balance < 1e-9`). Inspected `validation/failed/hamilton_fc_smoke_absolute_balance_gate_2026-12-14.json` (`passed: false`) and the partial pressure-scaling log.
6. Confirmed that `rkpm/fc_darcy.py` accepts only scalar mobility.
7. Checked the cited Jafarzadeh–Hillman remark (local PDF, section 4.2.4): DNI only, with stabilization "left for future extension". The paper paraphrases it accurately.
8. Hand-checked a few results:
   - Successive rates from table 4: 1.88, 1.93, 1.97, 1.98, consistent with "1.88–1.98".
   - Welge front speed for the Corey parameters: ≈ 2.012, consistent with 2.01, and consistent with the front at x/L ≈ 0.80 at t_D = 0.4 in figure 3.
   - Fractional-flow derivative bound (m+1)^2/(2m) = 3.6 against the numerical maximum 2.45 for m = 5: valid and conservative.
   - Table 8 ratio 1440/164 ≈ 8.8.
   - Signs of (22) and (50) traced back to the cell-indicator row of (20)–(21): consistent.
9. Ran `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py` on a scratch copy with `OPENBLAS_NUM_THREADS=1`: 12 passed in 2.25 s.

MINOR REVISION
