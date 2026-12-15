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

## Conservative Nitsche boundary (replaces the CWF-II point constraints)

The smooth boundary form contains the two negative consistency terms of the
CWF-II weak form (Hillman and Lin 2021, Eqs. 37, 39 and 49) acting on the total
pressure `p_h = p^RK + c`, plus a Nitsche penalty on the total trace
(manuscript `eq:nitsche-boundary`). The penalty of boundary segment `s`
(one owner cell and one physical side) is `theta * C_s * n.L n / h_s` with
`h_s = V_I / L_s`, `theta = 4`, and `C_s` the largest eigenvalue of a local
generalized eigenproblem: boundary flux energy over the nodal-plus-NSNI energy of
the particles whose supports reach the segment (`eq:nitsche-local-penalty`,
`rkpm.cwf.segment_penalty_constants`). Eigenvalues of the local energy below
`RANGE_TOLERANCE = 1e-10` of its largest are treated as zero; the cutoff is part
of the rule and its sensitivity is recorded by `check_nitsche_penalty.py`.

Testing with a cell indicator picks out the consistency and penalty terms, so
the boundary flux `F_f = |f| [ -n.L grad p^RK + kappa_s (p_h - p_0) ]`
(`eq:nitsche-flux`) closes each boundary-cell balance without multipliers.

The earlier version imposed the total trace by point constraints with
Lagrange-multiplier reactions and no penalty. It was indefinite on some
perturbed clouds and had a near-singular boundary mode on seed 7 at n=64. Its
artifacts are retained in `validation/superseded/cwf2_point_constraints_2026-12-15/`.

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
its derivative, VC integration constraints, the weak trace error (exact on patch tests),
quotient residuals, singular values of the nonsymmetric operator, and positive
definiteness of its symmetric part with the local penalty. Failed
results must remain recorded and must cause a nonzero validation exit.

Gate changes with the Nitsche boundary (approved by the author, 2026-12-15):

- Boundary trace. A weakly imposed boundary value carries a discretization
  error, so the strong trace gate (1e-11) applies to the affine patch tests
  only; elsewhere the weak trace error and its convergence rate are recorded.
  The bounded FC strong-trace gate (1e-10) is replaced by agreement of the FC
  and direct weak trace errors to 1e-8.
- FC operator equivalence. The local penalty constants are eigenvalues of small,
  sometimes ill-conditioned problems; FC and direct constants agree to about
  1e-10. Operators are therefore compared with shared constants at the unchanged
  1e-12, and the constants themselves are gated separately at 1e-8.
- Definiteness. `check_nitsche_penalty.py` requires the symmetric part of the
  system to be positive definite at `theta = 4` on every tested cloud and records
  the smallest sufficient `theta` per cloud.

## Exact assembled block system

Write `J c` for oriented interior jumps and `F p` for the average direct
normal mobility-gradient. `W_e` contains interface measures, `P` contains
`eta * mean(n.T K n) / h_e`, and `N p` is the direct boundary normal
mobility-gradient. At fine boundary quadrature points the total trace is
`B y = S_b p + P_b c`, with `y=(p,c)`, and `Kb` holds the segment penalties
`theta C_s n.L n / h_s` at those points. The assembled blocks are

```
A_pp = K_VCNSNI - S_b.T W_b N - N.T W_b S_b + S_b.T W_b Kb S_b
A_pc = -F.T W_e J - N.T W_b P_b + S_b.T W_b Kb P_b
A_cp = -J.T W_e F - P_b.T W_b N + P_b.T W_b Kb S_b
A_cc = J.T W_e P J + P_b.T W_b Kb P_b
b_p  = S.T diag(V) f - N.T W_b g + S_b.T W_b Kb g
b_c  = diag(V) f + P_b.T W_b Kb g
```

The consistency and interior adjoint terms use analytic direct boundary/interior
trial-basis derivatives. Only the volume test gradients receive the support-local
VC correction. Constant material affine consistency is checked on the full system.
With `gauge=(V,0)` we solve

```
[A       gauge] [y ] = [b]
[gauge.T 0    ] [mu]   [0]
```

The multiplier `mu` never enters a P0 row. Cell balance is

```
J.T W_e (-F p + P J c) + P_b.T W_b (-N p + Kb (B y - g)) = V f,
```

evaluated from flux primitives (`rkpm.cwf.interface_fluxes`,
`rkpm.cwf.boundary_fluxes`), not read from the assembled P0 rows.
