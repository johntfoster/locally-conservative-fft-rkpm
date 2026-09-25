# Foster engineering/prose review — cycle 03

Disposition: **No further prose edits recommended.** This final sequential pass found no material continuity, explanatory-order, or conclusion-scope issue that warrants another change. This is an editorial review, not an independent scientific acceptance vote.

## Scope and authority

Reviewed the canonical checkout at `/home/jfoster/projects/research/locally-conservative-fft-rkpm`. Read `AGENTS.md`, `VISION.md`, `agent-profile.json`, maintenance settings in `research-project.yml`, `paper/main.tex`, `paper/defs.tex`, every section, the generated TeX inputs, and the generated AI disclosure included by the root. Applied the local Foster engineering reviewer, Foster technical prose, and manuscript narrative review skills, including the narrative checklist. The prose profile embedded in `foster-technical-prose/SKILL.md` supplies the author-style guidance. The task remains review-only regardless of edit permissions in maintenance policy. Prior independent acceptance votes were not consulted.

## Contextual findings and dispositions

| Location | Assessment and disposition-ready reason | Priority / disposition |
| --- | --- | --- |
| `paper/main.tex:66`; `paper/sections/introduction.tex:3` | The physical need is stated before the method: an inaccurate cell balance becomes a spurious transport source. The introduction then separates enrichment, integration consistency, boundary reactions, and repeated pressure solution. The abstract and introduction agree on the scope. Additional motivation would repeat this explanation. | No issue; retain. |
| `paper/sections/enriched_formulation.tex:90`; `paper/sections/enriched_formulation.tex:198` | The cell corrections are introduced by what they enable, followed by the space and decomposition. The redundant representation is distinguished from the physical pressure datum. The local balance follows a clear purpose, test choice, equation, sign convention, and interpretation. The smooth-field limiting case provides the physical connection without claiming accuracy from conservation. | No issue; retain. |
| `paper/sections/nodal_integration.tex:4`; `paper/sections/nodal_integration.tex:98`; `paper/sections/nodal_integration.tex:139` | The integration rule is motivated by repeated material evaluation, stabilization by information missed at particles, and the boundary constraints by the pressure experienced by the fluid. The explanation preserves the separation among the smoothed baseline, the gradient-difference diagnostic, and the VC–NSNI/CWF–II extension. Specialized terminology is supported by its role. | No issue; retain. |
| `paper/sections/transport.tex:4`; `paper/sections/fft_rkpm.tex:4` | The same shared pressure flux connects the pressure construction to water inventory. The Fourier section then starts from the cost of resolving pressure under evolving mobility. The full block operator, physical-space mobility multiplication, constant-mobility preconditioner, and relaxation comparison follow in a useful order. Another conceptual bridge is unnecessary. | No issue; retain. |
| `paper/sections/results.tex:4`; `paper/sections/results.tex:335` | The three practical questions organize accuracy, conservation, and cost. Results distinguish stencil equivalence from a complete pressure solve, analytical transport from evolving-mobility displacement, and comparison to finer numerical solutions from physical validation. Runtime exclusions and the matched-discrete-accuracy comparison are explicit. | No issue; retain. |
| `paper/sections/conclusions.tex:4`; `paper/sections/conclusions.tex:31`; `paper/sections/conclusions.tex:42` | The conclusions state the engineering result before its restrictions. The preference for FFT–CG is confined to the tested problem and larger CPU grids. The ending gives a constructive basis for future developments while identifying the periodic-lattice, hardware, and physical-model limitations. It neither implies general speedup nor closes with a purely negative qualification. | No issue; retain. |
| Conservation, Fourier, and reproducibility appendices | The derivation details and execution-specific definitions are collected where the reader needs them. Some reminders about conservation versus accuracy and evidence scope recur, but they prevent distinct misinterpretations in separately consulted passages. Removing them would not clearly improve whole-paper continuity. | No issue; retain. |

## Automated triage

Ran `python3 .agent/shared/tools/review_scan.py SOURCE` separately for all 20 TeX files listed below. Every invocation exited successfully. Nineteen files had no findings. `paper/sections/fft_rkpm.tex:50` produced two `manual-delimiter` flags for the paired `\big` delimiters in the inverse-transform expression. These are mathematical typesetting candidates, not prose defects. Their presence does not obstruct the exposition, and changing them would violate the exact-mathematics constraint of this pass. **Disposition: retain both, no replacement.** The scan reports scientific correctness as not assessed; it does not establish mathematical validity.

