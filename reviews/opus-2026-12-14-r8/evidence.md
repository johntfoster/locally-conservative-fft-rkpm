# Simulated peer review (round opus-r8): numerical verification and source fidelity

This is a simulated AI peer review. It is not journal acceptance.

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman).
Reviewer emphasis: numerical verification and source fidelity. Report-ID prefix: E.

## Snapshot verification

- `sha256(MANIFEST.json)` = `479d6610f987ca96b42be2303d178b8ddad971d4fafd47de57b4f5aa01d9c273`, which equals `SNAPSHOT_ID`.
- The manifest lists 310 files (parent commit `28db7f4…`, round `opus-r8`). I re-hashed every listed file under `snapshot/source/`. None is missing, none has a mismatched digest, and `source/` holds no unlisted files.
- I read only the snapshot. All execution ran in a scratch copy (`/tmp/r8ev-src`).

## Summary

I traced every number in Section 6 (`paper/sections/results.tex`) and the appendices through four steps: the macro, then `paper/generated/*.tex`, then `validation/*.json` (plus `validation/failed/*` and `validation/hardware/hamilton-fc-20261214/*`), then the driver or emitter code that writes the number. Re-running `emit_paper_macros.py` on the snapshot artifacts reproduces all five generated files byte for byte.

Every artifact records one parent revision (`fc61b0a…`). Its `numerical_source_sha256` and `source_sha256` digests match the snapshot sources. The Hamilton FC and IMPES records also match the current `rkpm/` sources, and their `SHA256SUMS` verify. The emitter reads only `hamilton-fc-20261214`. None of the archived `1b1493a` hardware records feeds a macro, table or figure, which matches the appendix's statement that they are excluded.

I recomputed every derived quantity I checked from the JSON and found no discrepancy:
- rates, ratios, medians and counts;
- the FC-Darcy fitted and successive rates;
- the Welge speed (S\* = 0.6243, v\* = 2.0118);
- the setup and CSR/FC timing ratios;
- the sensitivity counts (4 of 5 monotone, 12 of 15 within one spacing, median 0.706);
- the CPU/GPU speedups;
- the scaling balance ratios.

The interpretations in the text are supported by the data:
- **Seed-7 cloud.** The check-cloud n = 16 and n = 32 errors in the sensitivity study equal the rate-check errors, so "same cloud" is literally true.
- **Uniform lattice.** The FC uniform sequence at n = 16 and 32 reproduces the direct VC-NSNI/CWF-II errors to about 1e-11 relative, so "extends the sequence" is justified.
- **Timing crossover.** It lies between a/h = 6 and 8.
- **Conservation claims.** Section 6.3 states plainly that the balance values measured on the extended-precision solution are not independent of the refinement. It also reports the double-precision value 1.35e-12, and the abstract and conclusions quote that value rather than the 1e-16 figures. The iterative-solve balance (6.57e-9 at n = 256) is attributed correctly to the solver tolerance and the local-flux normalization.
- **Retained failures.** All three are present and accurately described: the SCNI-Nitsche perturbed rate gate failure (1.388 < 1.5, `baseline_failures`), the output-relative FC metric failure (1.29e-12 > 1e-12; the `fcrkpm.py` digest is unchanged, so "the operator code is unchanged" is verified), and the absolute-balance smoke failure (2.44e-11 > 1e-12) with the partial CPU log. The gate change after that failure is disclosed.
- **Verification categories and timing.** Every claim carries a category, and no claim is presented as physical validation. Timing conclusions are restricted to this implementation, one thread and the shared host.

I found no incorrect number, no hand-typed result value, no mismatch between code and text, and no overstated verification claim that would mislead a careful reader. The remaining points are clarifications, listed as optional notes.

## REQUIRED changes

None.

## OPTIONAL notes

- **E-O1 (results.tex:470, balance-bound paragraph).** The text says "The reported runs of this study and of §6.10 fail the original bound and pass the replacement." This holds at the level of the study gate. Row by row it is narrower:
  - Only three rows exceed 1e-12: CG at n = 64 (8.36e-12), relaxation at n = 64 (3.55e-12) and CG at n = 128 (1.04e-12). The same three rows appear on Hamilton. All rows at n ≥ 256 and all sparse-LU rows satisfy the original bound.
  - The §6.10 IMPES trajectories (`impes.json`) are gated by neither bound. Their `passed` criterion uses only mass error, residual and saturation difference, and the record has no `balance_limit`.

  Suggested wording: "the studies fail the original bound (on the smallest lattices) … the single-solve rows pass the replacement."
