# Independent numerical-evidence review — round 01

This is simulated AI peer review, not journal acceptance. I reviewed the frozen snapshot independently, without consulting other reports or vote counts.

## Identity and integrity

- Snapshot: `round-01/snapshot`.
- SHA256 of `SNAPSHOT.sha256`: `b814ce9d140e4cdf7b6d6485794d1d2787db2898dbf5f0d0d900aadf3dd94695`, exactly the declared identifier.
- Rehashed **all 255 listed files**, first and again after execution: zero missing files and zero mismatches.
- Snapshot Git HEAD: `d2813b01011ad3b7f11130b6f3f994f440df5c3b`.
- Numerical artifact source commit: `56be81357b237219ff607ae5168493588f9bc4ff`. I executed the provenance loader's inventory and byte comparisons against that commit: all numerical inputs match. The difference between manuscript HEAD and numerical source commit is therefore not stale numerical evidence.
- No source edits or snapshot generators were executed. I inadvertently launched the initial unit tests in the read-only snapshot rather than the prepared scratch copy. All 68 tests passed; pytest emitted a cache-permission warning. Final inspection found no `__pycache__` or `.pytest_cache` additions, and all manifest hashes remained intact. All numerical reruns and emitter regeneration were performed in `/tmp/lcfrkpm-review-evidence`.

## Executed verification and findings

Environment: `/home/jfoster/miniconda3/envs/locally-conservative-fft-rkpm/bin/python`, with `PYTHONNOUSERSITE=1`, `OPENBLAS_NUM_THREADS=1`, and `OMP_NUM_THREADS=1` for numerical runs. This is the recorded manifest-created environment, not a separately invented environment.

1. `python -m pytest -q tests`: **68 passed**, with only the aforementioned read-only cache warning.
2. Full `check_manufactured_convergence.py`: all eight 8/16/32/64-per-direction cases rerun; entire `results` object exactly equals the frozen artifact. Uniform/perturbed fitted rates are 2.007425365341551 and 1.7089010550799824; worst finest error is 0.0016730840053821834. The manuscript correctly identifies this as a volume-weighted nodal pressure norm and does not turn the broken-gradient diagnostic into an H1 conformity claim.
3. Full `check_formulation_comparison.py`: all cases, convergence series, algebra checks and constrained singular-value checks rerun; entire `results` object exactly equals the frozen artifact, with `passes=true`. Rates for SCNI–Nitsche are 2.0095928458554835 / 1.5742377585161835, and VC–NSNI/CWF-II 1.8556370619482463 / 2.4933877458154967. Gates actually enforce patch/trace/equation errors below 1e-11, flux-relative balance below 1e-10, decreasing errors and rate >=1.5. The paper properly limits these to finite numerical checks. I found no tolerance relaxation in the tested driver.
4. Full `check_fft_equivalence.py`: frozen and rerun interpolation/derivative numerical-result fields agree exactly. Interpolation relative difference is 6.098199175054312e-16, derivative difference 3.893596195846164e-15, and the derivative stencil/RK comparison is zero. Reviewed `rkpm/fft.py`: negative-offset circular embedding, direct shift orientation, differentiation of the correction through `shape_functions`, cached kernel transform and uncached input transform agree with the stated experiment. Timings are medians of three warmed applications against NumPy roll sums; they are not pressure-solve timings. Rerun timings differ, as expected. Manuscript limitations are appropriately explicit.
5. Full `check_buckley_leverett.py`: entire `results` object exactly reproduced. Welge speed 2.011844634774995, crossing-trajectory speed 2.019585609094179, relative speed error 0.003847699859810192, inventory error 5.556056952054951e-15. The pressure-derived constant velocity, pre-breakthrough fitting, profile at t_D=0.4 and open-system mass accounting support the limited benchmark claim. No evolving-mobility simulation or empirical timestep independence is established or claimed.
6. Independently regenerated all five manuscript TeX outputs from frozen JSON into scratch: **each is byte-identical** to the frozen generated file. Inspected extracted PDF text against reported tables/rates. No reported-value mismatch was found.
7. Mixed precision is real and disclosed, not concealed: `rkpm/cwf.py:117–149` equilibrates and factors in double precision, accumulates in `longdouble`, and refines with original-factor P0 balance residuals. `paper/sections/nodal_integration.tex:184–190` explicitly states this. `provenance/execution-environment.json` records 63 mantissa bits and epsilon 1.084202172485504434e-19 for `longdouble`. The complete named-path rerun reproduces the particularly small balance and trace residuals. These values must not be presented as pure binary64 performance.

## Required minor changes

### E1 — Align the Buckley–Leverett evidence category across manuscript and artifacts

**Locations:** `validation/scripts/check_buckley_leverett.py:32,225`; `scripts/update_validation_provenance.py:17`; `validation/buckley_leverett.json` top-level `verification_category`; `validation/provenance.yml` execution entry; contrast `paper/sections/results.tex:8–10`.

The manuscript correctly describes an analytical benchmark, expressly not experimental physical validation, but the source writes the category `physical`, and the provenance validator requires that label. The repository authority requires a verification category for every claim; the machine-readable category currently communicates a stronger/different evidence class than the manuscript. Change the driver and category contract to `analytical`, regenerate associated artifacts/provenance through the normal process, and retain the present limited prose. No new physical experiment is requested; the existing numerical benchmark is adequate for its stated claim.

### E2 — Include the seventh validation script in the reproduction appendix

**Locations:** `paper/sections/reproduction_appendix.tex:29–36`; `Makefile` target `validate`.

The appendix says the target runs six independent scripts and lists six, omitting the VC–NSNI/CWF-II formulation comparison that actually runs seventh and supplies Table 6. Update the count/list and identify that comparison's gates. This is a documentation correction, not a missing implementation or a requirement for extra experiments.

## Optional suggestions (not acceptance conditions)

### E3 — Make timing hardware identification more specific

`validation/scripts/check_fft_equivalence.py:143–150` records Python, NumPy, architecture, system and thread environment, but not CPU model. Add a portable CPU-model observation where available to make the hardware-specific ratios easier to interpret. The paper already avoids a universal crossover claim, so this is not a numerical defect.

### E4 — Make long-double portability explicit in reproduction guidance

The execution record adequately pins the actual extended precision. A brief appendix note that `longdouble` precision varies by platform, with a diagnostic of mantissa bits, would help readers interpreting high-contrast residuals on systems where it aliases double. This is not grounds to reject the reported x86_64 results or alter any gate.

## Scope and limitations

I did not rerun the complete LaTeX build, regenerate the transport figure, or rerun standalone patch/conservation/spectrum generators. Those have frozen artifacts, matching generated manuscript outputs, and overlapping unit/comparison coverage; I do not misrepresent that as a full independent `make reproduce` run. No external bibliographic or historical-formulation verification was attempted in this numerical-evidence review. The retained historical failed comparison explicitly documents that its old HEAD was not a clean source snapshot; I treat it as a failure record, not reproducible evidence for that historical commit. No demand for a full FFT pressure solver, general two-phase coupling, or universal convergence proof is appropriate given the manuscript's explicit limitations.

The principal numerical evidence is reproducible and faithfully scoped. The two required corrections are minor consistency/documentation changes, not grounds for a new numerical method or expanded scientific scope.

MINOR REVISION
