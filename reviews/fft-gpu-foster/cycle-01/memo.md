# GPU extension: Foster review cycle 1

Reviewed publication revision `9d418a08a33626abe62482b5db6202af8ab48c82`.
Scope: review only, whole-paper engineering narrative with emphasis on the GPU extension. No manuscript edits authorized to this reviewer or applied.

## Focused recommendation

**F1 — Low priority, useful local clarification.** At `paper/sections/fft_rkpm.tex:153–156`, “The batched FFT implementation also keeps pressure and transport arrays on the device” introduces “the device” before identifying GPU execution. The preceding sentences describe the serial reference and timing boundaries, so the execution context changes without an explicit subject. Replace the opening with:

> For GPU execution, the batched FFT implementation keeps pressure and transport arrays on the device. Fixed operator symbols are prepared on the CPU during setup; subsequent transforms, material products, and vector updates use the device.

Retain the following scalar-convergence sentence and table reference. This identifies the execution choice before its implementation details, without changing the residency or setup claims. No equations, labels, numbers, or citations need change. This is the only recommended prose edit; it is not a scientific acceptance blocker.

## Contextual findings

- The abstract and introduction start with the physical need for balanced pressure fluxes in phase transport. The enriched-space explanation distinguishes uniform representation freedom from independent correction differences and local balance tests. This directly answers why enrichment remains useful after removing the redundant constant.
- `paper/sections/fft_rkpm.tex:4–11` motivates repeated pressure work through evolving mobility before introducing translated operators. Lines 63–118 identify the complete stabilized operator and then explain how variable mobility is retained. The equations serve the engineering explanation; no added derivation scaffolding is needed.
- `paper/sections/fft_rkpm.tex:120–145` clearly distinguishes pressure relaxation from physical-time transport. Retaining the same saturation update and pressure residual criterion makes the comparison interpretable. Do not recast relaxation as a different compressible flow model.
- `paper/sections/results.tex:414–461` reports same-machine hardware, warmup, thread settings, timed boundaries, and system activity. It states the decisive outcome directly: CPU FFT–CG remains faster on these grids; comparison with sparse LU does not demonstrate a GPU advantage. The single-action observation is scoped to recorded cases. The text avoids inferring an unmeasured large-grid crossover or NVIDIA execution from the software option name.
- The source labels CPU/GPU field agreement and conservation as implementation evidence, distinct from analytical and convergence studies. The subsequent refinement discussion preserves that distinction.
- `paper/sections/conclusions.tex:31–52` retains the engineering consequence—an implicit FFT pressure solve within IMPES—and ends constructively with the conservative flux and reproducible examples. GPU scope is neither hidden nor overstated. No revision is needed there.
- The abstract need not enumerate every hardware observation. Its CPU timing statement remains scoped and the GPU comparison is developed where its measurement conditions can be stated.

## Method and preservation

Read local authority (`AGENTS.md`, `VISION.md`, manifest and profile), the three requested skills and narrative checklist, root and notation definitions, all principal sections, and conservation/FFT/reproduction appendices. The author profile used is the abstract prose guidance in `foster-technical-prose`; no private writing samples were sought.

Ran read-only `review_scan.py` on `paper/main.tex`, `paper/sections/fft_rkpm.tex`, `paper/sections/results.tex`, and `paper/sections/conclusions.tex`. The root, results, and conclusions scans report no findings. The FFT scan reports only two manual-delimiter flags at line 50; these belong to an existing equation and warrant no prose change. The scan does not establish scientific correctness.

All 19 captured root, section, and generated TeX source hashes were unchanged after this review. No mathematical, citation, numerical, or implementation changes were made. No build, numerical experiment, or rendered-PDF inspection was performed by this review-only agent; the parent cycle is responsible for those checks after disposition. This memo is an editorial review, not a new analytical, convergence, physical-validation, or runtime verification claim.
