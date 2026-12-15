# Formulation and implementation specification

This document maps the boundary-smoothed baseline to the manuscript and code.
The separately named VC-NSNI extension with its Nitsche boundary is specified in
`docs/FORMULATION_COMPARISON.md`; neither path may silently replace the other.
Equations, code and measured evidence must agree before acceptance review.

## 1. Package and evidence

- `kernel.py`, `window.py`: RK shape functions and direct gradients.
- `cloud.py`, `domains.py`: particles and conservative integration geometry.
- `vci.py`: cellwise boundary-smoothed gradients and separate spectrum diagnostic.
- `eg.py`: symmetric enriched baseline, Nitsche data, gauge, fluxes and balance.
- `fft.py`: periodic interpolation/derivative stencils and direct/FFT actions.
- `transfer.py`: conservative flux-transfer helpers.
- `artifacts.py`: source-stamped JSON/CSV; `validation/scripts` supplies checks.
- `scripts/plot_validation.py`: recorded-artifact plotting, not a second solve.

NumPy and SciPy provide numerical computation; Matplotlib generates figures,
pytest runs unit tests, and LaTeX tools build the paper. The requirements state
version ranges, not an exact environment lock. Seeds and source/environment
metadata must be recorded. Timings are machine-dependent and not bitwise
reproducible.

## 2. RK approximation

With volume V_J, radius a and monomial vector P,

    M(x) = sum_J phi(||x-x_J||/a) V_J P(x-x_J) P(x-x_J)^T
    b(x) = solve(M(x), P(0))
    Psi_J(x) = phi(||x-x_J||/a) V_J P(x-x_J)^T b(x)

The cubic spline is radial (not tensor-product) and phi(0)=2/3. Constant
window normalization cancels in the corrected shape function. Implemented
basis degrees are zero and one; the reported baseline uses linear reproduction.
Analytic direct gradients include differentiation of the window, polynomial,
and correction coefficient, with db = -M^{-1}(dM)b. A pseudoinverse fallback
exists for poorly conditioned local moment matrices; do not claim every
artifact records its usage unless the artifact actually does.

Required checks are partition of unity, linear reproduction, and corresponding
gradient moments. RK coefficients c_J are not nodal pressure values.

## 3. Clouds

Uniform particles lie at Cartesian cell centers. Perturbed clouds displace
particles using a seeded random perturbation scaled by nominal spacing.
Integration volumes are recomputed from the domains rather than silently
retaining uniform weights. The artifact specifies size, perturbation and seed.

## 4. Geometry

In 1D, midpoint faces define exact disjoint intervals with unit face counting
measure. In 2D, nodal domains are Voronoi polygons clipped to the rectangular
physical domain. Tensor-product sites use Cartesian cells directly, with
midpoint faces and boundary clipping. For irregular clouds, SciPy Voronoi
neighbors define perpendicular-bisector half-planes; clipping the domain
rectangle by these half-planes produces each polygon without rasterization.

Cell areas and centroids are calculated from polygon vertices. Each pair of
neighbors has a single straight shared edge, whose actual length and normal
enter the flux and interior penalty. The two owners use the same edge
quadrature points with opposite outward normals.

The legacy `refine` argument and `domains.DEFAULT_REFINE` now control edge
quadrature only: an edge of length L has ceil(refine*L/sqrt(area/N))
subdivisions, each with two-point Gauss quadrature. Geometry does not depend on
this setting. `face_center` and `face_length` store quadrature points and
weights. This rule integrates the cubic boundary formula for diagonal cell
second moments exactly, including on oblique edges.

## 5. Enriched baseline assembly

    p_h(x in I) = sum_J Psi_J(x)p_J + c_I

Both component spaces contain constants. Work with their sum/quotient, not an
ungauged direct sum. The gauge (p,c)->(p+alpha,c-alpha) leaves p unchanged;
Dirichlet conditions alone do not remove it. The baseline imposes V^T p=0.

Let D be the cellwise smoothed gradient, S the nodal shape matrix, J the oriented
P0 jump matrix and B the averaged normal-flux matrix. The interior blocks are

    A_pp = sum_q D_q^T diag(V*k) D_q
    A_pc = -B^T diag(measure) J
    A_cp = A_pc^T
    A_cc = J^T diag(measure*eta/h_e) J
    b_p = S^T (V*q), b_c = V*q.

The smooth source must include the shape functions; V*q is not the correct RK
load merely because quadrature points coincide with particles. The smooth
rows retain the adjoint lifting A_pc; they do not decouple from enrichment.
The tested baseline uses scalar k and zero gravity.

    h_e = (V_I+V_J)/(2*measure)
    F_IJ = -measure * 0.5*(k_I D_Ip + k_J D_Jp).n_IJ
           + measure*(eta/h_e)*(c_I-c_J).

