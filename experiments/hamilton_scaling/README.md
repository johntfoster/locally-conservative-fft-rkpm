# Million-node CPU/HIP pressure scaling

This experiment uses the unchanged periodic stabilized pressure implementation
from numerical revision `1b1493a880621f83b1dac4b8dc2e7d516112ebf1` on Hamilton.
It measures one heterogeneous pressure solve at the displacement problem's
initial saturation, not a complete IMPES trajectory. It is implementation
verification and performance measurement, not physical validation.

The grid sequence is 64, 128, 256, 512, and 1000 cells per side. The final grid
has exactly 1,000,000 nodes and 2,000,000 pressure coefficients before removing
two constant modes. Every case uses FP64, the complete NSNI-stabilized operator,
both enrichment couplings and the same Fourier block preconditioner. CG and
pressure relaxation converge the same true residual to 1e-10. CPU execution
uses one thread; GPU execution uses AMD HIP on Radeon 8060S.

`run.py` records source hashes, synchronized three-repeat solve and application
timings, setup costs, iteration counts, true residuals, independently recomputed
cell balances, final fields, and CPU/GPU differences. Solves start from zero.
A preliminary small solve warms solver branches; each measured grid warms
operator and inverse transforms. Measurements are sequential, with other host
and display activity not disabled. Sparse LU is not run at these large sizes.
The independent application reference is the original unbatched CPU operator,
not a global sparse factorization. Failure artifacts and partial samples are
written without weakening tolerances.

Run using the isolated Hamilton environment documented in `docs/HAMILTON_GPU.md`:

```sh
python run.py --checkout /path/to/recorded/checkout --output /new/result/directory
```

The output directory must not exist. CPU/GPU timing comparisons use the same
host, physical problem, discretization, initial guess and convergence criterion.
The accepted paper and its archived small-grid results are not modified by this
experiment. Results and a generated comparison report will accompany the run.

The complete raw JSON and NPZ field archive is included under
`validation/hardware/hamilton-scaling-20260926/`. Original copies remain on
Hamilton. The checker validates source hashes, timings, residual gates, raw-file
hashes and CPU/GPU agreement; `python scripts/check_scaling_evidence.py` also
recomputes field differences locally. All arrays accompany the offline supplement.
An initial slow bulk transfer was stopped before this publication task; its
partial archive is retained under `.agent-runtime/gpu-scaling/`. The publication
workflow retrieves and verifies the complete fields. No numerical run was
interrupted and no raw field was removed.
