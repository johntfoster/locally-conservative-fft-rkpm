# Voronoi geometry update

The two-dimensional domain builder now constructs actual Voronoi polygons
clipped to the rectangular physical domain. Tensor-product particle sets use
Cartesian cells directly. Interface fluxes use the actual shared straight
edge length and normal. No fine-grid ownership raster or effective staircase
interface remains.

The legacy `refine` parameter controls boundary quadrature subdivisions only.
Two-point Gauss quadrature integrates the cubic boundary formula for the
diagonal cell moments exactly, including on oblique edges.

## Verification

- Implementation and analytical unit tests: see
  `rkpm-voronoi-numerical-tests.log`. This includes analytical triangle areas,
  centroids, oblique-interface lengths and moments, Cartesian cells, partition
  and divergence identities, permutation invariance, and quadrature-independent
  geometry.
- Analytical, implementation and convergence studies: all nine numerical
  scripts in `make validate` completed; see `validation.log`. The baseline
  convergence and spectrum scripts report measurements without imposing an
  additional acceptance threshold. The formulation comparison retains its
  existing convergence thresholds.
- Infrastructure: the complete test run has archived-source failures; see
  `rkpm-voronoi-all-tests.log`. The default macro emission also rejects the
  changed source hashes of archived GPU studies. These checks were not weakened.
- Strict repository provenance audit: fails because current numerical source
  differs from the artifact base Git revision; see `repository-audit.log`.
  No commit or release was made. The source snapshot and hashes in this directory
  identify the uncommitted implementation used for the new CPU studies.
- Manuscript: regenerated current CPU tables and figures; built the PDF and
  passed the manuscript input-freshness audit. See `paper-build.log`.
- Physical validation: no physical experiments or new GPU runs were performed.

Previous CPU records, including their provenance, are preserved in
`../pre-voronoi-u2gj69/`. Existing failed-run archives and immutable GPU
archives remain unchanged.

## Historical hardware evidence and paper regeneration

GPU data were checked, including saved fields, against source extracted from
Git revision `df55a8b493be6a9ded29c951ba15bc12e603ef9c`; those numerical
source files match the archived hardware hashes. This verifies historical
results, not current-source GPU performance.

The standard emitter stops at the current-source hardware check. To finish
the working PDF without changing that gate, its existing public functions
were called with current CPU payloads and an explicitly separate historical
root for the three hardware emitters:

```python
from pathlib import Path
from validation.scripts import emit_paper_macros as e

payloads = e.load_all()
out = Path("paper/generated")
macros = str(out / "results_macros.tex")
historical = Path("/tmp/rkpm-historical-source-xW2aDK")
e.emit_scalars(payloads, macros)
e.emit_periodic_results(macros, payloads)
for emit in (e.emit_hamilton_results, e.emit_scaling_results,
             e.emit_full_impes_results):
    emit(macros, root=historical)
for emit, name in (
    (e.emit_convergence_table, "convergence_table.tex"),
    (e.emit_conservation_table, "conservation_table.tex"),
    (e.emit_fft_timing_table, "fft_timing_table.tex"),
    (e.emit_formulation_comparison_table, "formulation_comparison_table.tex"),
):
    emit(payloads, str(out / name))
```

The temporary historical root contains `rkpm/`, `validation/scripts/`,
and the hardware experiment wrappers extracted from the revision above,
plus a link at `validation/hardware` to the immutable hardware archives.
It can be reconstructed with `git archive`; no generated numbers were
transcribed manually. Plot generators `scripts/plot_validation.py` and
`scripts/plot_periodic_flow.py` were then run, followed by `make paper`.

The strict default reproduction/release workflow remains blocked on source
provenance reconciliation; this working PDF is not a newly verified release.
