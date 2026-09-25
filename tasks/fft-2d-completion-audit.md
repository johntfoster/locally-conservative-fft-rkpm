# FFT / 2D goal completion audit

Status: **incomplete**. This is a requirement map, not a completion declaration.
Current immutable candidate: `2b31bda`, FFT round 02, manifest
`aa15c6c9058bf9039a3f0bf63d3f491e82f26fb2652c268068af0fa351d6855f`.
The chronological implementation/review checkpoint is `fft-2d-goal.md`.

| Requirement | Authoritative evidence | Current conclusion |
|---|---|---|
| Explain what enrichment adds despite the common constant redundancy | `paper/sections/enriched_formulation.tex`; indicator balance derivation; round-02 derivation/exposition reports | Supported: cell correction differences enlarge the field space; removing the common constant does not remove local balance equations. |
| Full FFT pressure action including applicable NSNI stabilization | `rkpm/periodic_flow.py`, `rkpm/spectral_pressure.py`, `rkpm/nsni.py`; `tests/test_periodic_flow.py`; `validation/periodic_flow_cpu.json` | CPU implementation verified against sparse action, implicit-field finite differences, gauges and independent flux balance. GPU execution remains unverified. |
| Substantive coupled 2D example | `rkpm/periodic_transport.py`; recorded heterogeneous periodic displacement in `validation/periodic_flow_cpu.json` | Implemented and run: evolving mobility, spatially separated wells, conservative upwind IMPES, three pressure solvers. |
| Accuracy beyond operator equality and mass balance | Manufactured pressure and coupled spatial/time refinement artifacts; analytical Buckley–Leverett artifact | Analytical and convergence evidence present. Saturation refinement uses numerical references, not experimental validation. |
| Compare serial/direct, implicit FFT and relaxation at matched accuracy | Three-repeat CPU artifact, generated Table 7/Figure 3, same residual tolerance and transport updates | CPU comparisons verified. Setup, solve and stepping measurements retained; stepping interval exclusions disclosed. No universal speedup claim. |
| Explicit versus implicit investigation consistent with user steering | `paper/sections/fft_rkpm.tex`, `transport.tex`; steering recorded in `fft-2d-goal.md` | Relaxation is explicitly distinguished from physical pressure evolution; user prioritized comparing FFT implicit pressure and relaxation within IMPES. A compressible surrogate was not introduced. |
| Hamilton GPU verification | Optional CuPy backend; pending permitted SSH account/alias | Incomplete. Hamilton reachable but Tailscale SSH rejects `jfoster`. Do not infer execution or speed from CPU results. |
| Whole-paper Foster engineering rewrite | Canonical main/sections; round-02 exposition review | Major rewrite completed and independently assessed. Required three subsequent Foster cycles still pending. |
| Three independent reviews; at least two exact ACCEPTs and all demonstrated defects resolved | `reviews/fft-round-02/`; frozen manifest and reviewer identities | All three reports return exact ACCEPT on the same manifest, with no required changes. Optional suggestions disposed in the round-02 response matrix. |
| Three Foster review/edit/build/visual-inspection cycles with invariants | To be created under `reviews/fft-foster/` | All three cycles complete with independent memos, dispositions, invariant proofs, builds and page inspections. Cycle 03 recommended no further edits; cumulative scientific invariants pass. |
| Fresh post-Foster independent acceptance | New final snapshot and three fresh reports | Pending; acceptance cannot be carried across changed prose. |
| Reproduction and provenance | Nine numerical drivers, generated outputs, canonical build, repository audits; offline supplement with Git histories | Candidate stages passed. Round-02 evidence reviewer independently restored supplement and reran tests/refinement. Final-state verification still required after edits. |
| Canonical editor handoff and PDF delivery | `paper/main.tex`, `paper/build/main.pdf`, final frozen digest | Working in canonical checkout; author identity preserved. Final reviewed PDF delivery pending. |
| Preserve failures, unrelated edits and scope | `validation/failed/`, `validation/exploratory/`, old read-only review snapshots, untracked workspace file | Preserved; no push, deployment or journal-acceptance claim. |

Before marking complete, replace every pending entry with current-source evidence,
confirm no writer is active, and compare the delivered PDF with the final manifest.
No physical validation is required or claimed in this numerical-method study.
