# Formulation and implementation specification

This document is the authority for the numerical implementation. It is the
theory-to-code traceability anchor: every equation here maps to a named
function, and every reported number in the manuscript comes from the validation
scripts that exercise those functions. Where the manuscript and this document
disagree, the manuscript is the scientific authority and this document is
corrected.

Notation follows `paper/defs.tex` and the manuscript sections.

## 1. Package layout

```
rkpm/
  __init__.py
  window.py       window functions and support
  kernel.py       correction function, moment matrix, RK shape functions and gradients
  cloud.py        particle clouds: uniform lattice and perturbed clouds (1D, 2D)
  domains.py      nodal representative domains and interface connectivity
  vci.py          variational-consistency correction and least-squares stabilization
  enriched.py     enriched assembly: smooth block, enrichment block, interface flux
  darcy.py        Darcy/BVP solve, Dirichlet/Neumann data, flux post-processing
  manufactured.py manufactured solutions and their sources
  metrics.py      error norms, conservation residual, eigenvalue diagnostics
  fftops.py       convolution kernels and FFT operator application
  transport.py    IMPES saturation update, fractional flow, Buckley-Leverett
  io.py           deterministic artifact writing (JSON/CSV)
tests/            unit tests for the above
validation/scripts/  the six checks plus the macro emitter
scripts/plot_validation.py  figures
```

Dependencies: NumPy, SciPy only (SciPy sparse solvers). No GPU, no external
solvers. Determinism: no ambient RNG; any pseudo-random perturbation uses a
fixed seed recorded in the artifact.

## 2. Reproducing-kernel approximation

Let `x_J` be particles with volumes `V_J`, window radius `a`, and monomial
basis `P(x)` of degree `p` (`p = 1` unless stated).

- Window: cubic spline `phi_a(r)` with support `r <= a`, normalised so
  `phi_a(0) = 1`. Include the 1D and 2D tensor-product forms.
- Moment matrix `M(x) = sum_J P(x - x_J) P(x - x_J)^T phi_a(x - x_J) V_J`.
- Correction vector `b(x) = M(x)^{-1} P(0)`; invert with a fallback to
  pseudo-inverse and record any fallback in the artifact.
- Shape function `Psi_I(x) = phi_a(x - x_I) P(x - x_I)^T b(x) V_I`.
- Shape function gradient:
  `grad Psi_I(x) = grad[phi_a(x-x_I)] P(x-x_I)^T b(x) V_I
                + phi_a(x-x_I) grad[P(x-x_I)]^T b(x) V_I
                + phi_a(x-x_I) P(x-x_I)^T grad[b](x) V_I`
  with `grad[b]` obtained by differentiating
  `M b = P(0)`: `grad b = -M^{-1} (grad M) b`.

Requirements: `sum_I Psi_I(x) = 1` and `sum_I Psi_I(x) P(x_I - x) = P(0)`
to machine precision on the interior of any cloud; a unit test asserts both.

## 3. Particle clouds

- `uniform_1d(n, a)`: `x_I = (I + 0.5)/n` on `[0,1]`, `V_I = 1/n`.
- `uniform_2d(nx, ny, a)`: Cartesian lattice, `V_I = 1/(nx*ny)`.
- `perturbed_1d(n, a, delta, seed)`, `perturbed_2d(nx, ny, a, delta, seed)`:
  every particle displaced by a uniform random vector of maximum magnitude
  `delta * h`, `h` the lattice spacing. Volumes recomputed as the areas of the
  nodal domains of Section 4. `delta = 0.3` unless stated.

## 4. Nodal representative domains and interfaces

- 1D: node `I` owns the segment `[ (x_{I-1}+x_I)/2 , (x_I+x_{I+1})/2 ]`
  clipped to the boundary; `V_I` is its length. Interfaces are the shared
  points, one per neighbouring pair.
- 2D uniform: Cartesian dual cells (bounding boxes of the Voronoi cell), which
  coincide with the Voronoi cell on a uniform lattice. Interfaces are the
  shared vertical and horizontal edges.
