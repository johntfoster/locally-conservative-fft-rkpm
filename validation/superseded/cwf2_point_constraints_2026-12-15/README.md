# Superseded: VC-NSNI with CWF-II point constraints

These artifacts are the last recorded results of the earlier boundary
treatment: VC-NSNI volume integration with penalty-free CWF-II boundary terms,
the boundary value imposed by point constraints on the total pressure at
side-segment midpoints, and Lagrange-multiplier reactions closing the
boundary-cell balances (path key `vc_nsni_cwf2`).

They are byte-for-byte the files committed at
`290e4e9e1d982a6c5c12c71587a732a9e0b18b1d`
(`git show 290e4e9:validation/<name>`), copied here on 2026-12-15 before the
validation scripts were rerun with the replacement method.

| file | content |
| --- | --- |
| `formulation_comparison.{json,csv}` | patch, manufactured, conservation and solvability gates of the point-constraint method (all passed) |
| `perturbed_sensitivity.{json,csv}` | five seeds at n = 16, 32, 64 (measurement, no gate) |
| `fc_darcy_equivalence.{json,csv}`, `fc_darcy_convergence.{json,csv}` | bounded fast-convolving solver with the constraint Schur complement |

## Why the method was replaced

The point-constraint operator is indefinite on the constraint kernel for some
perturbed clouds. The indefinite directions sit at one or two boundary
particles and their energy is dominated by the penalty-free boundary term. In
`perturbed_sensitivity.json` this appears as the seed-7 sequence, whose
relative L2 error rises from 2.31e-4 at n = 32 to 1.64e-3 at n = 64 (maximum
nodal error 1.27e-1, 0.79 spacings from the boundary), and as the outliers of
seed 41 at n = 16 and seed 101 at n = 32. Every declared gate of
`formulation_comparison.json` passed; the defect is a robustness defect that
the single-seed gates did not detect.

The replacement keeps VC-NSNI and imposes the boundary value by symmetric
Nitsche terms on the total pressure with one penalty per boundary segment,
`gamma_s = theta C_s`, computed from a local eigenvalue problem
(`rkpm.cwf.segment_penalty_constants`, `validation/scripts/check_nitsche_penalty.py`).
Current acceptance evidence is the regenerated `validation/*.json`.

These files are a historical record. Their `numerical_source_sha256` refers to
the superseded sources and they must not be mixed with current artifacts.

## SHA-256 of the archived files

| file | sha256 |
| --- | --- |
| `fc_darcy_convergence.csv` | `484369030dfe51e939617511ae26c56f8282d3c60b446956d370401c5ebb67a3` |
| `fc_darcy_convergence.json` | `b63d231d40d76f23d566549a10bbf8ad23d463a5f64d59de268485c8793db221` |
| `fc_darcy_equivalence.csv` | `88c3d5cb3537142998388d75e2df837c8cba211eb3eca1063b85021b1a00ea06` |
| `fc_darcy_equivalence.json` | `663a3a7b8bb0c4e09fbf1c26ae1ea43083c342edc747392578d687fb62934f1f` |
| `formulation_comparison.csv` | `a8ba34226297bb554a53b2717a15018a9e0f2b5b67bb2b18246c52bdde5195f9` |
| `formulation_comparison.json` | `3492f10983c6b12cea29c61a72c8b0c21cbda78079472eb60568eb7101c5e8c1` |
| `perturbed_sensitivity.csv` | `8a3c149ee4f216826395bc017dbc8d656ef672bb70859b2a3c5349f27b506c95` |
| `perturbed_sensitivity.json` | `ee0e740141eef9f9933089c957818cca4303b2fe9fdb35dc499d3d5327265239` |
