# Independent simulated CMAME review: numerical evidence and source fidelity

Snapshot: `fft-final-01`; publication commit `72f4fe8a4a23c10602e624df54620cb46790ff5a`; numerical source `1b1493a880621f83b1dac4b8dc2e7d516112ebf1`.

This is simulated AI peer review, not journal acceptance. I read `REVIEW_SCOPE.md` and the acceptance-cycle instructions and did not consult prior review reports or verdicts. Scientific sources, snapshot, and canonical manuscript were treated as read-only. Execution used an isolated restoration at `/tmp/fft-final-evidence/restored`.

## Identity and execution evidence

Before and after review, the SHA-256 of `SNAPSHOT.sha256` was exactly `01c21c860c3b7017a74e7a8a2cf0187600f9e991aa228214e9442616163e967c`. All **117** listed files were individually hashed on both occasions, with no missing files or mismatches. An earlier progress message incorrectly stated 120 files; the actual checked manifest has 117 entries and was unchanged.

The supplied supplement restored offline to its exact project and pinned workflow commits and verified 467 payload files. In that restoration, `scripts/validate_repository.py` passed all four audits: artifacts, regenerated manuscript data, manuscript build records, and provenance. The artifact audit compares the entire numerical-source inventory against the recorded source revision, rather than accepting the revision string alone. The generated-data audit regenerated all five manuscript inputs in temporary storage and found byte agreement.

Using the existing `locally-conservative-fft-rkpm` Conda Python, with `PYTHONNOUSERSITE=1` and OpenBLAS/OpenMP/MKL thread settings explicitly set to 1, I ran:

```text
python -m pytest -q tests/test_periodic_flow.py tests/test_fft.py tests/test_reproduction_contract.py
34 passed in 2.04s
```

These are fresh **implementation** and **infrastructure** checks. They include assembled-matrix/FFT action agreement, stabilized nullspace checks, independent implicit-gradient finite differences, heterogeneous pressure comparison against sparse LU, both spectral solvers and scattered flux balance, short evolving-mobility IMPES comparison, periodic manufactured-pressure refinement, and fail-closed evidence/emitter tests. The manufactured-pressure test also supplies fresh **analytical/convergence** evidence on its stated grids.

I independently recomputed the saved pressure and saturation maximum-norm differences against sparse LU, the recorded runtime medians and repetition counts, the monotonicity of both saturation error norms, and the explicit source hashes in the two periodic artifacts. All agreed. I also inspected the rendered PDF text for the timing, norm, and pressure-time-level statements.

## Required changes

None identified within this review's numerical evidence and source-fidelity scope.

## Findings with stable locations

- **EVD-01 — Numerical-source identity and generated values; infrastructure.** Locations: `scripts/update_validation_provenance.py:90`, `scripts/validate_repository.py:28`, `validation/scripts/emit_paper_macros.py:305`, `paper/generated/results_macros.tex:92`. The final prose is supported by artifacts tied to unchanged numerical source `1b1493a`. The displayed periodic values are emitted directly from recorded quantities. The exact artifact values include maximum operator difference `5.684341886080802e-14`, maximum cell-balance residual `5.169195627097167e-11`, maximum water-inventory discrepancy `1.0408340855860843e-17`, and maximum saturation difference `2.7860824758363378e-11`. The generated values and recorded data agree; normal display formatting does not replace the underlying values. No change required.

- **EVD-02 — Norm definitions and controls; implementation, analytical, and convergence.** Locations: `paper/sections/results.tex:51`, `:95`, `:148`, `:419`; `validation/scripts/check_manufactured_convergence.py:78`; `validation/scripts/check_cellwise_conservation.py:85`; `validation/scripts/check_fft_equivalence.py:118`; `validation/scripts/check_periodic_transport_refinement.py:27`. The manuscript distinguishes the volume-weighted relative total nodal-pressure error, flux/source-normalized cell balance, maximum-output-normalized interpolation/derivative differences, absolute periodic pressure RMS error, and unnormalized saturation mean-absolute/RMS errors. These descriptions match the implementations. The broken-gradient diagnostic is not presented as a full enriched energy norm. Spatial transport comparison uses coincident lattice locations and a common maximum time step; the text explicitly limits its interpretation to the represented saturation field. Both recorded saturation norms decrease in both studies, although the driver gates monotonicity of the L1 norm only. That distinction does not invalidate the factual L2 decrease reported for this dataset. No change required.

- **EVD-03 — Complete solver equivalence and timing; implementation.** Locations: `paper/sections/results.tex:353`, `:394`; `rkpm/periodic_transport.py:60`; `rkpm/spectral_pressure.py:71`; `validation/scripts/check_periodic_flow.py:71`; `scripts/plot_periodic_flow.py:47`. The pressure solvers share the same stabilized equations and evolving mobility. Iterative acceptance uses a recomputed true relative residual; sparse LU residuals and independently scattered balances are checked separately. The recorded iterative residuals remain below `1e-10`; all three methods take 24, 29, and 55 transport steps on the respective grids. The finest-grid median runtimes are `75.70996319386177`, `2.6222349759191275`, and `13.890147791011259` seconds for sparse LU, FFT-CG, and relaxation. These medians reproduce from three saved samples per solver. The code's runtime boundary excludes setup and final pressure reconstruction, matching the final prose; the figure's bars span saved samples. The abstract and conclusions restrict the advantage to larger tested CPU grids, consistent with the slower FFT-CG result at the smallest grid. No change required.

- **EVD-04 — IMPES pressure time level and field presentation; implementation.** Locations: `paper/sections/results.tex:347`; `rkpm/periodic_transport.py:61`; `scripts/plot_periodic_flow.py:23`. The pressure field is reconstructed from the last pressure solution computed before the final explicit saturation update. The figure caption expressly identifies this distinction, and the plot titles identify last-solve pressure and final saturation. Mobility is recomputed from current saturation at each step. The final prose does not claim a fresh pressure solve using final saturation. No change required.

- **EVD-05 — Strength and limits of the evidence; analytical, convergence, implementation, infrastructure.** Locations: `paper/sections/results.tex:1`, `:131`, `:192`, `:259`, `:419`; `paper/sections/conclusions.tex:17`; `paper/sections/reproduction_appendix.tex:1`. Polynomial reproduction, manufactured pressure refinement, the analytical Buckley–Leverett benchmark, finite recorded solvability diagnostics, and numerical-reference saturation refinement are distinguished from one another. The manuscript does not turn a finite conditioning/rank diagnostic into a general coercivity proof or conservation into an accuracy theorem. Failed prototype evidence remains separately present. The supplement is sufficient to restore the exact project and provenance objects offline, subject to installing the documented dependencies. No change required.

## Optional notes and review limits

No optional editorial change is requested. For interpretation, the timing results are measurements of the delivered implementations and recorded configuration, not an independently controlled performance campaign by this reviewer. I did not rerun the complete timing campaign or the entire numerical validation sequence, recreate the Conda environment, or rebuild LaTeX. Thread environment settings record intended controls; they do not by themselves measure active hardware threads. The final manuscript already states this distinction for the recorded settings and limits portability claims.

The fresh tests, restored infrastructure audits, source-level inspection, and recorded-data recomputations support acceptance of the present evidence claims. They provide no GPU execution evidence and no experimental or other physical validation. Detailed foundational citation assessment and an exhaustive mathematical proof audit are outside this complementary review's emphasis.

ACCEPT