- 2D perturbed: Voronoi cells via `scipy.spatial.Voronoi`, with the
  shared-edge list built from Voronoi ridge pairs. Domain volumes are the
  Voronoi cell areas. Interface measure `|Gamma_IJ|` is the ridge length.
- Each interface stores: the ordered pair (I,J), the outward normal `n_IJ`,
  the measure, and one or more quadrature points on the interface (use the
  ridge midpoint for simplicity, documented as such).

## 5. Enriched space and assembly

Degrees of freedom: nodal values `p_I` (smooth) and cell constants `pbar_I`
(enrichment), stacked as `[p ; pbar]`.

**Smooth block** (`v = Psi_J`), evaluated by nodal integration with the
variationally consistent gradients of Section 6:

```
A_JJ' = sum_K V_K a(x_K) gradVC Psi_J(x_K) . gradVC Psi_J'(x_K)  + stab_J
```

where `a(x)` is the diffusivity (scalar or tensor).

**Enrichment block** (`v = chi_I`):

```
F_IJ = - |Gamma_IJ| * avg(a)_{IJ} * ( grad p_h^RK(x_IJ) . n_IJ )
       + tau_IJ * |Gamma_IJ| * ( pbar_I - pbar_J )
```

`avg(a)_{IJ}` is the arithmetic average for the scalar case and, for a
discontinuous scalar permeability, the harmonic average; document which is used
in the artifact. The equation assembled in row `(N + I)` is

```
sum_J F_IJ = Q_I,     Q_I = q(x_I) V_I
```

with `F_IJ` computed **once per interface** and inserted as `+F_IJ` in row `I`
and `-F_IJ` in row `J`. Antisymmetry must be exact in floating point; this is a
hard requirement and is unit-tested.

Note that the smooth block couples only smooth DOFs, and the enrichment block
couples only enrichment DOFs, with the two blocks coupled through the RK
gradient in `F_IJ` and through the source. Assemble a single square system of
size `N + N`.

**Boundary conditions.** Dirichlet: replace the smooth row by `p_I = p_D(x_I)`
and the enrichment row by `pbar_I = p_D(x_I)` on Dirichlet nodes, with the
diagonal set to 1 and the row's off-diagonals zeroed. Neumann: add
`|Gamma_boundary| * g_N` to the corresponding row. Because the enrichment row
is an exact balance, a Neumann boundary flux enters that row directly.

**Solver.** `scipy.sparse.linalg.spsolve` on the sparse CSR matrix. Record
matrix size, nnz, and residual of the linear solve.

## 6. Consistency correction and stabilization

**VCI correction** (per shape function `J`, constant vector):

```
c_J = ( bnd_J - sum_K V_K grad Psi_J(x_K) ) / |Omega|
bnd_J = closed-integral over the domain boundary of Psi_J n
```

In 1D `bnd_J = Psi_J(1) - Psi_J(0)`; in 2D integrate `Psi_J n` over the four
domain edges with a Gauss rule, and document the rule. Then
`gradVC Psi_J(x_K) = grad Psi_J(x_K) + c_J`.

Required properties, each unit-tested:
1. `sum_K V_K gradVC Psi_J(x_K) = bnd_J` to machine precision.
2. `sum_J c_J = 0`, hence `sum_J gradVC Psi_J = 0`.

**Stabilization** (smooth block only):

```
stab(u,v) = sum_I gamma_I V_I ( grad u(x_I) - gbar u|_I ) . ( grad v(x_I) - gbar v|_I )
gbar u|_I = (1/V_I) * closed-integral over dOmega_I of u n      (divergence theorem)
```

Default `gamma_I = 1e-2 * trace(a) / h^2`-scaled; expose it and record the value
used. Required property, unit-tested: `stab(u,v) = 0` for `u` and `v` linear.

## 7. Validation cases

Each check writes a JSON artifact to `validation/<name>.json` and a CSV beside
it. All checks are deterministic and must run in well under a minute each
except the convergence study.

### `check_patch_test.py` → `validation/patch_test.json`
Interpolate `p(x,y) = 1 + 2x + 3y` (and the 1D analogue) exactly, apply the
smooth-block Laplace operator with naive gradients and with `gradVC`, and report
the maximum absolute nodal residual in each case.
Macros: `\PatchTestDirectError`, `\PatchTestVCIError`.

