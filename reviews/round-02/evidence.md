# Independent simulated AI peer review — numerical evidence and reproducibility

This is an independent simulated AI review of the supplied immutable candidate, not journal acceptance. The review considered numerical evidence, metadata, source provenance, implementation/claim correspondence, mixed precision, and offline restoration. No other reviewer reports were consulted.

## Identity and integrity

Reviewed snapshot: `/home/jfoster/projects/research/.worktrees/lcfrkpm-vcnsni/.agent-runtime/reviews/round-02/snapshot`.

The SHA-256 of `SNAPSHOT.sha256` was independently checked at the beginning and end and equaled `3c46cd953170665f0c2bb66c09a838f0e7310096d7a0615f7add5457686a284a`. Every one of its 265 file entries passed `sha256sum -c` both times. No snapshot file was modified and no generator was run there.

The supplement archive hash independently equaled its delivered checksum, `a9abd15ba28bf41e3ed38971fd7fc45c242c99f6b4d4b5c419a16d7380c15bc7`. It was extracted and restored under `/tmp/round2-evidence`, without contacting a repository server. Restoration checked out release `4427c22b3f183805047433f0b37b6709dcd4c2a5`, restored workflow revision `74309a56c009d65aa83f7729e6775fb8fea340ce`, and verified 277 payload files. The restored source/PDF was usable by the repository audit. The differing snapshot and restore file counts reflect different manifest scopes, not an inferred missing-file defect.

## Checks actually performed

All Python execution used the supplied conda interpreter with `PYTHONNOUSERSITE=1`, `PYTHONDONTWRITEBYTECODE=1`, `OPENBLAS_NUM_THREADS=1`, and `OMP_NUM_THREADS=1`.

1. In the restored scratch checkout, `python -m pytest -q -p no:cacheprovider tests`: **72 passed** in 2.82 seconds.
2. Before regenerating anything, `python scripts/validate_repository.py`: **PASS** for artifact, generated-output, manuscript-build-record, and provenance audits.
3. Independently compared all 22 numerical-input files identified by the provenance inventory against `git show 6885d2868d35685734a0a1cf57178143e3bea875:<file>`: exact byte equality with the snapshot. All seven recorded numerical artifacts identify that source revision. This is more informative than accepting the HEAD strings alone.
4. Ran the complete `make validate` in scratch: all seven numerical drivers and the manuscript emitter completed successfully, with no altered gates.
5. Compared every rerun artifact's complete `results` object with its frozen counterpart. All seven agreed exactly after excluding only FFT `timings` and `timing_crossover`, whose wall-clock observations necessarily vary. The FFT numerical results and environment fields agreed. Revision envelopes appropriately changed to the restored checkout's HEAD.
6. The regenerated results macros, convergence table, conservation table, and formulation-comparison table were byte-identical to the snapshot. Only the regenerated FFT timing table differed, as expected.
7. Observed `numpy.longdouble` precision was 63 mantissa bits and epsilon `1.084202172485504434e-19`, matching the execution-environment record.

## Evidence assessment

The numerical setup appendix corresponds to the executed parameters: support radius 2h, geometry refinement 8, perturbation magnitude 0.3h and Darcy seed 7, baseline coefficients 4 and 20, separate baseline and named-path refinement sequences, scalar contrast 1000, and the named rotated tensor with eigenvalue ratio 100 and angle 0.37. The transport initialization, inflow, sampled derivative CFL, pre-breakthrough crossing fit, and inventory normalization agree with the driver. The actual transport driver uses the mean pressure-derived interface velocity for this constant-velocity specialization; the manuscript does not turn this into evidence for evolving-mobility coupling.

Reproduction recovered baseline convergence rates 2.007425365341551 and 1.7089010550799824 and named-path rates 1.8556370619482463 and 2.4933877458154967. The named comparison recovered maximum balance error `5.689378615730363e-16`, trace error `2.7755575615628914e-17`, and normalized bordered-equation residual `1.5061120172472765e-15`. These are measurements for the stated cases, not extrapolated error bounds.

The manuscript appropriately separates analytical patch/transport evidence, manufactured convergence, implementation/operator checks, and infrastructure integrity. It does not label the Buckley–Leverett case experimental physical validation. The convergence and spectrum artifacts are measurements without invented pass status. The formulation comparison's implementation envelope contains explicit convergence subrecords, with a declared finite-sequence gate rather than a universal-order claim.

Code inspection of `rkpm/cwf.py` confirms double-precision sparse factorization, equilibration, extended-precision solution accumulation, and refinement using flux-factor balance for the enrichment rows. The manuscript discloses mixed precision and platform dependence. Its very small flux residual is therefore not presented as an ordinary double-only solver result. Boundary reactions are retained and distributed consistently; the separate full bordered-system residual prevents the flux diagnostic from being the only check. Existing tests additionally exercise anisotropic affine fields, boundary reaction necessity, implicit-derivative finite differences, and tensor stabilization energy.

The paper explicitly limits its claims: nodal rather than independently integrated continuum pressure error; finite clouds and penalty cases rather than coercivity; anisotropic conservation rather than general anisotropic pressure accuracy; periodic operator equivalence rather than an FFT pressure solve; NumPy direct-stencil timing rather than universal speedup; constant-velocity transport rather than fully coupled two-phase validation. These limits are consistent with the supplied evidence. Historical failed artifacts are explicitly segregated and their uncommitted-source limitation is disclosed, rather than treated as current reproducible evidence.

## Required defects

None demonstrated within this review's scope.

## Optional suggestion

**E1 — Narrow the artifact determinism docstring.** Location: `rkpm/artifacts.py:8–10`. The statement that rerunning a check on the same commit reproduces the artifact exactly is broader than the actual contract: the FFT driver stores measured timings, and floating-point results can vary with the environment. This review directly observed the timing table change. Consider saying that serialization of an identical payload is deterministic, while numerical portability is tolerance-based and timing is informational. The manuscript and supplement already make that distinction correctly, so this is optional internal-documentation cleanup, not a required scientific revision.

## Scope limitations

I did not recreate the conda environment from downloads, build a fresh PDF, perform a visual PDF inspection, independently reimplement the full numerical method, or test another architecture/precision platform. The restored delivered PDF/build records passed the supplied audit; this is not a claim of a fresh typesetting run. The numerical reproduction exercised the full declared validation matrix and existing test suite, not an enlarged stochastic cloud ensemble or new physical validation cases. This review does not independently establish literature priority or theorem applicability beyond the manuscript's explicitly limited numerical claims.

ACCEPT
