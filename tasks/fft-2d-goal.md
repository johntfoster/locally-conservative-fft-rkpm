# Two-dimensional FFT flow and manuscript revision

## Authority and durable state

- Active goal thread: `01a0d95b-6194-7650-b2c1-dff4b01dd22e`.
- User authorization: full FFT implementation including stabilization, a substantive
  2D example, measured serial/direct comparison, explicit versus IMPES investigation,
  entire-manuscript engineering rewrite for CMAME, repeated acceptance cycles and
  three Foster reviews (2026-09-25).
- Canonical checkout: `/home/jfoster/projects/research/locally-conservative-fft-rkpm`.
- Pre-existing untracked file: `locally-conservative-fft-rkpm.code-workspace`; preserve.
- Historical review snapshots and `tasks/acceptance-checkpoint.md` are historical
  evidence, not the state of this goal. Do not resume their writers or reuse votes.
- Current phase: inspect and implement the complete periodic 2D pressure operator.
- Writers: parent only. No review agents or numerical jobs launched yet.
- Delivery: verified PDF linked in this conversation. No external messaging authorized
  by the current request.

## Scientific plan and gates

1. Extend the actual RK operators to a 2D periodic enriched pressure solve, including
   implicit-gradient NSNI stabilization, transpose operators, face coupling and
   conservative fluxes. Check which consistency terms vanish on the uniform periodic
   lattice rather than omitting them without a derivation.
2. Verify each component against an independent direct/assembled implementation;
   verify local conservation, nullspaces and manufactured pressure/flux convergence.
   Preserve failed runs and do not weaken tolerances.
3. Add a substantive 2D evolving-mobility transport example. Compare direct and FFT
   pressure implementations with identical spatial operators and physical inputs.
   Distinguish this comparison from changing the time integration.
4. Investigate explicit stepping versus IMPES. Incompressible pressure is elliptic:
   explicit pressure relaxation is a solver iteration, not a physical pressure time
   step. Any compressibility introduced for physical explicit pressure evolution
   must be declared and matched in the comparator. Measure total cost at matched
   accuracy, including time-step restrictions and pressure convergence.
5. Record setup/application/solve/full-run timing distributions, hardware and thread
   configuration, support sizes, residuals and errors. Include a competitive serial
   sparse/direct baseline as well as the support-sum baseline. Never assume speedup.
6. Generate artifacts, tables and figures; rewrite the full paper around physical
   motivation, engineering consequences and measured results using Foster prose.
   Root: `paper/main.tex`; build: `make paper`; reproduction: `make reproduce`.
7. Freeze a new immutable candidate; three independent simulated AI reviewers,
   repeat until at least two exact ACCEPTs on one snapshot and all demonstrated
   correctness defects are resolved. Then three sequential Foster review/edit/build/
   page-inspection cycles and fresh independent review of the final changed snapshot.
8. Reproduce, reconcile the canonical checkout, verify the final PDF digest and
   deliver it here. Mark the goal complete only after these gates pass.

## Verification classification

- Infrastructure: environment, reproduction, artifact and snapshot integrity.
- Implementation: direct/FFT equality including stabilization and full pressure
  operator, algebraic residuals and independent cellwise balances.
- Analytical: manufactured solutions and justified limiting-case benchmarks.
- Convergence: spatial/time refinement and matched-error runtime comparisons.
- Physical validation: requires experimental data; none yet planned or claimed.

## Next action

Implement periodic implicit-gradient stencils and verify their complete stabilized
volume action before adding enrichment coupling and transport. Existing
`rkpm/nsni.py` contains the analytic implicit derivative; `rkpm/fft.py` currently
implements only interpolation and first derivatives. Existing 2D checks are patch
and convergence tests, not the requested flow/performance demonstration.

## User steering: GPU IMPES and relaxation

The user clarified: retain IMPES if the implicit solve can run on the GPU, keep
FFT operator assembly/application, and compare that implicit approach against
relaxation. Prioritize this comparison over changing the physical pressure model.
GPU residency must include Krylov vectors, FFTs, stabilization and mobility
products; CPU/GPU transfer and setup costs must be reported separately.

Current hardware inspection: `nvidia-smi` is installed but cannot communicate with
the NVIDIA driver. The project environment has no CuPy, PyTorch or JAX. GPU access
question is pending; CPU implementation and verification can proceed independently.
No GPU timing or GPU speedup may be claimed from CPU results.

