# Final independent simulated peer review: engineering exposition, notation, and claims

This is simulated AI peer review for the CMAME manuscript, not journal acceptance or human author approval. I reviewed this candidate independently without consulting other reviewer reports, historical verdicts, or review history inside the supplement.

## Snapshot and checks

- Snapshot: `.agent-runtime/reviews/fft-gpu-final-01/snapshot`.
- Declared publication revision: `7bf2cfa15c36c273188675d39f084b7a3041d87c`; recorded numerical revision: `1b1493a`.
- Manifest SHA-256 independently computed before and after review: `31f333bd25b8cbf8938a3c9f9a48ce2edb54940b30f3f968f408b614257a0008`.
- All **135** manifest entries were individually hashed before and after review: no missing files or mismatches. The snapshot was not modified.
- Read the complete manuscript source, including abstract, all substantive sections, appendices, and declarations; extracted the rendered PDF text. Rendered and visually inspected PDF pages 19–20 in `/tmp/gpu-final-exposition-render`, covering the displacement figure, original CPU timing table/figure, same-host GPU timing table, and accuracy discussion. These elements are legible, contained within the page, and consistent with their captions.
- Searched the frozen build log for overfull boxes, undefined references, and multiply defined references: none found.
- Read `docs/HAMILTON_GPU.md`, generated Hamilton macros, and the two archived comparison JSON artifacts. Independently recomputed all 18 runtime medians from raw samples, confirmed both result pass flags, matched grid/solver/step/iteration counts across devices, and recomputed the maximum CPU/HIP saturation difference as `9.992007221626409e-16`. The displayed table values and corresponding claim agree with those records.
- Initial use of `python` failed because that executable is absent; the complete before/after hash and data checks were performed successfully with `python3`. An attempted standalone Hamilton generated-file read found no such file; the actual macros were then inspected in `paper/generated/results_macros.tex`.

## Assessment

The opening sections establish the engineering need before developing the algebra: pressure flux must balance each control volume before carrying phase transport. The enrichment explanation in `paper/sections/enriched_formulation.tex`, subsection “Nodal representative domains and the enriched space,” now resolves the apparent redundancy directly. Only the uniform offset can be transferred between components without changing the field; differences of cell corrections still supply pressure jumps and independent local balance tests. The gauge is clearly separated from the physical pressure datum. This answers why enrichment is useful without implying that adding a redundant global constant alone creates conservation.

The manuscript distinguishes boundary smoothing, the gradient-difference spectrum diagnostic, and actual VC–NSNI implicit-gradient stabilization. Section 3 identifies the derivative of the implicit-gradient field and explains what information it restores between nodal samples. Section 5 carries that term, both consistency couplings, and the penalty into the complete periodic operator. The discussion makes clear that Fourier transforms apply fixed translated operators while variable mobility is multiplied in physical space. The resulting computational claim is scoped to a uniform periodic lattice, with nonperiodic boundary calculations separately identified.

The pressure-relaxation comparison remains within IMPES. Artificial iteration time is explicitly distinguished from physical fluid compressibility, and both iterative approaches converge the same pressure residual before using the same saturation update. Sparse LU is an assembled reference, not a claim that every conventional solver has its cost. The manuscript also acknowledges fixed support size and implementation-dependent crossover behavior.

The GPU addition reports the scientifically important negative result plainly: on these grids, CPU FFT–CG remains faster than GPU FFT–CG. The GPU advantage over sparse LU on the largest grid is not presented as an advantage over CPU FFT. The Hamilton table retains both sparse batch medians, states exclusions from the timed region, and discloses concurrent display/system activity. Device execution is called AMD HIP/ROCm rather than NVIDIA CUDA. The same-host accuracy comparison is implementation evidence, while the manufactured, analytical, and refinement studies are separately described. No physical validation or universal GPU crossover is claimed.

The narrative and figures therefore support an engineering paper with a complete computational example, rather than an operator identity presented as an application result. The limitations in the conclusions agree with the evidence and do not overextend the results to irregular-cloud FFT acceleration, arbitrary boundary conditions, or experimental flow prediction.

## Required changes

None.

## Optional notes

- **GFE-O1 — `paper/sections/fft_rkpm.tex:17–20`.** The sentence says that the moment matrix and correction depend on the coordinate difference and local arrangement. The intended lattice translation statement is clear from the following equation, but the moment matrix itself has no particular shape-function index `J`. A future polish could state directly that the moment matrix is identical at equivalent lattice locations and that the shape-function correction depends on the relative coordinate. This is an exposition refinement, not a defect in the stated translation identity.
- **GFE-O2 — `paper/sections/declarations.tex`, Data availability paragraph.** The broad sentence that the repository verification target “regenerates the data and the figures” could explicitly distinguish default CPU regeneration from auditing the archived optional GPU experiment. The detailed `docs/HAMILTON_GPU.md` already makes this distinction accurately. Adding that qualification to the short declaration would help a reader who consults only the availability statement; it does not change the reported scientific evidence.

## Limits of this review

This review did not rerun Hamilton measurements, restore the supplement, or independently reproduce the entire numerical suite. The targeted raw-data checks verify the reported comparison, not hardware isolation or repeatability on another device. I did not conduct a new full-text bibliography audit or claim a general coercivity proof. Those limits do not undermine the scoped exposition and claims assessed here.

ACCEPT
