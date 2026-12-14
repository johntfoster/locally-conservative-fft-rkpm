# Round opus-r1 response matrix

Snapshot `opus-r1`, SNAPSHOT_ID `88bdf44967742a9cebc3adbbb6238cddf716318899be8b1e1b1fe4f66b7937d2`
(commit 8d5d8e3). Simulated AI peer review, not journal acceptance. Verdicts: derivation MAJOR
REVISION, evidence MAJOR REVISION, exposition MAJOR REVISION. Reports are kept unchanged.

| IDs | Finding | Disposition |
|---|---|---|
| D-01 | NSNI stabilization weights moments by implicit component, not derivative direction | **Rebutted, with text added.** The implementation follows Hillman & Chen (2016), Eq. (32): the variation along direction i is represented by the gradient of the i-th implicit component, so M_ii weights component i. The repository test `test_tensor_nsni_energy_matches_source_implicit_displacement_expansion` integrates that expansion independently and fails for the swapped ordering. I first applied the reviewer's ordering; that test failed, and I reverted the change. nodal_integration.tex now states the ordering, its source, and that the two orderings differ for implicit gradients on non-square cells. |
| D-02, E-01, X-01 | Paper contradicts itself about GPU results; host not documented; hardware records missing from the snapshot | Fixed. Declarations, Appendix B and Appendix C now say the Dec-2026 same-host study is reported and the Sep-2026 archives of the earlier implementation are not. Appendix C documents both hosts, explains why their CPU times differ, and emits the CPU model as a macro. The snapshot now includes `validation/hardware/hamilton-fc-20261214/` and `experiments/hamilton_fc/`. |
| D-03 | Jafarzadeh-Hillman anticipated the NSNI/VC extension | Fixed in Sec. 5 and the introduction (their Sec. 4.2.4 remark). |
| D-04, X-06 | Notation overloads (P vs P^-1, p, a, chi, ...) | Fixed: the preconditioner is P^{-1}; the FC basis index is renamed alpha/gamma; the gauge vector is e_V; the cell indicator is \mathbb{I}_I, distinct from the lattice chi_I. Remaining overloads (lambda for phase mobility and multipliers, l for load and group) are separated by subscripts and left as they are. |
| D-05, E-03 | Extended-precision refinement targets the recomputed balance; not disclosed | Fixed in nodal_integration "Solution": the refinement drives exactly the balance residual, so for direct solves the reported balance measures how far the refinement converged. Table 1 caption distinguishes the refined enriched solve from the baseline's double-precision solve. |
| E-02 | Unreported failed record formulation_comparison_41de66cbdf61.json | Fixed: disclosed in Sec. 3 (revision and worst value emitted as macros). It predates the extended-precision refinement. |
| E-04 | Iterative balance at n=256 (6.6e-9) unreported | Fixed: reported, with the reason it grows with n. |
| E-05 | GMRES tolerance text vs code | Fixed: the text reports the achieved maximum residual and the declared bound; no hand-typed solver tolerance. |
| E-06, X-02 | Failed absolute-balance record misattributed; bound replaced after the failure; factor typed by hand | Fixed: the text names the n=24 GPU-host run, states the bound was replaced afterwards, and emits the factor and the bound range. |
| E-07, X-08 | Single-application timing conclusion overstated | Fixed in the results and conclusions: the sparse product was faster in 17 of 18 cases; the single exception may be a fluctuation on the shared host. |
| E-08 | Sparse LU baseline unspecified | Fixed: SciPy SuperLU with default ordering is named, and the conclusions are limited to it. |
| E-09, X-03 | Perturbed rate 2.48 needs a caveat | Fixed: caveat in Sec. 6.2, and a data-driven double dagger in Table 1. |
| X-04 | Mean multiplier mu unexplained, large values | Fixed: the meaning of the quotient equations is explained; max abs(mu) is emitted. |
| X-05 | Boundary-reaction transfer to transport untested; "complete" overstated | Fixed: contribution 1 and Sec. 6.8 state the transfer is formulated but not exercised; "complete" is removed. |
| X-07 | Sign of the reflected derivative kernel | Fixed: overline over the derivative kernel, with the identity stated. |
| X-09 | Roundoff claim not shown for all direct solves | Fixed: claim restricted to the enriched system, with the emitted bound. |
| D-O3, D-O5, D-O6, D-O7 | Dimension of M_I; hand-typed digits; owner-cell Lambda; inflow saturation | Fixed. |
| Other optional notes | Wording, figure ranges | Considered; not required. Some wording is addressed by the edits above. |

No numerical source file changed, so the evidence (artifact source digests) remains current. Only
the manuscript, the macro emitter (which is not hashed) and the snapshot list changed.
