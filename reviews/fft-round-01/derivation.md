# Independent simulated peer review: derivation and correctness

This is a simulated AI review for CMAME, not journal acceptance. I reviewed the immutable FFT round 01 snapshot, candidate publication commit b063b32, numerical source 1b1493a. I did not read other reviewer reports or historical votes. Locations below are relative to the snapshot's `source/` directory.

## Integrity and scope

Before review, the SHA-256 of `SNAPSHOT.sha256` matched `71c847065f32d457bf875cd3616fcb912041fab64c296191a57d8f5a557824d8`, and all 118 listed files matched their hashes. Final verification repeated both checks: 118/118 matched, zero mismatches. The snapshot and working manuscript were not edited. Execution occurred only in `/tmp/fft-derivation-review/source`, copied from the snapshot. The report is the only repository file written by this reviewer.

I read REVIEW_SCOPE.md, AGENTS.md, VISION.md, the manuscript root and its substantive sections, and text extracted from the supplied compiled PDF. I traced the pressure/NSNI/transport equations through the implementation and selected recorded verification artifacts. This assessment concerns mathematical and implementation correctness; I did not independently repeat the full release packaging or timing pipeline. The optional GPU backend is unverified and supplies no evidence for GPU performance.

## Assessment

The complete periodic pressure operator is correctly represented in the manuscript. Its four blocks preserve the smooth volume term, NSNI contribution, both adjoint interface couplings, and enrichment penalty. Variable mobility occurs between direct and transpose gradient operations in physical space; it is not incorrectly diagonalized in Fourier space. The independently assembled and batched implementations follow these equations. The two periodic means remove distinct constant freedoms, while zero source mean provides compatibility. These are implementation and analytical findings, not physical validation.

The conservative construction is also coherent at physical boundaries. Testing the baseline by a cell indicator eliminates the broken-gradient and adjoint terms and leaves precisely its stated flux balance. In the named nonperiodic extension, the total-trace multiplier enters the cell row with the same sign and integrated magnitude as the distributed boundary reaction. The manuscript explicitly identifies the nonsymmetric Petrov quotient and avoids inheriting an unsupported coercivity theorem from the smooth-space source. Its finite set of patch, convergence and rank checks is described at the appropriate scope.

No required correction was identified. Two optional additions could make the mathematical justification easier to follow without changing the reported method or results.

## Comments

### D1 — Optional: explain why the periodic CG and relaxation choices are admissible

**Locations:** `paper/sections/fft_rkpm.tex:86`, `paper/sections/fft_rkpm.tex:120`, `rkpm/periodic_flow.py:170`, `rkpm/spectral_pressure.py:88`.

**Category:** analytical, supported by implementation checks.

The tested penalty is 20 and the Fourier reference blocks are checked for positivity. These choices work, but the prose moves directly from the symmetric block system to CG and the damping formula. A short bound would explain both decisions. Write `g=(D_q c)_I`, `j=(J_q o)_I`, and `j_-=(J_q o)_{I-e_q}`. The non-stabilization energy can be regrouped into cell contributions

`k_I [ h^2 g^2 - h g (j+j_-) + (eta/2)(j^2+j_-^2) ]`.

Completing the square leaves a nonnegative remainder for `eta >= 1`, since `(j+j_-)^2 <= 2(j^2+j_-^2)`. NSNI adds another nonnegative term. Together with positivity of the nonzero constant-mobility Fourier blocks, this establishes positive definiteness on the two-mean-zero subspace for the tested setting. It also supplies the comparison `A(k) <= (k_max/k_mean) P`, explaining the damping `0.8 k_mean/k_max`. This would be an economical justification rather than a request for a general irregular-cloud theorem. No incorrect solve or unsupported general stability claim was found in the current bounded presentation.

### D2 — Optional: retain a manufactured variable-mobility accuracy check

**Locations:** `validation/scripts/check_periodic_flow.py:62`, `paper/sections/results.tex:359`, `rkpm/periodic_flow.py:91`.

**Category:** analytical and convergence; distinct from implementation equivalence.

The recorded periodic manufactured solution uses unit mobility. The evolving-mobility calculation separately checks sparse/FFT equivalence and numerical refinement, so the current stated claims are supported. An additional analytic variable-mobility case would provide a useful independent guard against a shared implementation error in all solver routes.

