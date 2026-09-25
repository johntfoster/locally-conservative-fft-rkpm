# Independent reviewer 1 — derivation and variational formulation

**SIMULATED AI PEER REVIEW.** This is an independent technical assessment of the frozen snapshot, not a journal acceptance decision.

## Snapshot integrity and scope

- Declared and independently computed SHA-256 of `SNAPSHOT.sha256`: `b814ce9d140e4cdf7b6d6485794d1d2787db2898dbf5f0d0d900aadf3dd94695`.
- Rehashed **all 255 listed files**, before and after review: **zero missing files; zero mismatches**.
- Snapshot Git HEAD: `d2813b01011ad3b7f11130b6f3f994f440df5c3b`.
- Read the snapshot authority/scope, manuscript source and PDF text, formulation specifications, relevant implementation, tests, and comparison artifacts. No other reviewer reports were read. Snapshot and live source were not modified; tests disabled bytecode and pytest cache generation.

The assessment concerns the baseline weak form, conservation proof, named VC-NSNI volume construction, and enriched CWF-II boundary/quotient extension. It does not certify general stability, general anisotropic accuracy, or a full FFT pressure solver; the manuscript itself does not claim these.

## Primary-source verification

Independently checked the author-hosted papers and confirmed the identities of the supplied full-text caches by titles, authors, journal details, and DOIs:

1. [Hillman–Chen, IJNME 107 (2016), 603–630, DOI 10.1002/nme.5183](https://www.mcharleshillman.com/uploads/7/1/8/9/71894909/2016_an_accelerated_convergent_and_stable_nodal_integration_in_galerkin_meshfree_methods_for_linear_and_nonlinear_mechanics.pdf), especially Eqs. 27–39, 47–49, and Appendix C.1–C.2.
2. [Hillman–Lin, CMAME 373 (2021), 113448, DOI 10.1016/j.cma.2020.113448](https://www.mcharleshillman.com/uploads/7/1/8/9/71894909/2021_consistent_weak_forms_in_meshfree_methods.pdf), especially Eqs. 37, 39, 49 and §4.4.

The implemented negative implicit-gradient selector, test-only support correction, and moment weighting of the gradient of each implicit scalar component match the first source. In particular, exchanging the two higher-gradient indices would be wrong; the current ordering is correct. The second source supports the two negative consistency terms, negative adjoint data lifting, and additional strong boundary enforcement. Neither source establishes this paper’s enriched quotient or its reaction transfer, and the manuscript expressly identifies those as its own extension.

## Findings

### Baseline and conservation — sound within stated scope

`paper/sections/enriched_formulation.tex`, Eqs. `mixed-weak`, `smooth-eq`, `local-balance`, and `global-balance`, agree with the assembled scalar Dirichlet blocks in `rkpm/eg.py`. The RK source is the quadrature functional `S.T @ (V*q)`, not collocation. Interior adjoint lifting is retained. The total boundary trace includes enrichment, and its positive Nitsche data lifting has the correct sign in every test row.

Testing by a cell indicator removes the broken-gradient and adjoint terms, leaving the stated outgoing interior and boundary fluxes. Oriented pair cancellation gives global balance. The manuscript correctly qualifies this as an algebraic balance of the discrete source, conditional on solving the equations, rather than a pressure-accuracy or stability theorem. Its ordinary sum of spaces and separate representation gauge are appropriate.

### Named volume operator — faithful and appropriately qualified

`paper/sections/nodal_integration.tex`, Eqs. `nsni-test-correction`–`nsni-volume`, match `rkpm/nsni.py`. The analytic implicit derivative differentiates the window, polynomial, and inverse moment matrix. Diagonal geometric moments are not fitted parameters. Omission of first/mixed moments on irregular cells is disclosed. The tensor contraction is explicitly an extension, not attributed to the scalar source theorem. No gradient-difference regularizer is mislabeled NSNI.

### Quotient, trace constraints, and reactions — coherent discrete construction

The bordered equation `cwf-quotient` matches `rkpm/cwf.py`. The smooth-only gauge border cannot contaminate a P0 row. The test-side correction does not generally preserve the redundant constant test combination; therefore a nonzero smooth multiplier is not by itself an inconsistency. Choosing the declared mean-zero smooth test/trial representatives defines a specific Petrov scheme, not simply a symmetric null-mode removal. The paper acknowledges this distinction.

The trace constraints apply to the total field at the declared independent boundary points. They do not claim pointwise enforcement between those points. Grouped reaction transfer integrates to the constraint reaction, so the boundary-inclusive P0 balance follows directly from the constrained system. This establishes conservation, not convergence of the reaction flux to the physical flux; no such unsupported inference is made.

### Evidence and independent numerical checks

Executed, read-only:

`PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 /home/jfoster/miniconda3/envs/locally-conservative-fft-rkpm/bin/python -m pytest -p no:cacheprovider -q tests/test_named_formulation.py tests/test_assembly.py`

Result: **22 passed in 1.20 s**. This includes affine reproduction, independently differenced implicit derivatives, anisotropic stabilization-index sensitivity, strong trace enforcement, and boundary reaction accounting.

Also performed an additional perturbed 7×7 case with seed 93, source `1+x`, and boundary data `1+x²`, without writing artifacts. An independently constructed null space of the complete trace/gauge constraint matrix gave projected residual **2.58e-15**. Constraint rank was **29/29**; the smooth multiplier was **−0.02913**, illustrating why its vanishing cannot be assumed. Relative cell balance was **1.89e-18** using the documented extended-precision evaluation. For independent random coefficients and random reactions, the recomputed flux residual agreed with the matrix P0 residual to **4.20e-15**. This last check does not depend on obtaining a balanced solved state.

The comparison artifact reports finite manufactured rates and small-system singular values, not an asymptotic or uniform coercivity theorem. The manuscript limits its anisotropic evidence to conservation and distinguishes discrete nodal error from continuum norms. These scope qualifications are scientifically necessary and present.

## Required changes

**None for this derivation-focused review.** No blocking mathematical or primary-source fidelity defect was found in the reviewed snapshot.

## Optional notes (stable comment IDs)

- **D1 — Clarify the constant-test wording.** At `paper/sections/nodal_integration.tex:167–170`, “corrected smooth tests need not annihilate constants individually” could more precisely say that the corrected gradients need not annihilate the **constant coefficient combination**, i.e. `sum_J Gtest[I,q,J]` need not vanish. Individual original basis gradients are already nonzero. The implemented quotient is clear from the surrounding equation, so this wording does not invalidate it.
- **D2 — Name the residual diagnostic literally.** `rkpm/cwf.py:184–195` calls the full normalized bordered-system residual `projected_equation_residual`. It is a useful, stronger algebraic check and implies the constrained projected equations, but it is not explicitly formed by projection. Renaming the field or documenting that implication would improve traceability. The independently projected check above confirms the current interpretation.
- **D3 — Bring the baseline module synopsis into agreement.** `rkpm/eg.py:7` still uses a direct-sum symbol, whereas the manuscript and `docs/FORMULATION.md` correctly use a sum/quotient. Lines 35–37 also overstate residuals as “round-off rather than at a tolerance”; the manuscript’s solve-residual qualification is preferable. These are ancillary documentation inconsistencies, not faults in the current derivation or executable assembly.

ACCEPT
