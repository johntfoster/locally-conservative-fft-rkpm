# Million-node manuscript acceptance

Authorized scope: integrate the recorded CPU/HIP pressure study through one
million nodes into canonical `paper/main.tex`, retaining the distinction between
individual initial-state pressure solves and full IMPES trajectories. Rebuild,
verify the evidence, run the manuscript-acceptance-cycle skill, complete three
Foster cycles, fresh review if edited, and deliver the matching PDF.

Prior reviewed CPU/GPU snapshots remain immutable. Author metadata and the
untracked workspace file are preserved. The prior durable goal is complete;
this is a new explicitly authorized manuscript task, not a new durable goal.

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
