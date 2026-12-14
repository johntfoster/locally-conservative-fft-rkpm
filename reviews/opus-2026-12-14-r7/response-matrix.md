# Round opus-r7 response matrix

Snapshot `opus-r7`, SNAPSHOT_ID `b263973e414541196be203c43c79459328598b62a31683136dd03ba192b8f8d4`
(commit 504ee51). Simulated AI peer review, not journal acceptance. Verdicts: derivation **ACCEPT**,
exposition **ACCEPT**, evidence MINOR REVISION. Two exact ACCEPTs on one immutable snapshot meet the
acceptance criterion of the manuscript-acceptance-cycle skill. Reports unchanged.

As the skill requires, the demonstrated reproducibility-claim defect is corrected after acceptance.
Because this changes content, acceptance does not carry over; a fresh round follows the Foster
editorial cycles.

| IDs | Finding | Disposition |
|---|---|---|
| E-01 (required) | Appendix claims failures are never overwritten; most drivers overwrite artifacts in place | Fixed: the appendix names the three drivers that archive failures automatically and says the other cited failures were archived by hand. |
| X-O1, E-O2 | FC setup column vs quoted preconditioner time | Caption clarified. |
| X-O2 | Lattice size of the per-application times | Stated. |
| E-O3 | Five equivalence cases, not six | Count emitted. |
| X-O12 | Abstract "mainly" vs body's non-separation | Qualified. |
| D-O1 | Zero-weighted-mean wording | Fixed (coefficient vectors). |
| D-O5 | CG curvature check scope | Fixed (batched solver only). |
| Other optional notes | Notation reuse, O(N log N) wording, Table 6 time-step mixing | Recorded for the author; not changed. |
