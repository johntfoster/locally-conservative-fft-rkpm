# Independent simulated review: exposition, notation, and claim scope

Candidate: `a3495284bb9fd671be77790d6d753b401f08a2fd`.
Snapshot: `.agent-runtime/reviews/full-impes-final-01/snapshot`.
This is a simulated AI review for the CMAME manuscript, not journal acceptance or author approval.

## Integrity and review scope

I read `REVIEW_SCOPE.md` first, then the complete manuscript source (main file, notation definitions, all sections, appendices, and declarations), and checked the compiled 31-page PDF using extracted text and representative rendered pages. Rendered inspection included pages 1, 4, 12, and 21–23: author/title/abstract, enriched-space explanation, complete FFT block operator, large-grid pressure timing, the complete million-node IMPES table, and the final saturation/cost figure. No prior or other reviews, verdicts, acceptance counts, or bundled review history were consulted.

Before and after the review, `sha256sum SNAPSHOT.sha256` returned the declared digest `a242ea4425304f44de1e6fedf8f54f78418fef04e19f72cf5171f465c8d124df`. Both `sha256sum -c SNAPSHOT.sha256` checks passed all 260 entries. No snapshot source or artifact was modified.

The checks below assess exposition and whether conclusions stay within the stated evidence. I did not rerun the numerical experiments, independently rederive every operator, audit every raw numerical field, verify primary literature externally, or test online publication availability. Integrity checks are infrastructure evidence; reading a reported numerical check is not an independent rerun of it.

## Required findings

None within this review remit.

## Assessment with stable identifiers

**EXP-01 — Engineering motivation and the enrichment gauge are clear.** Locations: `source/paper/sections/introduction.tex`, opening five paragraphs; `source/paper/sections/enriched_formulation.tex:58`, especially the decomposition and mean restriction; PDF page 4. The paper explains the physical consequence of an unbalanced pressure flux before introducing additional degrees of freedom. It distinguishes the useful cell-to-cell correction differences from the redundant uniform transfer between the smooth and constant components. The restriction on smooth coefficients is explicitly distinguished from a physical pressure datum. The periodic discussion later accounts for both constant freedoms. No correction is required. Evidence category: analytical formulation/exposition, supported by separately identified implementation checks.

**EXP-02 — The different integration and stabilization constructions remain distinct.** Locations: `source/paper/sections/nodal_integration.tex:24`, `:49`, `:77`, and `:136`; `source/paper/sections/fft_rkpm.tex:61`; PDF page 12. Boundary smoothing, the gradient-difference spectrum diagnostic, and actual VC–NSNI implicit-gradient stabilization are not conflated. The enriched CWF–II total-trace/reaction construction is identified as an extension rather than presented as a direct published theorem. The periodic operator includes the stabilization and both smooth/enrichment couplings; spatially varying mobility remains in physical space. Limitations concerning irregular cells, nonsymmetry, and periodic acceleration are explicit. No correction is required. Evidence categories: analytical formulation and reported implementation verification; no universal coercivity or arbitrary-cloud FFT result is asserted.

**EXP-03 — Solver and timing scopes are adequately separated.** Locations: `source/paper/sections/fft_rkpm.tex:120`; `source/paper/sections/results.tex:322`, `:464`, and `:536`; PDF pages 21–23. Small-grid complete IMPES medians, three-repeat initial-state large-grid pressure solves, and single-trajectory million-node IMPES timings have distinct captions and explanations. The complete runs state evolving mobility, preceding-pressure initialization, one CPU thread, sequential execution, one-step warmup, and inclusions/exclusions of the timing interval. The initial-pressure study states zero initialization and excludes full transport trajectories. Relaxation is correctly presented as a solver for the same implicit pressure equations within IMPES. AMD HIP/ROCm execution is identified rather than described as an NVIDIA measurement. No correction is required. Evidence category: implementation/performance measurement, with stated sampling limits.

**EXP-04 — Complete million-node results support their stated scope.** Locations: `source/paper/sections/results.tex:536–603`; `source/paper/main.tex:76–81`; `source/paper/sections/conclusions.tex`; PDF pages 1 and 21–24. Table 10 clearly reports one trajectory per method/device, 1073 steps, pressure time included in total time, and accumulated iteration counts. The accompanying figure labels the run count and separates pressure work from other stepping work. The reported CPU/GPU ratios, 5.21 and 5.65, are attached to these measured trajectories and repeated with the single-run caveat. The paper distinguishes the final stored pressure's time level from the final saturation and characterizes field agreement and inventory/balance checks as implementation evidence. It neither infers timing variability nor promises universal GPU benefit. No correction is required. Evidence category: implementation/performance; this is not additional physical validation or million-node convergence evidence.

**EXP-05 — Accuracy, conservation, and validation boundaries are explicit.** Locations: `source/paper/sections/results.tex:16–321` and `:605`; `source/paper/sections/transport.tex`; `source/paper/sections/conclusions.tex`. Linear patch behavior, manufactured pressure error, flux-relative balance, conditioning, analytical Buckley–Leverett behavior, and saturation refinement against numerical references are described as different checks. The spectrum diagnostic is not used as proof of stability of the entire enriched system. Tensor conservation is not promoted to tensor pressure-accuracy validation. The paper explicitly disclaims experimental validation and lists gravity, capillarity, physical boundaries for FFT acceleration, and broader hardware evidence as limits. No correction is required. Evidence categories: implementation, analytical, and convergence; physical validation is absent and is not claimed.

**EXP-06 — Author and rendered manuscript metadata agree.** Locations: `source/paper/main.tex:41–52`; PDF page 1 and PDF metadata. John T. Foster and Michael C. Hillman appear consistently in the source, rendered author block, and PDF author field. Foster's three affiliations and Hillman's Karagozian & Case affiliation are rendered, and the corresponding-author email is legible. The inspected mathematics, timing tables, figure axes, and captions remain readable. Evidence category: infrastructure/editorial verification; this does not independently verify institutional affiliations or author consent.

## Optional polish

**EXP-O1 — Nonblocking disclosure compression.** Location: `source/provenance/ai_use_statement.tex:4` and following paragraphs; PDF page 25. The disclosure contains a session UUID, detailed model-history qualifications, and repeated statements of author responsibility. A journal-facing version could retain the tools, purposes, responsibility, and limitations in a shorter paragraph while leaving detailed history in provenance. This is an editorial preference, not a required scientific or reproducibility correction; the present disclosure does not obstruct assessment of the contribution.

The manuscript is coherent and appropriately bounded for this exposition review. No additional numerical rerun is necessary to resolve an exposition finding because none requiring correction was identified.

ACCEPT
