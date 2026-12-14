# Simulated peer review, round 6: exposition, notation and claims

This is a simulated AI peer review. It is not journal acceptance.

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman)
Reviewer focus: exposition, notation and claims (report-ID prefix X)

## Snapshot verification

- `sha256(MANIFEST.json)` = `ac062f38cc44601d2e741bffe94fdb429a7501881974202872ea6a8f84510454`, which equals `SNAPSHOT_ID`.
- I re-hashed all 161 files listed in `MANIFEST.json` under `snapshot/source/`. There were 0 mismatches and 0 missing files.
- I read only the snapshot. Analyses ran on a copy in a scratch directory.

## Summary

I read the compiled 34-page PDF from start to finish and checked the rendered pages that hold figures and tables (pp. 17, 18, 21–26). The narrative moves cleanly from problem to method to evidence to conclusions:
- Section 1 states the physical motivation first: a transport step needs fluxes that balance in each cell.
- Sections 2 and 3 open with the physical point before the formalism: the cell constant as a control-volume test function, and integration by parts of an affine flux as the reason for (12).
- The scope limits are explicit and appear where the reader needs them:
  - the Buckley–Leverett benchmark uses the baseline pressure;
  - boundary reaction transfer to transport is not exercised;
  - irregular clouds stay outside the FFT route;
  - the tolerance change in section 6.9 followed a failure and is reported.
- Negative results are reported, not buried:
  - the SCNI perturbed gate fails;
  - the gate cloud's VC–NSNI error rises at n = 64;
  - 1 of 5 clouds diverges, and the cause is stated as unidentified;
  - CSR is faster per application in 15 of 18 cases;
  - the gauge multiplier is nonzero.

All numbers are typeset through generated macros. I found no hand-typed result values; the only literal numbers are method parameters such as ω = 0.8 and the n ≤ 256 memory limit. I traced several macros to their JSON artifacts and they matched (details below).

One claim in the abstract and the conclusions misstates what the GPU measurement compared, so the paper needs a minor revision. The other items are clarity notes.

## REQUIRED changes

**X-01. The abstract and conclusions overstate the GPU comparison by omitting that the CPU baseline is one thread.**
Locations: `source/paper/main.tex:78` (abstract) and `source/paper/sections/conclusions.tex:42`.

- The abstract says the GPU "completes a full displacement on the larger lattices several times faster than the CPU of the same host".
- The conclusions say the GPU is "about 8.47 times, and completes a full displacement 8.80 times, faster than the CPU on the same host".

Every measurement in section 6.10 (tables 8 and 9) compares the GPU with **one CPU thread**. Sections 6.10 and C.4 say so, and the trajectory record does not even log the thread settings (`results.tex:501, 514`). The host CPU is a multi-core AMD Ryzen AI MAX+ 395.

"The CPU of the same host" therefore tells a reader that the integrated GPU beats the whole processor by 8–9×. That was not measured, and a multithreaded FFT could close much of the gap. This is the claim from section 6.10 that readers will quote most, so the qualifier must appear where it is quoted.

Required fix: say "one CPU thread of the same host" in both places. Optionally also note in the conclusions that the trajectory CPU run's thread setting comes from the shared environment rather than from its own record.

## OPTIONAL notes

- **X-O1** (`results.tex:365–366`): "Water spreads from the injection region along the more permeable paths toward the production region."
  - The problem is mirror-symmetric about x = 0.25 and y = 0.5.
  - Along x and along y from the injector, κ = 3^(−cos 2πd) in both directions, so permeability rises identically in x and y.
  - The plume in figure 4 is elongated toward the producer and its periodic image. That is the source–sink dipole, not preferential channeling.
  - Suggest: "Water spreads from the low-permeability injection region toward the production center and its periodic image; the plume elongates along the dipole axis."
