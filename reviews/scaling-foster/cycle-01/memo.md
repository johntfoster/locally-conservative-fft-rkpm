# Foster engineering/prose cycle 1

## Findings and proposed bounded revisions

1. **Low priority — identify the ratio where it first appears.** `paper/sections/results.tex:505–509` calls the reported speedup “a time ratio” and later “a ratio.” The figure caption defines CPU/GPU, but the prose comparison is easier to follow if its direction is explicit at first use. Suggested change: “a time ratio of” → “a CPU/GPU time ratio of”. Retain the subsequent “respectively, giving a ratio of” because its ordering is then clear. This preserves all macros, values, commands, numerical meanings and claims.

2. **Low priority — make the remaining measurement task concrete.** `paper/sections/conclusions.tex:50–51`: “Complete large-grid transport runs and other devices require further measurements to extend the observed pressure-solve benefit.” Devices do not themselves require measurements, and “extend the benefit” can sound as though a favorable outcome is already expected. Suggested replacement: “Further measurements of complete large-grid transport runs and execution on other devices are needed to determine the extent of the observed pressure-solve benefit.” This retains the same stated evidence boundary and future task, with no added prediction or scientific claim. Preserve all surrounding text and command structure.

Neither item is a scientific acceptance blocker. No wholesale rewrite is recommended. The new subsection already begins with the physical problem and purpose, identifies fixed initial saturation and the zero starting guess, distinguishes nodes from pressure coefficients, states what timing includes, and separates individual pressure solves from complete displacement. Retain those distinctions.

## Whole-manuscript assessment

Reviewed the root, definitions, every included section and appendix, generated macro context, and declaration of AI assistance. The introduction motivates cell conservation through spurious transport sources. The enriched-space discussion explains that the redundant uniform offset does not remove independent cell corrections. The nodal-integration and FFT sections introduce the purpose of stabilization and material multiplication before their compact operator representation. The transport section connects a shared flow rate to phase inventory and distinguishes conservation from temporal accuracy. These passages provide the required engineering interpretation; changing their equations or rephrasing them for variety would not improve this cycle.

The abstract and conclusions distinguish the small-grid coupled comparison from the separate million-node pressure solves. The data-availability statement distinguishes default CPU regeneration, archived GPU auditing and optional hardware re-execution. Retain this scope. The timing table and scaling figure are connected to measured ratios and iteration counts rather than an asserted asymptotic speed law. The explicit verification category is implementation evidence; no new convergence or physical validation is asserted.

## Procedure and preservation

Applied local `foster-engineering-reviewer`, `foster-technical-prose` (including its author prose profile), and `manuscript-narrative-review` with its checklist. Read `AGENTS.md`, `VISION.md`, `agent-profile.json`, `research-project.yml`, the manuscript compilation graph, and definitions. `git config --get research.manuscriptFreeze` returned `true`; this was a review-only task and only this memo was written.

Ran `python3 .agent/shared/tools/review_scan.py paper/main.tex` and the same command for `paper/sections/results.tex`. Both returned zero findings, `edits_applied: false`, and `scientific_correctness: not-assessed`. Contextual review, rather than the empty scan, supports the assessment above.

Before/after SHA-256 dictionaries for all TeX files beneath `paper/` are byte-identical (19 files). Their canonical sorted compact-JSON aggregate SHA-256 is `7fe04e2fea5d025248a8f079115b9b7125be3406f55df00b9657bad8907eecd2`. Root SHA-256 is `aca88a552aaa25fcd4dba2ef5cc3dda3bbb3e77f7a2bc2e8ebf0d99e0b9d1cbb`; results-section SHA-256 is `2adbb00f76e4494fa734e2a4e62b8b388960bafcc1c51642fc6c0a542deafca8`. No source equation, symbol, citation, numeric literal, macro, or command was modified. No build or rendered-page inspection was run by this review-only agent; those remain the parent workflow’s duties after disposition. This is an editorial memo, not a new scientific acceptance vote.
