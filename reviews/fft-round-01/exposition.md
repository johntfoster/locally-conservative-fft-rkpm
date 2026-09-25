# Independent simulated AI peer review: engineering exposition

Candidate: `b063b32`; numerical source: `1b1493a`. Review scope: engineering exposition, notation, claim boundaries, numerical presentation, and suitability of the computational-method contribution for CMAME. This is an independent simulated review, not journal acceptance or a substitute for author review.

## Integrity and method

Before reading the manuscript, I verified that `SNAPSHOT.sha256` has SHA-256 `71c847065f32d457bf875cd3616fcb912041fab64c296191a57d8f5a557824d8` and that all 118 listed files pass their checksums. I read `REVIEW_SCOPE.md`, the frozen authority files, the complete manuscript root and included sections/macros, and the compiled 27-page PDF. I inspected rendered pages 19–20 at enlarged resolution, including both new two-dimensional figures, and checked selected numerical and plotting source to resolve presentation questions. The read-only Foster engineering review scan found no automated flags; the findings below come from contextual review. I used the repository's abstract prose profile, not private writing samples. No other review report or historical acceptance count was read. No frozen or working manuscript was edited, and no numerical generator was executed.

## Assessment

The paper presents a coherent computational-method contribution appropriate to an engineering audience: a locally conservative enriched RK approximation, two explicitly distinguished nodal-integration formulations, and a complete periodic FFT pressure solution coupled to evolving-mobility transport. The introduction explains the physical consequence of pressure imbalance before introducing enrichment. The gauge discussion distinguishes representation freedom from the physical pressure datum. The conservation derivation retains physical-boundary fluxes, and the reaction-flux explanation makes the enriched CWF-II construction intelligible without treating it as an automatic consequence of the cited smooth-space method.

The NSNI discussion explains the missing subcell gradient information before defining its implicit derivative. It clearly separates that stabilization from the gradient-difference spectrum diagnostic. The FFT section retains both enrichment couplings and the actual stabilization, explains physical-space mobility multiplication, and gives a useful engineering interpretation of pressure relaxation. The runtime comparison uses the same spatial equations and IMPES update, with matching saturation fields and a common iterative pressure tolerance. Its claims are limited to the measured implementations and CPU grids. These are substantial strengths.

The evidence categories are mostly explicit and appropriate: operator/solver agreement and balance are implementation verification; manufactured pressure and Buckley–Leverett comparisons provide analytical verification; refinement against a finer saturation solution provides convergence evidence. The supplement and checksum chain provide infrastructure evidence. Physical validation is not claimed. GPU execution remains unverified and no GPU performance conclusion is warranted or asserted.

Two minor but required presentation revisions remain. Neither requires new scientific claims or a new numerical experiment.

## Required revisions

### E1 — Make the periodic convergence checks self-contained

**Locations:** `source/paper/sections/results.tex:359–365`, `403–425`; `source/paper/sections/reproduction_appendix.tex:170–203`.

The manuscript reports periodic manufactured pressure rates without specifying that manufactured pressure, its source, mobility, grid sequence, or error normalization. The periodic transport table gives reference resolution and reference timestep but omits the spatial study's common timestep cap, the temporal study's fixed spatial resolution, and explicit definitions of its two saturation errors. The appendix's general displacement cap is different from the cap used for spatial refinement. Consequently, a reader cannot determine from the paper alone which variable is held fixed in each refinement study or whether the reported norms are absolute or relative.

The definitions already exist in the frozen implementation. `source/validation/scripts/check_periodic_flow.py:62–67` uses the sinusoidal periodic pressure and its source and computes a root-mean-square nodal pressure error. `source/validation/scripts/check_periodic_transport_refinement.py:24–45` records the common spatial cap, temporal grid, coincident-location sampling, mean absolute error, and root-mean-square error. Add a compact setup paragraph and explicit error definitions, with the numerical controls emitted from the authoritative artifacts as required by repository policy. State the evaluation time and distinguish the convergence-study settings from the runtime-study settings. This makes the analytical and convergence evidence independently interpretable without changing its scope.

### E2 — Repair overlapping tick labels in the runtime figure

**Locations:** `source/paper/sections/results.tex:394–400`; `source/scripts/plot_periodic_flow.py:38–54`; compiled PDF page 20, Figure 3.

The logarithmic x-axis labels overlap in both panels, particularly around the labels for two, three, and four hundred control volumes. This is visible in the rendered PDF, not merely a text-extraction artifact. The runtime comparison is a central result and its horizontal scale must be readable at publication size.

Set a sparse explicit tick set, preferably the actual tested control-volume counts, and suppress minor tick labels. Regenerate the figure through its source and rebuild the PDF. Verify both panels at the final inclusion width. Preserve the plotted observations and uncertainty bars.

## Optional improvements

### E3 — Clarify what the reported complete runtime includes

**Locations:** `source/paper/sections/fft_rkpm.tex:147–155`; `source/paper/sections/results.tex:367–399`; `source/rkpm/periodic_transport.py:51–58`, `99–105`.

The caption says setup is recorded separately, and the implementation starts its runtime clock after setup. Thus the comparison is a complete time-marching interval rather than an end-to-end wall-clock measurement including initialization. Make that inclusion boundary explicit in one sentence and consider reporting setup medians beside the runtime table. This would strengthen the engineering cost interpretation, especially on the smallest grid. The existing caveat is sufficient to avoid treating this as a scientific defect.

### E4 — Expand specialized abbreviations at their first substantive use

**Locations:** `source/paper/sections/introduction.tex:42–43`; `source/paper/sections/nodal_integration.tex:26`, `135–145`.

VC–NSNI and IMPES are introduced carefully, but CWF–II and SCNI are not expanded. Give their full method names once and retain the present physical descriptions. This would reduce the prerequisite vocabulary for porous-media engineers who do not work primarily in meshfree integration.

## Recommendation and integrity closure

The necessary revisions are bounded additions to the numerical setup description and one plotting correction. The paper's physical explanation, formulation distinctions, and verification limits are otherwise clear. I recommend minor revision on exposition grounds. This review does not certify every derivation, external citation, or runtime execution independently.

At completion I rechecked the manifest digest and all 118 listed files; all remain unchanged and pass verification.

MINOR REVISION
