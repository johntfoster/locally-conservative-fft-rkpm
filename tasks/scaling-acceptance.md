# Million-node manuscript acceptance

Authorized scope: integrate the recorded CPU/HIP pressure study through one
million nodes into canonical `paper/main.tex`, retaining the distinction between
individual initial-state pressure solves and full IMPES trajectories. Rebuild,
verify the evidence, run the manuscript-acceptance-cycle skill, complete three
Foster cycles, fresh review if edited, and deliver the matching PDF.

Prior reviewed CPU/GPU snapshots remain immutable. Author metadata and the
untracked workspace file are preserved. The original isolated-pressure goal is complete. A new durable goal is active
for the full million-node IMPES runs, paper update and renewed acceptance cycle.

## Evidence and implementation

Numerical solver source remains revision `1b1493a`. All large-grid measurements
were completed in the preceding experiment; no new GPU runtime is inferred
from this integration. Complete JSON, NPZ fields, protocol and software records
now live under `validation/hardware/hamilton-scaling-20260926/`. Raw field hashes
match the remote audit, and CPU/GPU and CG/relaxation pressure differences were
independently recomputed locally. This is implementation/performance evidence,
not an additional coupled convergence study or physical validation.

Generated values come from `validation/scripts/emit_paper_macros.py`, which
calls the fail-closed scaling checker. The scaling figure is regenerated from
the same JSON. Publication provenance covers the archive, scripts, report and
figure; default reproduction audits recorded GPU evidence and regenerates its
presentation without claiming new GPU execution. The data-availability statement
now makes this distinction explicit.

## Candidate preparation

57 focused tests passed, including corrupted source, timing, completion, and
field rejection. The original numerical source inventory and byte identity
remain checked by the repository audit. Builds and raw-field checks are recorded
under `.agent-runtime/reviews/scaling-01/`. Independent snapshot review pending.

## Expanded scope: full million-node IMPES

The user requested complete million-node IMPES trajectories and chose one run
per solver/device combination. The isolated-pressure snapshot received three
ACCEPT verdicts; its first Foster cycle made two prose clarifications. That
review remains historical and does not cover the new scientific content.

The sequential Hamilton batch runs GPU FFT--CG, CPU FFT--CG, GPU relaxation,
and CPU relaxation to physical time 0.02 with the unchanged numerical source
`1b1493a880621f83b1dac4b8dc2e7d516112ebf1`. Remote PID: 929987.
Remote root: `/home/john/.local/share/fft-rkpm-gpu/full-impes-20260926`.
The durable job uses `nohup`; progress and partial results survive client
disconnection. Local wrapper: `experiments/hamilton_full_impes/run.py`.
One warmup precedes each measured run. Single-run results will not be presented
as medians or used to infer timing variability. Numerical tolerances remain
unchanged. After integration, freeze a new candidate and repeat the acceptance
workflow including three Foster cycles and post-edit review.

Hamilton subsequently became unreachable (Tailscale offline, repeated SSH
timeouts across three goal turns). Last confirmed process was PID 929987,
GPU FFT--CG at step 670 and physical time 0.012476085593157544. The remote
job is not confirmed terminated. Goal blocked pending connectivity. On resume,
inspect the existing process and saved outputs before any restart. Prepared
checker, report, macro emitter and corruption tests await the complete archive.

## Recovery on 2026-09-28

Hamilton reconnected after a reboot. The original process was absent and had
completed no full trajectory; its last log was step 730 at time
0.013595335361826182. Original wrapper, log, protocol and warmup are preserved
under `validation/hardware/hamilton-full-impes-20260928/interrupted-20260926`.
The user restored the temporary /dev/kfd ACL. A HIP smoke check passed.
The unchanged wrapper was restarted at
`/home/john/.local/share/fft-rkpm-gpu/full-impes-20260928/run-01`, PID 97557.
A requested temporary sleep inhibitor was denied by the host; none is active.
No solver parameter or numerical tolerance changed. One completed measured
run per combination is still the publication protocol.

## Complete million-node trajectory evidence

All four September 28 trajectories completed to time 0.02 with 1073 transport
steps. The archive and final fields passed `scripts/check_full_impes_evidence.py`;
16 archive tests and the combined 35 archive/reproduction tests passed.
`make test` passed all 110 repository tests. An unrestricted pytest collection
also visited shared-workflow tools tests with absent external fixtures; its
failure log is retained under `.agent-runtime/full-impes/pytest.log`.

The full-run report, CSV, figure, generated macros, results subsection, abstract,
conclusions and reproduction documentation now include the recorded comparison.
No scientific solver source or tolerance changed. The canonical PDF builds to
31 pages; new table and figure pages were visually inspected. Publication
provenance and generated-data audits pass. Fresh independent review, three
Foster cycles, post-edit review and artifact delivery remain required.

## Full trajectory review round

Candidate `6ac1cb0f553920b8fcb4ab0a2d71db312811be87` received three exact
ACCEPT verdicts in `reviews/full-impes-01/`, all tied to manifest digest
`a120e5e163da9bfa2beb1a936827cad73ca50f3de1f1109b4e006568ed04a463`.
Every reviewer verified all 260 snapshot entries before and after review.
The evidence reviewer restored 662 supplement payload files, passed 110 tests,
and completed `make reproduce` in an isolated checkout. The fresh timings
remain verification observations and do not replace the Hamilton measurements.
No required findings remain; optional comments and dispositions are recorded
in the response matrix. Three Foster cycles and fresh post-edit review follow.
Hamilton connectivity was reconfirmed with Tailscale SSH; all requested hardware
runs are complete, with no duplicate launch needed.

All three Foster cycles are complete in `reviews/full-impes-foster/`. Cycle 1
clarified the maximum absolute field differences and plural acknowledgement;
cycles 2 and 3 found no further justified change. Every cycle passed structural
invariants, manuscript build and rendered-page inspection. The final baseline
comparison confirms unchanged equations, numbers, citations and scientific
artifacts across all three cycles. Post-edit independent review remains pending.

## Final independent review

Post-Foster candidate `a3495284bb9fd671be77790d6d753b401f08a2fd` received
three exact ACCEPT verdicts in `reviews/full-impes-final-01/`, all tied to
manifest `a242ea4425304f44de1e6fedf8f54f78418fef04e19f72cf5171f465c8d124df`.
All reviewers verified the 260 entries before and after review. Independent
checks include 37 derivation/implementation tests, a separate 110-test run,
669-file offline restoration, raw-field reconstruction, generated text
agreement, PDF build and repository audits. No required findings remain.
Optional documentation suggestions have explicit dispositions; publication
bytes remain unchanged. This is simulated AI peer review, not journal acceptance.
PDF and self-contained supplement delivery hashes are recorded under
`.agent-runtime/reviews/full-impes-final-01/delivery.json`.