- **X-O2** (`results.tex:501` and `:514`): The disclosure that the trajectory record does not log thread settings appears twice, the first time before the trajectories are introduced. Keep only the second instance. Consider adding "(thread setting not recorded in the trajectory artifact)" to the caption of table 8, which states "one CPU thread" as fact.
- **X-O3** (`results.tex:263` vs table 4): The text gives the n = 256 Schur-complement setup as 7.02 s. Table 4 lists "FC setup" 7.98 s, which also includes the box/kernel setup (0.96 s in `fc_darcy_convergence.json`). Say "of the 7.98 s setup, 7.02 s forms the Schur complement" so the reader can reconcile the two.
- **X-O4** (`results.tex:269`): "at the larger sizes the factorization dominates the direct cost". The artifact records only `direct_solve_seconds`, which covers equilibration, LU and the extended-precision refinement loop (`rkpm/cwf.py:118–141`). "the LU solve (factorization and refinement) dominates" matches what was measured.
- **X-O5** (`results.tex:252`): "The balance error grows with n at fixed residual because the residual is normalized by the global load..." This explanation is plausible but untested. "is consistent with" would be more accurate. The 7.48e-13 residual quoted in the equivalence paragraph comes from the refinement study (`FCDarcyMaxResidual` is read from `fc_darcy_convergence`), not from the equivalence runs. Attribute it accordingly.
- **X-O6** (`fc_rkpm.tex:160`): "the interpolant, both gradients, the implicit gradient and all NSNI derivatives" reads as if the implicit gradient were listed twice. Write "both components of the direct gradient".
- **X-O7** (`enriched_formulation.tex:84` vs C.4): Section 2.3 says the boundary uses a "fixed number of subdivisions of each boundary edge". C.4 gives ⌈8L/√(|Ω|/N)⌉, which depends on the edge length and N. Say "a number of subdivisions proportional to edge length over particle spacing (appendix C.4)".
- **X-O8** (`enriched_formulation.tex`, end of 2.3): "The differences between neighboring corrections still carry pressure jumps." This sentence dangles after the gauge discussion. Move it to 2.4 or drop it; 2.4 already states [[p_h]] = c_I − c_J.
- **X-O9** (`nodal_integration.tex:169–171`): "e_V = (V, 0)" is introduced twice in consecutive sentences.
- **X-O10** (`results.tex:147–153`): The definition (46) of ε_bal comes after a long parenthetical about extended versus double precision. Define (46) first, then explain what it measures for direct solves. The value of ε_floor is not given.
- **X-O11** (table 6 / `results.tex:430`): The spatial reference (96²) is only twice as fine as the finest test lattice, and the temporal reference only twice as fine as the finest step. The apparent acceleration in the last interval is therefore partly a reference artifact. The text rightly claims no rate; one sentence saying so would prevent misreading. Also state that the 12, 24 and 48 spatial runs use the same maximum step 1e-4 as the reference; the driver does this, but the text reads as if only the reference does.
- **X-O12** (table 7): The relaxation time 1.10 renders as "1.1" (round-pad=false), which is inconsistent with the three-figure entries around it.
- **X-O13** (sections 4, 6.7, C.4): The statement that the Buckley–Leverett benchmark uses the baseline pressure appears three times, in nearly identical words. Two would be enough.

## Checks executed

1. Verified the manifest hash against SNAPSHOT_ID and re-hashed all 161 listed files: all match, none missing.
2. Read the full `pdftotext -layout` text of `paper/build/main.pdf` (34 pp.). Rendered pp. 17, 18, 21–26 at 80 dpi and figures 1 and 4 at 200 dpi, and inspected figures 1–6 and tables 1–9.
3. Grepped every section `.tex` and `main.tex` for literal numbers. All result values are `\num{\Macro}` or generated table rows; the remaining literals are parameters.
4. Traced macros to artifacts in `validation/fc_darcy_convergence.json` and `fc_darcy_equivalence.json`:
   - `FCDarcyConvergenceBalance` = 6.57e-9 (n = 256);
   - `FCDarcyFinestPreconditionerSeconds` = 7.02;
   - FC setup total = 0.96 + 7.02 = 7.98;
   - n = 128 totals 2.34 / 46.5;
   - `FCDarcyMaxResidual` is sourced from the convergence study.
5. Arithmetic cross-checks against the tables:
   - table 8 ratios (12.7/6.74, 114/22.4, 1440/164);
   - table 3 setup-ratio range 2.60–29.1, the 3-of-18 crossover, and the monotone ratio with support size;
   - table 4 successive rates 1.88–1.98;
   - Welge front speed ≈ 2.01 recomputed by hand for Swr = Sor = 0.2 and nw = no = 2.
6. Checked numerically that the fractional-flow slope bound (m+1)²/(2m) in C.6 is a valid upper bound for m ∈ {0.2, 1, 2, 5, 10}.
7. Read the code paths behind the exposition claims:
   - The periodic Fourier-block positivity check (`periodic_flow.py:236–246`) checks det > 0 with nonnegative diagonals, which suffices for positive definiteness.
   - The CG curvature check and the true-residual acceptance are at `spectral_pressure.py:160–183`.
   - The extended-precision refinement loop is at `cwf.py:118–141`.
   - The per-cell-side boundary subdivision is in `fc_darcy.py:37–70`.
   - The displacement permeability and well setup are in `periodic_transport.py`; they confirm the symmetry used in X-O1.
   - The hardware record (`validation/hardware/hamilton-fc-20261214/`) shows that `run.py` logs thread variables and that `impes.json` has no thread field.
8. Checked the cited FC-RKPM statements against the local copy of arXiv:2403.19854 (pdftotext only):
   - the stabilization-left-to-future-work remark is in §4.2.4;
   - the non-uniform FFT remark is in §3;
   - the boundary-term choice is in §5.4.2.
9. Ran `OPENBLAS_NUM_THREADS=1 pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py` on a scratch copy: 12 passed in 3.9 s.

MINOR REVISION
