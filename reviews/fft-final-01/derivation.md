# Independent simulated AI peer review — fft-final-01

Emphasis: derivation, numerical correctness, and solver assumptions for a simulated CMAME review. This is not journal acceptance. Review date: 2026-09-25.

## Frozen scope and integrity

I reviewed only `fft-final-01/snapshot/REVIEW_SCOPE.md`, the frozen `source/` manuscript and implementation, and the current supplement metadata/payload. I did not inspect other review reports, prior verdicts, or historical source revisions. No snapshot or canonical scientific source was edited. Numerical execution used a separate scratch copy at `/tmp/fft-final-derivation-check`.

The SHA-256 digest of `SNAPSHOT.sha256` was confirmed before and after review as:

`01c21c860c3b7017a74e7a8a2cf0187600f9e991aa228214e9442616163e967c`

All 117 listed files passed both initial and final verification, with no missing files or mismatches. The supplement identifies release `72f4fe8a4a23c10602e624df54620cb46790ff5a`. All 11 entries in its internal payload manifest passed checksum verification, and its PDF is byte-identical to the reviewed PDF. This is infrastructure evidence for artifact identity; I did not rerun offline restoration or the complete reproduction/timing pipeline.

## Assessment

The manuscript supports its scoped contribution: adding cell-indicator equations to an RK pressure approximation yields a shared conservative numerical flux, and the complete periodic stabilized operator can be applied by FFT with heterogeneous mobility retained in physical space. The text distinguishes algebraic conservation, accuracy, and stability, and separates the boundary-smoothed baseline from the VC–NSNI extension. I found no derivation or implementation defect requiring revision.

### D-01 — Complete periodic pressure system and NSNI stabilization

**Status:** verified; no required change. **Locations:** `paper/sections/fft_rkpm.tex:72–118`, labels `eq:fft-full-volume`, `eq:fft-face-flux`, `eq:fft-full-system`; `paper/sections/nodal_integration.tex`, labels `eq:nsni-implicit` and `eq:nsni-volume`; `rkpm/periodic_flow.py`, `rkpm/spectral_pressure.py`, and `rkpm/nsni.py`.

The volume block contains both direct-gradient energy and the implicit-gradient NSNI contribution with the square-cell moment `h^4/12`. The implementation differentiates the window, polynomial factor, and moment inverse in `U`; it does not substitute an ordinary RK Hessian. The off-diagonal blocks have the correct transpose relation and signs. Multiplication by mobility occurs between gradient and transpose-gradient operations. The jump penalty uses the stated arithmetic face mobility. The independent face scatter equals the cell-indicator row, with the source scaled by cell area. These facts support the claim that the FFT evaluates the complete specified pressure system.

**Evidence:** analytical inspection and implementation checks, including finite differences of the implicit-gradient field, variable-mobility sparse/FFT action agreement, symmetry, and the small-system two-null-mode check. These do not establish accuracy for arbitrary clouds or nonperiodic FFT operators.

### D-02 — Gauges, preconditioner, and pressure relaxation

**Status:** verified; optional exposition note below. **Locations:** `paper/sections/fft_rkpm.tex:105–151`; `PeriodicDarcy.constant_inverse`, `PeriodicDarcy.solve_sparse`, and `SpectralPressure.solve`.

The two mean conditions remove the redundant component offset and the physical constant pressure mode. Zero-mean source gives compatibility with both constant rows because the RK shape functions reproduce constants. Pinning one coefficient in each component for sparse LU, then removing both means, preserves pressure gradients, fluxes, and the compatible omitted equations. The constant-mobility inverse uses the full coupled Fourier block, including NSNI and both couplings; its zero-frequency treatment is appropriate.

For the reported periodic scalar-mobility construction, the use of CG and the relaxation damping is justified more strongly than operator symmetry alone. Write `g_i=(D_q c)_i`, `a_i=(J_q o)_i`, and `b_i=(J_q o)_{i-e_q}`. The non-stabilization energy is a sum over cells and directions of

`k_i [h^2 g_i^2 - h g_i(a_i+b_i) + (eta/2)(a_i^2+b_i^2)]`.

Completing the square bounds the last two jump terms below by `(eta-1)(a_i^2+b_i^2)/2`. Thus, for `eta>1`, each local mobility-weighted contribution is positive semidefinite; stabilization is also positive semidefinite. With the common derivative/stabilization kernel restricted to constants, the two-gauge quotient is positive definite. The reported `eta=20` and tested lattice satisfy these conditions. Moreover, `k_min A(1) <= A(k) <= k_max A(1)`, so the preconditioned eigenvalues lie between `k_min/k_mean` and `k_max/k_mean`. The stated damping gives a contractive Richardson iteration on that quotient.

