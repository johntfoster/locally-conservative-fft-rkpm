# FFT / 2D goal completion audit

Status: **CPU manuscript accepted and delivered; broader goal blocked on GPU access**.
Current immutable candidate: `72f4fe8`, final FFT round 01, manifest
`01c21c860c3b7017a74e7a8a2cf0187600f9e991aa228214e9442616163e967c`.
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
| Whole-paper Foster engineering rewrite | Canonical main/sections; round-02 exposition review | Whole-paper rewrite, all three Foster cycles and fresh final independent review complete. |
| Three independent reviews; at least two exact ACCEPTs and all demonstrated defects resolved | `reviews/fft-round-02/`; frozen manifest and reviewer identities | All three reports return exact ACCEPT on the same manifest, with no required changes. Optional suggestions disposed in the round-02 response matrix. |
| Three Foster review/edit/build/visual-inspection cycles with invariants | `reviews/fft-foster/` | All three cycles complete with independent memos, dispositions, invariant proofs, builds and page inspections. Cycle 03 recommended no further edits; cumulative scientific invariants pass. |
| Fresh post-Foster independent acceptance | New final snapshot and three fresh reports | All three final reports return exact ACCEPT on the post-Foster manifest; no required changes. Final response matrix disposes optional notes without source changes. |
| Reproduction and provenance | Nine numerical drivers, generated outputs, canonical build, repository audits; offline supplement with Git histories | Full numerical stages passed before prose-only cycles. Final-state four audits pass; final reviewer restored 467 files and verified source/generated-data identity. All 115 canonical publication files match the 117-entry frozen snapshot. |
| Canonical editor handoff and PDF delivery | `paper/main.tex`, `paper/build/main.pdf`, final frozen digest | Canonical PDF and supplement links supplied to the user. Post-delivery hashes match the final accepted snapshot; receipt record is reviews/fft-final-01/delivery.md. Download confirmation is not observable. Author identity preserved. |
| Preserve failures, unrelated edits and scope | `validation/failed/`, `validation/exploratory/`, old read-only review snapshots, untracked workspace file | Preserved; no push, deployment or journal-acceptance claim. |

The only incomplete execution requirement is GPU verification. The repeated
Hamilton policy denial requires user-supplied permitted access. All reviewers are
terminal, the canonical publication files match the final snapshot, and delivered
artifact hashes were rechecked. Do not mark the broader goal complete.
No physical validation is required or claimed in this numerical-method study.
