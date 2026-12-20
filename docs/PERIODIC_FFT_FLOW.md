# Periodic two-dimensional FFT flow implementation

> **Status (2026-12-14).** The periodic operator is now evaluated in the fast-convolving
> form of Jafarzadeh and Hillman (see `docs/FC_RKPM.md`); the direct reference sums over
> periodic image particles. Statements below about the collapsed-stencil FFT
> implementation and its CPU/HIP measurements refer to revision `1b1493a` and are
> historical; they are not reported for the current implementation.

This document records the extension under development for the 2026-09-25 goal.
It is not an acceptance report. The canonical manuscript incorporates the
extension. The CPU manuscript completed independent review; newly added AMD
GPU evidence is documented in `HAMILTON_GPU.md` and requires fresh manuscript review.

## Physical problem and discrete equations

A unit periodic square is divided into square control volumes with spacing h.
The pressure consists of a continuous RK reconstruction and one constant per
cell. Both coefficient means are fixed to zero: one condition removes the
redundant representation, and one chooses the physical pressure datum.
Periodic sources must have zero total rate.

The implementation uses the implicit derivative H[t][q] = d_q U_t from
`rkpm/nsni.py`. The smooth volume operator is

    K = h² sum_q G_q^T diag(k) G_q
        + h⁴/12 sum_tq H_tq^T diag(k) H_tq.

The square-cell second moment is h⁴/12. On this uniform periodic lattice the
VC correction vanishes because each gradient column sums to zero and there
is no external boundary integral. The direct gradients remain in both interior
consistency couplings. No ordinary RK Hessian replaces H.

Let J_q c = c_I - c_(I+e_q), B_q average adjacent cell values, and
T_q = diag(eta B_q k / h). For each positive coordinate face the outgoing
integrated flux is

    f_q = h (-B_q diag(k) G_q p + T_q J_q c).

The full pressure matrix has blocks

    A_pp = K
    A_pc = -h sum_q G_q^T diag(k) B_q^T J_q
    A_cp = A_pc^T
    A_cc = h sum_q J_q^T T_q J_q.

The source vector is h² [S^T q, q] for unknowns [p, c]. P0 rows are exactly sum_q J_q^T f_q = h² q.
The balance check scatters the computed face fluxes independently, so it can
catch sign or indexing defects in the operator action.

## FFT assembly and pressure solvers

The fixed RK interpolation, gradient and implicit-derivative stencils are
assembled into Fourier symbols. FFT applications and their conjugate-symbol
transposes replace support sums. Variable mobility is a pointwise multiplication
between those applications in physical space. The heterogeneous pressure
matrix is therefore not diagonalized as a single Fourier multiplier.

Three solvers implement the same equations:

- Serial sparse LU explicitly assembles all blocks, eliminates one coefficient
  per constant nullspace, and restores zero means after solving. Source
  compatibility supplies the omitted equations; this avoids dense gauge columns. Reassembly and refactorization are included at every
  pressure step when mobility changes.
- FFT implicit solution uses conjugate gradients with a constant-mobility
  Fourier 2-by-2 block inverse as preconditioner. Variable coefficients remain
  in the full matrix-free residual.
- FFT relaxation uses damped preconditioned Richardson iteration with the same
  Fourier inverse and damping 0.8 mean(k)/max(k). It converges the same elliptic
  pressure equations to the same true relative residual tolerance. It is a
  pseudo-time pressure solver, not a compressible physical model.

The direct stencil implementation and explicit sparse block assembly are
independent references for the batched spectral implementation. Unit tests also
check implicit derivatives by finite differences, the constant nullspaces,
manufactured pressure refinement, and pressure/flux/transport agreement.

`SpectralPressure(device='cuda')` uses optional CuPy arrays for transforms,
material products, Krylov vectors, relaxation, and transport. Fixed symbols are
constructed on the CPU and transferred once during setup. Scalar convergence
checks synchronize; no iteration transfers the pressure vector to the CPU.
Timing synchronizes the stream. The legacy option name also selects HIP when
CuPy is built for ROCm. AMD GPU execution passed the archived Hamilton
comparison in `HAMILTON_GPU.md`; NVIDIA CUDA execution has not been measured.
CuPy's timing guidance is at
<https://docs.cupy.dev/en/stable/user_guide/performance.html>.

## Two-dimensional water displacement

The initial water saturation is 0.05. Quadratic relative permeabilities give
lambda_w = s² and lambda_o = (1-s)²/5. Total mobility is permeability times
(lambda_w + lambda_o). Permeability varies as
exp(log(3) sin(2 pi x) cos(2 pi y)), giving smooth two-dimensional heterogeneity.
Equal Gaussian injection and production regions are centered at (0.25, 0.5)
and (0.75, 0.5), with width 0.07. The net positive source injects pure water;
production removes phases at the local fractional flow. Porosity is 0.2.
All quantities in this benchmark are nondimensional.

Every physical step solves pressure at the current saturation, obtains shared
conservative face fluxes, and advances saturation with explicit upwinding. The
same IMPES update is used with all pressure solvers. A derivative bound for
fractional flow controls the transport time step along with a prescribed cap.
There is no clipping or redistribution to force saturation bounds or mass balance.

The comparison records identical-operator pressure and saturation differences,
cell balances, global phase mass, pressure iterations, setup, pressure time and
full time. These are implementation checks. Manufactured pressure tests are
analytical/convergence evidence. Spatial and temporal transport refinement is recorded in
`validation/periodic_transport_refinement.json`; its reference is a finer
numerical solution rather than an exact or experimental solution. No experimental validation is claimed.

## Reproduction and remaining work

    python3 tools/run_project_python.py -m pytest -q tests/test_periodic_flow.py
    python3 tools/run_project_python.py validation/scripts/check_periodic_flow.py
    python3 tools/run_project_python.py validation/scripts/check_periodic_flow.py --device cuda

The last command requires a functioning supported GPU and matching CuPy in the selected
Python environment. Failed validation writes a separate timestamped JSON artifact.
Every successful comparison records source-file hashes, including uncommitted
implementation files, and thread settings. Exploratory results are kept in git
history at the tag `archive/pre-cleanup` (`validation/exploratory/`).

The complete CPU validation, macro/figure generation, canonical manuscript build,
and repository/provenance audit stages have passed against numerical source
`1b1493a`. These stages were executed individually; this statement does not imply
a new single-command `make reproduce` run. Spatial/time refinement and the
artifact-derived manuscript figures and tables are included.

The CPU candidate completed three independent simulated peer reviews, three
Foster cycles, and fresh independent acceptance. Its immutable snapshot remains
unchanged. Hamilton CPU/HIP measurements now extend the evidence; see
`HAMILTON_GPU.md`, and `tasks/fft-2d-completion-audit.md` at the tag
`archive/pre-cleanup` for the review gates.
