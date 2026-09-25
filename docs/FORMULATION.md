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
  vci.py          variational-consistency correction and stabilising stiffness
  eg.py           enriched Galerkin assembly: smooth block, enrichment block,
                  interface and boundary fluxes, cellwise balance residuals
  fft.py          convolution kernels, FFT operator application, timing
  transfer.py     conservative pressure-to-transport flux transfer, saturation update
  artifacts.py    deterministic artifact writing (JSON/CSV)
tests/            unit tests for the above
validation/scripts/  the six checks plus the macro emitter
paper/generated/  emitted macros and table rows (generated, never hand-edited)
```

The layout above is the layout as implemented.  An earlier revision of this
document listed `enriched.py`, `darcy.py`, `manufactured.py`, `metrics.py`,
`fftops.py`, `transport.py` and `io.py` as separate modules; the implementation
consolidates those into `eg.py`, `fft.py`, `transfer.py` and `artifacts.py`, and
this document is corrected to match the code.  Figures under `scripts/` are not
implemented.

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

`avg(a)_{IJ}` is the arithmetic average, `0.5 (a_I + a_J)`; a harmonic average
for discontinuous permeability is *not* implemented, and the arithmetic average
is recorded as the average in use.  The equation assembled in row `(N + I)` is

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

**Boundary conditions.** Particles sit at nodal-domain centroids, so in general
no particle lies on the boundary and a strong nodal Dirichlet condition cannot
be stated at all. Dirichlet data are imposed **weakly at the boundary facet
centres** by a Nitsche formulation,

```
N1 = -int kappa (grad p . n) q,    N2 = -int kappa (grad q . n) p,
N3 = +int (gamma / h) p q,
```

using the same facet quadrature as the VC gradient, so the cancellation against
the volume term is exact to round-off rather than approximate. The boundary
control volumes carry the corresponding outward flux
`Phi_f = |f| (kappa grad p . n)_I - (gamma / h_f) |f| (p_f - p_D)`, which the
cellwise balance must include; omitting it leaves boundary cells unbalanced at
O(contrast). A pure Neumann problem carries no boundary facet data. The
enrichment has a one-parameter gauge freedom `(c, o) -> (c + alpha, o - alpha)`
that leaves the pressure unchanged; it is removed by `sum_I V_I c_I = 0`
imposed with a Lagrange multiplier.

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

**Stabilization** (smooth block only), as implemented:

```
K = K_vc + alpha * K_stab
K_stab[I,J] = sum_K V_K kappa_K
    ( grad Psi_I - gradVC Psi_I )(x_K) . ( grad Psi_J - gradVC Psi_J )(x_K)