There is no harmonic average or permeability factor in this baseline penalty.
For a boundary facet owned by I, trace p_f=S_f p+c_I, h_f=V_I/|f| and
beta_f=gamma/h_f. Full Nitsche terms are

    -<k Dp.n,v> - <k Dv.n,p> + <beta p,v>

with load -<k Dv.n,g>+<beta g,v>. In particular the P0 source lifting has the
same positive penalty sign as the smooth lifting. The outgoing boundary flux is

    F_D = |f|[-k D_Ip.n + beta_f*(p_f-g_f)].

The current helper stores Phi=-F_D. The cell balance subtracts Phi:

    R_I = sum_J F_IJ + sum_f F_D - V_I*q_I.

Physical Neumann data and mixed conditions are not established by merely
passing bc=None. The pure-Neumann fallback must be assessed separately.
Dirichlet assembly is CSR with a gauge-constrained sparse direct solve;
shape/gradient arrays and the legacy pure-Neumann fallback may remain dense.

## 6. Integration and independent stabilization diagnostic

The baseline uses cellwise boundary smoothing:

    D_I Psi_J = (1/V_I) sum_{f in boundary(I)} |f| Psi_J(x_f)n_If.

Interior facets telescope globally; partition of unity and affine facet
quadrature give constant annihilation and linear reproduction. This is not the
global constant-additive VCI correction formerly written in this document.

The diagnostic `volume_stiffness` may additionally form

    K_stab = alpha sum_I V_I k_I (G_I-D_I)^T (G_I-D_I)

where G is the analytic direct gradient. This is PSD and annihilates reproduced
linear fields. The baseline Darcy assembler does not include it. The measured
spectrum has no extra null modes beyond the constant on the tested clouds;
its observed effect is conditioning. Labels such as direct in legacy artifacts
refer to alpha=0 smoothed stiffness, not the raw direct-gradient stiffness.
No coercivity threshold is inferred from the conservation penalty sweep.

Genuine VC-NSNI uses implicit higher gradients, cell moments, and test-side
consistency corrections. It is distinct from this diagnostic; its generally
nonsymmetric operator and Nitsche enriched boundary treatment require the
separate comparison specification and gates.

## 7. Evidence contract

- Patch: distinguish interior integration residual from total assembled nodal
  pressure error with nonhomogeneous Dirichlet data. Symmetric uniform direct
  stencils can pass; perturbed clouds expose the integration defect.
- Manufactured: p*=sin(pi x)sin(pi y), source 2*pi^2*p*, both cloud types.
  Compare total nodal pressure S*p+c, not smooth pressure alone. Volume-weighted
  discrete L2 and broken-gradient seminorm are not continuum integrated norms.
  Fit rates from the complete recorded sequence; preserve each adjacent rate.
- Conservation: heterogeneous scalar mobility contrast and penalty sweep,
  with all boundary cells included. Relative denominator is sum abs interior
  flux + sum abs boundary flux + abs source, not source alone. Any anisotropic
  extension must have its own named tensor evidence.
- Spectrum: count near-null eigenvalues at a recorded relative threshold and
  report null-excluded conditioning. Distinguish a diagnostic smooth operator
  from the full coupled solve.
- FFT: periodic interpolation and derivative stencils compared with circular
  direct sums and independent analytic RK rows/moments. Odd derivative signs
  require explicit orientation checks. Boundary-layer fraction is geometry,
  not evidence that a hybrid correction or FFT Darcy solver was exercised.
  Cached median timings compare stated support-radius-to-spacing ratios;
  compact direct work is O(N*s), FFT work O(N log N). No universal speedup.
- Buckley–Leverett: solve unit-mobility pressure once; its mean interface flux
  defines constant transport velocity. Use recorded Corey parameters and
  characteristic CFL. Time is t_D=u*t/(phi*L). Fit the interior crossing speed
  before breakthrough. Record an earlier profile for the analytical shock and
  rarefaction comparison. Water inventory changes by integrated boundary flow.

Each artifact identifies source revision, formulation and inputs sufficient
for regeneration. Failed numerical criteria must preserve their artifacts and
cause a nonzero validation gate; successful execution alone is not acceptance.
Convergence/spectrum criteria must be declared before testing, not adjusted to
fit results. Every results macro/table is generated by the emitter; never
hand-edit generated outputs. Missing fields/artifacts must fail, not default.

## 8. Publication gates

The two named formulations require their own nonhomogeneous patch,
manufactured convergence, boundary-inclusive conservation and applicable
spectrum checks. Do not omit failures or transfer baseline acceptance to the
new method. After sources and evidence agree, run the reproducibility chain,
freeze an immutable snapshot, and use the independent manuscript acceptance
workflow. The PDF delivered must match the accepted snapshot.
