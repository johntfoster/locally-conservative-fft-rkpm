# Independent simulated peer review — numerical evidence and reproduction

Snapshot: `full-impes-01`, publication candidate `6ac1cb0f553920b8fcb4ab0a2d71db312811be87`.
Declared and independently computed SHA-256 of `SNAPSHOT.sha256`:
`a120e5e163da9bfa2beb1a936827cad73ca50f3de1f1109b4e006568ed04a463`.

I read `REVIEW_SCOPE.md`, reviewed the complete manuscript source and its numerical claims, inspected the compiled PDF text and rendered pages 22–23, and independently examined the experiment, solver, audit, and generation paths. No prior review reports, other reviewers' findings, or acceptance counts were consulted. This is simulated AI peer review, not journal acceptance.

## Integrity and executed checks

- Before review: the manifest digest matched the declared digest, and `sha256sum -c SNAPSHOT.sha256` verified **all 260 listed files**, including the supplement. After review: the same digest and **260/260** file checks passed again. The immutable snapshot was not edited.
- Independently extracted `supplement.tar` and ran its `restore.py` into `/tmp/full-impes-evidence-review/restored`. Restoration used the included bundles, restored the candidate and workflow revision `74309a56c009d65aa83f7729e6775fb8fea340ce`, and verified all **662 payload files** without a repository server. This establishes infrastructure reproduction and delivered identity.
- In that restored checkout, `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m pytest -q tests` completed: **110 passed in 22.34 s**. The suite includes independent sparse/FFT action and solve comparisons, evolving-mobility transport, named-formulation tests, and intentional corruption cases for the evidence and publication gates. These are implementation checks.
- Ran both `scripts/check_full_impes_evidence.py` and `scripts/check_scaling_evidence.py` with their raw-field verification enabled through their command-line entry points: both passed. These checks read the raw arrays and verify source/archive hashes, recorded cases, tolerance gates, and field differences.
- Before regenerating numerical evidence, reran `validation/scripts/emit_paper_macros.py`: all 162 base macros and generated table files were identical to the restored tracked inputs. The appended hardware macros/table rows also remained unchanged. This establishes generated-claim agreement with the frozen artifacts.
- Independently read all four million-node NPZ datasets and trajectory records with a separate NumPy calculation. Reconstructed the permeability and periodic Gaussian source from the stated problem, checked agreement with the archived arrays, recomputed pressure/saturation differences, summed all time increments and iterations, and checked the maximum per-step inventory errors. Every trajectory has **1073** steps and reaches **0.02**. The final water inventories agree near **0.029708612078604** and the saved pressures have negligible mean.
- Ran the full `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 make reproduce` in the restored scratch checkout. It completed successfully, including all numerical drivers, figures, LaTeX build, provenance generation, and `audit_artifacts`, `audit_generated`, `audit_manuscript`, and `audit_provenance`. This executed the implementation, analytical, and convergence checks on this review host; no physical validation was performed or inferred. Local environment: Python 3.10.12, NumPy 2.2.6, SciPy 1.15.3. The log is `/tmp/full-impes-evidence-review/reproduce.log`.

The fresh CPU run also retained the expected matched-solution ordering at 48 cells per side: median stepping times were 78.88932159682736 s for sparse LU, 2.711926044896245 s for FFT–CG, and 14.226007228018716 s for relaxation. All took 55 transport steps; the FFT saturation discrepancies from sparse LU were below 1.5e-11. These new host timings are verification observations, not replacements for the frozen paper's timing data.

## Required findings

None. I found no demonstrated correctness, evidence-fidelity, or reproduction defect requiring revision.

## Comments and assessment

**E1 — Supported result: full trajectory timing and agreement.** Locations: `paper/sections/results.tex:536–603`; `rkpm/periodic_transport.py:58–110`; `experiments/hamilton_full_impes/run.py`; `validation/scripts/emit_paper_macros.py:441–476`.

The new comparison measures complete IMPES stepping, with mobility updated at every step and the previous coefficient vector reused as the pressure initial guess. Both pressure algorithms converge the same implicit equations. Inspection of the timing boundaries confirms that pressure solves, conservative fluxes, saturation updates, synchronization, diagnostic reductions, and progress logging are included; setup and final reconstruction/host transfer are excluded. Pressure time is a subset of stepping time. The final pressure/saturation temporal offset is accurately disclosed.

My independent arithmetic gives CPU/GPU stepping-time ratios **5.205922522660078** for CG and **5.645218407293657** for relaxation. The maximum final saturation difference is **1.7749432479341465e-10**, and the maximum pressure difference is **5.383390955238099e-11**, relative to CPU CG. The archived maximum true pressure residual is **9.999644768863816e-11**, maximum cell-balance residual **3.155331096506792e-14**, and maximum inventory discrepancy **1.5265566588595902e-15**. These agree with the generated inputs and rendered claims. CG accumulates 23314 iterations on each device; relaxation accumulates 121986 on CPU and 121985 on HIP. Table 10 correctly preserves that difference.

The paper separates these single trajectories from the three-repeat initial-state pressure study and the repeated small-grid full-IMPES study. It labels the runtime evidence as implementation/performance evidence, identifies AMD HIP rather than NVIDIA CUDA, and does not claim measured timing variability, universal device speedup, or physical validation. These qualifications are appropriate.

**E2 — Optional future audit enhancement; no current revision required.** Locations: `rkpm/periodic_transport.py:75–98`; `scripts/check_full_impes_evidence.py:61–98`; `paper/sections/results.tex:583–591`.

The saved histories retain every timestep, iteration count, saturation range, and inventory error, but pressure residual and cell balance are retained as trajectory maxima rather than as per-step histories. The saved final pressure is reconstructed total pressure, not both coefficient fields; the final saturation follows the final pressure solve. Consequently, an independent reader can reproduce field agreement and history arithmetic from this archive, but cannot reconstruct every pressure residual or independently recompute its maximum without replaying the trajectory. The source explicitly computes the true residual, balance, and maxima, and the successful independent operator/solver and reproduction checks support the current aggregate claims. For a future hardware study, retaining the two scalar diagnostics per step, and optionally the final coefficients and pre-update saturation, would make those further checks possible without another expensive trajectory. This is an observability improvement, not evidence that the reported maxima are incorrect.

## Limits

I did not rerun the optional million-node Hamilton CPU/HIP experiments or independently certify the historical wall-clock measurements. Hash identity establishes the archive's consistency, not an external attestation of when hardware ran. The scope-limited single-run claims are supported by their source, records, and comparisons. I did not perform an external full-text citation audit or claim a new mathematical stability/convergence theorem. The manufactured-solution, Buckley–Leverett, and coupled numerical-refinement evidence are appropriately distinguished from algebraic conservation and from physical validation. The full fresh reproduction and all post-review integrity checks passed.

ACCEPT
