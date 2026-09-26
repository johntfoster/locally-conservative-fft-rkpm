# Final independent simulated peer review: derivation and correctness

This is simulated AI peer review, not journal acceptance. I reviewed the immutable final GPU candidate independently and did not consult other reports, historical votes, or supplement review history.

Snapshot: `.agent-runtime/reviews/fft-gpu-final-01/snapshot`.
Publication revision: `7bf2cfa15c36c273188675d39f084b7a3041d87c`.
Numerical revision: `1b1493a880621f83b1dac4b8dc2e7d516112ebf1`.
Manifest SHA-256: `31f333bd25b8cbf8938a3c9f9a48ce2edb54940b30f3f968f408b614257a0008`.
All 135 listed files were rehashed before and after review. No missing files or mismatches occurred. The snapshot was not modified.

## Required changes

None identified.

## Findings

- **GFD-01 — enrichment, gauge and conservation (verified).** `source/paper/sections/enriched_formulation.tex`, equations `eq:space` through `eq:global-balance`, and `conservation_appendix.tex`: the shared constant explains only a representation redundancy. Nonconstant cell corrections still introduce jumps and independent balance tests. The mean restriction acts on the smooth block and does not remove the indicator equations. Interface signs, both consistency couplings, source quadrature, and the physical-boundary contribution agree with the stated local and global conservation identities.
- **GFD-02 — stabilization and boundary extension (verified).** `source/paper/sections/nodal_integration.tex`, equations `eq:nsni-implicit`, `eq:nsni-volume`, `eq:cwf-quotient`, and `eq:cwf-reaction-flux`: the implicit gradient is differentiated with its moment correction, rather than replaced by an ordinary shape Hessian. The tensor contraction and cell moments agree with `rkpm/nsni.py`. The nonsymmetric corrected-test path and diagonal-moment approximation are explicitly scoped. The total-trace reaction enters the indicator equation with the same sign and integrated magnitude as the reported boundary flux.
- **GFD-03 — full periodic pressure system (verified).** `source/paper/sections/fft_rkpm.tex`, equations `eq:fft-full-volume` through `eq:fft-full-system`, and `source/rkpm/{periodic_flow,spectral_pressure}.py`: the h-scaling, square-cell second moment, variable-mobility multiplication, conjugated adjoints, two couplings, and penalty agree between manuscript, sparse assembly, and batched FFT action. The two mean constraints remove the representation and physical-pressure constants. Sparse datum elimination is compatible with the same quotient problem. The constant-mobility two-by-two Fourier inverse has the correct conjugate off-diagonal entries.
- **GFD-04 — retained IMPES and device evidence (verified).** `source/paper/sections/{transport,results,reproduction_appendix}.tex`, `source/rkpm/periodic_transport.py`, and archived Hamilton results: relaxation converges the same elliptic pressure equations and does not alter the incompressible model. Both iterative methods check a recomputed true residual. Phase fluxes are shared and upwinded; the production term contributes to the outgoing CFL scale; no saturation clipping is used. The paper distinguishes the last pressure solve from the final saturation state. CPU/HIP evidence concerns the same discrete problem, with no claim that the legacy cuda option denotes NVIDIA hardware. The reported lack of a GPU advantage over CPU FFT on these grids is consistent with the archived results.

## Optional note

- **GFD-O1 — pressure iteration justification.** `source/paper/sections/fft_rkpm.tex:121–138`: a short sufficient positive-definiteness and spectral-bound argument would make the choice of CG and the relaxation factor more self-contained. The complete operator includes negative consistency couplings, so positivity of mobility alone is not the entire argument; the chosen penalty and stabilization matter. This is optional for this evidence-scoped manuscript, which does not claim universal coercivity or convergence for arbitrary penalties. The independent projected-spectrum check below supports the stated tested regime.

## Checks performed

Read the complete manuscript root and included scientific sections, the conservation and FFT appendices, reproduction setup, declarations, and Hamilton protocol documentation. Traced the principal formulas into the frozen numerical implementation. Copied frozen code and tests into `/tmp/fft-gpu-final-derivation` and ran, from that scratch directory:

```text
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m pytest -q   tests/test_periodic_flow.py tests/test_named_formulation.py   tests/test_assembly.py tests/test_fft.py
37 passed in 2.32s
```

These implementation/analytical checks include independent sparse/FFT action agreement, finite-difference differentiation of the implicit field, heterogeneous pressure solutions, null modes, manufactured pressure refinement, nonperiodic constrained assembly, and all three coupled IMPES solvers. An initial shell probe found no `python` command; subsequent checks used the repository conda interpreter. An initial test launch outside scratch was repeated from scratch so it is the isolated run above that is counted.

An additional independent diagnostic used n=12, penalty 20, support 2.5h, seeded random mobility exp(U[-3,3]), and a dense orthonormal basis excluding both block constants. The full matrix symmetry defect was 2.22e-16. Generalized eigenvalues against the mean-mobility reference ranged from 0.07700831 to 3.62071313; the recorded damping gave spectral radius 0.98907755. Applying the constant Fourier inverse to its independently assembled matrix action recovered a random zero-mean vector to maximum error 5.63e-14. These are implementation checks of one additional heterogeneous case, not a universal theorem. A dense sampling of the quadratic fractional-flow derivative for viscosity ratio 5 gave maximum 2.45321856, below the stated conservative bound 3.6.

Independently compared corresponding archived CPU/HIP final arrays for every grid and solver. Maximum saturation difference was 9.992007221626409e-16, maximum pressure difference 6.661338147750939e-16; iteration and transport-step counts matched. Maximum recorded pressure residual across the two batches was 9.991696453543859e-11. This confirms device implementation agreement from the archive; I did not rerun GPU hardware measurements. No experimental physical validation is inferred.

## Limitations

I did not independently remeasure timings, execute the entire long validation suite, or re-audit all external reference full texts. The direct implementation and small-grid spectral checks do not establish an arbitrary-cloud coercivity theorem, and the recorded same-host experiment does not establish a universal GPU crossover. Those limitations are consistent with the manuscript claims.

ACCEPT
