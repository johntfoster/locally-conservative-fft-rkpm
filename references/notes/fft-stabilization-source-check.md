# Stabilization and boundary-source check, 2026-09-25

The full author-hosted papers were inspected while revising the manuscript prose.
The implementation's enriched extension is not attributed to either source.

- Hillman and Chen (2016), DOI 10.1002/nme.5183: equations (47)–(49),
  printed page 615, support the support-local assumed-test-gradient correction.
  Appendix C.1, equations (C.1)–(C.2), printed page 628, supplies the Poisson
  volume and implicit-gradient stabilization matrices. The moment index selects
  the implicit component; both coordinate derivatives occur inside that component's
  gradient. Appendix B.3 differentiates the implicit field, including its correction.
  [Full text](https://www.mcharleshillman.com/uploads/7/1/8/9/71894909/2016_an_accelerated_convergent_and_stable_nodal_integration_in_galerkin_meshfree_methods_for_linear_and_nonlinear_mechanics.pdf).
- Hillman and Lin (2021), DOI 10.1016/j.cma.2020.113448: equation (39) and
  equations (49a,b) retain both boundary consistency terms and the prescribed-data
  lifting. Section 4.4 requires essential boundary enforcement on the uncondensed
  system. The present total-trace multipliers and transfer of their reactions to
  enriched cell balances are additional construction.
  [Full text](https://www.mcharleshillman.com/uploads/7/1/8/9/71894909/2021_consistent_weak_forms_in_meshfree_methods.pdf).

Verdict: these sources support the unchanged smooth-space ingredient identities.
The periodic reduction and complete FFT enriched operator are derived and verified
in this repository; neither source supplies their verification.
