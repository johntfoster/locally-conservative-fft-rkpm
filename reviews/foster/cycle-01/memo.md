# Foster cycle 01 — diagnostic definitions and evidence wording

Completed sequentially before cycle 02. Applicable skills: Foster Engineering Reviewer, Foster Technical Prose, Manuscript Narrative Review, Manuscript Acceptance Cycle. No separate local author profile found; the pinned Foster profile governs.

## Review and dispositions
- Required round-03 X1, results periodic-operator paragraph: the denominator and aggregation domain were implicit. Added plain-language maximum absolute difference/direct-output normalization and scope over smooth/random fields, interval/planar lattices and derivative directions. Existing numerical measure unchanged.
- Required X1, nodal-integration paragraph after eq:cwf-quotient: added verbal definition of the original unequilibrated bordered-system maximum residual scaled by the larger of unity and maximum absolute right-hand side, and absolute maximum total-trace mismatch. Checked against rkpm/cwf.py diagnostics; no new method or scientific claim.
- Required X2, reproduction appendix artifact paragraph: limited automatic insertion to reported experimental quantities; distinguished missing-field emitter failure from source freshness/generated-output/provenance checks in the full pipeline. LaTeX compilation alone is not freshness proof.
- Optional title replacement and schematic deferred: these are not necessary reporting fixes and introduce scope/layout/asset changes beyond this strict prose pass.

## Proof and validation
Commands: review_scan.py on results; check.py cycle-01 before/after; make paper; pdftotext; pdftoppm pages 8,12,13,19; actual view_image inspection of all four PNGs.
All protected per-file command counts, literal-digit multisets, exact displayed and inline mathematics, label/reference/citation strings match. All 59 scientific-file hashes match. Build succeeded. Rendered definitions and appendix are legible; existing floats split the FFT paragraph across pages 12/13 but no content clips or overlaps. No numerical generators or provenance changes performed.
Artifacts: before.json, after.json, invariant-proof.txt, before/, triage.txt, build.log, paper.txt, page-08.png, page-12.png, page-13.png, page-19.png.