Completed initial gate: `python3 tools/run_project_python.py -m pytest -q
 tests/test_periodic_flow.py` passed 4 tests (full variable-mobility FFT action
versus sparse assembly, independent finite-difference check of implicit derivative,
periodic manufactured pressure convergence and local balance, source compatibility).
New files: `rkpm/periodic_flow.py`, `tests/test_periodic_flow.py`. The next patch for
a Fourier block preconditioner and sparse LU comparator failed before editing due
to sandbox startup failure; it still needs to be applied.

## Implementation milestone

- Added `rkpm/periodic_flow.py`: full periodic enriched pressure action, explicit
  sparse assembly, Fourier block inverse/preconditioner, and bordered sparse LU.
- Added `rkpm/spectral_pressure.py`: batched FFT operator construction/application
  with all NSNI terms; NumPy and optional CuPy arrays; preconditioned CG and damped
  preconditioned Richardson pressure relaxation. CUDA path not yet run.
- Added `rkpm/periodic_transport.py`: periodic 2D heterogeneous, evolving-mobility
  water displacement with quadratic relative permeability and conservative upwind
  IMPES; selectable sparse LU, FFT CG, or FFT relaxation. No saturation clipping.
- Added `validation/scripts/check_periodic_flow.py` and substantive tests in
  `tests/test_periodic_flow.py` (7 passing). FFT plus periodic focused suite passed
  before transport addition (14 tests); full suite running in exec session 53457.
- Initial CPU comparison completed for 12 and 24 cells per side, one repetition,
  final time .01; exploratory results retained in `validation/exploratory/`.
  Saturation differences from sparse LU remain below 6e-11; conservation gates pass.
  These are preliminary timings, not final publication data.
- Next: repeated larger-grid CPU comparison; temporal/spatial transport refinement;
  device verification if hardware is supplied; integration with generated figures,
  macros, provenance and reproduction; engineering rewrite and all review gates.
- No manuscript source edits or review rounds have been performed for this goal yet.

Full existing and new suite: 79 tests passed in 3.71 seconds. Larger repeated
CPU benchmark is running in exec session 9664 (12/24/48, three repeats, time .02).
Thread settings confirmed: OpenBLAS/MKL/OpenMP all 1. Detailed new equation/code
mapping: `docs/PERIODIC_FFT_FLOW.md`. GPU access question still pending.

## Resume checkpoint (GPU steering incorporated)

- Active durable runtime goal remains active; do not mark complete.
- Full `tests/` suite passed: 79 tests. `git diff --check` passed.
- Repeated benchmark session 9664 is still running (last observed process 1407430,
  ~100% of one CPU). It has completed 12 and 24 grids and is processing 48. Poll
  the existing session rather than launching a duplicate timing run. At n=24,
  three-repeat full-run medians were sparse LU 2.61101138102822 s, FFT CG
  0.8506499479990453 s, relaxation 4.271850516786799 s, final time .02. Wait for
  final artifact before citing or integrating these as publication evidence.
- No independent reviewer agents are active. No other writer is active.
- Pending user question: GPU host/allocation details. `nvidia-smi` cannot communicate
  with the local driver. Do not infer GPU timing from the passing CPU backend.
- Next implementation refinement: inspect sparse gauge elimination as an alternative
  to dense bordered constraints so the serial reference remains competitive;
  preserve the current benchmark before any solver or benchmark edits. Then add
  transport spatial/time refinement and convergence artifacts.
- The initial exploratory artifact uses .01 final time and one repetition. The
  active repeated run uses .02 and three repetitions; do not mix these timings.
- Entire-manuscript rewrite, generated results/figures, full reproduction and all
  new acceptance/Foster cycles remain outstanding. No completion claimed.

## Hamilton GPU access (user authorized)

The user designated Hamilton on the Tailscale network for GPU testing.
Tailscale resolves Hamilton to 100.89.233.48 and reports it active. Normal SSH
failed because no known host key was established. Tailscale-authenticated SSH
failed with `tailnet policy does not permit you to SSH as user "jfoster"`.
A concise question for the Hamilton username/SSH alias is pending. Do not disable
host verification or assume a different account. Remote GPU tests have not run.

## Current continuation progress

- Repeated CPU benchmark session 9664 completed successfully. Full artifact is
  `validation/periodic_flow_cpu.json`; a preserved copy is
  `validation/exploratory/periodic_flow_cpu_bordered_three_repeats.json`.
  Manufactured pressure refinement rates are recorded as 1.974844591622769 and
  1.9935215849060717. All balance/equality gates passed.
