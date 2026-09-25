# Independent simulated CMAME peer review — engineering exposition, notation, and claims

Round: fft-round-02. This is simulated AI peer review, not journal acceptance.

Snapshot: `.agent-runtime/reviews/fft-round-02/snapshot`.
Declared and observed SHA-256 of `SNAPSHOT.sha256`: `aa15c6c9058bf9039a3f0bf63d3f491e82f26fb2652c268068af0fa351d6855f`.

## Integrity and scope

I read `REVIEW_SCOPE.md` and the acceptance-cycle skill. Before and after review, `sha256sum -c SNAPSHOT.sha256` verified all 117 listed files with no missing files or mismatches; the manifest digest matched the declared identifier on both checks. I read the frozen manuscript, relevant implementation and recorded artifacts, and visually inspected compiled PDF pages 19–20 at the manuscript figure proportions. Temporary PDF text and page images were written under `/tmp`; the snapshot was not modified. No other reviewer reports or previous verdicts were consulted. This review did not independently rerun the numerical suite and does not claim a new experimental or hardware validation.

## Assessment

**E-01 — The engineering argument is self-contained.** Locations: `source/paper/sections/introduction.tex`, paragraphs 1–5; `source/paper/sections/enriched_formulation.tex`, lines 3–15, 79–119, and 181–247. The manuscript starts with the practical consequence of local pressure imbalance for transport, explains why cell-indicator tests provide the missing balance equations, and distinguishes the smooth reconstruction from the pressure correction. It explains the redundant constant representation and separates its gauge from the physical pressure datum. The smooth equation retains the adjoint lifting, so readers are not led to mistake enrichment for a postprocessing correction. Boundary-inclusive shared fluxes and the accuracy limits of conservation are stated explicitly. Verification category: implementation and analytical argument.

**E-02 — The full FFT stabilization and coupling are described.** Locations: `source/paper/sections/nodal_integration.tex`, subsection “VC-NSNI volume operator”; `source/paper/sections/fft_rkpm.tex`, lines 62–155; `source/paper/sections/fft_appendix.tex`, final paragraph. The implicit-gradient field and its derivative are defined before use; the distinction from an ordinary shape-function Hessian is clear. The periodic volume block includes the cell-moment stabilization, and the coupled matrix displays both off-diagonal terms and the jump penalty. Physical-space mobility multiplication and conjugate-symbol transpose application make the heterogeneous operator intelligible without assuming Fourier diagonalization of heterogeneous material. The mean-mobility block inverse is identified as a preconditioner. Pressure relaxation is accurately presented as an alternative elliptic iteration inside the same IMPES method. Verification category: implementation, supported by recorded operator equivalence.

**E-03 — Accuracy and refinement evidence are adequately scoped.** Locations: `source/paper/sections/results.tex`, manufactured Darcy subsection, analytical Buckley–Leverett subsection, and final periodic-displacement paragraphs; `source/paper/sections/reproduction_appendix.tex`, recorded setups and coupled periodic setup. The baseline error is a relative, volume-weighted total nodal pressure error; the periodic manufactured error is absolute RMS pressure error; saturation errors are absolute mean and RMS differences. These distinctions are explicit. The periodic manufactured source, domain, mobility, and grids are specified. The saturation studies state the fixed spatial-study timestep cap, fixed temporal-study grid, finer references, common final time, and coincident-location sampling. The text correctly limits the resulting claim to convergence against numerical references, alongside the separate analytical transport comparison. Verification categories: analytical and convergence; no physical validation is claimed.

**E-04 — CPU timings are interpretable and visually legible.** Locations: `source/paper/sections/results.tex`, Table 7 and Figure 3; `source/paper/sections/fft_rkpm.tex`, lines 139–164; `source/rkpm/periodic_transport.py`, lines 52–109; `source/validation/scripts/check_periodic_flow.py`, solver-comparison loop. The same discrete operator, evolving mobility, transport method, and pressure residual target support the accuracy-matched comparison. The sparse reference is explicitly assembled and refactorized as mobility changes; the FFT methods include their pressure iterations. The paper states that time-stepping runtimes exclude setup and final field reconstruction, consistent with the timer boundaries I inspected. Three repetition medians and iteration/factorization counts are reported. Figure 3 has readable, nonoverlapping control-volume ticks and clear solver labels; the displacement panels and their pressure/saturation time-level caption are also legible. The limited grid range supports the stated “larger tested grids” conclusion, not a universal crossover claim. Verification categories: infrastructure/timing and implementation.

**E-05 — Claims respect CPU and periodic-domain scope.** Locations: `source/paper/sections/fft_rkpm.tex`, lines 153–172; `source/paper/sections/conclusions.tex`, final paragraph. The manuscript does not convert CPU timing into a GPU speedup or imply a measured device run. Physical boundaries and irregular clouds remain outside the accelerated periodic solve. Gravity, capillarity, and experimental comparisons are stated as future extensions. Verification category: scope assessment; GPU and physical validation remain unestablished.

## Required changes

None from this review.

## Optional notes

**E-O01 — Mention the iterative initial guess in the timing description.** Locations: `source/paper/sections/fft_rkpm.tex`, subsection “Implicit solution and pressure relaxation”; `source/rkpm/periodic_transport.py`, lines 57–73. The code supplies the preceding pressure solution as the next iterative initial guess. A brief sentence would make the reported iteration counts easier to interpret without consulting the implementation. This is a reporting enhancement, not a fairness defect: reusing the preceding pressure is a reasonable part of the tested implicit algorithm, the relevant code is supplied, and the manuscript already restricts its timing conclusions to these implementations.

The engineering exposition, numerical evidence categories, figure presentation, and scope of claims are suitable for the stated computational-method contribution. No mandatory exposition revision is needed for this immutable candidate.

ACCEPT
