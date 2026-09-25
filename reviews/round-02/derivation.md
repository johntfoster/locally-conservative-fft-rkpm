# Independent derivation and correctness review — round 02

This is a simulated AI peer review, not journal acceptance. I reviewed the immutable snapshot's manuscript source and extracted compiled PDF, the relevant implementation, and selected tests. I did not consult other reviewer reports. My recommendation is minor revision for one local dimensional-definition correction; I found no blocking defect in the stated conservative formulation or named-method construction.

## Integrity and review conditions

At both the beginning and end, the SHA-256 of `SNAPSHOT.sha256` was `3c46cd953170665f0c2bb66c09a838f0e7310096d7a0615f7add5457686a284a`. All 265 listed files were individually hashed and matched at both checks. The snapshot and live source tree were not modified. Executed scientific code used scratch copies under `/tmp/lcfrkpm-round02-derivation`, `PYTHONDONTWRITEBYTECODE=1`, and pytest's cache provider was disabled. No artifact generators were run.

Primary-source identity was checked against the title, author, journal and DOI printed in the cached full texts: Hillman–Chen, *An accelerated, convergent, and stable nodal integration in Galerkin meshfree methods for linear and nonlinear mechanics*, IJNME 107 (2016), 603–630, DOI 10.1002/nme.5183; and Hillman–Lin, *Consistent weak forms for meshfree methods: Full realization of h-refinement, p-refinement, and a-refinement in strong-type essential boundary condition enforcement*, CMAME 373 (2021), 113448, DOI 10.1016/j.cma.2020.113448. These were the supplied `/tmp/lcfrkpm-primary-audit/nsni.txt` and `cwf.txt`, not secondary summaries.

## Required correction

### D1 — Minor: distinguish physical cell lengths from normalized cell fractions in the BL timestep

**Locations:** `paper/sections/results.tex:267–269`; `validation/scripts/check_buckley_leverett.py`, the assignment `dt = CFL * PHI * LENGTH * float(np.min(V)) / ...` (line 112); compare `paper/sections/transport.tex`, equation `eq:cfl`, and the update `step / (PHI * V)` in the script.

The results section prints `Delta t = CFL phi L min_I V_I / (|u| max|f_w'|)`. Elsewhere `V_I` is the actual control-volume measure and, in this one-dimensional unit-cross-section problem, a cell length. The physical-time CFL bound implied by the implemented finite-volume update is instead

`Delta t = CFL phi min_I V_I / (|u| max|f_w'|)`.

The extra `L` is justified only if the factor called `V_I` is explicitly a dimensionless fraction `Delta x_I/L`, in which case the update and inventory definitions must use `L V_I`. As written, the manuscript mixes these conventions. This is numerically invisible in the reported case because `L=1`; it does not invalidate the reported shock speed, inventory error, or timestep. Remove the redundant length factor under the established physical-volume convention, or explicitly introduce a distinct normalized cell fraction. No additional physical experiment or expanded benchmark scope is required.

## Derivation and primary-source assessment

