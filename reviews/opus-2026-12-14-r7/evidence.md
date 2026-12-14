# Simulated peer review (round 7): numerical verification and source fidelity

Reviewer focus: evidence (report-ID prefix E). This is a simulated AI peer review. It is not a journal acceptance decision.

## Snapshot verification

- `sha256(MANIFEST.json)` = `b263973e414541196be203c43c79459328598b62a31683136dd03ba192b8f8d4`, which matches `SNAPSHOT_ID`.
- I re-hashed all 310 files listed in the manifest under `snapshot/source/`. There were 0 mismatches and 0 missing files. No file under `source/` is absent from the manifest.
- All 13 required validation artifacts carry the same `git_revision` (`fc61b0a`) and the same `numerical_source_sha256` set. All 38 recorded digests match the snapshot sources.
- The Hamilton records (`validation/hardware/hamilton-fc-20261214/summary.json`, `impes.json`) match their `SHA256SUMS`. Their recorded `rkpm/*` and `check_pressure_scaling.py` digests match the snapshot sources.

## Summary

I traced every macro in Section 6 and in Appendices A, B and C through the chain from macro to `paper/generated/*.tex`, to `validation/*.json` (or `validation/failed/*`, or `validation/hardware/hamilton-fc-20261214/*`), to the driver that wrote the value.

- **Macros regenerate exactly.** Running `emit_paper_macros.py` on a scratch copy reproduces all five generated files byte for byte.
- **No hand-typed numbers.** I found no hand-typed result number in `results.tex`, the appendices, the conclusions or the abstract. The only literal constants are implementation parameters in `fc_appendix.tex`: `10^{-12}` and "64 rows". Both match the code.
- **Hand checks agree with the artifacts.** I recomputed these quantities by hand from the artifacts and the text agrees:
  - the fitted and successive rates (FC Darcy 1.94; baseline gate-cloud rates 1.23 and 1.54);
  - the median and min/max entries of Table 2;
  - the crossover cases in Table 3 (3 of 18, all at a/h=8);
  - the setup ratios (2.60 to 29.1);
  - the n=128 FC and direct totals (2.34 s and 46.5 s);
  - the CPU/GPU ratios;
  - the Welge speed (2.0118).
- **Retained failures are reported correctly.**
  - The SCNI baseline perturbed gate failure is retained (dagger in Table 1; `baseline_passes=false`).
  - The output-relative FFT metric failure is retained. Its operator source digests equal the current ones, so the text's claim that the current code would fail the original metric is correct.
  - The absolute balance-gate failure is retained: Hamilton n=24 smoke record (2.44e-11, from the relaxation row), the bound history file and the interrupted CPU log.
  - The e3c460b double-precision conservation failure is retained (4 cases = 1 scalar + 3 tensor).
- **Excluded archives are not used.** The older Hamilton GPU archives (`hamilton-20260926`, `-scaling-`, `-full-impes-`) feed no macro, as the appendix says.
- **Verification categories are stated and not overstated.**
  - Conservation is stated as holding to roundoff only for the extended-precision direct solves, with the double-precision value 1.35e-12 also reported. For iterative solves it is stated as holding to the solver tolerance.
  - Timing conclusions are qualified as implementation measurements.
  - The VC–NSNI perturbed-cloud nonmonotonicity is reported as an open limitation. I reproduced it independently: the seed-7 errors at n=32 and n=64 match the artifact to all digits.
- **Drivers apply the gates the paper states.** Patch/trace/residual 1e-11, balance 1e-10, rate ≥1.5 with monotone errors, FC residual 1e-11, FC balance 1e-7, IMPES absolute balance 1e-9, and `2 rtol ||b||` for pressure scaling.
- **Disclosed post-failure metric changes.** The FFT normalization and the balance bound were both changed after a failure. Both changes are disclosed with the failed values.

One code/text mismatch remains in the reproducibility appendix. It concerns how failed runs are preserved, which is a repository rule this review was asked to hold the paper to.

