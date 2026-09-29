# Independent simulated peer review — derivation and correctness

Round: scaling-01. Candidate: 7b932fa635c3def25b6f69c05f60fe4960d76b4b. This is simulated AI peer review, not journal acceptance.

## Integrity and scope

I read REVIEW_SCOPE.md, the entire manuscript source and relevant rendered PDF text, the periodic pressure implementation, and scaling execution protocol. I did not consult another review or prior votes. Before and after review, SHA-256 of SNAPSHOT.sha256 equaled `8564de2ecbc817f6d260a0d88ec4d6fe31eff9504ec1e0dd9836d9081bd3dd22`. All 220 entries passed both times, with no missing files or mismatches. The snapshot was not modified. Executions used copied source in `/tmp/scaling-derivation-review`.

## Required changes

None.

## Findings

**SD-01 — Complete stabilized operator: no change required.** Locations: `paper/sections/fft_rkpm.tex`, equations `eq:fft-full-volume`, `eq:fft-face-flux`, `eq:fft-full-system`; `rkpm/periodic_flow.py`; `rkpm/spectral_pressure.py`. The smooth block contains the direct-gradient term and all implicit-gradient stabilization terms with h^4/12 square-cell moments. Both off-diagonal couplings are adjoints with the stated face-average and jump orientation. The lower row is the independently scattered flux balance. Variable mobility is multiplied in physical space before transpose application. Both constant modes are removed consistently with representation freedom and the pressure datum. The enrichment explanation distinguishes the redundant global constant from nonuniform cell corrections.

**SD-02 — Correct scope of scaling: no change required.** Locations: `paper/sections/results.tex:464–539`, abstract, conclusions; `experiments/hamilton_scaling/run.py`. The new sequence solves initial displacement pressure, not complete large-grid IMPES trajectories. Source normalization, permeability, initial mobility, support, penalty, zero initial guess, and stopping rule agree with the formulation. Timings synchronize the device and include scalar convergence checks, excluding setup, reconstruction and transfer. Sparse factorization is explicitly absent from this sequence. The million-node grid correctly has two million coefficients before mean constraints. The text retains the small-grid CPU advantage and calls the new checks implementation evidence, not physical validation or additional transport convergence.

**SD-03 — Independently verified endpoint coefficients: no change required.** Locations: archived `fields_{64,1000}_{cpu,cuda}_{cg,relaxation}.npz`. I independently recomputed pressure, full projected residual, and face-scattered balance with the separate unbatched CPU operator for all eight endpoint cases. Every evaluated residual was below the original 1e-10 stopping threshold. At n=1000, CPU/GPU CG residuals were approximately 5.7180e-11/5.7185e-11 and relaxation residuals 9.9594e-11/9.9607e-11. Across these cases, maximum independently evaluated balance was 8.3575e-12; reconstruction differed from stored pressure by at most 2.220446049250313e-15. Last-digit differences from the archive reflect independently ordered transforms. These checks support the archived CPU/HIP equivalence at the largest size.

**SD-04 — Optional theoretical clarification.** Location: `paper/sections/fft_rkpm.tex:120–139`. A concise sufficient coercivity/penalty condition for this periodic scalar-mobility form and a bound motivating the relaxation factor would strengthen the solver explanation. This is optional: the manuscript does not claim a universal stability theorem, states the tested penalty, and retains true-residual acceptance. No defect in the measured sequence is demonstrated.

## Executed checks and limits

- Exact manifest digest and 220/220 entries verified before and after review.
- Isolated `test_periodic_flow.py` and `test_fft.py`: **15 passed** with one-thread settings and cache/bytecode writes disabled. The first generic `python` invocation was unavailable; the successful run used the existing conda Python.
- Independent coefficient audit: eight endpoint fields, full unbatched residual, pressure reconstruction, and face balance; all met original manuscript residual/balance thresholds.
- Rendered PDF text contains the new table, largest-grid CG ratio 5.50, relaxation ratio 6.48, and pressure-only timing scope.
- No hardware timing rerun, physical-validation experiment, general coercivity proof, or exhaustive independent retrieval of cited literature was performed. The bounded implementation and timing claims remain supported.

ACCEPT
