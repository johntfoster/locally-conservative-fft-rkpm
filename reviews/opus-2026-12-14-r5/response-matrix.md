# Round opus-r5 response matrix

Snapshot `opus-r5`, SNAPSHOT_ID `df50ef03de75b377fff034f208bf0c8c74c0cef455b3805f4f791d2de8bb4295`
(commit 00af6fe). Simulated AI peer review. Verdicts: derivation MINOR REVISION, evidence MINOR
REVISION, exposition MINOR REVISION. Reports unchanged. All items are text-only; no numerical source changed.

| IDs | Finding | Disposition |
|---|---|---|
| D-01 | The mean condition affects the total pressure when mu != 0 | Fixed in Sec. 2.3: e_V is part of the discretization, the volume weights follow the nodal quadrature, cell balances are independent of the choice, and the accuracy results apply to this choice. The reviewer's gauge-sensitivity numbers are not in an artifact, so they are not quoted. |
| D-02 | CG needs positive definiteness, which requires a sufficiently large penalty | Fixed: stated, with the recorded eta and the implementation's checks. |
| X-01, E-02 | Table 1 and the headline mix extended- and double-precision balances | Fixed: Table 1 and the conclusions use the double-rounded enriched balance; the abstract uses the emitted value; extended-precision values are labeled as such. |
| X-02, E-01 | "Timing fluctuation" contradicts the trend | Fixed: crossover between the two largest supports, stated from the data. |
| X-03 | "one CPU thread" for the IMPES trajectory not recorded | Qualified: the same single-thread environment as the solve study; the record itself does not log the threads. |
| X-04, D-O1 | mu without a scale | Fixed: mu reported by test type with its mobility scale. |
| X-05 | Missing verification labels | Fixed for the Sec. 6.6 timing, the BL inventory and the GPU paragraph. |
| Optional notes | Abstract length, notation, jargon | Considered. Revision hashes remain only in the appendix and in the disclosure of the old record. |
