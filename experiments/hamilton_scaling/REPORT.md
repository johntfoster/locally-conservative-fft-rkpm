# CPU/AMD GPU scaling through one million nodes

Implementation verification and performance measurement on Hamilton (Ryzen AI MAX+ 395 / Radeon 8060S, HIP/ROCm).

These are **single heterogeneous pressure solves from a zero initial guess**, at the initial saturation of the periodic displacement. They are not full IMPES trajectory runtimes. The complete stabilized enriched operator is unchanged. CPU uses one thread. Values are medians of three synchronized repetitions; setup and field transfer are excluded. Raw samples retain the observed spread. Other host/display activity was not disabled.

| Nodes | Method | CPU (s) | GPU (s) | CPU/GPU ratio | Iterations |
|---:|---|---:|---:|---:|---:|
| 4,096 | cg | 0.02287 | 0.06151 | 0.3718 | 37 |
| 4,096 | relaxation | 0.1298 | 0.2744 | 0.4729 | 230 |
| 16,384 | cg | 0.09714 | 0.08088 | 1.201 | 37 |
| 16,384 | relaxation | 0.5823 | 0.3756 | 1.55 | 231 |
| 65,536 | cg | 0.6695 | 0.1656 | 4.043 | 38 |
| 65,536 | relaxation | 4.193 | 0.7287 | 5.754 | 231 |
| 262,144 | cg | 3.475 | 0.3821 | 9.095 | 39 |
| 262,144 | relaxation | 19.07 | 2.751 | 6.931 | 231 |
| 1,000,000 | cg | 11.56 | 2.101 | 5.504 | 39 |
| 1,000,000 | relaxation | 63.37 | 9.771 | 6.485 | 231 |

True relative residual maximum: `9.959426039511771e-11` (required at most `1e-10`).
Maximum CPU/GPU pressure difference: `2.220446049250313e-15`.
Maximum independently recomputed cell-balance residual: `8.35743453608817e-12`.

The largest grid is 1000 × 1000 nodes, with two million pressure coefficients before the two mean constraints. Matching CPU/GPU iteration counts and checked final fields support the timing comparison. This is implementation evidence, not physical validation, and gives no full-trajectory speedup claim.

Full-precision tabulated values are in `comparison.csv`. The raw JSON, NPZ fields, execution log, protocol, source hashes, software lock and independent field audit are archived locally in `validation/hardware/hamilton-scaling-20260926/`. The publication supplement includes these fields for offline audit. Reproduce the report with `python experiments/hamilton_scaling/report.py`. The manuscript table is generated from these same raw artifacts.

## Full stabilized operator application

| Nodes | CPU FFT action (s) | GPU FFT action (s) | CPU/GPU ratio |
|---:|---:|---:|---:|
| 4,096 | 0.0004595 | 0.001422 | 0.3231 |
| 16,384 | 0.001964 | 0.002031 | 0.9668 |
| 65,536 | 0.01466 | 0.002921 | 5.019 |
| 262,144 | 0.0716 | 0.01042 | 6.875 |
| 1,000,000 | 0.2247 | 0.05622 | 3.997 |

## Recorded pressure-solve ranges

| Nodes | Method | CPU min–max (s) | GPU min–max (s) |
|---:|---|---:|---:|
| 4,096 | cg | 0.02237–0.02291 | 0.06019–0.0676 |
| 4,096 | relaxation | 0.1289–0.1307 | 0.2681–0.295 |
| 16,384 | cg | 0.09685–0.09824 | 0.07538–0.08366 |
| 16,384 | relaxation | 0.5672–0.5885 | 0.3417–0.4332 |
| 65,536 | cg | 0.6668–0.6783 | 0.1628–0.1695 |
| 65,536 | relaxation | 3.534–4.25 | 0.5942–0.8511 |
| 262,144 | cg | 3.417–3.591 | 0.3375–0.5048 |
| 262,144 | relaxation | 18.82–19.78 | 1.808–2.982 |
| 1,000,000 | cg | 11.42–11.66 | 1.941–2.286 |
| 1,000,000 | relaxation | 62.66–63.66 | 9.734–9.872 |
