# Million-node full IMPES comparison

This optional hardware experiment runs the complete periodic two-phase
water-displacement problem on a 1000 by 1000 grid to physical time 0.02.
It uses the unchanged `rkpm.periodic_transport.displacement` implementation.
The pressure operator includes the stabilization terms; total mobility evolves
with saturation and the previous pressure solution initializes the next solve.
FFT–CG and damped pressure relaxation are both pressure solvers within IMPES.

The user requested one measured run per CPU/GPU and pressure-solver combination.
The runs execute sequentially on Hamilton, using one CPU thread and the AMD
Radeon 8060S HIP runtime. The legacy `cuda` device name denotes HIP here.
Each combination first executes a separate one-step warmup. The measured
interval includes every pressure solve, flux calculation, explicit saturation
update, conservation check, and per-step diagnostic synchronization. Setup and
final pressure reconstruction/host transfer are recorded outside that interval.
Progress logging every ten pressure solves adds a small included overhead.
The final saved pressure is the pressure used in the last IMPES update; the
saved saturation is the saturation after that update.

The four runs use the same final time, CFL restriction, material properties,
pressure tolerance, and initial state. Single-run time ratios do not estimate
run-to-run variability. These are implementation/performance checks of one
benchmark and device, not new convergence or physical-validation evidence.

## Remote execution

Use the existing isolated Hamilton environment described in
`docs/HAMILTON_GPU.md`. With that environment sourced, run:

```sh
python experiments/hamilton_full_impes/run.py \
  --checkout /path/to/unchanged/numerical/checkout \
  --output /path/to/new/output-directory
```

The output directory must not already exist. Preserve failures and partial
results. `progress.json` is an atomic live checkpoint; `completed-cases.json`
records finished trajectories. `summary.json` is written only after all four
trajectories and final-field comparisons pass. The protocol records source
and wrapper hashes, software, timing scope, run order, and thread settings.