**Optional D-O1:** A short statement of the positive-definiteness/support assumption or this periodic energy bound near `fft_rkpm.tex:122` would make the solver rationale more self-contained. This is an exposition improvement, not a required correction: the stated setup, implementation safeguards, and independent checks support the computations. This argument is not a coercivity theorem for the nonsymmetric nonperiodic formulation or arbitrary penalties.

### D-03 — Boundary reactions and local conservation

**Status:** verified; no required change. **Locations:** `paper/sections/enriched_formulation.tex`, labels `eq:mixed-weak`, `eq:local-balance`, and `eq:global-balance`; `paper/sections/nodal_integration.tex`, labels `eq:cwf-quotient` and `eq:cwf-reaction-flux`; `rkpm/cwf.py`.

Cell-indicator testing eliminates the broken-gradient volume and adjoint-test terms and yields the stated boundary-inclusive flux balance. In the constrained extension, the trace reaction enters the adjacent cell row with the same sign and magnitude as its distributed boundary flux. The proportional distribution sums to the original multiplier. The smooth mean constraint does not contaminate the retained cell-indicator rows. The text correctly acknowledges that corrected smooth test gradients can make the volume matrix nonsymmetric and the mean multiplier nonzero. It also distinguishes this enriched total-trace/reaction construction from the cited smooth-space formulation.

**Evidence:** analytical row tracing and implementation tests for constrained equations, traces, gauges, and recomputed flux balances. The tests do not prove general coercivity or anisotropic pressure accuracy; the manuscript does not claim those conclusions.

### D-04 — Conservative transfer and transport claims

**Status:** verified; no required change. **Locations:** `paper/sections/transport.tex:1–77`; `paper/sections/reproduction_appendix.tex`, subsection “Coupled periodic displacement setup”; `rkpm/periodic_transport.py`; `paper/sections/results.tex`, subsection “Two-dimensional displacement and complete FFT pressure solves.”

The upwind water flux is shared by both cells and therefore cancels in the global inventory sum. Production removes the local fractional flow and enters the outgoing-flow time-step bound. The implementation updates mobility each step, solves pressure, transfers its actual face fluxes, and advances saturation without clipping. The derivative bound and production treatment are consistent with the stated quadratic fractional-flow law. Pressure relaxation is correctly described as an elliptic solver within IMPES, not physical compressibility. The figure caption appropriately distinguishes the last pressure solve from the subsequently updated saturation.

The one-dimensional benchmark is explicitly a separate constant-velocity analytical check, while the two-dimensional refinement uses a finer numerical reference. CPU timing comparisons are confined to matched discrete calculations. No experimental physical validation or verified GPU performance is asserted.

## Independent execution

Using the manifest-recorded Conda Python with `PYTHONNOUSERSITE=1`, `OPENBLAS_NUM_THREADS=1`, and `OMP_NUM_THREADS=1`, the scratch-copy command

`python -m pytest -q tests/test_periodic_flow.py tests/test_named_formulation.py tests/test_assembly.py`

completed with **29 passed in 2.23 s**. This includes complete pressure-action comparison, implicit-derivative finite differences, manufactured periodic pressure refinement, incompatible-source rejection, both FFT solver comparisons, evolving-mobility IMPES agreement, and the nonperiodic enriched assembly/constraint tests.

A separate reviewer-written test used an 8-by-8 periodic lattice, penalty 20, random positive mobility `exp(U[-3,3])`, and an explicit orthonormal basis of the two-mean-zero subspace. Generalized eigenvalues were `[0.11737530304075666, 3.314267014422448]`, inside the mobility bounds `[0.017738407538569038, 5.998268428958937]`; the relaxation spectral radius was `0.9843454417646156`. Applying the full constant operator and its Fourier inverse recovered a projected random vector with relative error `1.6937673103114275e-14`.

For an independent random compatible source, FFT–CG and relaxation converged in 52 and 1333 iterations. Their recomputed relative residuals were `9.933129911177529e-11` and `9.920655539926007e-11`; relative solution differences from sparse LU were `3.341797923351551e-11` and `1.9044409151616208e-11`. Independently scattered maximum cell balances were `4.6229798418215284e-12` and `1.0207508449600056e-11`. These are implementation/solver checks, not additional manuscript performance or physical-validation results.

## Required changes and limits

Required changes: none. Optional note: D-O1 only.

This review establishes derivation consistency and targeted CPU implementation evidence for the frozen candidate. It does not replace full-text bibliographic verification, a general convergence proof, hardware performance replication, complete release restoration, or experimental physical validation. Existing analytical and convergence studies are interpreted within their stated test families. No prior acceptance status was used.

ACCEPT
