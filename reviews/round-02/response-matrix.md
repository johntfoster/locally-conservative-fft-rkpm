# Round 02 response matrix

Simulated AI peer review, not journal acceptance. Snapshot:
`3c46cd953170665f0c2bb66c09a838f0e7310096d7a0615f7add5457686a284a`.
Candidate `4427c22b3f183805047433f0b37b6709dcd4c2a5`.
All 265 hashes verified by every reviewer. Verdicts: one ACCEPT, two MINOR
REVISION. Offline supplement restoration, all72 tests and complete numerical
validation independently passed. No acceptance is claimed for this round.

| ID | Finding | Disposition |
|---|---|---|
| D1 | Extra length in physical-volume CFL | Accepted: remove redundant length factor in driver and manuscript. It is numerically invisible for the stated unit column; verify existing results unchanged. |
| X1 | Active DOI macro still renders angle brackets incorrectly | Accepted: fix actual defs.tex definition, remove no-op fallback. Parent independently found this too. Round01 attempted fix was ineffective; visual and extracted-PDF verification required now. |
| X2 | Wrong exact-release locator | Accepted: release.json identifies exact source/workflow revisions; docs/SUPPLEMENT.md supplies commands. Correct manuscript pointer without circular commit embedding. |
| E1 | Artifact determinism overstated | Accepted: deterministic serialization of identical payloads; timings and cross-environment floating-point results are not promised byte-identical. |
| X3 | Window normalization comment/formula clarity | Correct module comment to actual phi(0)=2/3. Defer duplicating the piecewise window in the paper: explicit source in shipped supplement fixes its convention, and no reproduction failure was demonstrated. |
| X4 | Trace-map and rank-threshold definitions | Accepted: define shape-value rows and emit the existing relative SVD threshold from recorded metadata. No numerical gate changes. |
| D2 | Insufficient support can invoke pseudoinverse on an untested rectangular cloud | Document explicit invertible-moment prerequisite and the tested square-cloud scope. Defer new generalized support-selection/fail-fast implementation: reviewer confirms this exploratory input violates the formulation prerequisite, not the stated evidence. No claim of accuracy for such clouds is made. |

Verification: source d6aeb0729aa7d2687ec308e54661510bc2d99f16, all72 tests pass, full make reproduce succeeds. All pre-existing non-timing numerical results match round02 exactly. Effective DOI angle brackets now verified in extracted text and rasterized PDF page21. PDF has no unresolved references, fatal errors or overfull boxes. Fresh independent review required.
