# Independent simulated CMAME peer review — derivation and correctness

Reviewer identity: `/root/fft_round02_derivation`. This is simulated AI peer review, not journal acceptance. Review date: 2026-09-25.

## Frozen identity and independence

Reviewed round: `fft-round-02`. Snapshot: `.agent-runtime/reviews/fft-round-02/snapshot`. Candidate publication revision: `2b31bda4a09869649d6ad762d723c30c61441426`; numerical artifact revision: `1b1493a880621f83b1dac4b8dc2e7d516112ebf1`.

Before and after review, SHA-256 of `SNAPSHOT.sha256` equaled the declared identifier `aa15c6c9058bf9039a3f0bf63d3f491e82f26fb2652c268068af0fa351d6855f`. Every one of its 117 listed files was rehashed successfully on both occasions; none was missing or mismatched. The supplement's 11 internally listed payload files also matched their hashes. Its release metadata identifies the candidate revision above and workflow revision `74309a56c009d65aa83f7729e6775fb8fea340ce`.

I read `REVIEW_SCOPE.md` and reviewed only frozen manuscript, implementation, tests, recorded evidence, and supplement metadata/payload. I read no other reviewer reports or earlier votes and launched no subagents. I made no source or snapshot edits. Executions used `/tmp/fft-r02-derivation-ch9EQV`, copied from the frozen source. The only review deliverable written is this report.

## Assessment

The local-balance derivation, the complete periodic NSNI operator, the pressure gauges, and the iterative pressure calculations support the claims within their stated scope. I found no required mathematical or implementation correction.

**D-01 — Local conservation follows from the retained indicator rows.** Locations: `source/paper/sections/enriched_formulation.tex:157–240`, `source/paper/sections/conservation_appendix.tex:4–47`, and `source/paper/sections/nodal_integration.tex:172–201`. Category: analytical and implementation verification. The flux signs agree with the outward normal and pressure-jump definitions. Choosing a cell indicator removes the smooth volume and adjoint terms and retains the interior and boundary fluxes with the stated source quadrature. The coefficient-mean constraint acts only on smooth rows. For the named constrained extension, the boundary reaction enters the indicator equation with the same sign and total magnitude as its distributed boundary flux. The text correctly separates conservation of the discrete source from pressure accuracy and does not infer an enriched-space coercivity theorem from the cited smooth-space formulation.

**D-02 — The FFT action includes the actual implicit-gradient stabilization and both couplings.** Locations: `source/paper/sections/nodal_integration.tex:98–134`, `source/paper/sections/fft_rkpm.tex:61–118`, `source/rkpm/nsni.py:29–70`, `source/rkpm/periodic_flow.py:64–139`, and `source/rkpm/spectral_pressure.py:50–69`. Category: analytical and implementation verification. Differentiation of the implicit field retains the derivative of the inverse moment matrix. The square-cell moment is correctly `h^4/12`; the volume scaling is `h^2`. The smooth/enrichment off-diagonal blocks are transposes, with the correct negative sign and face factor `h`. Physical-space multiplication by current mobility remains between gradient and transpose-gradient operations. No ordinary Hessian, filter, or uniform-mobility substitution replaces the heterogeneous NSNI residual. Independent sparse assembly and finite-difference checks meaningfully exercise these identities.

**D-03 — The two periodic gauges and solver comparisons are consistent.** Locations: `source/paper/sections/fft_rkpm.tex:105–151`, `source/rkpm/periodic_flow.py:141–216`, and `source/rkpm/spectral_pressure.py:71–122`. Category: analytical and implementation verification. Separate means remove representation redundancy and the physical pressure datum. The zero-source compatibility condition supplies the equations omitted by sparse datum elimination; restoring the means does not alter pressure gradients or correction jumps. The reference inverse uses the coupled Fourier blocks, including stabilization. The batched solver checks a recomputed residual before accepting either CG or relaxation. Relaxation is correctly described as another elliptic pressure solver inside the same IMPES update, not a physical compressibility model. The recorded support and penalty admit the required positive spectrum in the tests and the additional diagnostic below.

**D-04 — Conservative transport and the scope of accuracy evidence are stated correctly.** Locations: `source/paper/sections/transport.tex:16–75`, `source/paper/sections/reproduction_appendix.tex:170–203`, `source/paper/sections/results.tex:319–425`, and `source/rkpm/periodic_transport.py:59–110`. Category: implementation, analytical, and convergence verification. A shared upstream state preserves antisymmetry of phase flux. The timestep includes production in the outgoing-flow scale and uses a conservative fractional-flow derivative bound. The last pressure solve uses the saturation before the final update, as the caption now states. The paper distinguishes manufactured pressure accuracy, numerical saturation refinement, and algebraic solver equivalence. It makes no experimental physical-validation or hardware-verified GPU claim.

## Independent execution

With the supplied Conda interpreter and `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONNOUSERSITE=1`, I ran:

```text
python -m pytest -q tests/test_periodic_flow.py tests/test_named_formulation.py tests/test_assembly.py tests/test_fft.py
37 passed in 2.37s
```

These tests cover full heterogeneous operator equivalence and symmetry, the two constant modes, finite differences of implicit-gradient stencils, periodic manufactured refinement, direct/FFT solution and balance agreement, both iterative methods, evolving-mobility transport, and nonperiodic enriched assembly/constraints.

I additionally formed an independently projected dense generalized eigenproblem at `n=12`, support `2.5h`, penalty `20`, with NumPy seed `92426` and mobility `exp(U[-1.5,1.5])`. The reference was the assembled constant-mean-mobility operator. Its projected eigenvalues ranged from `0.3124082981119143` to `2.5486905977596432`; the stated relaxation damping gave spectral radius `0.9184790612745293`. The largest action on either constant mode was `2.842170943040401e-14`. For a subsequent zero-mean random source, CG took 30 iterations with true relative residual `4.283532142554762e-11`, maximum coefficient difference from sparse LU `4.055015871695655e-13`, and independently scattered balance maximum `1.638397750802767e-12`. Relaxation took 248 iterations, with corresponding values `9.864184862786409e-11`, `1.1140151301436418e-12`, and `7.743672023052817e-12`.

These are additional implementation/analytical diagnostics, not replacements for the recorded manuscript measurements. I did not rerun the complete timing/refinement campaign, reproduce the PDF build, conduct an external full-text citation audit, or execute a GPU backend. Hash and supplement checks establish infrastructure identity, not new scientific execution of every archived result. No physical validation was performed or inferred.

## Required changes

None.

## Optional note

**D-OPT-01 — Explain the positive-operator basis for the periodic solver.** Location: `source/paper/sections/fft_rkpm.tex:120–137`; supporting code: `source/rkpm/periodic_flow.py:170–193`, `source/tests/test_periodic_flow.py:9–23`. Category: analytical exposition. A brief explanation that CG applies on the two-mean-zero subspace, with positive reference blocks checked for the selected support/penalty, would help readers connect the solver to its algebraic assumptions. A sufficient-penalty argument could be useful future theory. This is optional: the manuscript already limits its conclusions to tested cases, and the existing spectrum tests and independent diagnostic support the reported computations. Do not turn those finite checks into a claim for every support, penalty, or particle arrangement.

ACCEPT