- Improved `solve_sparse` to eliminate one coefficient per nullspace and restore
  zero means, avoiding dense multiplier columns. Seven focused tests passed;
  a 48-grid short displacement passed true residual and balance checks. The
  repeated benchmark must be regenerated for this improved serial implementation.
- Rewrote 20 prose passages in `paper/sections/enriched_formulation.tex` using
  Foster engineering order. Display equations and labels are byte-identical to
  HEAD. `make paper` succeeded (22 pages), `git diff --check` passed; page 3 was
  rendered and visually inspected. This is an initial substantive prose rewrite,
  not one of the required post-acceptance Foster cycles.
- Added `validation/scripts/check_periodic_transport_refinement.py`: spatial
  12/24/48 against 96-grid reference and temporal refinement at n=24 against
  dt=.00005. Current live exec session is 93964; poll it, do not duplicate.
- Added `scripts/plot_periodic_flow.py` to generate pressure/permeability/saturation
  maps and repeated timing plots from artifacts. Not yet executed or integrated.
- GPU login question is still pending. All overall completion gates remain active.

Refinement session 93964 completed successfully: spatial and temporal L1 errors
both decrease monotonically; mass and cell-balance gates pass. Evidence is
`validation/periodic_transport_refinement.json` and CSV. This is numerical
reference convergence, not exact-solution or experimental validation.
Figure generator executed successfully for the preserved CPU timing artifact;
regenerate after the improved serial-reference timing run completes.

Latest repeated CPU benchmark handle: exec session 91713, improved sparse datum
elimination, same grids/repetitions/final time as prior run. Poll this session.
No other numerical run or writer is active. Hamilton username remains pending.
Next: inspect generated figures; integrate full FFT equations and results into
manuscript, rewrite remaining sections, add reproduction/provenance integration,
verify GPU when accessible, then execute all required new review gates.

## Full FFT manuscript integration

- Improved-reference benchmark session 91713 completed. At n=48 the recorded
  full-run medians are 75.95629341900349 s sparse LU, 2.556164064211771 s FFT-CG,
  and 13.484063386917114 s relaxation. All equivalence/conservation gates passed.
  Final publication timing should be regenerated in the sequential reproduction
  run; development manuscript builds overlapped parts of this run.
- Replaced obsolete interpolation-only discussion in `paper/sections/fft_rkpm.tex`
  with full NSNI volume, enriched block system, face fluxes, variable mobility,
  Fourier block preconditioning and pressure relaxation. Added exact code-aligned
  equations; no external method attribution was invented.
- Updated transport explanation to evolving-mobility IMPES. Added artifact-driven
  2D flow maps, timing and refinement tables/figures to results. All reported new
  numerical values are emitted by `emit_paper_macros.py` from JSON artifacts.
- Rewrote abstract and conclusions around engineering purpose and demonstrated
  results; reconciled the introduction's obsolete final scope paragraphs.
  Remaining manuscript sections still need the full prose review/rewrite.
- Added periodic artifacts to Makefile validation/figures and provenance audit;
  extended generated-output regeneration to the new macros. Source-freshness and
  common-revision gates remain strict. Current mixed revisions are openly reported;
  the final full reproduction/provenance gate has NOT passed.
- All 79 tests passed after integration. Latest canonical build session 23458;
  inspect its completion/log. Numerical jobs are otherwise stopped.
- No new immutable review round or post-acceptance Foster cycle has started.
- Hamilton login remains pending. Do not claim a GPU run.

Figure inspection completed for the 2D panels. Corrected the image extents to
respect nodes at i/n and periodic half-cells, using wrapped padding rather than
a half-cell plotting shift. Regenerated the figures and rebuilt the canonical
PDF. Latest build handle 34252; prior integrated build produced 26 pages with
no reported overfull boxes. No numerical run remains active.

## Numerical source revision and continued prose revision

- Recorded tested numerical files in local source commit `1b1493a` through the
  repository commit skill and hooks. No push. The freeze remained enabled for
  that code-only commit; manuscript edits and the unrelated workspace file were
  not staged. User-authorized manuscript revision continues in the working tree.
- Rewrote nodal integration/stabilization and numerical-results exposition around
  physical purpose, retaining their display equations. Moved artifact residual
  field definitions to the reproduction appendix.
- Inspected primary Hillman–Chen (2016) and Hillman–Lin (2021) full texts and
  documented exact supporting equations in
  `references/notes/fft-stabilization-source-check.md`.
- Recorded actual coupled-problem parameters in each displacement result and
  added generated macros plus a self-contained periodic setup appendix.
