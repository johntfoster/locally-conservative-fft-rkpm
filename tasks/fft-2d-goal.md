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

## FFT round 02 frozen and under review

- Revised candidate committed locally through normal hooks as `2b31bda`;
  manuscript freeze restored to true. Unrelated workspace file untouched.
- Supplement `.agent-runtime/delivery/fft-candidate-2b31bda.tar`, SHA-256
  `65d051ca4c6c9995124f9cf89e243f167bd3f7616af356e865b48d23c71ec867`.
- Read-only snapshot `.agent-runtime/reviews/fft-round-02/snapshot`, 117 files;
  manifest digest `aa15c6c9058bf9039a3f0bf63d3f491e82f26fb2652c268068af0fa351d6855f`.
- Three fresh reviewers running: `/root/fft_round02_derivation`,
  `/root/fft_round02_evidence`, `/root/fft_round02_exposition`. Reports will be
  `reviews/fft-round-02/{derivation,evidence,exposition}.md`. Do not duplicate.
- Await all reports before dispositions/revisions. Need two exact ACCEPTs on
  this snapshot, resolve demonstrated defects, then three sequential Foster
  review/edit/build/image-inspection cycles and fresh independent review.
- GPU account question remains pending; the candidate claims CPU results only.

## FFT round 02 report checkpoint

- Derivation and exposition final reports both return exact ACCEPT with no required
  changes. Optional notes concern solver positivity context and reuse of the
  preceding pressure solution as initial guess. Do not count the round complete
  until the evidence report is received.
- Evidence reviewer `/root/fft_round02_evidence` is live and finishing its existing
  full periodic rerun: exec session 39978, scratch checkout
  `/tmp/fft-evidence-round02/checkout`, log `/tmp/fft-evidence-round02/periodic.log`.
  It has independently verified supplement restore, four audits, all 81 tests,
  and exact agreement of all saturation-refinement errors. Do not duplicate its run.
- New `tasks/fft-2d-completion-audit.md` maps every goal requirement to evidence
  and pending gates. Goal remains incomplete. Invariant helper and editorial
  preparation notes are under `.agent-runtime/reviews/fft-foster/`.
- Minor 1.29936 pt overfull paragraph warning on page 18 is visually unclipped;
  resolve with a prose rewrite in the first authorized Foster cycle, preserving
  exact mathematics and all protected counts. No reviewed source changed this turn.

## FFT round 02 accepted; Foster cycle 01 underway

- All three reports now end exact ACCEPT on the round-02 snapshot; all 117 files
  verified by every reviewer. No required changes remain. The evidence reviewer
  completed session 39978 with exit 0; all non-timing periodic outputs and all
  refinement errors reproduced exactly. Earlier snapshots remain unchanged.
- Round-02 response matrix records optional suggestions and dispositions.
  Reused pressure initial guesses are now explained in implementation docs;
  manuscript claims remain unchanged. Reference-diagnostic and L2 regression
  enhancements are deferred rather than mixed into prose-only editing.
- First required Foster reviewer `/root/fft_foster_cycle01` is active, review-only;
  memo destination `reviews/fft-foster/cycle-01/memo.md`. Do not duplicate.
  Parent will apply bounded prose changes and run invariant/build/image checks.
  Baseline stored under `.agent-runtime/reviews/fft-foster/cycle-01/`.
- Three sequential cycles and final independent review still required. GPU access
  question remains pending; no blocked status while editorial work can progress.

## Foster cycle 01 complete

- Memo, dispositions, before/after invariant records and change patch are under
  `reviews/fft-foster/cycle-01/`. Applied four bounded prose recommendations;
  retained the exact distinction between analytical and equivalence checks.
- Protected structural counts, literal digits, exact math/references and scientific
  file hashes match. Build passes; prior small overfull paragraph is resolved.
  Rendered pages 12, 15 and 18 inspected: no clipping or overlap.
- Next: cycle 02 on the updated canonical paper, then cycle 03, fresh independent
  snapshot/review, final provenance/build/delivery audit. GPU access still pending.

Cycle-02 reviewer `/root/fft_foster_cycle02` is now active (review-only), memo
`reviews/fft-foster/cycle-02/memo.md`. Baseline stored under the matching runtime
cycle directory. Do not duplicate or start cycle 03 before this cycle completes.

## Foster cycle 02 complete

- Accepted two just-in-time definition clarifications for phase flow/source and
  Corey parameters. Memo/dispositions/patch/invariant records are under
  `reviews/fft-foster/cycle-02/`. All protected quantities and scientific hashes
  match. `make paper` passes without overfull or undefined-reference warnings.
