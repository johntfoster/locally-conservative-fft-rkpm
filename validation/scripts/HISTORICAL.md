# Historical review scripts

`hillman_boundary_quadrature.py`, `hillman_convergence_sensitivity.py`,
`hillman_factorial.py` and `hillman_recheck_formulations.py` reproduce the
2026-11-03 review study of the earlier CWF-II point-constraint boundary
(code at commit `df55a8b`). They are kept byte-identical so that the hashes
recorded in their `validation/hillman_*_2026-11-03.json` outputs still match.
They call boundary routines that were removed when CWF-II was replaced by the
per-segment Nitsche boundary on 2026-12-15, so they do not run against the
current code; check out `df55a8b` to rerun them. They are not part of
`make validate`.
