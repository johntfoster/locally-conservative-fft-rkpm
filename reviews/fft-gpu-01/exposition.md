# Independent exposition review: fft-gpu-01

This is simulated AI peer review for CMAME, not journal acceptance. The review concerns the immutable candidate specified in REVIEW_SCOPE.md. I did not consult other reviewer reports, prior verdicts, or acceptance counts.

## Snapshot integrity

The SHA-256 digest of SNAPSHOT.sha256 is `c2b4b09adfa9e2f58355fe0c602c93ef3afc13125ef0763ec8e6f2237bbb06f5`, matching the requested identifier. All 135 listed files were present and matched their hashes both before and after review. The snapshot was not modified. PDF extraction and rendering used `/tmp/gpu-exposition-review`.

## Assessment

The narrative is appropriate for a computational engineering methods paper. It introduces the need for a conservative pressure flux before the enriched approximation, explains what the extra cell tests accomplish, and distinguishes conservation from accuracy. In particular, the discussion after the pressure decomposition explains why transferring one uniform constant between components does not eliminate the useful nonuniform enrichment. The smooth reconstruction and correction remain coupled.

The stabilization section explains the numerical role of within-cell gradient variation before presenting the implicit-gradient construction. The periodic section retains the actual stabilization, both consistency couplings, and the jump penalty. Its distinction between changing material mobility in physical space and a constant-mobility Fourier preconditioner is understandable. Pressure relaxation is clearly an alternative linear iteration within IMPES, rather than a new physical compressibility model.

The two-dimensional example supplies permeability, pressure, saturation, solver costs, and separate spatial/temporal refinement. Evidence categories and limits are stated: implementation equivalence, analytical comparisons, and convergence are not presented as experimental validation. The same-host comparison properly preserves the unfavorable GPU-versus-CPU FFT finding. Sparse LU batch medians are both represented, and the discussion does not confuse beating sparse factorization with a GPU benefit. HIP/ROCm is explicitly identified; no NVIDIA measurement is claimed. Setup exclusions, scalar synchronization, warmup, and ongoing display activity are disclosed.

## Required changes

None identified within the exposition, notation, claims, and layout scope of this review.

## Optional notes

- **EXP-GPU-01 — Hardware identification beside timing tables.** `source/paper/sections/results.tex:378` and `:414` (Tables 7 and 8, rendered pages 19–20): consider naming the CPU model associated with each timing series directly in the table caption or nearby prose. The second series explicitly identifies its AMD GPU, and the companion `docs/HAMILTON_GPU.md` identifies the Ryzen host, but a reader of the paper alone must look beyond these tables for the CPU identity. Stating that Table 8 is a separate same-host CPU/HIP experiment would also make its relationship to the preceding CPU table immediate. This is an optional presentation improvement: the results are not numerically combined, and no cross-host GPU speedup is claimed.
- **EXP-GPU-02 — Local stencil notation.** `source/paper/sections/fft_rkpm.tex:25`: interpolation is denoted by the local stencil symbol G, whereas the earlier NSNI section uses indexed G for direct gradients and the full periodic system uses S for interpolation. Definitions and subscripts disambiguate the current text, but using a consistent interpolation symbol would reduce the reader’s notation burden. This is not a demonstrated mathematical inconsistency and does not require a change for this candidate.

## Checks performed and limits

Read the manuscript root, introduction, enriched formulation, nodal integration, transport, FFT formulation, results, conclusions, FFT appendix, and reproduction appendix; inspected hardware protocol documentation. Extracted the complete PDF text to check the rendered hardware values and narrative. Visually inspected rendered pages 19 and 20, including the two-dimensional fields, CPU timing table, timing figure, same-host hardware table, and refinement discussion. Figure legends, color scales, table columns, and page margins were legible, with no clipping on those pages. The captured LaTeX log contained no overfull boxes, undefined references, multiply defined references, or LaTeX warnings matching the search. I did not independently rerun the numerical solvers or hardware timings; those are outside this exposition-focused review. No claim of experimental physical validation is made.

ACCEPT
