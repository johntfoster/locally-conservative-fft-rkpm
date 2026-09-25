# Independent simulated CMAME peer review — exposition, notation, and claims

Round: `fft-final-01`.
Snapshot: `.agent-runtime/reviews/fft-final-01/snapshot`.
Declared and observed manifest SHA-256: `01c21c860c3b7017a74e7a8a2cf0187600f9e991aa228214e9442616163e967c`.
Candidate publication revision: `72f4fe8a4a23c10602e624df54620cb46790ff5a`.

This is simulated AI peer review, not journal acceptance. I read the review skill, `REVIEW_SCOPE.md`, the frozen manuscript source and appendices, its compiled PDF, supplement instructions, and supplement release metadata. I did not read previous reviews, verdicts, or historical manuscript versions. I did not modify manuscript sources or rerun numerical benchmarks.

## Integrity and evidence scope

Before review, the manifest digest matched the declared identity and all 117 listed files passed SHA-256 verification. After review, I independently repeated the digest and all-file checks: 117 passed, no missing files or mismatches. I also verified all 11 entries in the supplement's payload manifest, including the opaque Git bundles without consulting their histories. The supplement's PDF is byte-identical to the reviewed PDF.

My assessment concerns engineering exposition, internal notation, precision of claim scope, and presentation. Numerical measurements are assessed as recorded evidence, not independently reproduced measurements. The evidence categories are appropriately separated: implementation checks for operator equivalence, algebraic balance, and solver agreement; analytical checks for manufactured pressure and Buckley–Leverett transport; convergence evidence for spatial and temporal refinement; infrastructure evidence for reproducibility and packaging. No experimental physical validation or measured GPU performance is claimed.

## Assessment

**EXP-F01-01 — satisfactory; physical motivation and enrichment.** Locations: `source/paper/sections/introduction.tex`, opening five paragraphs; `source/paper/sections/enriched_formulation.tex`, subsection “Nodal representative domains and the enriched space,” especially lines 100–120. The manuscript starts from the engineering consequence of a flux imbalance in phase transport. It explains why the smooth reconstruction supplies gradients while independent cell indicators supply the local balances. The explicit transformation `(c,o) -> (c + alpha 1, o - alpha 1)` makes the redundant constant intelligible, and the text correctly separates removal of this representation freedom from the physical pressure datum. The added cellwise differences remain useful even though one global direction is redundant. No required clarification remains.

**EXP-F01-02 — satisfactory; stabilized FFT and solver meaning.** Locations: `source/paper/sections/nodal_integration.tex`, subsections “VC-NSNI volume operator” and “Conservative enriched CWF-II extension”; `source/paper/sections/fft_rkpm.tex`, subsections “The complete pressure operator on a periodic square” and “Implicit solution and pressure relaxation.” The implicit-gradient derivative is distinguished from an ordinary RK Hessian and from the separate gradient-difference diagnostic. The full periodic block system displays the stabilization, both coupling blocks, and jump penalty. Variable mobility remains in physical space; constant mobility is introduced only in the reference inverse. The two mean constraints and the artificial-time meaning of pressure relaxation are explained. This is self-contained at the level needed to understand the computational comparison. The nonperiodic reaction-flux extension is not attributed wholesale to the earlier smooth-space method.

**EXP-F01-03 — satisfactory; accuracy, refinement, and transport controls.** Locations: `source/paper/sections/results.tex`, subsections “Manufactured Darcy convergence,” “Analytical Buckley–Leverett benchmark,” and “Two-dimensional displacement and complete FFT pressure solves,” especially lines 414–429; `source/paper/sections/reproduction_appendix.tex`, “Coupled periodic displacement setup.” The text specifies total nodal pressure, distinguishes the discrete pressure norm from the broken-gradient diagnostic, and avoids treating local conservation as proof of accuracy. The transport comparison states its numerical references, fixed spatial/temporal controls, unnormalized mean-absolute and RMS errors, and coincident-point sampling. The one-dimensional analytical benchmark is explicitly a constant-velocity check, with a front-speed sampling procedure and inventory definition. The coupled two-dimensional calculation separately updates mobility, includes production in its timestep scale, and checks saturation bounds. The claims remain bounded by these tests.

**EXP-F01-04 — satisfactory; runtime scope and limitations.** Locations: `source/paper/sections/results.tex`, lines 376–410; `source/paper/sections/fft_rkpm.tex`, “Computational scope.” The table clearly reports time stepping, excludes initial setup and final reconstruction, states repetitions and counts, and compares methods at the same discrete operator and iterative residual tolerance. The small support stencil comparison is also explicitly implementation-specific. The discussion recognizes the fixed-neighbor direct-work scaling and limits the accelerated pressure implementation to periodic uniform lattices. CPU observations are not extrapolated to GPU hardware.

**EXP-F01-05 — satisfactory; engineering voice and PDF legibility.** Locations: `source/paper/build/main.pdf`, especially pages 12 and 18–20; corresponding FFT system and result figures/tables. I inspected page images for the complete stabilized pressure matrix, all three figures, and the timing/refinement tables. Equations and labels fit; figure axes, legends, color bars, and the source/production markers are legible; table headings and values are readable. The build log has no matched overfull, undefined-reference, or warning messages. The exposition generally gives the physical role before its compact notation and differentiates the two integration formulations consistently.

## Required changes

None within this review's scope.

## Optional editorial notes

**EXP-F01-O1 — optional; tighten the concluding cost phrase.** Location: `source/paper/sections/conclusions.tex`, lines 34–35. “Reduces the total computational cost” could be made more precise as “reduces the time-stepping cost” to mirror the timing table's explicit exclusions. The detailed results already state the exclusions prominently, so this is a wording refinement rather than a material unsupported performance claim.

**EXP-F01-O2 — optional; keep the final results floats before the conclusions.** Locations: `source/paper/sections/results.tex`, lines 405–444, and `source/paper/sections/conclusions.tex`, line 1; rendered PDF pages 19–20. Figure 3 and Table 8 appear after the conclusion heading and interrupt its first paragraph across the page boundary. A float barrier at the section transition could improve reading continuity. Nothing is clipped or ambiguous, so this is optional layout polish.

The manuscript communicates its scientific construction, computational comparison, and verification limits clearly enough for acceptance in this independent exposition review.

ACCEPT
