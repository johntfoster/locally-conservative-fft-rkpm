# Same-host CPU and AMD GPU comparison

> **Status (2026-12-14).** The periodic operator is now evaluated in the fast-convolving
> form of Jafarzadeh and Hillman (see `docs/FC_RKPM.md`); the direct reference sums over
> periodic image particles. Statements below about the collapsed-stencil FFT
> implementation and its CPU/HIP measurements refer to revision `1b1493a` and are
> historical; they are not reported for the current implementation.

This optional experiment extends the default CPU reproduction with actual HIP
execution on Hamilton, an AMD Ryzen AI MAX+ 395 host with Radeon 8060S integrated
graphics (gfx1151). It is implementation verification and a timing measurement,
not physical validation. It does not establish an NVIDIA CUDA result.

The authoritative archive is `validation/hardware/hamilton-20260926/`.
`results/comparison-01/` contains unmodified driver JSON/CSV, the warmup protocol,
completion flag, hardware/software metadata, and dependency lock. The exact
wrapper is `run_comparison.py`; its digest is recorded in `protocol.json`.
`cpu-inventory.json` records the host CPU. The setup logs retain the initial
missing-library and missing-header failures and their successful retries.
The short smoke run is retained separately and is not used for timing claims.

## Recorded experiment

The numerical checkout was detached at
`1b1493a880621f83b1dac4b8dc2e7d516112ebf1`. The driver and all its recorded
scientific source hashes match the main CPU study. No solver code was changed
to obtain device execution. Python 3.12.14, NumPy 2.5.3, SciPy 1.18.1,
CuPy ROCm 14.2.0, and the ROCm 7.14.0 SDK were installed in an isolated user
virtual environment. `hardware-environment.json` records the actual HIP runtime
and device properties; CuPy retains CUDA names in some API/configuration fields.

For grids 12, 24, and 48 cells per side, both iterative solvers were warmed on
CPU and GPU with a displacement to time 0.002. Sequential CPU and HIP batches
then ran three repetitions of each sparse LU, FFT--CG, and FFT-relaxation
calculation to time 0.02. BLAS/OpenMP thread environment variables were fixed
at one. No other host services or display activity were stopped. Runs were not
randomized or interleaved; the evidence is a limited same-host comparison.

Time stepping includes pressure and saturation work, device scalar checks and
synchronization. Initial setup and final field reconstruction are excluded
from these runtimes and setup samples are recorded separately. The GPU path
retains field arrays on the device. The sparse reference runs on CPU in both
batches. The manuscript preserves both sparse batch medians as a range rather
than selecting the more favorable denominator. Full samples, pressure times,
setup samples, errors, histories, and final fields remain available in JSON.

CPU FFT--CG is faster than GPU FFT--CG on every tested grid. GPU CG and
relaxation both beat sparse LU on the largest grid. Relaxation is slower than
CG on both devices. A single GPU operator action is slower than the CPU sparse
stencil action in all recorded cases. These results establish neither a GPU
advantage over CPU FFT nor a universal grid-size crossover.

## Audit without a GPU

Run from the repository root:

```sh
python3 scripts/check_hamilton_evidence.py
python3 validation/scripts/emit_paper_macros.py
make paper
make provenance validate-repository
```

The audit checks source hashes, protocol identity, actual HIP metadata,
completion flags, residual/conservation gates, median calculations, and
matched CPU/GPU final fields and iteration counts. Macro generation fails
if this archived evidence is missing, stale, or fails these checks. The
archive is included in publication provenance and the reproduction supplement.
Default `make reproduce` audits these recorded hardware results; it does not
claim to rerun a GPU measurement on a CPU-only machine.

## Repeat on compatible AMD hardware

Create a new isolated experiment directory with an environment variable
`RKPM_GPU_ROOT`. Place a checkout of the recorded numerical revision in its
`checkout` subdirectory. Do not run in the canonical checkout: the driver
writes `validation/periodic_flow_cpu.*` and `periodic_flow_cuda.*`.
Use a Python 3.12 virtual environment and the archived dependency lock as the
version specification. The AMD SDK packages come from the official index
<https://repo.amd.com/rocm/whl-multi-arch/>; install
`rocm[devel,libraries,device-gfx1151]==7.14.0` and initialize it with
`python -m rocm_sdk init`. CuPy is the `cupy-rocm-7-0==14.2.0` distribution.
The archived `env.sh` shows the SDK library and PATH settings; replace its
experiment root with the new directory. The account needs compute and render
device access. Do not overwrite another experiment or alter system services.

