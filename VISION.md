# Vision

Develop a finished, independently reviewed paper and reproducible code for
locally conservative, nodally integrated RKPM, with carefully separated
numerical formulations, complete FFT pressure solves and coupled two-dimensional transport.

The structural contribution is the enriched space: smooth RK coefficients plus
cellwise constants, with the redundant constant representation removed by a
gauge. The full coupled weak form includes interior adjoint lifting and
physical-boundary terms. Its P0 rows are boundary-inclusive conservative
balances. Conservation is an algebraic identity for a solved system, not a
proof of approximation accuracy or stability.

## Required tracks

1. Preserve a rigorously identified boundary-smoothed symmetric interior-penalty
   baseline, using scalar gravity-free Darcy problems and Nitsche data.
2. Implement genuine VC-NSNI as a separately named path, based on
   primary formulations, not by relabeling the baseline gradient-difference
   regularizer. Its boundary imposes the total pressure by Nitsche's method
   with the CWF-II consistency terms and a locally computed penalty (this
   replaced the earlier CWF-II point constraints and reaction flux on
   2026-12-15). The enriched extension, gauge and Nitsche boundary flux
   need their own derivation and verification. See docs/FORMULATION_COMPARISON.md.
3. Run nonhomogeneous patch, manufactured convergence, boundary-inclusive
   balance and spectrum gates for each path. Preserve failures and identify
   every plotted method. Tensor/anisotropic claims require a tensor test.
4. Establish direct/FFT interpolation and derivative equivalence independently
   of the Darcy solve. Measure timing against compact direct support sums at
   stated support sizes; do not infer speedup from equivalence. Implement the
   full periodic pressure operator, including NSNI stabilization and enrichment
   couplings. Compare serial sparse solution, FFT implicit solution and pressure
   relaxation within the same IMPES update. Verify GPU execution on designated
   hardware before reporting device performance.
5. Demonstrate conservative upwind transport with an analytical
   Buckley–Leverett benchmark. Distinguish constant-flux transport from a
   evolving-mobility two-dimensional displacement. Verify spatial and temporal
   refinement and match accuracy when comparing runtime. Gravity, capillarity
   and experimental validation remain separate extensions.
6. Build a manuscript whose numbers come from generated artifacts, reproduce
   all validation and figures, then complete the frozen-snapshot acceptance
   and editorial cycles and deliver the matching PDF.

Current numerical evidence supports only the methods identified by its source
revision and formulation metadata. No rank-recovery story, anisotropy result,
physical experiment, or FFT pressure acceleration may be inferred from a
passing baseline test. The shared workflow is pinned at .agent/shared.
