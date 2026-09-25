# Response matrix — FFT round 01

Snapshot ID: `71c847065f32d457bf875cd3616fcb912041fab64c296191a57d8f5a557824d8`.
All three reports received and preserved unchanged: derivation ACCEPT,
exposition MINOR REVISION, evidence MINOR REVISION. This is simulated AI review.
No acceptance carries to the revised candidate.

| Comment | Disposition and evidence | Change / verification |
|---|---|---|
| E1, required | Accepted. The refinement implementation records common spatial step cap and fixed temporal grid; pressure driver specifies the manufactured solution and RMS error. | Results now give pressure/source/unit mobility/grid sequence, unnormalized error definitions, common spatial time cap, fixed temporal grid, and evaluation time. Numerical controls are emitted from existing JSON. Regenerate macros and build. |
| E2, required | Accepted. Default logarithmic ticks crowd the two-panel timing figure. | Plot generator uses only recorded control-volume counts and suppresses minor x ticks. Regenerate figures and inspect at manuscript scale. |
| N1, required | Accepted. IMPES pressure is solved at the beginning of the last step; saturation is returned after its update. | Corrected prose, caption, and panel titles. No extra pressure solve and no change to timed numerical work. |
| E3 / N3, optional | Accepted. Runtime excludes setup and final field reconstruction. | Table and prose state the interval explicitly; plot title identifies time stepping. Existing setup samples remain in the artifact. |
| E4, optional | Accepted. Expand acronyms at first introduction. | Expanded consistent weak form II and stabilized conforming nodal integration. |
| D1, optional | Deferred. Reviewer confirms quotient-space SPD and damping bound; no demonstrated defect or unsupported claim requires a longer proof. | Existing operator equations, nullspace tests and true-residual checks remain authoritative. Further algebra would work against the requested engineering emphasis. |
| D2, optional | Deferred. Variable-mobility manufactured convergence is useful additional coverage, but current constant-mobility analytical and variable-mobility implementation/coupled convergence claims are explicitly distinguished. | Do not copy reviewer exploratory numbers into manuscript. No additional scientific claim made. |
| N2 / N5 | No change requested; full operator and provenance independently verified. | Preserve recorded numerical evidence and immutable snapshot. |
| N4, optional | Deferred. Additional diagnostics for the two numerical reference runs would improve future audit detail; current source fixes their controls, and no failed reference or unsupported convergence claim was found. | Results now expose the controls and norms. Do not fabricate absent diagnostics or overwrite recorded results. |

Scientific solver and validation-driver sources are unchanged. Presentation-only
corrections require regenerated macros/figures, affected tests, PDF build, visual
inspection and provenance audits, not new timing samples. Verification outcomes
are recorded in the durable task checkpoint after completion.