### `check_manufactured_convergence.py` → `validation/manufactured_convergence.json`
`p*(x,y) = sin(pi x) sin(pi y)`, `q = 2 pi^2 sin(pi x) sin(pi y)`, unit square,
Dirichlet data from `p*`. Uniform and perturbed clouds, `N = 8, 16, 32, 64`.
Report relative `L2` error of the smooth part at the particles against
`p*(x_I)` weighted by `V_I`, and the observed rates by least-squares fit of
`log e` against `log h`.
Macros: `\ConvergenceTableRows`, `\ConvRateRegular`, `\ConvRatePerturbed`,
`\ConvErrorFinest`.

### `check_cellwise_conservation.py` → `validation/cellwise_conservation.json`
Solve the enriched Darcy problem with a piecewise-constant permeability of
contrast `1e3` across `x = 0.5`, anisotropic tensor `diag(k1, k2)` with
`k1/k2 = 100` in one region, a random perturbation `delta = 0.3`, and a source
that is nonzero so the through-flow is nonzero. Recompute
`R_I = Q_I - sum_J F_IJ` from the fluxes and report `max_I |R_I|` and
`max_I |R_I| / Q_I` for a sweep of `tau` over at least three decades and for the
unperturbed and perturbed clouds.
Macros: `\ConservationContrast`, `\ConservationTableRows`.

### `check_stabilization_spectrum.py` → `validation/stabilization_spectrum.json`
Assemble the nodal-integrated smooth-block stiffness with and without
stabilization on a perturbed 2D cloud; report the count of eigenvalues below
`1e-10 * lambda_max` excluding the physical null space, for each case.
Macros: `\NullModeDirect`, `\NullModeStabilized`.

### `check_fft_equivalence.py` → `validation/fft_equivalence.json`
Periodic uniform lattice, `N = 64` per direction (report `N`). Build the
translation-invariant interpolation and derivative kernels from one reference
row; apply both the direct support sum and the FFT representation to a smooth
field and to a pseudo-random field. Report the maximum relative difference over
interior rows. For a non-periodic lattice, report the fraction of particles
lying within the window radius of the boundary.
Macros: `\FFTGridN`, `\FFTMaxRelError`, `\FFTBoundaryFraction`.

### `check_buckley_leverett.py` → `validation/buckley_leverett.json`
1D column `[0,1]`, `phi = 0.2`, Corey relative permeabilities with
`Swr = 0.2`, `Sor = 0.2`, `nw = 2`, `no = 2`, unit total velocity imposed by
the boundary flux. Solve the enriched pressure once, transfer the interface
flux, and advance the saturation with the upwind scheme of the manuscript,
timestep from the CFL condition with `CFL = 0.5`. Report the discrete front
speed (location of `Sw = 0.5` at the final dimensionless time divded by that
time), the Welge tangent speed from the fractional-flow curve, the relative
error between them, and the maximum relative global water-inventory error over
the run. Grid `n = 200` control volumes, final dimensionless time `1.0`.
Macros: `\BLErrorFrontSpeed`, `\BLMassBalanceError`, `\BLGridN`,
`\BLFinalTime`.

### `emit_paper_macros.py` → `paper/generated/results_macros.tex`
Reads every JSON artifact above and writes the macro file, plus
`paper/generated/convergence_table.tex` and
`paper/generated/conservation_table.tex` containing the tabular rows. Every
macro is wrapped in `\providecommand` so the manuscript builds before the first
run. The emitter **must** fail loudly if an artifact is missing or a required
field is absent; it must never invent or round a value.

## 8. Hard requirements

- Antisymmetry of `F_IJ` exact to machine precision, unit-tested.
- Cellwise residual `R_I` at round-off in every configuration tested,
  independent of `tau`, contrast, and perturbation.
- No tolerance, grid, or parameter may be tuned to make a check pass. Report
  what is measured, including failures.
- Report the verification category of every artifact: implementation,
  analytical, convergence, or physical validation.