## REQUIRED changes

**E-01: The claim that failed runs are always preserved does not match most drivers.**
- **Where:** `paper/sections/reproduction_appendix.tex:57-58`, which states: "Failed runs are kept under `validation/failed/` and are never overwritten by later passing runs."
- **What the code does:**
  - `rkpm/artifacts.py:98-107` (`write_artifact`) always writes `validation/<name>.json` in place.
  - Only three drivers send a failure to `validation/failed/` automatically:
    - `check_formulation_comparison.py:189-200` archives the previous failing artifact on the next run;
    - `check_periodic_flow.py:102-106` and `check_periodic_transport_refinement.py:56-60` write to `failed/` in an exception handler.
  - The drivers behind most Section 6 numbers write a failing artifact to the normal path and then exit, so the next passing run overwrites it. This applies to `check_fft_equivalence.py:258,267-268`, `check_fc_darcy.py:169,189,198-199` and `check_pressure_scaling.py:97,102-103`; the `"failed artifact retained"` / `"artifact retained"` messages refer only to that overwritable file. The same holds for `check_patch_test`, `check_manufactured_convergence`, `check_cellwise_conservation`, `check_stabilization_spectrum`, `check_buckley_leverett` and `check_perturbed_sensitivity`.
- **What actually happened:** The two failures this paper relies on for these drivers were archived by hand under dated names: `fft_equivalence_output_relative_metric_2026-12-14.json` and `pressure_scaling_absolute_balance_gate_partial_2026-12-14.log`.
- **Why it matters:** As written, the sentence tells a reader that the evidence pipeline guarantees failures cannot be lost. That guarantee is about verification status, and the code does not provide it for 9 of 12 drivers.
- **Fix:** Either
  - state the actual mechanism, for example: "three drivers archive failures automatically; for the others, failed artifacts were copied to `validation/failed/` by hand, and the records listed there are all the failures encountered"; or
  - make `write_artifact` (or each driver) move an existing or failing artifact into `validation/failed/` before overwriting it.

## OPTIONAL notes

**E-O1: The thread setting of the Hamilton IMPES CPU trajectory is asserted but not recorded (`results.tex:499,512`).**
- The text says, twice, that the CPU trajectory ran in the same single-thread environment as the solve study, while admitting the record does not log it.
- The artifacts contain internal evidence that supports the claim, and the paper could cite it:
  - At n=512, the IMPES CPU pressure time per CG iteration is 1420.6 s / 12344 ≈ 0.115 s. The solve study gives 4.27 s / 39 ≈ 0.110 s.
  - The GPU figures agree in the same way: 0.0130 s against 0.0126 s.
- The two near-identical sentences at lines 499 and 512 could be merged into one.

**E-O2: The Table 4 "FC setup" column includes more than the caption says (`results.tex:263,273-276`).**
- The column is `fc_setup_seconds + fc_preconditioner_seconds`, so it also includes operator construction: moment convolutions, boundary direct sums and VC correction. That is 0.96 s of the 7.98 s at n=256.
- The caption says only "setup includes the box preconditioner and constraint Schur complement". The text quotes 7.02 s, which is the preconditioner alone. Both statements are correct, but a reader comparing the text with the table will see 7.02 against 7.98.
- "Dominated by the constraint Schur complement" is also not measured separately. `prepare_preconditioner` times the box symbols, the Schur formation and the LU together.

**E-O3: The FC Darcy equivalence cases are not a full factorial (`results.tex:248-249`; `check_fc_darcy.py:39`).**
- The cases are (n, a/h) ∈ {(8,2.0), (12,2.0), (16,2.0), (12,2.5), (16,2.5)}. There is no n=8 case with a/h=2.5.
- "8, 12, 16 particles per side and supports 2.0, 2.5" suggests six cases; the run has five.