- **Baseline variational signs:** The two negative consistency terms, positive penalty terms, and the negative-adjoint/positive-penalty Dirichlet lifting in `enriched_formulation.tex` are mutually consistent. Testing by a cell indicator gives the stated outgoing flux `-|e| average(k Dp) dot n + |e| tau (o_I-o_J)` and boundary flux `|f|[-k Dp dot n + beta(p-g)]`. The smooth source is correctly `S^T(Vq)`, not collocated `Vq`. Interior antisymmetry and global cancellation follow with the declared once-per-face orientation.
- **Boundary reactions:** In `cwf.py`, the enrichment rows contain `P_boundary^T lambda` with a positive sign on the left. Adding the distributed reaction to the outward physical gradient flux therefore has the correct sign. The length fractions sum to each constraint reaction. This is a constrained-system numerical flux, not an assertion that the raw Darcy boundary flux already balances independently.
- **Gauge versus Petrov quotient:** The baseline constant redundancy and the named path's nonsymmetric quotient are appropriately distinguished. A test-gradient correction can destroy the constant left-null combination even when the physical constant-shift trial representation remains redundant. The manuscript explicitly permits a nonzero smooth multiplier, retains all P0 balance equations through the bordered formulation, and does not misidentify it as a symmetric nullspace projection. This is a defined enriched extension, not something established automatically by the cited smooth-space theory.
- **VC-NSNI fidelity:** The support-local, test-only correction agrees with Hillman–Chen Eqs. (47)–(49). The minus sign in the implicit derivative agrees with their Eqs. (27)–(30). Crucially, their Eqs. (32)–(39) attach each second moment to the implicit displacement/field component and then differentiate that component spatially. The manuscript's `M_It H_ItqJ A_Iqr H_ItrL` and the code match this indexing. An ordinary RK Hessian or a transposed moment weighting would not be equivalent. The absence of a fitted stabilization coefficient is accurate. Omitted first/mixed moments and the tensor extension are explicitly disclosed.
- **CWF-II fidelity:** Both negative boundary terms and the negative boundary lift agree with Hillman–Lin Eqs. (37)/(39), and strong physical-boundary trace constraints are present. The manuscript does not pretend that simply deleting a Nitsche penalty implements the source method. The enrichment, off-node total-trace constraints, reaction distribution and quotient are clearly labeled extensions. The nonsymmetric volume operator also explains why the final matrix need not inherit the symmetry of smooth CWF-II alone.
- **Analytical BL definitions and scope:** The initial/inlet data, Corey law, PVI time, pre-breakthrough crossing fit and open-system inventory are sufficiently defined. For the stated parameters, the exact shock saturation is `0.2 + 0.6/sqrt(2) = 0.6242640687119285` and dimensionless shock speed is `(1+sqrt(2))/(2*0.6) = 2.0118446353109127`; the script's finite-difference/root calculation agrees. A final-time crossing after breakthrough is correctly not used. The manuscript limits this to a constant-velocity analytical transport benchmark and does not claim evolving-mobility two-phase validation, FFT pressure-solve validation, or a general stability theorem.

## Optional improvement, not an acceptance condition

### D2 — Fail fast on loss of boundary-support unisolvency

`rkpm/kernel.py:shape_functions` exposes a pseudoinverse flag, but named-path assembly does not check it at boundary quadrature points. An exploratory `perturbed_2d(7,5,seed=91)` cloud with its default support radius used pseudoinverses at 188 boundary quadrature points, with maximum boundary partition-of-unity error `0.022489300759594544`. Consequently, its constant representation no longer supplies an accurate right-null mode. This rectangular default-support experiment violates the invertible-moment prerequisite of the mathematical construction and is not evidence against the reported square-cloud tests. Nevertheless, checking boundary reproduction/pseudoinverse diagnostics and rejecting insufficient support would prevent a silently invalid future use. Enlarging the advertised scope is not requested.

## Tests actually performed

1. Scratch-copy execution with the existing `locally-conservative-fft-rkpm` conda interpreter:
   `python -m pytest -p no:cacheprovider tests/test_named_formulation.py tests/test_assembly.py tests/test_reproduction.py -q` — **46 passed in 1.74 s**. This includes analytic implicit-gradient finite differences, affine annihilation, test-only consistency correction, tensor stabilization energy indexing, nonhomogeneous patch solves, high-contrast reaction balance and constrained-system rank checks.
2. Independent scratch calculation on `perturbed_2d(7,7,seed=91)`, constant SPD tensor `[[3,.4],[.4,1]]`, source `1+x`, and boundary data `1-x`: unprojected assembled P0 residual including trace reactions `1.8566e-15`; net outgoing boundary flux minus integrated discrete source `7.6111e-17`; nonzero smooth multiplier `0.0114586`. The right constant-mode residual was `9.6435e-13`, whereas the left constant-mode residual was `0.723568`, directly illustrating why the named path must not be treated as a symmetric gauge problem. No boundary pseudoinverse fallback occurred in this check.
3. The exploratory rectangular-support case described under D2 was also run and is disclosed rather than discarded. Its balance equations remained algebraically satisfied, but that fact did not restore lost reproduction.
4. Independently evaluated the exact Corey/Welge values above and compared the supplied routine: saturation `0.6242640686168516`, speed `2.011844634774995`. The maximum derivative for these parameters is `10/3`, agreeing with the centered-difference value `3.3333333329665926` at `S=0.5`.
5. Read the compiled manuscript through PDF text extraction and cross-checked the relevant displayed formulas and reported named-path quantities against source/macros. I did not rerun the full convergence, timing, transport trajectory or manuscript-build pipelines; those existing artifacts were inspected, not independently regenerated.

MINOR REVISION