```

Both gradients are exact for fields in the reproduced basis, so their difference
annihilates those fields and the added term does not perturb consistency; that is
verified by the patch test rather than assumed. `alpha` defaults to `1`.

**Measured behaviour, which differs from the usual rationale.** The anticipated
justification for this term is that nodal integration leaves spurious near-null
modes. On the clouds tested (perturbed 2D, `n` up to 32, `delta` up to 0.45)
that is **not** observed: the smooth-block stiffness has exactly one null
eigenvalue, the constant mode, with and without stabilization, and no eigenvalue
falls below `1e-10 * lambda_max`. The measured effect of `K_stab` is a reduction
of the null-excluded condition number by a factor of roughly three to four (for
example `3.9e3 -> 9.2e2` at `n = 32`), because the VC correction replaces the
pointwise gradient with a domain-averaged one and so acts as a smoother. See
`validation/stabilization_spectrum.json`.

## 7. Validation cases

Each check writes a JSON artifact to `validation/<name>.json` and a CSV beside
it. All checks are deterministic and must run in well under a minute each
except the convergence study.

### `check_patch_test.py` → `validation/patch_test.json`
Interpolate `p(x,y) = 1 + 2x + 3y` (and the 1D analogue) exactly. Two distinct
measurements are reported, because one number cannot separate the two effects at
work.

*Interior residual.* Applied to a linear field the bare smooth-block volume
stiffness leaves `r_I = c . int_{dOmega} Psi_I n dA`, the boundary trace of the
shape function. RKPM shape functions do not vanish on `dOmega`, so this is
non-zero and is a property of the unassembled operator, not a patch-test
failure; it must not be reported as one. It is informative only at particles
whose window does not touch `dOmega`, where the trace vanishes identically and
the residual tests directly whether the gradient is linearly exact. Measured:
with `gradVC` it is at round-off, and with naive gradients it is also at
round-off on a *uniform* lattice (whose symmetric stencil makes nodal
integration accidentally exact) but `O(1e-1)` on perturbed clouds. That
contrast is the point of the correction, and it only appears on irregular
clouds.

*Assembled node error.* The actual patch test: solve the assembled enriched
system with Dirichlet data taken from the exact field and compare node values.
This must be at round-off.

Macros: `\PatchTestDirectError` (naive-gradient interior residual),
`\PatchTestVCIError` (VC interior residual), `\PatchTestAssembledError`.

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
contrast `1e3` across `x = 0.5`, a random perturbation `delta = 0.3`, and a
source that is nonzero so the through-flow is nonzero. Recompute
`R_I = sum_e F_Ie - sum_f Phi_f - V_I f(x_I)` from the fluxes, boundary flux
included, and report `max_I |R_I|` together with its relative size for a sweep
of the penalty over at least three decades and for the unperturbed and perturbed
clouds.

The relative size is `|R_I|` normalised by the flux crossing cell `I`,
`|R_I| / (sum_e |F_Ie| + sum_f |Phi_f| + |V_I f|)`, not by `Q_I`. `R_I` is a
difference of fluxes, so the flux is its natural scale; dividing a round-off
residual by `V_I f`, which can be as small as `1/64`, reports `~1e-10` with no
physical content.

The boundary term is not optional. Boundary control volumes carry the outward
Nitsche flux `Phi_f`; omitting it leaves them unbalanced at `O(contrast)`
(measured `8.5e1` and `3.2e2` for uniform and perturbed clouds) while interior
cells stay at round-off, which is exactly the failure mode that looks like a
passing check if only interior cells are inspected.

Specification deviation: the anisotropic tensor `diag(k1, k2)` with
`k1/k2 = 100` requested above is **not** exercised, because `rkpm.eg` supports
scalar mobility only. The artifact records `anisotropy_supported: false`.
Macros: `\ConservationContrast`, `\ConservationTableRows`,
`\ConservationMaxResidual`, `\ConservationMaxRelativeError`.

### `check_stabilization_spectrum.py` → `validation/stabilization_spectrum.json`
Assemble the nodal-integrated smooth-block stiffness with and without
stabilization on perturbed and uniform 2D clouds; report the count of
eigenvalues below `1e-10 * lambda_max` excluding the physical null space.

Measured: that count is `0` in every case, with and without stabilization. No
spurious near-null modes were found, so the operator is not rank deficient on
the tested clouds and stabilization is not needed for solvability. The macro
names are kept for the manuscript contract and their measured values are `0`
and `0`; the genuine measured effect of the stabilization is the reduction of
the null-excluded condition number, reported by `\CondDirect`,
`\CondStabilized` and `\CondImprovement`. Conditioning is reported with the null
mode excluded, since including a null eigenvalue makes `cond` a ratio against
its own round-off.
Macros: `\NullModeDirect`, `\NullModeStabilized`, `\CondDirect`,
`\CondStabilized`, `\CondImprovement`.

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
timestep from the CFL condition with `CFL = 0.5`, taken from the fastest
characteristic rather than from the unit velocity. Grid `n = 200` control
volumes, final dimensionless time `1.0`.

Time is measured in pore volumes injected, `t_D = u t / (phi L)`. The front
speed is only comparable with the Welge tangent in that unit; in physical time
the front moves at `u fw' / phi`, a factor `1 / phi` faster, which is a
normalisation error rather than a discretisation error.

Final-time quotient: with the Corey parameters fixed above, the Welge tangent
speed is about `2.0` per unit dimensionless time, so the shock breaks through at
`t_D ~ 0.49` and no `Sw = 0.5` crossing exists inside the column at `t_D = 1`.
The final-time quotient requested above is therefore **undefined** for these
parameters, and the check reports instead the shock speed from the least-squares
slope of the crossing trajectory over the interval where the crossing is inside
the column, together with the breakthrough time and an explicit flag. Mass
balance is tracked as inventory against the cumulative boundary flux, not as
conservation of inventory, because the column is open at the inlet.
Macros: `\BLErrorFrontSpeed`, `\BLMassBalanceError`, `\BLGridN`,
`\BLFinalTime`, `\BLWelgeSpeed`, `\BLDiscreteFrontSpeed`.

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
  independent of `tau`, contrast, and perturbation. This includes **boundary
  control volumes**: the outward Nitsche flux `Phi_f` must appear in the balance
  of every cell touching `dOmega`, not only in the interior rows. A check that
  inspects interior cells alone passes while boundary cells are wrong by
  O(contrast), so the boundary term is part of the requirement, not an extra.
- No tolerance, grid, or parameter may be tuned to make a check pass. Report
  what is measured, including failures.
- Report the verification category of every artifact: implementation,
  analytical, convergence, or physical validation.
