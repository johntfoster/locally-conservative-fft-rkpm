# GPU extension: Foster review cycle 2

## Disposition recommendation

No further prose edits are recommended. The cycle-1 clarification at `paper/sections/fft_rkpm.tex:153` now identifies GPU execution before describing device residency. The change closes the transition from the serial sparse reference to the GPU implementation without adding unnecessary terminology. The current prose should be retained rather than rewritten for variety.

## Contextual review

- `paper/main.tex` and `paper/sections/introduction.tex` motivate the method through balanced pressure fluxes and phase transport. They introduce the approximation, integration issue, and repeated pressure cost in that order. The abstract's CPU timing statement is scoped correctly; adding a hardware inventory there would obscure the principal contribution.
- `paper/sections/enriched_formulation.tex` explains that the uniform offset is redundant while differences between neighboring cell corrections supply pressure jumps and independent balance tests. This answers why enrichment is useful before the gauge is imposed. The physical role of each approximation component remains understandable without an additional theorem or notation.
- `paper/sections/nodal_integration.tex` and `paper/sections/transport.tex` establish the roles of stabilization, interface fluxes, and the conservative saturation update before their numerical use. The explanations distinguish conservation from approximation accuracy and timestep stability. Their existing mathematical detail serves the construction and requires no added editorial scaffolding.
- `paper/sections/fft_rkpm.tex:120–159` explains both pressure solvers as ways to converge the same equations within IMPES. The serial reference and GPU execution paragraphs follow naturally. The new opening explicitly introduces the execution context, then identifies setup, device work, and scalar synchronization. No mathematical or algorithmic claim needs rewriting.
- `paper/sections/results.tex:389–461` moves from the recorded CPU timings to a same-machine CPU/GPU comparison with its own warmup, thread controls, timing exclusions, and system-activity qualification. The two timing tables have distinct purposes. The discussion states the measured outcome directly and does not confuse faster execution than sparse factorization with faster execution than CPU FFT. The unmeasured larger-grid crossover is left open.
- `paper/sections/results.tex:451–480` connects field agreement, iteration counts, balance, and inventory to implementation verification before turning to spatial and temporal refinement. This is a useful distinction in evidence, not an interruption in the engineering narrative.
- `paper/sections/conclusions.tex:31–52` ties the timing results back to retaining an implicit FFT pressure solve within IMPES. Its GPU statement remains limited to the tested grids. The final paragraph states the extensions and ends constructively with the conservative flux and reproducible examples.

## Method, scan, and preservation

Read local authority, maintenance policy and the frozen-state setting (`research.manuscriptFreeze=true`), the root and notation definitions, principal manuscript sections and appendices, and the requested three skills with the narrative checklist. The author profile used is the abstract explanatory guidance in `foster-technical-prose`; no private author samples were sought. This is a review-only memo and does not rely on peer-review votes.

Ran `python3 .agent/shared/tools/review_scan.py` independently on the root, FFT section, results, and conclusions. Root, results, and conclusions report no findings. The FFT section reports two manual-delimiter flags on line 50 in an existing mathematical display; these do not warrant a prose edit. Automated triage is not a scientific-correctness check.

All captured TeX source hashes below were verified byte-identical before and after review. No source, equation, label, citation, number, or implementation was changed. No numerical experiment, PDF build, or rendered-page inspection was performed by this review-only agent; the parent cycle performs build and visual checks after disposition. This memo adds editorial evidence only, not analytical, convergence, physical-validation, or timing evidence.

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