I ran such a check in scratch with `p=sin(2*pi*x) cos(2*pi*y)`, `k=2+0.5 sin(2*pi*x)`, and `q=8*pi^2*k*p - 2*pi^2*cos(2*pi*x)^2*cos(2*pi*y)`. RMS total-pressure errors on n=12,24,48 were respectively 0.022066557043320077, 0.005615456193793147, and 0.0014102904450676342. The decrease is approximately second order. Recomputed relative residuals were below 8.2e-11 and maximum absolute cell balances below 1.5e-11. These are reviewer checks, not numbers proposed for insertion into the manuscript without its normal artifact pipeline.

## Detailed verification record

- **NSNI identity and indexing — analytical/source attribution.** `paper/sections/nodal_integration.tex:100–129` and `rkpm/nsni.py:29–69,131–136` use the spatial derivative of the implicit field, including derivatives of the moment inverse. The moment index selects the implicit component; it does not select the inner coordinate derivative. I independently retrieved and read the pertinent primary-source passages: Hillman and Chen, equations (47)–(49), Appendix B.3, and Appendix C.1–C.2. The source's Poisson matrices confirm the stated scalar contraction. The manuscript identifies the tensor contraction as its extension and limits the tensor test to conservation. [Primary full text](https://www.mcharleshillman.com/uploads/7/1/8/9/71894909/2016_an_accelerated_convergent_and_stable_nodal_integration_in_galerkin_meshfree_methods_for_linear_and_nonlinear_mechanics.pdf).
- **Boundary terms and reaction transfer — analytical/implementation.** `paper/sections/nodal_integration.tex:147–200` agrees with `rkpm/cwf.py:91–117,157–178`. Both boundary consistency terms and the prescribed-data lifting are supported by Hillman and Lin, equations (39), (49a,b), and section 4.4. The total-trace constraint, enrichment and conservative reaction distribution are explicitly distinguished as the present construction. [Primary full text](https://www.mcharleshillman.com/uploads/7/1/8/9/71894909/2021_consistent_weak_forms_in_meshfree_methods.pdf).
- **FFT operator, gauge and solver termination — implementation.** `paper/sections/fft_rkpm.tex:72–151`, `rkpm/periodic_flow.py:91–215`, and `rkpm/spectral_pressure.py:50–122` agree on signs, measures, source interpolation transpose and Fourier conjugation. Sparse principal-submatrix elimination followed by mean restoration is compatible with the two nullspaces. Iterative acceptance recomputes the true residual; pressure relaxation remains an elliptic solver inside IMPES.
- **Transport/CFL — analytical/implementation.** `paper/sections/transport.tex:5–75` and `rkpm/periodic_transport.py:59–98` use one oriented water flux and opposite scattering. Production is included in the timestep outflow scale. The quadratic fractional-flow derivative bound follows from `2m S(1-S) <= m/2` and `m S^2+(1-S)^2 >= m/(m+1)`. The code checks saturation bounds without clipping, and inventory change is checked against accumulated source. The displayed CFL's subsequent production qualification matches the implementation.
- **Targeted execution — implementation/analytical.** In scratch, `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m pytest -q tests/test_periodic_flow.py tests/test_named_formulation.py tests/test_assembly.py` passed all 29 tests. These include implicit-field finite differences, variable-mobility symmetry/rank, direct/FFT/sparse equivalence, manufactured pressure convergence, trace/reaction balances, and all three evolving-mobility solvers. A nonfatal pytest cache-permission warning arose because the copy retained frozen directory permissions; it did not affect the test results. An initial command using unqualified `python` failed because that executable was absent; the successful run used system Python 3.
- **Recorded refinement — convergence.** `validation/periodic_transport_refinement.csv` contains decreasing spatial and temporal errors; the manuscript states that these use finer numerical references. The periodic pressure artifact also records decreasing manufactured errors. These checks establish the measured convergence, not universal asymptotic order.
- **Scope — physical validation.** No experiment or hardware-verified GPU execution was reviewed or claimed. Gravity, capillarity, irregular-cloud FFT acceleration and physical-boundary FFT correction remain outside the demonstrated scope. The manuscript states these limits clearly.

ACCEPT