- Full suite passed again (79 tests). Full `make validate` is now running against
  `1b1493a`, exec session 34889, log `/tmp/lcfrkpm-full-validation.log`. It had
  completed patch tests and entered manufactured convergence at last inspection.
  Poll the same handle; do not launch duplicate numerical jobs.
- While this run is incomplete, the latest generated macros do not yet contain
  the new setup parameters; rebuild only after the emitter at the end of the
  run succeeds. The previous PDF is not a final delivery artifact.
- After validation: generate figures without rerunning timed jobs, build, run
  provenance and repository audit, visually inspect the expanded manuscript, and
  prepare the new immutable review candidate. GPU login still pending.

## Publication preparation while full validation runs

Updated README, periodic-method documentation, project verification status,
source-export paths and AI disclosure registry to reflect the full periodic
FFT/IMPES extension without claiming GPU execution or final acceptance.
The old acceptance checkpoint and immutable reports remain untouched.
Full validation session 34889 is still active; it passed the original named
comparison and has reached repeated 2D timings. No second numerical job started.

## Further publication checks

- Introduction now explains the physical role of the two integration choices and
  conservative boundary reactions before naming their algebraic construction.
  FFT appendix now describes batched implicit-derivative and transpose actions.
- Verified all nodal-integration display equations remain byte-identical to HEAD.
- Added two failure-guard tests for new periodic artifacts in the macro emitter;
  run them with the full tests after the numerical timing run finishes.
- Full validation session 34889 remains active on the 48-grid timing cases.
  Avoid competing numerical work until the timing driver finishes.
- Next publication commit must include all intended manuscript/source documentation,
  generators, artifacts and figures, excluding the user's untracked workspace file.
  Source revision 1b1493a remains the numerical authority; no scientific source
  changes occurred during this running validation.

## New immutable review round started

- Full numerical validation session 34889 completed successfully. All artifacts
  now identify numerical source `1b1493a880621f83b1dac4b8dc2e7d516112ebf1`.
  New tests bring the suite to 81 passing. Figure generation, 27-page canonical
  PDF build and all four repository/provenance audits passed.
- Recorded publication candidate in local commit `b063b32` through hooks.
  Manuscript commit freeze was temporarily opened for the user-authorized revision
  and restored to true. Unrelated workspace file remains untracked and untouched.
- Created offline supplement `.agent-runtime/delivery/fft-candidate-b063b32.tar`,
  SHA-256 `151b1a6842fcda71537398124a4318c19187e7b9226516693c4854be25ed6b5d`.
  Independent scratch restore verified 439 files and all repository audits passed.
  Restore record: `.agent-runtime/reviews/fft-round-01/offline-restore.json`.
- Frozen read-only snapshot:
  `.agent-runtime/reviews/fft-round-01/snapshot`, 118 manifest-listed files.
  Manifest SHA-256 / snapshot ID:
  `71c847065f32d457bf875cd3616fcb912041fab64c296191a57d8f5a557824d8`.
- Three fresh independent reviewers are running (do not duplicate):
  `/root/fft_review_derivation`, `/root/fft_review_evidence`,
  `/root/fft_review_exposition`. Reports go only to corresponding filenames in
  `reviews/fft-round-01/`. Initial derivation and evidence manifest checks passed.
  No verdict is yet recorded, and no old acceptance is counted.
- Wait for all reports, resolve substantive findings in a response matrix, repeat
  snapshot/review until qualifying acceptance, then run three sequential Foster
  cycles and fresh review. Broader GPU verification still awaits Hamilton login.

## FFT round 01 complete; required revisions verified

- All three immutable-snapshot reviews completed: derivation ACCEPT;
  evidence MINOR REVISION; exposition MINOR REVISION. Reports preserved under
  `reviews/fft-round-01/`; response matrix disposes every substantive finding.
- Corrected pressure time-level labeling, exposed convergence controls and error
  definitions through artifact-generated macros, removed crowded timing-axis
  ticks, clarified measured runtime interval, and expanded integration acronyms.
  Numerical solvers, drivers and recorded samples are unchanged.
- Affected reproduction tests: 19 passed. Macro/figure regeneration, canonical
  PDF rebuild and all four repository audits passed. Inspected corrected PDF
  pages 19 and 20 at manuscript scale; labels are legible and no content clipped.
- Prepare a clean revised publication candidate and new checksummed supplement,
  freeze FFT round 02, and obtain three fresh independent reports. Old votes do
  not count for the revised snapshot. Three Foster cycles follow acceptance.
- Hamilton remains reachable but Tailscale SSH rejects `jfoster`; GPU hardware
  verification awaits the permitted account/SSH alias already requested.
