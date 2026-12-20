# Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration

John T. Foster and Michael C. Hillman

An enriched reproducing kernel particle method (RKPM) whose pressure equations
are local fluid balances, with variationally consistent naturally stabilized
nodal integration (VC-NSNI), Nitsche's method on the total boundary pressure,
and fast-convolving (FFT) operators on uniform lattices, applied to Darcy and
two-phase flow.

## Start here

| What | Where |
| --- | --- |
| Paper (PDF) | <https://johntfoster.github.io/locally-conservative-fft-rkpm/manuscript/main.pdf>, or `paper/build/main.pdf` after `make paper`; source `paper/main.tex` and `paper/sections/*.tex` |
| Paper (HTML, with equation-to-code notes) | <https://johntfoster.github.io/locally-conservative-fft-rkpm/> |
| Code | `rkpm/` (Python, NumPy/SciPy) |
| Numerical checks | `validation/scripts/check_*.py`; recorded results in `validation/*.json` |
| Tests | `tests/` |
| Equation-to-code maps | `docs/FORMULATION_COMPARISON.md` (enriched method), `docs/FC_RKPM.md` (fast-convolving form) |

Every number in the results section is read from `validation/*.json` by
`validation/scripts/emit_paper_macros.py` into `paper/generated/`; none is typed
by hand.

### Where each part of the method lives

| Manuscript | Code |
| --- | --- |
| RK shape functions, moment matrix (Sec. 2) | `rkpm/kernel.py`, `rkpm/window.py` |
| Nodal cells, interfaces, boundary quadrature | `rkpm/domains.py`, `rkpm/cloud.py` |
| VC-NSNI test-gradient correction and stabilization (Sec. 3) | `rkpm/nsni.py` |
| Enriched system, Nitsche boundary, local penalty, cell balance (Sec. 3) | `rkpm/cwf.py` (`assemble`, `segment_penalty_constants`, `boundary_fluxes`, `balance`) |
| SCNI-Nitsche comparison baseline | `rkpm/eg.py`, `rkpm/vci.py` |
| Flux transfer and IMPES transport (Sec. 4) | `rkpm/transfer.py`, `rkpm/periodic_transport.py` |
| Fast-convolving operators (Sec. 5) | `rkpm/fcrkpm.py`; bounded solver `rkpm/fc_darcy.py`; periodic `rkpm/periodic_flow.py`, `rkpm/spectral_pressure.py`; GMRES `rkpm/krylov.py` |

`rkpm/cwf.py` keeps its historical name: it now implements the Nitsche boundary
that replaced the earlier CWF-II point constraints (see below).

## Run it

```sh
git clone --recurse-submodules https://github.com/johntfoster/locally-conservative-fft-rkpm
cd locally-conservative-fft-rkpm
conda env create -f environment.yml
conda activate locally-conservative-fft-rkpm
make test        # unit and regression tests, about one minute
make validate    # every numerical check, then the manuscript macros
make figures     # plots from the recorded results
make paper       # paper/build/main.pdf (needs LaTeX and latexmk)
```

`make reproduce` runs all of these plus provenance and repository checks.
`make validate` takes about 30 minutes on one thread of the reference host and
rewrites `validation/*.json`; the periodic pressure-scaling study is the
longest part. A single check runs on its own, for example:

```sh
python validation/scripts/check_patch_test.py
python validation/scripts/check_perturbed_sensitivity.py
python validation/scripts/check_nitsche_penalty.py
```

Each script prints its gates and exits nonzero if one fails. The Makefile pins
BLAS and OpenMP to one thread. All recorded CPU timings come from one host
(AMD Ryzen AI MAX+ 395, one thread; `validation/hardware/hamilton-cpu-20261215/`);
the GPU timings come from the same host's Radeon 8060S
(`validation/hardware/hamilton-fc-20261214/`, see `docs/HAMILTON_GPU.md`).

## Boundary treatment: what changed on 2026-12-15

The enriched method first imposed the total boundary pressure by point
constraints with Lagrange multipliers (CWF-II, no boundary penalty). On one
perturbed cloud its error rose under refinement. Diagnostics traced this to a
near-singular boundary mode: without a penalty the symmetric boundary term made
the operator indefinite on some clouds. The method now uses Nitsche's method on
the total pressure with a penalty computed per boundary segment from a local
eigenvalue estimate (`theta = 4`). With it every tested cloud converges
monotonically and the system is positive definite on all 95 perturbed clouds
tested. The superseded results are kept in
`validation/superseded/cwf2_point_constraints_2026-12-15/`, and the manuscript
reports both. Scripts named `validation/scripts/hillman_*.py` are dated studies
of the superseded code (2026-11-03 review); they record the revision they ran
against.

## Manuscript acceptance

The revision workflow, task records and review snapshots that led here are kept
in git history at the tag `archive/pre-cleanup`; `main` holds only the shared
standard content layout (`.agent/shared/LAYOUT.md`). Review means simulated independent AI peer review on a hashed immutable snapshot,
followed by prose review and fresh review after edits; it is not acceptance by
a journal. Do not infer a final release or accepted manuscript from the presence
of a build artifact.

This repository is set up as an independent paper with its own authority; the
shared workflow lives in the pinned `.agent/shared` submodule.

## License

Code: Apache-2.0. Manuscript: CC BY 4.0. See `LICENSES.md`.