Capture the new hardware/software metadata and freeze the environment into
`hardware-environment.json` and `requirements-lock.txt` at that experiment
root. Copy the archived wrapper there and execute it with the isolated Python.
It asserts HIP execution, performs warmups, then calls the unchanged numerical
driver. It refuses an existing `results/comparison-01` directory and preserves
exceptions in a failed result. A new run needs new provenance and review; it
must not silently replace this archive or its timing claims.

## Large-grid pressure scaling

The separate study in `experiments/hamilton_scaling/` uses the same recorded
scientific source and hardware, with 64, 128, 256, 512 and 1000 nodes per side.
It measures individual pressure solves at initial saturation 0.05, from zero
initial guesses, at the same true residual tolerance. It does not execute the
full displacement at these sizes. CPU execution uses one thread. All raw fields
and timing samples are in `validation/hardware/hamilton-scaling-20260926/` and
the offline supplement.

Run `python scripts/check_scaling_evidence.py` for source/hash/field checks and
`python experiments/hamilton_scaling/report.py` to regenerate the standalone
table and plots. The manuscript emitter reads the same validated JSON. Default
reproduction regenerates plots and audits archived hardware data; a fresh GPU
run requires the isolated environment and `experiments/hamilton_scaling/run.py`.
The large-grid GPU benefit applies to the measured pressure problems, while the
small-grid coupled study retains its independently measured CPU advantage.

## Complete million-node IMPES trajectories

`experiments/hamilton_full_impes/REPORT.md` reports the complete 1000 by 1000
periodic displacement to time 0.02. All four combinations (CPU/GPU, FFT–CG/FFT
relaxation) completed 1073 transport steps with evolving mobility. The user
requested one measured trajectory per combination. Cases ran sequentially on
the same host, with one CPU thread, the unchanged stabilized operator and
pressure tolerance, and a separate one-step warmup for each case. Relaxation
is an iterative solver of the implicit pressure equation within IMPES.

Raw histories, final fields, protocol, environment records and the compressed
run log are archived in `validation/hardware/hamilton-full-impes-20260928/`.
The interrupted September 26 attempt is preserved in its `interrupted-20260926/`
subdirectory. It supplies no completed trajectory timing. The September 28
batch restarted the complete protocol using the same wrapper and solver source.
The CG artifacts were retrieved while GPU relaxation ran, and GPU relaxation
artifacts were retrieved while CPU relaxation ran; these read-only transfers
are disclosed in the archived field-audit records. Display and other host
activity remained enabled. Single-run ratios do not estimate timing variability.

Run `python scripts/check_full_impes_evidence.py` to audit hashes, source,
parameters, all step histories and final fields. Run
`python experiments/hamilton_full_impes/report.py` to regenerate the report,
CSV and figure. Default reproduction audits the archive without requiring a
GPU or repeating the long hardware experiment. The experiment README gives
optional re-execution instructions and the exact timing scope.

The measured interval includes pressure solves, flux evaluation, explicit
transport, conservation diagnostics, synchronization and progress logging.
Setup and final reconstruction/transfer are excluded. The saved pressure is
used in the last IMPES update; the saved saturation is after that update.
Agreement across implementations is not a new convergence or physical
validation result.

## CPU validation suite on Hamilton

Every reported timing comes from Hamilton. The CPU studies (operator timing,
bounded Darcy, periodic IMPES, pressure scaling) are produced by running the
whole `make validate` suite there with one thread, through
`experiments/hamilton_cpu/run.sh`; `experiments/hamilton_cpu/remote.sh` copies
the working tree to Hamilton, starts the run detached, and pulls back
`validation/*.json|csv` plus the archive `validation/hardware/hamilton-cpu-<date>/`
(host record `environment.json`, `run.log`, `SHA256SUMS`). Figures, macros,
the manuscript and the site are then regenerated locally from those artifacts.