**E-O4: The abstract slightly overstates where the perturbed-cloud errors sit (`main.tex:78`).**
- The abstract says "On perturbed clouds the largest errors sit at particles next to the boundary." By the paper's own count, this holds in 12 of 15 cases. In the others the largest error lies 1.2, 6.6 and 14.4 spacings from the boundary.
- "Mostly" or "in most cases" would match Section 6.2.

**E-O5: The Figure 1 caption does not distinguish the two panels (`results.tex:133-136`).**
- The dashed uniform-FC line and the 128/256 ticks appear only in the VC–NSNI panel.
- The caption could say "left panel only".

**E-O6: The two post-failure metric changes could be labeled as relaxations (`results.tex:196-199,467`).**
- Both changes are disclosed with the failed values and the rationale. In both cases the replacement is looser than the original:
  - the product scale is at least the output scale;
  - `2 rtol ||b||` is at least 1.57e-12, against the original 1e-12.
- One clause saying so explicitly would remove any impression that the new metrics are neutral.

## Checks executed

1. Verified the snapshot: the SHA-256 of `MANIFEST.json` against `SNAPSHOT_ID`, a re-hash of all 310 listed files, and a search for unlisted files.
2. Checked artifact provenance: one revision and one digest set across the 13 required artifacts, with all 38 digests matching the sources. I also checked the Hamilton `SHA256SUMS` and the recorded source digests against the snapshot.
3. Ran `emit_paper_macros.py` in the scratch copy `/tmp/r7ev-src`. It wrote 269 macros, and `diff -r` against the snapshot's `paper/generated/` showed the outputs are identical.
4. Ran `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py` with `OPENBLAS_NUM_THREADS=1`: 12 passed.
5. Ran an independent FC Darcy check at n=12, a/h=2.5 with heterogeneous mobility:
   - operator relative difference 7.9e-16;
   - FC/direct pressure difference 9.4e-13;
   - GMRES residual 6.6e-13;
   - FC balance 7.1e-12;
   - direct balance 5.9e-18;
   - FC affine patch error at n=12 of 3.3e-12.
6. Recomputed the Welge front speed independently (Brent root of the tangency condition): 2.011845, which matches `\BLWelgeSpeed`.
7. Reproduced the seed-7 VC–NSNI sensitivity cases at n=32 and n=64. I got e0,h = 2.3078e-4 and 1.6363e-3, and largest nodal error 2.402e-3 and 0.1268. These are identical to the artifact and confirm the reported rise in error.
8. Recomputed by hand from the JSON:
   - the FC Darcy fitted rate (1.9425) and successive rates;
   - the baseline successive rates (1.2348 and 1.5411) from the gate errors;
   - the cross-artifact consistency of the seed-7 n=32 errors between `formulation_comparison` and `perturbed_sensitivity`;
   - the agreement of the uniform n=16 and n=32 errors between the gate and FC Darcy (`fc_darcy_convergence`);
   - the counts of boundary distances below one spacing (12 of 15) and the minimum appreciable-trace counts (15 of 15);
   - the Table 3 ratios and crossover cases;
   - the Table 9 ratios, and the per-iteration consistency of the Hamilton IMPES and solve-study times.
9. Read the drivers' gate logic (`check_formulation_comparison`, `check_perturbed_sensitivity`, `check_fft_equivalence`, `check_fc_darcy`, `check_pressure_scaling`, `check_periodic_flow`, `check_periodic_transport_refinement`, Hamilton `run.py`/`impes.py`) and compared it with the text. I also checked:
   - that the extended-precision refinement is used only on the CWF path (`cwf.solve`) and that the baseline is solved in double (`eg.spsolve`), which supports the Table 1 caption;
   - that FC timing does not double-count the preconditioner (it is built lazily in `solve`, outside the timed constructor).
10. Rendered page 16 (Table 1) with `pdftoppm` and read the `pdftotext -layout` output for Section 6 and the appendices: no unresolved references, and the tables match the macros.

MINOR REVISION
