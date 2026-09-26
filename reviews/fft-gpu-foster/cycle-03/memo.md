# GPU extension: Foster review cycle 3

## Recommendation

No further prose edits are recommended. Retain the current manuscript. The GPU addition explains the execution model, measured cost, and engineering consequence without displacing the paper's central argument about conservative pressure-to-transport transfer. Further stylistic substitutions would add variety without resolving a substantive explanatory problem.

## Contextual assessment

- `paper/main.tex` and `paper/sections/introduction.tex` introduce the physical need for a locally balanced flow rate before the enriched approximation and FFT machinery. The abstract makes a scoped CPU timing claim; it need not enumerate the separate hardware comparison.
- `paper/sections/enriched_formulation.tex`, subsection “Nodal representative domains and the enriched space,” distinguishes the redundant uniform offset from differences between neighboring corrections. The reader can see what enrichment buys: independent cell balance tests and pressure jumps, while the gauge selects a representation. This explanation answers the motivating enrichment question without additional formalism.
- `paper/sections/nodal_integration.tex` explains what nodal sampling misses before defining the implicit-gradient stabilization. Its separate baseline, spectrum diagnostic, and VC–NSNI construction retain their different numerical roles. `paper/sections/transport.tex` then explains how the shared total flux carries phase mass and why conservation alone does not ensure transport accuracy.
- `paper/sections/fft_rkpm.tex:63–118` connects each block of the stabilized pressure equations to its physical or numerical role before explaining transform evaluation with variable mobility. The subsequent solver discussion explains that relaxation converges the same pressure equations within IMPES; it does not confuse the pressure iteration with a change in physical time integration.
- `paper/sections/fft_rkpm.tex:146–159` now moves clearly from the explicitly assembled serial reference to GPU execution. The execution context precedes device residency, setup, and host synchronization. No extra implementation terminology is needed.
- `paper/sections/results.tex:393–461` distinguishes the original CPU study from the same-machine CPU/HIP comparison. The measurement conditions are available before the timing interpretation. The text states both relevant outcomes: GPU FFT beats sparse factorization on the largest tested grid, while CPU FFT–CG remains faster than GPU FFT–CG on these grids. It does not infer a GPU advantage from the sparse comparison or claim an unmeasured crossover.
- `paper/sections/results.tex:451–480` separates field agreement and conservation as implementation checks from the subsequent saturation refinement evidence. The verification categories support the engineering interpretation without treating algebraic balance as proof of accuracy.
- `paper/sections/conclusions.tex:31–52` returns to the practical choice of retaining IMPES with an implicit FFT pressure solve. Hardware limitations are stated in terms of the measured grids, and the closing paragraph identifies constructive extensions and the basis supplied by the present method.

The root compilation graph, notation definitions, principal sections, conservation/FFT/reproduction appendices, and end matter were inspected for whole-paper continuity. No additional equation, notation, citation, or numerical change is proposed by this editorial review.

## Review method and limits

Applied the local `foster-engineering-reviewer`, `foster-technical-prose`, and `manuscript-narrative-review` skills and the narrative checklist. Read repository authority and maintenance policy; the Git manuscript freeze is true. The author profile is the abstract explanatory guidance in `foster-technical-prose`; no private writing samples were used. This review does not depend on prior acceptance counts.

Ran `python3 .agent/shared/tools/review_scan.py` separately on the root, FFT section, results, and conclusions. All scans exited successfully. Root, results, and conclusions returned no findings. The FFT scan returned two manual-delimiter candidates in its existing display at line 50; neither warrants a prose revision. The scans are triage, not scientific-correctness evidence.

All 20 captured TeX files, including generated tables and the AI disclosure, were verified byte-identical before and after the review. This agent changed only this memo in the repository. No build, rendered-page inspection, numerical test, or new runtime experiment was performed by this review-only agent; disposition, build, visual inspection, and structural invariants remain the parent cycle's responsibility. This memo supplies editorial evidence only, not new implementation, analytical, convergence, or physical validation.

## Verified TeX SHA-256 inventory

- `paper/defs.tex`: `e85d5bf9482be91c5b27a27c4b03fe1aa395938d4bae1c2dbb76600ea4da0be3`
- `paper/generated/conservation_table.tex`: `5a4c6f4b85ff8e1eca8458be1eacbd2d3f4a049d0dd4af8bfe0cac92465a49c4`
- `paper/generated/convergence_table.tex`: `50dd472d4824905428dec5647f4cbf47a66fe698e780c001bf845f1bd7968ccd`
- `paper/generated/fft_timing_table.tex`: `9eb14392476299e963b62d84ba6f493e850423920e20bee5c07cc1257e411004`
- `paper/generated/formulation_comparison_table.tex`: `0152bd654bca5796d3393cd9d058a96d1bd683ba818f194495fbed784f76a736`
- `paper/generated/results_macros.tex`: `5026bbccae702bdbb2c70c161ced3d9f026e9adfc02918197c9cd6ae2df39288`
- `paper/main.tex`: `22085d88de4274c54679dba06b7af545bcd0e3efb409048cfb99e6b1f5ca26c1`
- `paper/sections/acknowledgements.tex`: `72f0a7aa4d8f0aa33acf852da6272de847bd70b2331c2e0d397f6daf77d76a74`
- `paper/sections/conclusions.tex`: `3fda495bcd065d48f08cc101e3eb637d2d2f7a05b8ad331fa1ebeb47bad277fa`
- `paper/sections/conservation_appendix.tex`: `06cc9da6a49cf9021c78292ff75718deecfcfe74693fb3e72d98cd7d381a4dc6`
- `paper/sections/declarations.tex`: `f820838f4b6c137624834e17767f20343e52c6b54217d7186424496e997f2d5e`
- `paper/sections/enriched_formulation.tex`: `be14297494cb2cda3c9ee24f5b52f79a8c9c4d19f9a2bafec66d9979d51ecff1`
- `paper/sections/fft_appendix.tex`: `154fc7394faa9397be7b473e44c924028061d6b7f6c66d58dabebe2f6f2a626e`
- `paper/sections/fft_rkpm.tex`: `a33a43b8757c5ebf1bd650f173c7a242f5db48d39c78ccd842b6ce31dcd5216e`
- `paper/sections/introduction.tex`: `ddf748e3f942cdf7c98ddb01825aa42efedeee3dc14bd1777c281c45c3894120`
- `paper/sections/nodal_integration.tex`: `8a0926d256bb97bc0c661a5d22736109b69de3c9d2201f6a0be6de22797033e4`
- `paper/sections/reproduction_appendix.tex`: `0c58a8e5a6a7bb132e4afabf72cc20d1f4ab8bf0a416f7cc288ebfd9be0639e0`
- `paper/sections/results.tex`: `042dc2834894b62436e07c973e68f3182639c3a722534dcb4d7ff06bcb4c7686`
- `paper/sections/transport.tex`: `4ac9bf2c1ca88df5e8fcd94c21e2621489d4d79ce5a7416715cdee328a42d286`
- `provenance/ai_use_statement.tex`: `cdbebfcbd24d0b274c9e1dcbf282d9fc58c490e2ce3b60c3a036e0fd2ae19e85`