- **E-O2 (results.tex:516).** "Which used the same single-thread environment" is asserted without a record, as the text itself admits. The artifacts do support it indirectly. At n = 512 the IMPES CPU pressure time per CG iteration (1420.6 s / 12344 = 0.115 s) matches the single-solve study (4.27 s / 39 = 0.110 s). At n = 128 the figures are 0.0038 s against 0.0036 s. Citing this consistency, or logging the thread settings in `impes.py` for future runs, would make the claim checkable.
- **E-O3 (results.tex:107).** "The affine patch test passes on every cloud of this study." `check_perturbed_sensitivity.py` applies no gate. The comparison is implicitly against the 1e-11 tolerance of §6.1. Say so explicitly; the worst case, 6.86e-12 at seed 41 and n = 16, is within a factor of 1.5 of that tolerance.
- **E-O4 (results.tex:111–113).** "The moment matrices there reach condition number 2.34e6": `max_cond_trace` is the maximum over all constraint points of a cloud. It is not necessarily attained at the points with two appreciable particles. Suggest "at constraint points".
- **E-O5 (emit_paper_macros.py, `emit_formulation_comparison_table`).** The double dagger is triggered by `seed7_monotone == False` over n = 16, 32, 64. That condition would also fire for a rise from 16 to 32. The caption says the error "rises on the next refinement (n = 64)". This is true for the current data (the error falls from 16 to 32 and rises from 32 to 64), but the code does not test exactly what the caption states.
- **E-O6 (reproduction_appendix.tex:103; results.tex:93–107, 135).** A few setup integers are typed by hand: n ≤ 256 for the two largest supports, n = 32 and 64, and "n = 16 to 64". They are consistent with the JSON (`timing_max_size` and the sensitivity sizes), and the emitter keys on the same values. Deriving them from the artifacts would fully close the rule that no number is typed by hand.
- **E-O7 (results.tex:386).** The periodic operator difference of 5.68e-14 is an absolute maximum (`check_periodic_flow.py`, `max_error`), whereas the other operator comparisons are relative. Stating the scale would avoid ambiguity.
- **E-O8 (results.tex:266).** "GMRES iterations grow slowly, from 23 to 53": the count more than doubles over a 16-fold refinement. "Grow moderately" is more neutral.
- **E-O9 (main.tex abstract).** "The largest errors sit at particles next to the boundary." This holds in 12 of 15 cases. In the other three the distances are 1.23, 6.56 and 14.4 spacings. "In most cases" would match §6.2 exactly.
- **E-O10.** The archived `1b1493a` audit scripts (`check_hamilton_evidence.py` and related) need Git history (`historical_sources.py`), so they could not be exercised in the snapshot. When run against the current sources they fail by design. This is not a defect, because the manuscript does not report those results.

## Checks executed

1. Verified the integrity of the manifest and SNAPSHOT_ID, and re-hashed all 310 files (Python `hashlib`).
2. Re-ran `validation/scripts/emit_paper_macros.py` in the scratch copy. All five `paper/generated/*.tex` files are byte-identical, and all artifacts come from one revision.
3. Checked the artifact provenance digests (`numerical_source_sha256`, `source_sha256`) for all 13 required artifacts and for the Hamilton `summary.json` and `impes.json` against the snapshot sources: no mismatch. `sha256sum -c SHA256SUMS` passes for the Hamilton archive. The archived `impes.py` and `run.py` are identical to `experiments/hamilton_fc/`.
4. `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py`: 12 passed. `pytest -q tests/test_reproduction_contract.py tests/test_named_formulation.py`: 32 passed.
5. Ran an independent FC-versus-direct bounded Darcy check at n = 10, a size not in the recorded set, with heterogeneous mobility and a = 2h:
   - operator action relative difference 1.3e-15;
   - pressure difference 7.8e-13;
   - GMRES true residual 3.6e-13;
   - flux-relative balance 5.3e-12 (FC) and 5.2e-18 (direct, extended precision).

   This is consistent with the reported equivalence.
6. Recomputed from the JSON:
   - FC-Darcy fitted rate 1.9425 and successive rates 1.879–1.983;
   - the Welge tangency;
   - the timing ratio ranges and crossover set;
   - setup ratios 2.60–29.1;
   - sensitivity monotone counts, boundary-distance statistics and patch maxima;
   - scaling balance limits and ratios, row by row;
   - Hamilton speedups and the CPU-faster lattice;
   - IMPES speedups and per-iteration costs;
   - the counts in the old failed formulation record (4 cases: 1 scalar, 3 tensor; worst 4.79e-9);
   - the failed FC output-relative value.
7. Read all drivers that produce Section 6 numbers and compared their gates and metrics with the text: `check_formulation_comparison`, `check_perturbed_sensitivity`, `check_fft_equivalence`, `check_fc_darcy`, `check_periodic_flow`, `check_periodic_transport_refinement`, `check_pressure_scaling`, `check_buckley_leverett`, and the Hamilton `run.py` and `impes.py`.
8. Rendered the PDF (`pdftotext -layout`; `pdftoppm` for pages 17, 18 and 20). Checked Tables 1–9 and Figures 1–6 against the macros, captions and text.
9. `scripts/validate_repository.py` could not complete in the scratch copy because it needs Git ("unknown artifact parent revision"). Its generated-output audit is covered by check 2.

ACCEPT
