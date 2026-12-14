# Source-grounded formulation comparison

This file distinguishes the implemented baseline from the requested named method.
The latter combines published smooth-space ingredients with an explicitly derived
enriched-space extension; it is not a claim that the cited papers prove this
extension. Validation status is determined by `validation/formulation_comparison.json`,
not by this design document.

## Primary sources

1. Hillman and Chen (2016), *An accelerated, convergent, and stable nodal
   integration in Galerkin meshfree methods for linear and nonlinear mechanics*,
   IJNME 107:603–630, DOI <https://doi.org/10.1002/nme.5183>.
   [Author-hosted full text](https://www.mcharleshillman.com/uploads/7/1/8/9/71894909/2016_an_accelerated_convergent_and_stable_nodal_integration_in_galerkin_meshfree_methods_for_linear_and_nonlinear_mechanics.pdf).
2. Hillman and Lin (2021), *Consistent weak forms for meshfree methods: Full
   realization of h-refinement, p-refinement, and a-refinement in strong-type
   essential boundary condition enforcement*, CMAME 373:113448,
   DOI <https://doi.org/10.1016/j.cma.2020.113448>.
   [Author-hosted full text](https://www.mcharleshillman.com/uploads/7/1/8/9/71894909/2021_consistent_weak_forms_in_meshfree_methods.pdf).

## Baseline

The baseline uses cell-boundary-smoothed gradients on both sides of its volume
bilinear form, symmetric interior-penalty enrichment couplings, and weak Nitsche
Dirichlet conditions. The boundary penalty length is the owner-cell volume divided
by the total physical-side measure belonging to that cell, not divided by an
individual boundary quadrature weight; the latter would make the penalty
depend on subdivision of the same edge. The `vci_gradient` function is a
legacy name for this boundary-smoothed construction, not the support-wise
VC test correction used by the distinct VC-NSNI path. The separate gradient-difference spectrum experiment is
not the stabilization of this Darcy solve. Its smooth body-force vector must be
`S.T @ (V*f)`; its P0 vector is `V*f`.

## VC-NSNI ingredients

With local polynomial coordinate `r=x-X_I`, let `M=sum_I w_I P(r)P(r).T`.
The moment matrix must be invertible at all particles, boundary quadrature
points and grouped trace points; insufficient-support clouds are outside the
reported tests. The implementation currently permits a pseudoinverse fallback,
so a future caller must check support unisolvency rather than infer it from an
algebraically small balance residual. The reported comparisons use the stated
square clouds; an exploratory rectangular default-support cloud that lost
boundary reproduction is not a validated extension of that scope.
The ordinary selector is `(1,0,...)`; the implicit derivative selector in
coordinate q is `-e_(q+1)` (2016 Eqs. 27–30). Directly differentiating that
implicit-derivative shape supplies `H_q`; this is not the ordinary Hessian or
a difference between smoothed and direct gradients.

The linear-consistency correction is
`Gtest[J,I,q]=Gdirect[J,I,q]+R[J,I]*delta[I,q]`, with R the support
indicator, and `delta=(boundary_integral(S*n)-sum_J V_J Gdirect[J,I,:]) /
sum_J V_J R[J,I]` (Eqs. 47–49).
The volume block is `sum_q Gtest_q.T W Gdirect_q +
sum_(q,r) H_(q,r).T diag(kappa*M_q) H_(q,r)` for scalar mobility
(Appendix C.1–C.2). Trial gradients remain direct; the matrix is generally
nonsymmetric. Cell moments `M_q=int_cell (x_q-X_Jq)^2` replace a tunable
stabilization coefficient. The diagonal-moment approximation neglects first
and mixed moments on irregular cells, as distinct from exact expanded-cell
quadrature; no exactness for arbitrary cell geometries is asserted.

## Conservative CWF-II extension

The smooth boundary form contains the two negative consistency terms and the
negative adjoint lifting of 2021 Eqs. 37, 39, and 49. There is no Nitsche penalty.
Section 4.4 still requires strong boundary constraints: setting a penalty to
zero without a boundary transformation is not this method.

Off-node total-trace degrees of freedom are collocated at physical boundary
points, distinct from the Voronoi-edge boundary quadrature. The trace map is
`T=[S_boundary,P_boundary]`, including the owner P0 contribution. Enforcing
`T(p,c)=g` by reactions retains all P0 equations. The transpose of the P0
trace block transfers those reactions into the boundary-cell balance; omitting
this transfer would destroy boundary conservation.

The smooth constant overlaps the enrichment constants. A mean-zero smooth
trial and test quotient (`V.T*p=0`) selects a unique representative without
removing any P0 test. A smooth-only bordered constraint is its algebraic
realization. Because support-local VC changes test gradients, its multiplier
need not vanish; projected smooth residuals and every raw P0 residual are the
appropriate checks. The named path does not claim a symmetric matrix.

## Gates

Both paths require nonhomogeneous affine patch tests on uniform/perturbed 1D/2D
clouds, manufactured convergence, and boundary-inclusive cell balance. The named
path additionally checks implicit-gradient reproduction, affine annihilation of
its derivative, VC integration constraints, trace constraints, quotient
residuals, and singular values of the nonsymmetric constrained operator. Failed
results must remain recorded and must cause a nonzero validation exit.

## Exact assembled block system

Write `J c` for oriented interior jumps and `F p` for the average direct
normal mobility-gradient. `W_e` contains interface measures, `P` contains
`eta * mean(n.T K n) / h_e`, and `N p` is the direct boundary normal
mobility-gradient. At fine boundary quadrature points the total trace is
`B y = S_b p + P_b c`, with `y=(p,c)`. The assembled blocks are

```
A_pp = K_VCNSNI - S_b.T W_b N - N.T W_b S_b
A_pc = -F.T W_e J - N.T W_b P_b
A_cp = -J.T W_e F - P_b.T W_b N
A_cc = J.T W_e P J
b_p  = S.T diag(V) f - N.T W_b g_boundary
b_c  = diag(V) f
```

The CWF-II and interior adjoint terms use analytic direct boundary/interior
trial-basis derivatives. Only the volume test gradients receive the support-local
VC correction. This convention is explicit: it is not a claim that the
assumed volume-test gradient is the derivative of one globally defined scalar
function. Constant material affine consistency is checked on the full system.

Let `T=[S_t,P_t]` be the total trace map at independent physical-boundary
nodes, `gauge=(V,0)`, and `C=stack(T,gauge.T)`. We solve

```
[A C.T] [y     ] = [b           ]
[C 0  ] [lambda]   [g_trace, 0  ]
```

The last multiplier is the smooth quotient reaction; it never enters a P0
row. The remaining multipliers are total-trace reactions. Cell balance is

```
J.T W_e (-F p + P J c) - P_b.T W_b N p + P_t.T lambda_trace = V f.
```

This identity, evaluated from flux primitives rather than read from the
assembled P0 rows, includes boundary cells and drives the conservation gate.
The displayed block is nonsymmetric because `K_VCNSNI` is Petrov--Galerkin.
No coercivity theorem for this enriched extension is asserted by the finite
test suite.

## Linear algebra and arithmetic

Large mobility contrast and anisotropy create disparate scales between material
and trace constraints. The named solver equilibrates rows and columns by their
maximum absolute entry, factors in float64 with sparse SuperLU, and performs
at most five residual-refinement corrections. Residuals and the accumulated
solution use `numpy.longdouble` (extended precision on the recorded Linux
platform); P0 residuals are evaluated through the flux factors. This is a
mixed-precision implementation, not an all-double-precision claim. The first
unrefined comparison failed unchanged balance/trace tolerances; the generated
failed artifact is retained under `validation/failed/`.

## Artifact scope

`check_formulation_comparison.py` writes one JSON/CSV pair. Its named-path
anisotropic tests use a rotated SPD tensor, eigenvalue ratio 100 and regional
material contrast 1000. Scalar baseline comparisons retain that baseline's
penalty convention; named-path penalties additionally scale with mean normal
mobility. Thus this compares complete formulations, not an isolated stabilization
parameter. The baseline continues to support scalar mobility only.

Manufactured comparison uses `u=1+x+sin(pi*x)*sin(pi*y)`, with nonhomogeneous
Dirichlet values, on 8, 16 and 32 particles per coordinate. The preregistered
implementation gate is monotone error and fitted rate at least 1.5; observed
rates are reported, not rounded to a claimed theoretical order. Individual
refinement rates can vary and this finite study is not an asymptotic proof.

### Implicit-gradient index convention

Appendix C.2 of Hillman--Chen defines `B_x=[d_x U_x,d_y U_x].T` and
`B_y=[d_x U_y,d_y U_y].T`. Accordingly the moment index selects the implicit
component: `H[t][q]=d_q U_t`, and the stabilization is
`sum_tqr M_t H[t][q].T K[q,r] H[t][r]`. Interchanging the two H indices
would describe a different expansion. Equation 32 expands the strain of the
implicit displacement `uhat_t`; it is not an ordinary Taylor expansion of an
implicit-gradient vector, whose differentiation need not commute. A separate
test differentiates the implicit scalar fields numerically and integrates
this affine expansion on unequal-moment cells with a rotated SPD tensor.
