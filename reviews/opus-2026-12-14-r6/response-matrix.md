# Round opus-r6 response matrix

Snapshot `opus-r6`, SNAPSHOT_ID `ac062f38cc44601d2e741bffe94fdb429a7501881974202872ea6a8f84510454`
(commit 855824b). Simulated AI peer review. Verdicts: derivation **ACCEPT**, evidence MINOR
REVISION, exposition MINOR REVISION. At the user's request, an additional combined review on Fable 5.2
(`fable-full.md`) returned MINOR REVISION. Its required items coincide with E-01 and X-01 and add
E-02. It is recorded separately and not counted among the three-reviewer votes. Reports unchanged.

| IDs | Finding | Disposition |
|---|---|---|
| E-01 (evidence and Fable) | Residual bound quoted from the refinement artifact for the equivalence solves | Fixed: a separate emitted macro for the equivalence study; each value quoted with its own study. |
| X-01 (exposition and Fable) | GPU speedup should say "one CPU thread" | Fixed in the abstract and conclusions. |
| Fable E-02 | Baseline penalties are not mobility-weighted | Fixed: the baseline's eta/h_e and gamma/h_b are stated, with the unit-mobility coincidence. |
| X-O1, X-O3, X-O4 | Plume wording; preconditioner setup wording; factorization includes refinement | Fixed. |
| Snapshot scope (E-O) | provenance/ and older hardware archives missing from the snapshot | The snapshot now includes validation/hardware/**, experiments/**, provenance/* and scripts/*.py. |
| Other optional notes | Notation reuse, tolerances, O(N log N) wording | Considered; not required. |
