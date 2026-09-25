# Independent exposition review — round 01

This is a simulated AI peer review, not journal acceptance or human author approval. My remit is exposition, notation, claim scope, physical interpretation, attribution, readability, and self-containment. I did not consult other reviewers or their reports.

## Snapshot and inspection record

- Reviewed snapshot: `/home/jfoster/projects/research/.worktrees/lcfrkpm-vcnsni/.agent-runtime/reviews/round-01/snapshot`.
- Independently computed SHA256 of `SNAPSHOT.sha256`: `b814ce9d140e4cdf7b6d6485794d1d2787db2898dbf5f0d0d900aadf3dd94695`, identical to the declared snapshot ID.
- Independently rehashed all 255 manifest entries: **zero missing files and zero mismatches**.
- Snapshot Git HEAD: `d2813b01011ad3b7f11130b6f3f994f440df5c3b`. Git status reports only the untracked snapshot manifest, with no tracked modifications.
- Reviewed PDF: `paper/build/main.pdf`, 19 pages, SHA256 `997a92ef91615e8c43f67742fa93fbb145952040be2fc6d290e83fbdf4e398a8`.
- Read the actual PDF through layout-preserving extraction, all manuscript sections and bibliography, and relevant implementation, validation scripts/artifacts, and formulation notes. Rendered and visually inspected PDF pages 11–15, including numerical tables and the saturation figure. Read snapshot `AGENTS.md`.
- No snapshot or live scientific files were modified; no build or numerical regeneration was performed. Scratch PDF renderings are under `/tmp`. This review does not independently certify the entire numerical suite or the full proofs in the cited external papers.

## Overall assessment

The central exposition is substantially sound. The enrichment-row argument is explicit, boundary-inclusive, and correctly separated from approximation error and stability. The distinction between a sum and a direct sum of spaces, the coefficient-versus-nodal-pressure distinction, and the representation gauge are particularly useful. The named VC-NSNI/CWF-II extension is separated from the SCNI-type baseline and from the gradient-difference diagnostic. The manuscript identifies which ingredients are published and which are its own extension, including the tensor contraction, diagonal-moment approximation, quotient, and reaction transfer. It does not claim that published smooth-space analysis proves the enriched method.

Physical scope is appropriately limited: the transport benchmark is constant velocity, not a general coupled multiphase simulator; the tensor example checks conservation, not anisotropic accuracy; the periodic FFT experiment is not a pressure solver. The tables and figure inspected visually are legible, without clipped numbers or overlapping columns. The saturation plot distinguishes the analytical and computed curves clearly. I found no exposition-based reason to demand new physical experiments or an FFT pressure implementation.

The remaining required revisions are localized self-containment and documentation corrections, not demonstrated failures of the mathematical construction.

## Required changes

### X1 — Specify the actual analytical transport problem

**Locations:** PDF §4 and §6.7 (pp. 9, 14–15); `paper/sections/transport.tex`; `paper/sections/results.tex:243–260`; implementation evidence in `validation/scripts/check_buckley_leverett.py:50–88,95–111,113–122,173–184`.

“Corey relative permeabilities” does not uniquely define the fractional-flow curve. The PDF gives numerical shock speeds but omits the exponents, residual saturations, viscosity ratio/equal-viscosity convention, initial and injected saturations, and actual CFL factor. It also describes an unspecified saturation crossing and unspecified inventory normalization. A reader cannot recover the reported analytical speed or numerical comparison from the paper alone.

Add a compact benchmark definition: effective saturation and fractional-flow formula; the recorded `Swr=Sor=0.2`, exponents 2, equal phase-viscosity convention implied by `fw=krw/(krw+kro)`, initial saturation 0.2, injection saturation 0.8, and outflow treatment; the constant pressure-derived velocity and nondimensionalization; CFL 0.5; the linearly interpolated `Sw=0.5` crossing fit; and the inventory scale used in the error. State the Welge tangent equation or equivalent Rankine–Hugoniot condition. Generate recorded numerical parameters from artifacts where required by repository policy. No new transport study is requested.

