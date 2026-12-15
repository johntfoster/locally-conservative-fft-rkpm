# Fast-convolving RKPM: equation-to-code map

This note maps the manuscript's fast-convolving section (`paper/sections/fc_rkpm.tex`,
labels `eq:fc-*`) to the implementation and to the checks that verify each term.
The convolution form follows Jafarzadeh and Hillman, *An Ultra-high-speed
Reproducing Kernel Particle Method*, arXiv:2403.19854 (local copy:
`references/jafarzadeh2024/jafarzadeh2024fastconvolving.pdf`), cited below as JH.

| Manuscript | Meaning | JH | Implementation | Verification |
|---|---|---|---|---|
| `eq:fc-chi` | characteristic function, box embedding | (40), Sec. 5.1 | `rkpm.fcrkpm.FCLattice(chi=...)`, `embedded_unit_box` | `check_fft_equivalence.py` dense: no nonzero entry outside Ω |
| `eq:fc-convolution` | circular convolution, reflected kernel | (34), (55) | `FCLattice.fft/ifft`, `kernel_hat.conj()` | dense/field equivalence |
| `eq:fc-kernel` | fixed kernels `K_p = P_p φ_a` | (44) | `FCLattice._build_kernels` (`kernel`, `kernel_grad`, `moment_kernel*`) | dense equivalence |
| `eq:fc-shape` | corrected-kernel shape function; moment matrix by convolution | (41), (49), (80) | `FCLattice._build_corrections` | dense equivalence vs `rkpm.kernel.shape_function_matrix` |
| `eq:fc-interpolation` | interpolation | (63), (94) | `FCLattice.evaluate(which=('value',))` | dense, fields, affine reproduction |
| `eq:fc-gradient` | direct gradient incl. `∇b = -M⁻¹(∇M)b` | not in JH (JH uses implicit gradients) | `evaluate(which=('gradient',))`, `correction_grad[:,0]` | dense vs `rkpm.kernel.direct_gradient_matrix` |
| `eq:fc-implicit` | implicit gradient and NSNI derivative | (42)–(47) for `U`; `H` is new | `evaluate(which=('implicit','hessian'))`, `correction[:,1:]`, `correction_grad[:,1:]` | dense vs `rkpm.nsni.implicit_gradient`; FD test `tests/test_periodic_flow.py` |
| `eq:fc-generic` | one set of convolutions for all operators | — | `FCLattice.convolved` (1 FFT + s(d+1) iFFT) | all of the above |
| `eq:fc-adjoint` | transposed operators grouped by kernel | (57), (91) | `FCLattice.adjoint` | bounded operator vs `rkpm.cwf.assemble` |
| `eq:fc-flow` | VC test-gradient flow term as transpose + support convolution | — | `FCDarcy.apply` (`flow`, `support_sum`) | `check_fc_darcy.py` operator difference |
| VC correction `δ_J` | column sums and support volume by convolution; target `t_J` direct | — | `FCDarcy.__init__` (`column`, `support_volume`, `target`) | `vc_correction_relative_difference` |
| `eq:fc-face-flux` | enrichment couplings by lattice shifts | — | `FCDarcy.apply`, `FCDarcy.interface_fluxes`; periodic `PeriodicDarcy.apply`, `SpectralPressure.apply` | balance recomputation |
| load | transposed interpolation of `Vq` | (60), (92) | `FCLattice.adjoint(value=...)` | `load_relative_difference` |
| boundary terms (not convolutional) | Nitsche terms (`eq:nitsche-boundary`), `t_J` at off-lattice points; local penalty constants by one small eigenproblem per segment | App. A needs on-lattice points; Sec. 5.4.2 allows direct | `rkpm.fc_darcy.unit_square_boundary`, `sparse_shapes`, `rkpm.cwf.segment_penalty_constants` | penalty-constant difference (1e-8), operator difference with shared constants (1e-12), equivalence |
| `eq:fc-relaxation`, solvers | periodic CG / relaxation; bounded right-preconditioned GMRES with box inverse + Woodbury boundary correction (segment penalties lumped at centroids, plus mean row) | Sec. 5.4.3 (Krylov) | `SpectralPressure.solve`, `FCDarcy.solve`, `rkpm.krylov.gmres` | IMPES solver agreement; FC vs LU solutions |

## Not convolutional (stated in Section `sec:fc-limits`)

* Boundary quadrature points lie off the cell-centred lattice; their
  RK values need `M(x^f)` at non-lattice points. Direct support sums, `O(N_Γ M_Γ)`.
* The mean-condition multiplier: one dense bordering row and column.
* Perturbed clouds: shape functions are not functions of `x_I − x_J`; all
  perturbed-cloud results use the direct implementation.
* Upwind transport: pointwise selection on face fluxes, `O(N)`.

## Periodic special case

With `chi = 1` the corrections are uniform; `PeriodicDarcy.symbols()` reads the
collapsed stencils off the FC route by applying it to an impulse. The direct
reference `rkpm.periodic_flow.periodic_direct_operators` sums over periodic image
particles and shares no data with the FFT route.