- Rendered pages 10 and 17 inspected and legible. Next: third sequential Foster
  review, apply worthwhile prose changes only, build/invariant/page checks, then
  freeze and independently re-review the resulting canonical manuscript.

Cycle-03 reviewer `/root/fft_foster_cycle03` is active, review-only. Memo path
`reviews/fft-foster/cycle-03/memo.md`; baseline under matching runtime directory.
Do not duplicate. Final independent review follows completion of this cycle.

## All three Foster cycles complete

- Cycle 03 independently recommends no further prose edits. Its memo, no-edit
  disposition, empty patch and invariant records are in `reviews/fft-foster/cycle-03/`.
- `make paper` passes/current. Rendered pages 1 and 21 inspected and legible.
  `reviews/fft-foster/cumulative-proof.txt` confirms all protected scientific
  structure and hashes match the accepted round-02 baseline through every cycle.
- Next: refresh publication provenance, run repository audits, record the reviewed
  editorial changes through normal hooks, package/freeze a fresh candidate, then
  three fresh independent reviewers. No old vote carries across the prose changes.
- GPU execution remains pending permitted Hamilton access. Author identities,
  failed evidence, immutable snapshots and unrelated workspace file are preserved.

## Fresh final review candidate frozen

- Post-Foster candidate recorded through normal hooks as `72f4fe8`; manuscript
  commit freeze restored to true. A patch-report whitespace check initially
  rejected standard blank context lines; zero-context reports preserve the same
  cycle changes and pass checks. No hook bypass or numerical change occurred.
- Supplement `.agent-runtime/delivery/fft-candidate-72f4fe8.tar`, SHA-256
  `2a9598d04de2158976b3014b7f9c6c8db327cd9ea759cc20b5ef9e7f59b65ba1`.
- Immutable snapshot `.agent-runtime/reviews/fft-final-01/snapshot`, 117 files;
  manifest digest `01c21c860c3b7017a74e7a8a2cf0187600f9e991aa228214e9442616163e967c`.
  PDF SHA-256 `68e1ce93ec7ddf7d2893bad51292604e94879ebc47c8f78363dba2955364dc8c`.
- Three fresh reviewers active: `/root/fft_final_derivation`,
  `/root/fft_final_evidence`, `/root/fft_final_exposition`. Reports will be under
  `reviews/fft-final-01/`. Do not duplicate or count old votes.
- Await all reports, resolve demonstrated defects, confirm at least two exact
  ACCEPTs on this snapshot, then verify canonical PDF identity and deliver it.
  Completion audit remains open for final review/delivery and GPU access.

Hamilton access rechecked while final reviews run: `tailscale ssh
jfoster@hamilton nvidia-smi ...` exits 255 with the same tailnet-policy denial.
No account guessing, policy change, host-verification bypass or GPU claim.
The requested permitted account/alias remains unanswered; editorial/final-review
work continues independently.

## Final independent acceptance complete; delivery prepared

- All three final reports identify the same final manifest and end exact ACCEPT.
  No required changes. Final response matrix disposes every substantive note;
  no manuscript source changed afterward. Interim evidence progress typo (120
  instead of 117 files) reconciled; all actual hashes and manifest identity pass.
- All 115 canonical publication files match the frozen 117-entry snapshot.
  PDF SHA-256 remains `68e1ce93ec7ddf7d2893bad51292604e94879ebc47c8f78363dba2955364dc8c`.
  Four final audits pass. Three Foster cycles and fresh acceptance gates complete.
- Delivery metadata prepared at `.agent-runtime/reviews/fft-final-01/delivery.json`.
  Provide canonical PDF link to user, then recheck digest in next continuation
  and record link-delivery status (download/receipt not independently observable).
- Broader goal remains incomplete solely for GPU execution after delivery. The
  user-designated Hamilton host rejects `jfoster` under Tailscale SSH policy;
  permitted account/access remains unanswered. Do not fabricate GPU evidence.

## Post-delivery audit and sole remaining blocker

- Canonical PDF and supplement links supplied in the preceding final response.
  Both post-delivery hashes match accepted artifacts. No user download receipt
  is observable; see `reviews/fft-final-01/delivery.md` for exact scope/evidence.
- All three final reviews and all Foster cycles complete; no scientific writer
  remains. Every independent CPU/manuscript/reproduction/delivery gate is handled.
- Hamilton SSH rechecked and again exits 255: tailnet policy denies `jfoster`.
  This same missing-access condition has persisted for at least three consecutive
  goal continuations. With independent work now finished, GPU testing cannot
  proceed without a permitted account/alias or access-policy change by the user.
- Record final review/handoff evidence through normal hooks, then mark the durable
  goal blocked, not complete. Resume GPU verification when authorized access is
  supplied. Do not reinterpret the accepted CPU evidence as a device run.

