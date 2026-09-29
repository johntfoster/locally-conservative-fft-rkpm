# Independent simulated peer review — derivation and correctness

Round: `full-impes-01`. This is simulated AI peer review, not journal acceptance.

Snapshot: `.agent-runtime/reviews/full-impes-01/snapshot`.
Declared and independently confirmed SHA-256 of `SNAPSHOT.sha256`:
`a120e5e163da9bfa2beb1a936827cad73ca50f3de1f1109b4e006568ed04a463`.

## Integrity and scope

I read `REVIEW_SCOPE.md` and verified the manifest digest and **all 260 listed files**, including the PDF and supplement archive, before review. I repeated the complete check after review: all 260 entries passed, with no missing files or mismatches, and the manifest digest was unchanged. I did not modify the snapshot or consult other reviewers or prior review reports. Executable checks used a separate writable copy at `/tmp/derivation-full-impes-01/source`.

I reviewed the manuscript root, definitions, all included scientific sections and appendices, the results macros relevant to the new claim, and the associated numerical implementation. I used the derivation-auditor workflow and its surface scanner to trace dependencies. I inspected the compiled PDF text and visually inspected PDF page 12 (complete pressure blocks and relaxation), page 22 (scaling and complete-run table), and page 23 (million-node displacement and refinement). This is not an exhaustive page-by-page visual typography audit.

## Required findings

None. I found no demonstrated mathematical or implementation defect requiring revision within the stated scope.

## Derivation and evidence findings

**D1 — Local conservation and boundary reactions are consistently derived.** Locations: `source/paper/sections/enriched_formulation.tex`, baseline weak form and boundary-inclusive balance; `source/paper/sections/nodal_integration.tex:170–201`; conservation appendix. The cell-indicator test removes broken-gradient terms and the adjoint lifting while retaining the consistency and penalty fluxes. The prescribed orientation reverses both the normal and correction jump, yielding opposite contributions to adjacent cells. The Nitsche boundary lifting is retained in the baseline flux. For the separate constrained formulation, the positive reaction contribution agrees with the first bordered-system row, and distributing a boundary-group reaction by facet length recovers its entire cell-row contribution. The smooth-coefficient mean condition has no cell-row component. The manuscript correctly distinguishes conservation of the nodally integrated source from quadrature accuracy and distinguishes the two physical-boundary treatments. Category: analytical derivation, supported by implementation tests.

**D2 — The FFT operator retains the actual stabilization and both enrichment couplings.** Locations: `source/paper/sections/nodal_integration.tex:97–134`; `source/paper/sections/fft_rkpm.tex:61–118`; `source/rkpm/nsni.py`, `source/rkpm/periodic_flow.py`, `source/rkpm/spectral_pressure.py`. The implicit derivative differentiates the window, polynomial, and moment inverse. The tensor indices in the stabilization match the stated gradient of each implicit component. On the periodic square, the corrected-gradient residual vanishes; the resulting smooth block is symmetric and the cross blocks are transposes. The face divergence is the cell-indicator block. Spatially varying mobility is inserted between forward and adjoint stencil actions rather than substituted by a constant Fourier multiplier. Only the preconditioner uses mean mobility. The two constant modes are projected out consistently in both Fourier and sparse solutions. Categories: analytical derivation and implementation.

**D3 — IMPES, sources, timestep restriction, and conservation are compatible.** Locations: `source/paper/sections/transport.tex`; `source/paper/sections/reproduction_appendix.tex`, coupled setup; `source/rkpm/periodic_transport.py`. The upstream phase fraction is shared by both cells. Production enters both the phase sink and the outgoing-flow timestep scale. For the quadratic law, the stated derivative bound follows from the positive minimum of the mobility denominator and the bound on the derivative numerator. Evolving saturation updates mobility before each pressure solution; the previous coefficient solution initializes the next solve. No post-update clipping or cellwise inventory correction is used. The saved pressure and saturation refer to different sides of the last explicit update, exactly as disclosed. Categories: analytical transport structure and implementation; the separate manufactured and refinement studies address accuracy.

**D4 — The new complete-run claim is supported at its stated scope.** Locations: `source/paper/sections/results.tex:536–603`, abstract, conclusions; `source/experiments/hamilton_full_impes/run.py`; archived `run-01` protocol, histories, results, and fields. Each of four trajectories reaches time 0.02 in 1073 transport steps. The archived runtime ratios recompute to 5.205922522660078 for CG and 5.645218407293657 for relaxation. The maximum archived true relative pressure residual is 9.999644768863816e-11. The raw final arrays reproduce the recorded maximum saturation and pressure differences, 1.7749432479341465e-10 and 5.383390955238099e-11. The pressure iteration totals retain the one-iteration CPU/GPU relaxation difference rather than silently asserting identical counts. The full trajectories are clearly separated from three-repeat initial-state pressure measurements. Single-run scope, one CPU thread, HIP/ROCm hardware, and timing exclusions are disclosed. These results establish implementation agreement and measured performance on this host, not a universal speedup or physical validation.

## Optional note

**D5 — A short positivity rationale would strengthen the solver explanation.** Location: `source/paper/sections/fft_rkpm.tex:120–139`. An optional sentence could connect CG to the periodic symmetric operator and the chosen penalty. Weighted Cauchy–Schwarz bounds the face average term by adjacent mobility-weighted gradient energies; completing the penalty square leaves a nonnegative gradient contribution for a sufficiently large penalty, with stabilization controlling additional smooth modes. The existing tested positive spectrum, checked Fourier determinants, and explicit scope limitations are adequate for the present computational claims. This is an explanatory suggestion, not a required correction or a request for an unrestricted coercivity theorem.

## Actual checks and limitations

- Infrastructure: initial and final `sha256sum -c SNAPSHOT.sha256` passed all 260 entries; the independently computed manifest digest matched the declared value both times.
- Implementation/analytical/convergence: with the recorded conda Python and one-thread settings, `python -m pytest -q tests/test_periodic_flow.py tests/test_named_formulation.py tests/test_assembly.py tests/test_full_impes_evidence.py` passed **45 tests in 11.06 seconds**. These include independent sparse/FFT actions, constrained patch and reaction balance, implicit-gradient finite differences and tensor energy, periodic manufactured pressure refinement, and evolving-mobility three-solver transport agreement.
- Implementation/provenance: `python scripts/check_full_impes_evidence.py` passed the full million-node protocol, source hashes, complete histories, internal archive hashes, and all final raw-field comparisons.
- An initial generic `python` invocation was unavailable on the non-login shell; rerunning with `/home/jfoster/miniconda3/envs/locally-conservative-fft-rkpm/bin/python` succeeded. No scientific check was weakened.
- I did not rerun the long million-node trajectories, execute HIP hardware, independently measure timing variability, or repeat the full reproduction chain. The archive audit verifies internal consistency and source correspondence; it cannot independently attest every intermediate million-node field or the original wall-clock measurements. I did not conduct a fresh full-text literature/citation audit. No physical-validation claim is made or inferred.

ACCEPT