### X2 — Give a compact numerical-setup record in the paper

**Locations:** PDF §§2.2, 3.6, 6.1–6.6; `paper/sections/enriched_formulation.tex:60–71`; `paper/sections/nodal_integration.tex:216–231`; `paper/sections/results.tex`; supporting definitions in `rkpm/cloud.py:15–70`, `rkpm/domains.py:35–38`, `rkpm/eg.py:51–54`, and the validation scripts.

The results repeatedly refer to “recorded” choices but leave several defining choices entirely in code. Examples include the Darcy support-radius ratio, perturbation distribution/amplitude and seed, fine-lattice geometry refinement, baseline boundary penalty, and the source/boundary/interface geometry for the heterogeneous case. The named tensor case specifies contrast and eigenvalue ratio but not rotation angle. These choices matter when interpreting the perturbed-cloud rates and the penalty/balance comparisons.

Add a concise setup table or appendix with values and definitions for each distinct experiment, rather than requiring source-code discovery. The current code supplies, among other choices, radius factor 2, perturbations with amplitude 0.3 times coordinate spacing, seed 7 in the convergence/comparison experiments, geometry refinement 8, baseline defaults `eta=4` and `gamma=20`, and tensor rotation 0.37 radians. Verify each value against its specific experiment rather than assuming every script shares defaults. Include spectrum threshold and diagnostic coefficient, and timing dimension/hardware/thread context if not otherwise stated. This is documentation of existing evidence, not a request to expand the test matrix.

### X3 — Synchronize the reproduction description and verification category

**Locations:** PDF Appendix C.2 (p. 18); `paper/sections/reproduction_appendix.tex:29–36`; `Makefile:25–33`; `validation/scripts/check_buckley_leverett.py:32`; `validation/buckley_leverett.json` field `verification_category`.

Appendix C says the validation target runs six checks and omits the seventh, `check_formulation_comparison.py`, although §6.6 relies on it. Update the enumeration so readers can locate the evidence for the named path.

Separately, the manuscript correctly calls Buckley–Leverett an analytical benchmark, but the corresponding artifact classifies it as `physical` and the script calls it physical validation. Align this metadata with the manuscript's analytical-verification interpretation (and any schema/provenance consumers), rather than leaving two incompatible evidence categories in the same release. This does not challenge the benchmark result.

## Optional suggestions

### X4 — Make the abstract represent the full manuscript

**Location:** `paper/main.tex`, abstract; PDF p. 1.

The abstract describes the baseline, conditioning diagnostic, transport, and FFT experiment but omits the separately implemented VC-NSNI/CWF-II extension that occupies substantial method and results sections. One sentence identifying that extension and the finite nature of its evidence would improve indexing and accurately represent the contribution. A title mentioning “periodic FFT operator evaluation” would also communicate the actual scope more immediately than “FFT-accelerated operators for Darcy and two-phase flow,” although the body already gives the necessary qualifications.

### X5 — Small notation and editorial cleanups

**Locations:** `paper/sections/fft_appendix.tex:4–20`; PDF Appendix B; `all.bib` entry `chen2001stabilized`; PDF reference [4].

Replace “possible derivative stencil” and “would be/would satisfy” with present-tense statements, since the derivatives are now implemented and checked. Format the long Chen et al. DOI through an appropriate DOI/URL mechanism: the PDF extraction displays its angle brackets as inverted punctuation. Neither issue changes the results.

## Recommendation

Address X1–X3 and rebuild the matching PDF. These changes should be achievable without changing the formulation or claiming additional numerical evidence. The reviewed paper's cautious scope and explicit conservation derivation are strengths; the chief remaining issue is that the PDF currently relies too heavily on code to define the reported experiments.

MINOR REVISION
