# Independent exposition and self-containment review — round 02

This is a simulated independent AI peer review, not journal acceptance or human author approval. I assessed the frozen manuscript on its own merits, with emphasis on engineering explanation, definitions, experiment specification, numerical presentation, reproducibility, and claim scope. I did not consult other reviews or communicate with other reviewers.

## Snapshot and inspection record

- Snapshot: `/home/jfoster/projects/research/.worktrees/lcfrkpm-vcnsni/.agent-runtime/reviews/round-02/snapshot`.
- Declared and observed SHA-256 of `SNAPSHOT.sha256`: `3c46cd953170665f0c2bb66c09a838f0e7310096d7a0615f7add5457686a284a`.
- Initial verification: all **265/265** listed files passed SHA-256 verification.
- End verification: manifest digest unchanged; all **265/265** listed files passed independent Python SHA-256 verification, with zero failures.
- Read the snapshot AGENTS.md, manuscript source, generated tables/macros and bibliography; examined the actual **21-page** `paper/build/main.pdf` through text extraction and rendered pages. Visually inspected PDF pages **7, 8, 12, 14, 15, 19, 20, 21**, covering the named formulation, balance and convergence tables, comparison table, BL setup/figure, reproduction parameters, and bibliography. Scratch extraction/rendering was confined to `/tmp`.
- Examined relevant implementation and recorded evidence, particularly `validation/scripts/check_buckley_leverett.py`, `validation/buckley_leverett.json`, `validation/scripts/check_formulation_comparison.py`, `validation/formulation_comparison.json`, `validation/scripts/setup_metadata.py`, `rkpm/cloud.py`, `rkpm/window.py`, and the constrained solve/flux implementation in `rkpm/cwf.py`. Read `docs/SUPPLEMENT.md` and the included archive's `release.json` without restoring or executing it.
- No snapshot/live-source edits, numerical generators, or fresh solver runs were performed. This review does not independently certify execution reproducibility or fidelity to unavailable full-text external references.

## Overall assessment

The scientific exposition is substantially self-contained and appropriately bounded. The manuscript makes clear why cell-indicator tests add local balances, why this does not prove pressure accuracy or stability, why the representation gauge is separate from physical pressure data, and how adjoint lifting couples the two approximation components. The boundary-inclusive balance equations and sign convention are particularly helpful.

The named VC–NSNI/CWF–II path is not silently conflated with the SCNI-type baseline or the gradient-difference diagnostic. Its test-only correction, implicit-gradient derivative, diagonal moment approximation, nonsymmetric matrix, total-trace constraint, smooth quotient, and retained reaction flux are specified. The manuscript explicitly identifies the enriched/tensor extensions and does not inherit a published smooth-space theorem without proof. The mixed-precision linear algebra and the misleadingly named artifact residual field are disclosed.

Appendix C supplies the experimental parameters that otherwise would require source archaeology: radius 2h, perturbation amplitude 0.3h and seed 7, geometry refinement 8, penalties, grid sequences, material interface and contrast, tensor angle 0.37 and anisotropy 100, timing implementation and controls. The named comparison's nonzero affine boundary lift is distinguished from the longer baseline convergence sequence. These details agree with the inspected comparison script and metadata.

The Buckley–Leverett case gives the Corey law and endpoint saturations, viscosities, porosity, initial/inlet/outlet conditions, pressure forcing, dimensionless time, CFL procedure, front estimator, and open-inventory error. The recorded numerical quantities agree with the displayed rounded results: velocity approximately 1, Welge speed 2.0118446, fitted speed 2.0195856, relative difference 0.00384770, and inventory error 5.55606e-15. It is correctly described as a once-solved constant-mobility pressure input to transport, not a general two-phase simulator.

The FFT discussion is unusually careful about what was actually run. It separates periodic interpolation/derivative equivalence from a Darcy solver, identifies circular-shift NumPy stencils as the comparator, distinguishes cached kernel transforms from per-application field transforms, and avoids a universal speedup claim. The broad title is adequately qualified by the abstract and body, although a narrower title would be possible.

The rendered tables are readable: particle counts are integers, exponents are clear, and the named-path table does not collide or clip. The BL figure has legible axes, distinguishable curves, and an informative caption. I found no overfull/undefined-reference warnings in the inspected build log. There is one concrete bibliography rendering defect described below.

## Required corrections

### X1 — Repair the rendered legacy DOI, not its correct BibTeX source (minor)

**Locations:** PDF p. 21, reference [4]; `paper/defs.tex:58`; `paper/main.tex` DOI fallback immediately before `\\begin{document}`; `all.bib:53`.

The printed DOI for Chen et al. (2001) renders the literal angle brackets as inverted punctuation: the PDF visibly contains `50:2¡435::AID-NME32¿3.0.CO;2-A` rather than the source's `50:2<435::AID-NME32>3.0.CO;2-A`. This is visible in the rasterized page and reproduced in text extraction, not merely a PDF extraction artifact. The BibTeX DOI is correct. `paper/defs.tex` defines `\\doi` with raw `#1` as displayed text; the later `\\providecommand` in main cannot replace that existing definition.

**Requested change:** use a URL-safe/literal-text formatter for the displayed DOI in the effective definition, retaining the correct hyperlink target. Rebuild and visually verify reference [4] and its extracted DOI. This is a bibliographic accuracy correction, not a numerical or scientific revision.

### X2 — Correct the exact-release locator (minor)

**Locations:** PDF p. 18, Appendix C.1; `paper/sections/reproduction_appendix.tex:14–15`; `docs/SUPPLEMENT.md`; archive member `rkpm-supplement-4427c22b3f18/release.json`.

The manuscript says the supplement's “exact commit and verification commands are recorded in docs/SUPPLEMENT.md.” That document supplies the commands and packaging/restoration explanation, but does **not** record an exact commit. The included archive does: its `release.json` identifies `4427c22b3f183805047433f0b37b6709dcd4c2a5` and the workflow revision.

**Requested change:** direct readers to the supplement's `release.json` for release identity and to `docs/SUPPLEMENT.md` for verification/restoration instructions, or actually add the claimed release identity at the stated location using a non-circular release convention. The archive is present, so this is an inaccurate locator rather than missing reproducibility evidence. No new numerical experiments are needed.

## Optional improvements — not acceptance conditions

### X3 — Make the window convention explicit

**Location:** `paper/sections/enriched_formulation.tex:32`, Appendix C.4; `rkpm/window.py`.

A short piecewise formula for the radial cubic window would eliminate ambiguity among support-radius conventions for readers implementing the method from the paper alone. The accompanying code already resolves it. Separately, the window module's opening docstring says the value at zero is 1 although its formula gives 2/3; that normalization cancels in the RK correction, but the comment could be corrected.

### X4 — Add two compact definitions for readers reproducing diagnostics independently

**Locations:** section 3.4 immediately before equation (28); section 6.6 constrained singular-value paragraph.

State explicitly that the rows of `S_boundary` are RK shape values at the grouped trace points, and give the relative singular-value nullity threshold (the script uses `1e-10` times the largest singular value). Both are inferable or recoverable from the supplement, so their absence does not prevent understanding the formulation or the reported limited rank claim.

## Recommendation

Only small presentation/reproducibility-reference corrections are required within this review's remit. I find no exposition-based reason to require new experiments, broaden the claims, or redo the mathematical development. Rebuild and re-inspect the corrected PDF, and freeze the resulting new bytes for any subsequent review.

MINOR REVISION
