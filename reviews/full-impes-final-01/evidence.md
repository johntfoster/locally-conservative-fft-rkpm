# Independent simulated peer review: numerical evidence and reproduction

Candidate: `a3495284bb9fd671be77790d6d753b401f08a2fd`.
Snapshot: `.agent-runtime/reviews/full-impes-final-01/snapshot`.
Declared and independently observed SHA-256 of `SNAPSHOT.sha256`:
`a242ea4425304f44de1e6fedf8f54f78418fef04e19f72cf5171f465c8d124df`.
All 260 entries verified before and after review, with no missing files or mismatches. This is simulated AI peer review, not journal acceptance. No other review reports, verdicts, or acceptance counts were consulted.

## Required changes

None identified within the numerical-evidence, source-fidelity, and reproduction scope.

## Findings and evidence

**EVID-01 — Full-run claim and timing scope are supported (implementation evidence).** Locations: `paper/sections/results.tex:536–603`, `paper/main.tex` abstract, `paper/sections/conclusions.tex`, `experiments/hamilton_full_impes/run.py`, and `rkpm/periodic_transport.py:54–121`. The million-node study is correctly separated from the three-repeat initial-state pressure study and from small-grid complete trajectories. The complete study has one measured run per solver/device after a separate one-step warmup. The timed loop includes changing mobility, previous-pressure initialization, pressure solves, flux and saturation updates, conservation diagnostics, synchronization, and observation overhead; setup and final reconstruction/transfer are excluded. Pressure time is nested within total time. The recorded `cuda` device is explicitly HIP on AMD Radeon 8060S. Single-run and one-thread restrictions are stated rather than implying a variability estimate or general hardware crossover.

Independent arithmetic from the four raw result records gives CPU/GPU total-time ratios 5.205922522660078 for CG and 5.645218407293657 for relaxation. Pressure accounts for 98.59397444571382%–99.81882184651868% of the recorded time, supporting the stated dominance. All four histories contain 1073 steps and reach time 0.02 to floating-point accuracy. Accumulated pressure iterations match each history; the one-iteration CPU/GPU relaxation difference is preserved in the table.

**EVID-02 — Raw fields and scientific-source identity support implementation agreement.** Locations: `validation/hardware/hamilton-full-impes-20260928/run-01/`, `scripts/check_full_impes_evidence.py`, `rkpm/spectral_pressure.py:71–122`. The raw-field audit passes with all four full-size finite pressure, saturation, permeability, and source arrays. Independent calculations reproduce the maximum final saturation difference 1.7749432479341465e-10 and pressure difference 5.383390955238099e-11 relative to CPU CG. I separately reconstructed the prescribed million-node permeability and normalized periodic source fields and compared each archive against them, and checked pressure means. Every numerical-source hash also matches its blob at the archived source revision `1b1493a880621f83b1dac4b8dc2e7d516112ebf1`; the wrapper hash matches its protocol.

The recorded maxima are true pressure residual 9.999644768863816e-11, cell-balance residual 3.155331096506792e-14, and water-inventory discrepancy 1.5265566588595902e-15. The solver explicitly rechecks its true residual before accepting. The manuscript correctly distinguishes last-step pressure from post-update saturation. These are implementation/conservation observations; they are not independent discretization-error or physical-validation estimates.

**EVID-03 — Artifact-to-manuscript generation is coherent (infrastructure and implementation evidence).** Locations: `validation/scripts/emit_paper_macros.py:439–475`, `experiments/hamilton_full_impes/report.py`, `tests/test_full_impes_evidence.py`, `paper/generated/`, PDF Table 10 and Figure 5. Macro and table regeneration and the full-run report/CSV regeneration produced no tracked text differences. Generation requires the archive, scientific parameters, source hashes, history consistency, and successful comparisons; the figure/report additionally verify raw fields. Corruption tests exercise missing data, source changes, failed/inconsistent histories and results, timing, residuals, and changes to the common physical problem. The generated figure uses GPU CG saturation and seconds-to-minutes conversion for the complete timing partition.

**EVID-04 — Offline restoration and scoped independent checks succeed (infrastructure evidence).** Locations: `scripts/package_supplement.py`, `docs/SUPPLEMENT.md`, `Makefile`, `scripts/validate_repository.py`. I restored the supplement without a repository server into `/tmp/impes-evidence-final-mymlh4nj/checkout`; restoration verified 669 files, the exact candidate, and workflow pin `74309a56c009d65aa83f7729e6775fb8fea340ce`. Only this scratch checkout was used for execution. No snapshot files were changed.

Using the installed `locally-conservative-fft-rkpm` Python environment:

- `python scripts/check_full_impes_evidence.py`: passed histories, hashes, and raw fields.
- `python scripts/check_scaling_evidence.py`: passed separate initial-pressure evidence and independently recomputed field differences.
- `python -m pytest -q tests`: 110 passed in 22.85 seconds.
- `python validation/scripts/emit_paper_macros.py`: passed; generated numerical text unchanged.
- `python experiments/hamilton_full_impes/report.py`: passed; report/CSV unchanged; regenerated figure.
- `make paper`: passed, 31 pages; no warnings or overfull boxes found in the resulting log.
- After `python scripts/update_validation_provenance.py`, `python scripts/validate_repository.py`: all artifact, generated-output, manuscript, and provenance audits passed.

The first repository audit after scratch figure/PDF regeneration correctly rejected stale provenance for those newly generated build artifacts; refreshing provenance resolved it. This is expected enforcement, not an original-candidate failure. The frozen and rebuilt PDF text differ only in extraction of the en dash in the regenerated figure title (`FFT CG` versus `FFT–CG`), not in numerical or manuscript content. Rendered pages 22–23 were inspected: the timing table, scaling figure, full-run saturation/cost figure, and refinement table are legible and consistent with the surrounding claims.

## Optional notes

No optional revision is requested. Further repeated timing and other-device experiments would extend the evidence, as the manuscript already states, but are not prerequisites for its restricted single-run claim.

## Limits and evidence categories

I did not rerun any hardware trajectory, recreate the dependency environment from downloads, or rerun the expensive full `make reproduce` numerical-validation chain. The independent scope instead combines offline restoration, all 110 tests, both large-grid archive audits, additional raw-field/source reconstruction, generation agreement, PDF rebuild, and repository audits. This checks the changed performance evidence and its reproduction path without pretending to remeasure Hamilton timings. Full per-step spatial fields are not archived, so trajectory-wide residual and inventory maxima are checked through the recorded outputs and source logic, not independently recomputed at every historical state.

The manuscript distinguishes infrastructure checks, implementation equivalence/conservation, analytical Buckley–Leverett comparison, and pressure/transport convergence studies. No physical or experimental validation is claimed. The million-node results support the stated implementation and performance comparison, not universal speedup or additional convergence evidence. No substantive numerical-evidence inconsistency was found.

ACCEPT
