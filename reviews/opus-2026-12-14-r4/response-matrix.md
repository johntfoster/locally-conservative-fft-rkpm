# Round opus-r4 response matrix

Snapshot `opus-r4`, SNAPSHOT_ID `8634fb24842e46a6755b99ac0dbbc2c4d366f377ac56d6322c8e5b2260ff412f`
(commit fc61b0a). Simulated AI peer review. Verdicts: derivation MINOR REVISION (mathematics correct;
two notation items), evidence MINOR REVISION, exposition MINOR REVISION. Reports unchanged.

Two items had recurred since round 2: the balance of the double-rounded direct solution, and patch
tests on the sensitivity clouds. They are now resolved with recorded data. The drivers record them,
and the full validation chain was rerun from one source set.

| IDs | Finding | Disposition |
|---|---|---|
| X-02 (also r2 E-01, r3 E-02) | Double-precision balance of the direct solution never reported | Fixed with data: check_formulation_comparison.py records `double_precision_balance`; emitted and reported in Sec. 3 and Sec. 6.3. |
| X-06 (also r2/r3) | Patch tests not run on the sensitivity clouds | Fixed with data: check_perturbed_sensitivity.py runs the affine patch test on every cloud for both methods; the maximum and the gate-cloud n=64 value are emitted. |
| X-01 | Solve-time attribution in conclusions; SuperLU caveat | Fixed. |
| X-03 | Bound loosened after failure | Disclosed explicitly: under the original bound the recorded runs fail; under the replacement they pass. The section 6.8 forward reference is removed. The author must decide whether this gate change is acceptable (see REPORT). |
| X-04 | "Trace error" label | Renamed "Constraint residual", with matching text. |
| X-05 | Legends hide data | Legends moved in Figs. 2 and 6. |
| X-07 | Garbled generated sentences | Generated sentence merges equal lists; CPU model string trimmed. |
| E-01 | Affine gate and NSNI-derivative value unreported | Fixed: the gate is read from the driver source by the emitter; the value is reported. |
| E-02 | Current implementation would still fail the original FC metric | Stated. |
| E-03 | Warm start of the iterative IMPES solvers | Disclosed in the text, the Table 5 caption and the GPU IMPES text. |
| D-01 | eta and N(I) undefined | Defined at first use. |
| D-02 | H^(ij) index convention | Stated as the (j,i) entry of H_IJ. |
| D-O1, D-O2, E-O (sparse LU timed once) | Wording | Fixed. |