## Hamilton access resumed as john (2026-09-26)

- User supplied `john`, completed Tailscale identity check, and granted requested
  temporary `/dev/kfd` ACL. SSH and both compute/render device access now work.
  No GPU-access blocker remains from the prior jfoster account.
- Hardware: AMD Ryzen AI MAX+ 395, Radeon 8060S (gfx1151); use ROCm/HIP.
  Existing Miniforge environments had no CuPy/Torch/JAX. Created isolated
  `/home/john/.local/share/fft-rkpm-gpu/20260926/venv`, Python 3.12.14.
- Official CuPy ROCm 14.2.0 installed with NumPy 2.5.3 and SciPy 1.18.1. Initial
  import failed because libamdhip64.so.7 was absent; no numerical test ran.
  AMD ROCm7.14 libraries/device-gfx1151 installation now running in session28529;
  remote log `logs/rocm-install.log`. Do not duplicate the install.
- Exact numerical source1b1493a restored from checksummed Git bundle to remote
  `checkout/`; all eight recorded source hashes match accepted CPU artifacts.
- Local preparation/checkpoint: `.agent-runtime/gpu-transfer/hamilton-john-20260926/`.
  Next: poll existing install, identify library paths, run actual FP64 FFT smoke
  test, then operator/solver/transport checks and same-host CPU/GPU timings.
  Preserve all failures and accepted CPU manuscript. Do not call AMD runs CUDA
  measurements merely because the legacy driver option is named `cuda`.

## First actual AMD GPU solver execution passed

- Completed ROCm7.14 runtime and development-header installation in the isolated
  user environment. Preserved initial import and missing-Thrust-header failures.
  CuPy reports AMD ROCm, Radeon8060S/gfx1151, HIP runtime71460850.
- FP64 GPU FFT round-trip passed. Unchanged source1b1493a then passed a complete
  n12 coupled pressure/transport smoke at t=.002 with sparse LU, GPU FFT-CG and
  GPU relaxation. All operator, residual, balance and solution gates passed.
- Full warmed same-host comparison now RUNNING in exec session25513; remote log
  `/home/john/.local/share/fft-rkpm-gpu/20260926/logs/comparison-01.log`.
  Wrapper runs CPU and HIP sequentially at12,24,48, t=.02, three repetitions,
  after warming both iterative solvers on each grid. Do not duplicate or launch
  competing numerical work. Wrapper/protocol/hardware/dependency records retained.
- The legacy source option is `cuda` but actual runtime is AMD HIP; preserve raw
  source provenance and label evidence correctly. Initial smoke timings include
  compilation and are not publication speed measurements. Formal comparison pending.

### Hamilton results integrated, 2026-09-26

Completed session 25513 and retrieved all raw CPU/HIP evidence. The same-host
comparison preserves the negative GPU-versus-CPU FFT performance result and
the positive GPU-versus-sparse comparison on the largest grid. No numerical
source changes were required. Generated table, provenance registration,
reproduction documentation, and 51 passing integrity tests are ready for a
new review snapshot. Prior CPU acceptance and three Foster cycles remain
immutable; new hardware claims require fresh review before final delivery.

### GPU acceptance and final editorial cycles

Candidate 9d418a0 received three independent exact ACCEPTs on the same 135-file
manifest. No required changes were found. Optional suggestions are dispositioned
in reviews/fft-gpu-01/response-matrix.md. Three additional sequential Foster
cycles are complete in reviews/fft-gpu-foster/. One bounded prose clarification
introduces GPU execution before device-residency details; cycles two and three
recommended no further edits. Per-cycle and cumulative invariant proofs pass,
canonical builds are current, and pages 13, 20 and 21 were visually inspected.
Fresh post-editorial independent review and updated delivery remain.

### Final GPU candidate accepted

Post-editorial candidate 7bf2cfa received three fresh exact ACCEPTs on manifest
31f333bd25b8cbf8938a3c9f9a48ce2edb54940b30f3f968f408b614257a0008.
All 135 files were verified independently before and after review; no required
changes. Reports and dispositions are in reviews/fft-gpu-final-01/. The evidence
review restored 521 supplement files and passed all four audits and 34 tests;
the derivation review passed 37 tests and independent operator diagnostics.
The canonical 133 publication files match the frozen candidate. Final PDF and
supplement links are prepared; receipt/hash verification follows. No scientific
or editorial work remains, and no separate watcher needs removal.

Final PDF and supplement links were supplied to the user and their SHA-256
digests reverified afterward. Receipt: reviews/fft-gpu-final-01/delivery.md.
All requested work and delivery gates are satisfied; the goal can be completed.
