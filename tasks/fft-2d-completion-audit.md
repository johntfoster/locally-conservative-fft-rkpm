# FFT / 2D goal completion audit

Status: **CPU manuscript accepted and delivered; Hamilton CPU/HIP measurements passed; updated manuscript review pending**.
Current immutable candidate: `72f4fe8`, final FFT round 01, manifest
`01c21c860c3b7017a74e7a8a2cf0187600f9e991aa228214e9442616163e967c`.
The chronological implementation/review checkpoint is `fft-2d-goal.md`.

| Requirement | Authoritative evidence | Current conclusion |
|---|---|---|
| Explain what enrichment adds despite the common constant redundancy | `paper/sections/enriched_formulation.tex`; indicator balance derivation; round-02 derivation/exposition reports | Supported: cell correction differences enlarge the field space; removing the common constant does not remove local balance equations. |
| Full FFT pressure action including applicable NSNI stabilization | `rkpm/periodic_flow.py`, `rkpm/spectral_pressure.py`, `rkpm/nsni.py`; `tests/test_periodic_flow.py`; `validation/periodic_flow_cpu.json` | CPU implementation verified against sparse action, implicit-field finite differences, gauges and independent flux balance. AMD HIP execution now passed the archived Hamilton comparison. |
| Substantive coupled 2D example | `rkpm/periodic_transport.py`; recorded heterogeneous periodic displacement in `validation/periodic_flow_cpu.json` | Implemented and run: evolving mobility, spatially separated wells, conservative upwind IMPES, three pressure solvers. |
| Accuracy beyond operator equality and mass balance | Manufactured pressure and coupled spatial/time refinement artifacts; analytical Buckley–Leverett artifact | Analytical and convergence evidence present. Saturation refinement uses numerical references, not experimental validation. |
| Compare serial/direct, implicit FFT and relaxation at matched accuracy | Three-repeat CPU artifact, generated Table 7/Figure 3, same residual tolerance and transport updates | CPU comparisons verified. Setup, solve and stepping measurements retained; stepping interval exclusions disclosed. No universal speedup claim. |
| Explicit versus implicit investigation consistent with user steering | `paper/sections/fft_rkpm.tex`, `transport.tex`; steering recorded in `fft-2d-goal.md` | Relaxation is explicitly distinguished from physical pressure evolution; user prioritized comparing FFT implicit pressure and relaxation within IMPES. A compressible surrogate was not introduced. |
| Hamilton GPU verification | `validation/hardware/hamilton-20260926/results/comparison-01/` | Same-host warmed CPU/HIP measurements passed on Radeon 8060S; fresh manuscript review is pending. |
| Whole-paper Foster engineering rewrite | Canonical main/sections; round-02 exposition review | Whole-paper rewrite, all three Foster cycles and fresh final independent review complete. |
| Three independent reviews; at least two exact ACCEPTs and all demonstrated defects resolved | `reviews/fft-round-02/`; frozen manifest and reviewer identities | All three reports return exact ACCEPT on the same manifest, with no required changes. Optional suggestions disposed in the round-02 response matrix. |
| Three Foster review/edit/build/visual-inspection cycles with invariants | `reviews/fft-foster/` | All three cycles complete with independent memos, dispositions, invariant proofs, builds and page inspections. Cycle 03 recommended no further edits; cumulative scientific invariants pass. |
| Fresh post-Foster independent acceptance | New final snapshot and three fresh reports | All three final reports return exact ACCEPT on the post-Foster manifest; no required changes. Final response matrix disposes optional notes without source changes. |
| Reproduction and provenance | Nine numerical drivers, generated outputs, canonical build, repository audits; offline supplement with Git histories | Full numerical stages passed before prose-only cycles. Final-state four audits pass; final reviewer restored 467 files and verified source/generated-data identity. All 115 canonical publication files match the 117-entry frozen snapshot. |
| Canonical editor handoff and PDF delivery | `paper/main.tex`, `paper/build/main.pdf`, final frozen digest | Canonical PDF and supplement links supplied to the user. Post-delivery hashes match the final accepted snapshot; receipt record is reviews/fft-final-01/delivery.md. Download confirmation is not observable. Author identity preserved. |
| Preserve failures, unrelated edits and scope | `validation/failed/`, `validation/exploratory/`, old read-only review snapshots, untracked workspace file | Preserved; no push, deployment or journal-acceptance claim. |

The GPU execution requirement is now satisfied. The table above preserves the
completed CPU acceptance history; its votes do not apply to the changed GPU
manuscript. Fresh review and updated delivery remain before goal completion.
No physical validation is required or claimed in this numerical-method study.

## Completed Hamilton experiment, 2026-09-26

The user completed authentication and compute-device access. The isolated ROCm
environment ran the unchanged numerical revision on Radeon 8060S. All warmups
and three-repetition grid comparisons completed. Raw results, failures and
setup logs are archived; `scripts/check_hamilton_evidence.py` checks source
hashes, matched fields, residuals and medians. The new generated manuscript
table reports both CPU sparse batches, CPU FFT and GPU FFT. The initial
publication regression run found four fixture failures after hardware evidence
became required; fixtures now include that evidence, and all 51 focused tests
pass, including corruption rejection. The original failure log is preserved.
The paper builds without unresolved references or overfull boxes. Page 20
was visually inspected. Fresh immutable review and updated delivery remain.