## Preservation and verification categories

- **Infrastructure:** Recorded SHA-256 digests before the contextual review and compared them after all read-only scans. All 20 files remained byte-identical. The memo is the only repository file written by this review.
- **Implementation, analytical, and convergence:** Reviewed how the existing manuscript identifies and limits these evidence categories. No numerical runs, artifact regeneration, code audits, or new verification claims were made.
- **Physical validation:** No experimental evidence was added or inferred; the manuscript explicitly states that physical validation is not provided.
- No replacements are proposed. Exact inline/display mathematics, symbols, TeX-command counts, digit multisets, labels, citations, and references are consequently unchanged. The parent workflow retains responsibility for the build, invariant proof, visual inspection, and final review snapshot. Those checks were not duplicated here.

## Unchanged source hashes

| Source | SHA-256 before and after |
| --- | --- |
| `paper/main.tex` | `22085d88de4274c54679dba06b7af545bcd0e3efb409048cfb99e6b1f5ca26c1` |
| `paper/defs.tex` | `e85d5bf9482be91c5b27a27c4b03fe1aa395938d4bae1c2dbb76600ea4da0be3` |
| `paper/sections/acknowledgements.tex` | `72f0a7aa4d8f0aa33acf852da6272de847bd70b2331c2e0d397f6daf77d76a74` |
| `paper/sections/conclusions.tex` | `85c73c2da9770007b82c399cb89c95991e906f47e9858e371ef04ff95dd1fca7` |
| `paper/sections/conservation_appendix.tex` | `06cc9da6a49cf9021c78292ff75718deecfcfe74693fb3e72d98cd7d381a4dc6` |
| `paper/sections/declarations.tex` | `f820838f4b6c137624834e17767f20343e52c6b54217d7186424496e997f2d5e` |
| `paper/sections/enriched_formulation.tex` | `be14297494cb2cda3c9ee24f5b52f79a8c9c4d19f9a2bafec66d9979d51ecff1` |
| `paper/sections/fft_appendix.tex` | `154fc7394faa9397be7b473e44c924028061d6b7f6c66d58dabebe2f6f2a626e` |
| `paper/sections/fft_rkpm.tex` | `398f6c54f747fc15e32e825c1053415d1ae89ae3037bf96495daf3b31491821b` |
| `paper/sections/introduction.tex` | `ddf748e3f942cdf7c98ddb01825aa42efedeee3dc14bd1777c281c45c3894120` |
| `paper/sections/nodal_integration.tex` | `8a0926d256bb97bc0c661a5d22736109b69de3c9d2201f6a0be6de22797033e4` |
| `paper/sections/reproduction_appendix.tex` | `0c58a8e5a6a7bb132e4afabf72cc20d1f4ab8bf0a416f7cc288ebfd9be0639e0` |
| `paper/sections/results.tex` | `be9dce96c413fc7aab371826685648ff0b565e3e621ae9850c1524b13c008c0e` |
| `paper/sections/transport.tex` | `4ac9bf2c1ca88df5e8fcd94c21e2621489d4d79ce5a7416715cdee328a42d286` |
| `paper/generated/conservation_table.tex` | `5a4c6f4b85ff8e1eca8458be1eacbd2d3f4a049d0dd4af8bfe0cac92465a49c4` |
| `paper/generated/convergence_table.tex` | `50dd472d4824905428dec5647f4cbf47a66fe698e780c001bf845f1bd7968ccd` |
| `paper/generated/fft_timing_table.tex` | `9eb14392476299e963b62d84ba6f493e850423920e20bee5c07cc1257e411004` |
| `paper/generated/formulation_comparison_table.tex` | `0152bd654bca5796d3393cd9d058a96d1bd683ba818f194495fbed784f76a736` |
| `paper/generated/results_macros.tex` | `3c44a6f157f8da5c374d76cc65df2cbf1a87da5aee6c8bfdbfcedae939e80901` |
| `provenance/ai_use_statement.tex` | `8039ad338289f0d637224db1284aaa5c01e2cd7744b881c041bb16378ecc62e1` |
