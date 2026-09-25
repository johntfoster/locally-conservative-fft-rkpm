# VS Code handoff repair

- [x] Preserve canonical-checkout local author/affiliation changes and old build outputs.
- [x] Fast-forward canonical main to the completed scientific manuscript.
- [x] Commit title, author, editor configuration, and skill integration together.
- [x] Verify canonical editor-equivalent builds, skill routes, tests, and provenance.
- [x] Prepare canonical source/output paths and full change inventory for delivery.

The historical milestone below records an intermediate baseline, not current
scientific status. The finished implementation and review records are in the
repository; this repair changes the editor handoff, title, and author metadata.

# Sparse baseline validation milestone

- [x] Verify isolated worktree, branch, HEAD, and clean starting state.
- [x] Assemble Darcy blocks and the Dirichlet gauge system as CSR; preserve every existing interface and boundary term.
- [x] Verify sparse bilinear form, constrained solution, and existing regression tests.
- [x] Run the full manufactured sequence and all six scripts through `make validate`; generate macro/table artifacts.
- [x] Record measured results and remaining scientific blockers; commit without pushing.

## Scope

This milestone changes baseline storage/linear algebra only. VC-NSNI, a new CWF boundary-trace formulation, and manuscript review are explicitly deferred. The existing pure-Neumann minimum-norm solve is preserved.

## Review

Implementation verification: 33 tests pass (`make test`, NumPy 2.2.6, SciPy 1.15.3). Independent facet-bilinear-form tests cover Neumann and Dirichlet assembly; the constrained sparse solution matches a dense reference. Direct comparison with pre-change assembly on a perturbed heterogeneous 6x6 cloud measured maximum matrix difference 5.33e-15, RHS difference 7.11e-15, and pressure difference 5.30e-14. A diagnostic assertion demanding bitwise-equal RHS was too strict for reordered sparse summation (7.11e-15 difference); no production/test tolerance was changed.

Largest-case implementation diagnostic (64x64 perturbed cloud, seed 7, delta 0.3): Darcy matrix 8192x8192, 623188 nonzeros, CSR storage 7511028 bytes; constrained system 8193x8193 with 631380 nonzeros. Maximum original-equation residual 3.87962231784833e-14; normwise backward error 1.4238792984548145e-15; gauge residual 1.975416358268589e-16. Dense gradient and shape-function storage remain; this is not an end-to-end linear-memory implementation.

Convergence verification: all eight manufactured cases completed (8x8 through 64x64 on both clouds). Fitted L2 rates are 2.015407682540619 uniform and 1.875452765376853 perturbed, with worst finest-grid L2 error 1.919416e-3. The perturbed-cloud rate is measured, not rounded up to second order.

`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONUNBUFFERED=1 make validate` completed all six scripts and the emitter with exit 0. Every explicit `passes` flag is true; convergence and spectrum are reported measurements, not threshold-gated checks. All six JSON artifacts identify source commit `26a18d059ac4ba276cb033c9cc4648298290420d`. Generated outputs contain 24 scalar macros, 8 convergence rows, and 8 conservation rows. Exact macro values were checked against the JSON fields.

- Analytical: assembled linear patch max node error 7.587264e-13 (tolerance 1e-11).
- Implementation: boundary-inclusive conservation max relative balance error 3.448482e-13 (tolerance 1e-10), including contrast 1e3 and the unchanged penalty sweep. Max absolute residual 1.324807e-11.
- Implementation: spectrum found zero spurious null modes both with and without the existing stabilization; worst perturbed null-excluded condition numbers 3.913e3 and 9.218e2. This is a conditioning comparison, not evidence of NSNI implementation.
- Implementation: FFT/direct relative difference 6.098199e-16 and stencil/RKPM difference zero. Timing is machine-dependent and does not establish universal FFT speedup.
- Physical: Buckley-Leverett relative front-speed error 3.847119e-3 and mass-balance error 6.215250e-15; front has left the domain at final time, as explicitly recorded by the script.
- Infrastructure: `make test` passes 33 tests; `git diff --check` passes. No tolerances or grid sizes were changed.

## Remaining scope and blockers

- VC-NSNI and the requested CWF boundary-trace formulation are not implemented by this storage/solver change; the existing Nitsche terms are preserved.
- The spectrum experiment remains the existing gradient-difference stabilization comparison, not an NSNI result.
- Tensor anisotropy is unsupported; conservation validation explicitly reports this gap.
- Pure-Neumann minimum-norm solves and gradient/shape-function storage remain dense.
- No manuscript review, manuscript build, push, or PR is included in this milestone.

## VS Code handoff verification (2026-09-25)

- Canonical main fast-forwarded from 2395fe8 to the completed manuscript and editor integration; local Michael C. Hillman / Karagozian & Case edits retained, with original stash and recovery copies preserved.
- Root and paper-directory builds pass. Installed LaTeX Workshop 10.19.0 live log records BUILD_DONE at 11:14:16 and selects paper/build/main.pdf; no PDF viewer was open for that path. Preview interaction itself remains unverified.
- 35 skills readable through each of four configured harness directories; all four profile checks pass. Repository-owned skill variants retained; see docs/VSCODE.md.
- Canonical test suite: 72 passed. All four repository audits pass following a forced fresh PDF build; numerical source and recorded scientific measurements are unchanged.
- Nothing pushed or deployed. Original frozen acceptance snapshots remain unchanged.
