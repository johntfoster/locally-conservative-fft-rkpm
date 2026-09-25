# Sparse baseline validation milestone

- [x] Verify isolated worktree, branch, HEAD, and clean starting state.
- [x] Assemble Darcy blocks and the Dirichlet gauge system as CSR; preserve every existing interface and boundary term.
- [x] Verify sparse bilinear form, constrained solution, and existing regression tests.
- [ ] Run the full manufactured sequence and all six scripts through `make validate`; generate macro/table artifacts.
- [ ] Record measured results and remaining scientific blockers; commit without pushing.

## Scope

This milestone changes baseline storage/linear algebra only. VC-NSNI, a new CWF boundary-trace formulation, and manuscript review are explicitly deferred. The existing pure-Neumann minimum-norm solve is preserved.

## Review

Implementation verification: 33 tests pass. Independent facet-bilinear-form tests cover Neumann and Dirichlet assembly; the constrained sparse solution matches a dense reference. Direct comparison with pre-change assembly on a perturbed heterogeneous 6x6 cloud measured maximum matrix difference 5.33e-15, RHS difference 7.11e-15, and pressure difference 5.30e-14. A diagnostic assertion demanding bitwise-equal RHS was too strict for reordered sparse summation (7.11e-15 difference); no production/test tolerance was changed. Full validation is pending.
