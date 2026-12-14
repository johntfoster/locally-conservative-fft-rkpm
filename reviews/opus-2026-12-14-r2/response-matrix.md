# Round opus-r2 response matrix

Snapshot `opus-r2`, SNAPSHOT_ID `171a7e28fb068137e8035751ea89a2ccc795a8c1a56518be4a1bdb889a9495f9`
(commit 3adc061). Simulated AI peer review. Verdicts: derivation MINOR REVISION, evidence MINOR
REVISION, exposition MINOR REVISION. Reports unchanged.

| IDs | Finding | Disposition |
|---|---|---|
| E-01, E-02, X-01 | Direct-solve balances measured on the extended-precision vector; "roundoff" and "independently recomputed" overstated | Fixed. The abstract and conclusions now say "to the accuracy of the linear solve". Sec. 3 states that the values are measured on the extended-precision solution and that rounding to double limits the balance to double-precision accuracy relative to the fluxes. Double-rounded values were not added because that would require a new driver run; this is stated qualitatively. |
| E-03 | Old failed record misdescribed | Fixed: emitted counts of failed scalar and tensor cases, on the balance or trace tolerance. |
| E-04, X-04 | Hamilton CPU times attributed to idleness | Fixed: different processors, load not measured, times not comparable. |
| E-05, X-06 | Weak-support diagnostic double-counted; "both methods" | Fixed: counted per cloud and described as cloud-only. |
| E-06, X-13 | Size of the finest boundary error; "some clouds"; abstract scope | Fixed: gate-cloud max nodal errors (n=32, 64, baseline) emitted; abstract says one of five clouds, that coupled transport is shown on a periodic domain, and that BL uses the baseline pressure. |
| E-07 | Old absolute bound: recorded studies also exceed it; partial CPU log; hand-typed 1e-12 | Fixed: the value is no longer stated by hand; the recorded maximum is shown and the partial log is mentioned. |
| E-08, D-06 | "shifts only for larger supports"; hand-typed counts | Fixed: the conclusion uses emitted counts and the largest support only. |
| X-02 | SCNI baseline undefined; Nitsche claims wrong | Fixed: the baseline is defined as enriched/conservative with Nitsche total-pressure enforcement and smoothed gradients; the claims now refer to combining VC-NSNI with Nitsche. |
| X-03 | Assembly vs factorization attribution | Fixed: factorization avoidance attributed to the FFT-preconditioned Krylov solver, and the missing separation is stated. |
| X-05 | CPU also faster for relaxation at n=64 | Fixed: emitted for both solvers. |
| X-07 | Sec. 6.8 balance gate | The text now says the residual is within the driver's asserted absolute bound (the value is in the driver, not in the artifact). |
| X-08, D-04 | Symbol M overloaded | Neighbor count renamed N_s throughout. The RK moment matrix (bold M(x)) and the cell moments M_I keep their established notation and are distinguished by argument and index. |
| X-09, D-03 | NSNI ordering statement incomplete | Fixed: the orderings also differ with anisotropic mobility. |
| X-10 | Fig. 2 clips the n=128 direct point | Fixed: headroom added. |
| X-11 | Data availability vs App. C.1 | Fixed: consistent wording. |
| X-12 | AI declaration: "the author", repeated sentence, "recorded above" | Fixed in the generator and registry (plural authors, duplicate removed, OpenClaw entry). |
| D-01, D-02 | Boundary sums can be shifted-kernel convolutions; irregular-cloud reason | Fixed: direct boundary evaluation is presented as a cost-justified choice, and the obstruction on irregular clouds is that the offsets are off the lattice. |
| D-05 | Schur-complement setup cost understated | Fixed: cost order stated; finest-level setup vs solve times emitted. |
| D-07 | Abstract says the couplings use FFTs | Fixed: they use lattice shifts. |

No numerical source changed; the evidence remains current.
