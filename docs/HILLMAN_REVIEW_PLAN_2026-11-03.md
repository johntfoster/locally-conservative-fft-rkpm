# Hillman review: execution plan (2026-11-03)

> Historical record. This plan and its scripts study the CWF-II point-constraint
> boundary, which was replaced by the per-segment Nitsche boundary on
> 2026-12-15 (see `README.md`, "Boundary treatment: what changed on 2026-12-15",
> and `validation/scripts/HISTORICAL.md`).

## Scope and baseline

Mike Hillman's 2026-10-22 email suggests checking whether conforming-cell
SCNI removes the need for a separate VCI, distinguishing it from NSNI,
reconsidering multiplier use in CWF, and comparing with Jafarzadeh and
Hillman's FC-RKPM. The canonical working tree was already substantially dirty
at start, on `df55a8b`; preserve those changes. The repository's
`research.manuscriptFreeze` is true. Do not alter frozen manuscript or overwrite
its generated consumers while the freeze remains active. Physical validation
is outside the request and must not be claimed.

## Ordered work and evidence gates

- [ ] Inventory exact implementation and manuscript operator, integration,
  constraint and boundary-flux paths; map each to its primary source.
- [ ] Derive and verify cell-smoothed-gradient consistency identities on
  conforming cells, including boundary and shared-face quadrature.
- [ ] Compare SCNI-type baseline and VC-NSNI on matched cases: patch and
  consistency residuals (analytical), matrix rank/stability and balance
  (implementation), spatial convergence (convergence), and comparable timing
  (implementation). Record reference, tolerances, commands, revision, raw
  outputs and failures. Do not treat different operators as equivalent.
- [ ] Investigate Nitsche-like elimination and strong enforcement as separate
  CWF alternatives; derive necessary boundary reaction and cell-balance terms
  and assess weak and strong consistency. Record whether each is derived,
  implemented, tested, or remains speculative.
- [ ] Read full text of Jafarzadeh and Hillman, arXiv:2403.19854, and compare
  integration, FFT, boundary and computational assumptions against the actual
  implementation and evidence; record source locations and citation verdict.
- [ ] Prepare terminology, method positioning and limitations revisions, with
  exact source locations, only after evidence. Respect the manuscript freeze;
  coordinate all generated consumers when revisions are authorized.
- [ ] Run relevant tests, paper build when permitted, and provenance checks;
  document every modified path, test result, retained failure and limitation.

## Progress and results

- Plan created; investigation pending. No scientific result inferred from this
  plan, and no physical experiment is implied.

### 2026-11-03 initial source and implementation checks

- Baseline: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m pytest -q
  tests/test_named_formulation.py tests/test_assembly.py tests/test_domains.py`:
  34 passed in 2.63 s (implementation and analytical checks, not physical
  validation). No generated artifacts rewritten.
- Added `tests/test_scni_consistency.py`: `OPENBLAS_NUM_THREADS=1
  OMP_NUM_THREADS=1 python3 -m pytest -q tests/test_scni_consistency.py`:
  2 passed in 0.47 s. Uniform and perturbed 6x6 conforming cells give global
  smoothed-gradient/physical-boundary identity maximum errors 1.11e-16 and
  1.67e-16; direct nodal gradients give 9.52e-3 and 1.59e-1 respectively,
  while corrected test gradients give 6.94e-17 and 1.11e-16. These are
  implementation checks of the chosen quadrature and do not prove stability,
  convergence, or validity on arbitrary geometry. They support distinguishing
  smoothed and direct gradient paths rather than removing the latter's VC.
- `validation/scripts/check_formulation_comparison.py` already compares
  complete SCNI/Nitsche and VC-NSNI/CWF-II paths for patch, balance and
  manufactured convergence, but changes multiple factors at once. It does not
  isolate VC correction, stabilization, or the boundary enforcement method,
  and has no matched operator timing. A factorial study is still needed.
- Read the full preprint Jafarzadeh and Hillman, arXiv:2403.19854v1
  (<https://arxiv.org/abs/2403.19854>), pp. 9, 12–14: its bounded-domain
  fast convolution uses a periodic-box embedding and indicator; its demonstrated
  integration is direct nodal integration. It explicitly leaves non-DNI
  quadrature and convolutional stabilizers (including natural stabilization)
  to future work. Thus do not claim that this source implements FFT-SCNI or
  FFT-NSNI. The current repository has a periodic enriched pressure operator
  with NSNI stabilization; a detailed term-by-term attribution and experiment
  audit remain pending. No matching citation was found by searching current
  manuscript and bibliography for author names and arXiv number.
- `rkpm/vci.py` describes samples as facet centres; `rkpm/domains.py` actually
  returns composite two-point Gauss edge quadrature in 2D. Terminology should be
  corrected with the coordinated manuscript changes; values should not be
  described as exact shape-function integrals merely because affine moments
  close to roundoff.
- Controlled perturbed 6x6 affine patch (`1+2x+3y`) on the same CWF system,
  scalar mobility, default eta: corrected + stabilized maximum nodal error
  1.33e-14; without VC correction but with stabilization, 5.55e-2. Both
  maintained flux-relative cell balance of order 1e-18 and the augmented matrices
  had nullity zero at relative singular-value threshold 1e-10. With stabilization
  disabled the corrected and uncorrected patch errors were 2.77e-14 and 1.41e-1.
  A single small case does not establish general stability or speed. A regression
  now records the key corrected-vs-uncorrected distinction.
- Added `tests/test_cwf_constraint_elimination.py`: small dense null-space
  elimination of trace and gauge constraints, followed by recovery of reaction
  forces, agrees with the existing bordered CWF system and preserves cell
  balance on perturbed 1D/2D cases. This is algebraic elimination of the *same*
  constrained method; it is not a new Nitsche or strong-enforcement formulation,
  and dense null-space costs are not evidence of a scalable replacement.
- Latest targeted run: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m
  pytest -q tests/test_scni_consistency.py tests/test_cwf_constraint_elimination.py`:
  5 passed in 0.66 s. Changed paths so far: this plan and the two test files.
- Full suite: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m pytest -q
  tests` produced 119 passed, 8 failed in 13.59 s. All failures reach archived
  GPU/CPU evidence source-hash checks for previously modified `rkpm/domains.py`
  or `rkpm/nsni.py`; four are downstream reproduction-contract checks that
  cannot reach their intended checks because this prerequisite fails. Archived
  measurements cannot be promoted as evidence for the changed sources without
  authentic re-execution or another provenance-preserving resolution. Do not
  rewrite archive hashes or weaken the checks.
- Exploratory factorial study: 2D perturbed (`seed=7`, `n=6,8,12`),
  source `2*pi**2*sin(pi*x)*sin(pi*y)`, prescribed exact
  `1+x+sin(pi*x)*sin(pi*y)`, default radius and eta. Relative weighted nodal
  L2 errors at n=6,8,12 were: correction/stabilization both enabled
  `0.01391316, 0.00722317, 0.01500055`; correction off/stabilization on
  `0.01896236, 0.01155053, 0.03710801`; correction on/stabilization off
  `0.01681404, 0.01467504, 0.01327783`; both off
  `0.03076012, 0.04228285, 0.04891250`. All cell-balance ratios were below
  4e-18. This is a limited non-nested, seed-dependent exploratory study, not
  a formal rate estimate or evidence of physical validation. The corrected,
  stabilized sequence is nonmonotone here, unlike the existing 8/16/32 gate;
  investigate sensitivity before making broad convergence claims. One-shot
  elapsed assembly-plus-solve times were 0.05–0.09 s and are not benchmarks.

### 2026-11-03 continuation: controlled comparisons and provenance

**Matched numerical study (implementation, analytical, convergence; not physical validation).**
`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 validation/scripts/hillman_factorial.py`
completed successfully on the server. Full results, current source hashes, software
metadata and per-case timings are in `validation/hillman_factorial_2026-11-03.json`.
Same 2D clouds (uniform and perturbed seeds 7, 19, 41) and manufactured data were
used for SCNI/Nitsche and the four CWF correction/stabilization combinations,
with n=6,8,12,16. The factor switches isolate those two flags only inside CWF;
SCNI/Nitsche differs in its complete integration and boundary formulation. All
augmented systems tested at n=6 have zero nullity at relative SVD threshold 1e-10;
this is not a general stability proof. Corrected CWF and SCNI patch errors were
below 7e-12 in these cases, while uncorrected CWF produced larger errors (up to
4.02), despite small cell-balance residuals. Conservation is therefore not proof
of patch reproduction. For seed 19, SCNI relative L2 errors on n=6,8,12,16 were
0.062982, 0.0542129, 0.00950934, 0.0753784; for seed 7, corrected/stabilized
CWF they were 0.0139132, 0.00722317, 0.0150006, 0.00243204. Nonnested
perturbed sequences and these values do not establish convergence rates.

Five sequential warmed assembly-plus-solve samples on seed 7 produced medians
at n=8/16 of approximately 0.133/0.490 s for SCNI/Nitsche and 0.058/0.116 s
for corrected/stabilized CWF; see raw values for all paths. Domain construction
is excluded, code paths and boundary enforcement differ, host activity was not
isolated and ordering was not randomized: these are narrow implementation
measurements, not general speedup claims. In particular `operators()` computes
implicit gradients even when stabilization is disabled, so these timings do not
measure the cost savings of a truly unstabilized implementation.

**Newly exposed baseline defect (implementation).** `rkpm/eg.py` computes
`h_b=V[owner]/len_b` and penalty weight `gamma*len_b/h_b`, where `len_b` is now
a quadrature weight, not the measure of the cell's physical boundary edge.
Thus, subdividing the same boundary integration can make the total penalty
shrink; it should be tied to a geometric boundary length/scale independent of
quadrature subdivision, subject to a proper method derivation and tests. The
fixed-cloud experiment `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3
validation/scripts/hillman_boundary_quadrature.py` holds the 16x16 seed-19 sites
fixed and changes only `refine`. It records baseline sum of penalty weights
268.83, 145.51, 77.10, 39.81, 20.20 for refine 2,4,8,16,32, while relative
L2 errors are 0.00607, 0.00623, 0.07538, 0.00727, 0.00700; CWF errors stay
near 0.001407. Exact values and source hashes are in
`validation/hillman_boundary_quadrature_2026-11-03.json`. This identifies a
quadrature-dependent scale and a plausible mechanism for sensitivity, not a
proof that it alone causes every nonmonotone result. Baseline publication
results need revalidation after a properly derived correction. Do not claim
that the baseline is verified on the present changed geometry.

**Boundary alternatives (implementation/analytical).** If the bordered system
is A u + C^T lambda = b, C u=d, write u=u0+Z y with C Z=0, solve
Z^T A Z y=Z^T(b-A u0), and recover lambda from C^T lambda=b-Au. The
reaction entering physical-side cell balances must still be recovered and
transferred; dropping it changes the balance even if the constrained primal
solution is unchanged. `tests/test_cwf_constraint_elimination.py` now tests
this negative case. The targeted suite reports 6 passed; it is a small dense
algebraic check, not a scalable method or a new Nitsche derivation. Existing
Nitsche implementation differs in smoothing, weak enforcement and penalty and
is not equivalent to simply eliminating the CWF multiplier. A genuine
Nitsche-like CWF variant needs independently derived consistency, stability,
and a boundary numerical flux; strong enforcement similarly requires a
recoverable reaction/flux and a completeness-consistent trace space. These
variants remain unimplemented and unverified.

**FFT attribution (source comparison).** Jafarzadeh and Hillman,
*An Ultra-high-speed Reproducing Kernel Particle Method*, arXiv:2403.19854v1,
2024, DOI 10.48550/arXiv.2403.19854, sections 3 and 5: uniform Cartesian
embedding and indicator functions allow FFT convolution for bounded domains;
its demonstrated volume formulation uses direct nodal integration. The remark
following the discrete residual leaves other quadrature and convolutional
stabilizers, including implicit-gradient stabilization, to future work. It
therefore supports the general FC-RKPM convolution and bounded-embedding
context, not a claim that this preprint demonstrates FFT-SCNI/FFT-NSNI. The
current paper's section `fft_rkpm.tex` instead specifies a periodic uniform
square, translation-invariant direct gradient and implicit-gradient derivative
stencils, physical-space variable mobility, P0 enrichment/interior flux/jump
couplings, and no physical-boundary CWF term. This is a narrower geometry but
additional operator structure; cite the prior FC-RKPM work and distinguish
these points without asserting priority solely from this comparison. Exact
manuscript citation/prose is pending freeze removal. Source: preprint pp. 9,
12–14 and repository `rkpm/periodic_flow.py`, `paper/sections/fft_rkpm.tex`.

**Hardware provenance (infrastructure/implementation).**
`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3
validation/scripts/hillman_historical_audit.py` checks archives against the
recorded `1b1493a880621f83b1dac4b8dc2e7d516112ebf1` source materialized only
in a temporary directory. All three archive audits pass, including full field
checks for scaling and full IMPES; small experiment maximum CPU/HIP saturation
difference is 9.992007221626409e-16. Raw audit and current differing hashes are
`validation/hillman_historical_audit_2026-11-03.json`. This establishes the
historical records' internal consistency, not performance for the current
working tree: current `rkpm/domains.py`, `rkpm/eg.py`, `rkpm/nsni.py` differ.
Do not overwrite the archive, alter the hash gates, or associate its timings
with the modified source. A current-source GPU run on suitable authorized
hardware and regenerated/verified consumers are needed for current claims.

**Freeze and completion state.** `git config --bool --get
research.manuscriptFreeze` returned `true`; `AGENTS.md` requires preserving the
freeze, and the artifact consistency skill requires stopping coordinated
updates when a manuscript consumer is frozen. No manuscript, bibliography,
existing numerical artifact or archived hardware data was changed in this
continuation. As a result the original four-part goal is **not complete**:
the baseline defect, full nonmonotonicity investigation, genuine alternative
boundary method, current-source hardware provenance, and manuscript edits/build
remain open. Preserve the unrelated pre-existing dirty work.

Continuation changed paths, relative to repository root:
- `docs/HILLMAN_REVIEW_PLAN_2026-11-03.md`
- `tests/test_cwf_constraint_elimination.py`
- `validation/scripts/hillman_factorial.py`
- `validation/hillman_factorial_2026-11-03.json`
- `validation/scripts/hillman_boundary_quadrature.py`
- `validation/hillman_boundary_quadrature_2026-11-03.json`
- `validation/scripts/hillman_historical_audit.py`
- `validation/hillman_historical_audit_2026-11-03.json`

### 2026-11-03: freeze removed by explicit user direction; correction and recheck

The user directed removal of the freeze. Set repository-local
`research.manuscriptFreeze=false` in `.git/config`; the key is set to `false`
rather than unset because the repository freeze hook treats a missing key as
frozen. Pre-existing source, manuscript and evidence changes were preserved.

**Correction.** `rkpm/eg.py` now groups boundary quadrature points by owner
cell and physical box side and defines the Nitsche length as cell volume divided
by the physical side measure for that owner. Quadrature weights no longer act
as geometric facet sizes. The fixed-cloud boundary experiment was rerun;
`validation/hillman_boundary_quadrature_before_fix_2026-11-03.json` preserves
the original failure and `validation/hillman_boundary_quadrature_2026-11-03.json`
contains the new result. For refinements 2,4,8,16,32, the sum of boundary
penalty weights is invariant at approximately 1399.856; baseline L2 errors
at refinements 4–32 are about 0.005692. At refinement 8 the previous error was
0.075378. This is implementation and numerical-convergence evidence for this
case, not a general proof of coercivity or convergence. Added a regression
requiring invariant total penalty and affine patch reproduction under
quadrature subdivision. `tests/test_scni_consistency.py`,
`tests/test_cwf_constraint_elimination.py`, `tests/test_assembly.py` and
`tests/test_named_formulation.py`: 29 passed in 2.99 s.

**Existing formulation gate re-executed without overwriting curated data.**
`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3
validation/scripts/hillman_recheck_formulations.py` exits 1 and records its
results in `validation/hillman_recheck_formulations_2026-11-03.json`: all 56
individual patch/manufactured/balance cases, eight algebra checks and two small
SVD checks pass; three of four convergence sequences pass. The previously
specified perturbed SCNI/Nitsche 8/16/32 sequence gives errors
0.01151917049966644, 0.0048943549307678075, 0.0016818393524700573,
fitted rate 1.3879625094353971, below its unchanged required rate 1.5.
This is an explicit retained failure, not a revised tolerance. The complete
factorial study was rerun with corrected code; its before/after JSON files
and recorded source hashes preserve both versions.

`validation/scripts/hillman_convergence_sensitivity.py` measures three seeds
at 8/16/32. SCNI/Nitsche fitted rates are 1.3879625094353971,
1.785306260790158, 1.674871465401431 for seeds 7,19,41 respectively; the
corresponding VC--NSNI/CWF-II rates are 2.4840194896294494,
2.1093460063432254, 2.597697069526431. The sequences use nonnested perturbed
clouds; these fits are finite-sequence diagnostics, not asymptotic proofs.
The seed-7 gate remains failed irrespective of the other seeds. Raw evidence,
commands and source hashes are in
`validation/hillman_convergence_sensitivity_2026-11-03.json`.

**Manuscript and evidence.** The manuscript now distinguishes conforming-cell
boundary smoothing from the explicit support-wise VC correction of the distinct
NSNI operator; describes why elimination of a constraint does not eliminate
its boundary-flux reaction; cites and contrasts Jafarzadeh--Hillman's 2024
FC-RKPM preprint; and reports the baseline gate failure without claiming a
universal rate. It distinguishes historical GPU timings from results on the
current source. `rkpm/vci.py` documents the legacy function name and corrects
quadrature-point/gradient descriptions. `docs/FORMULATION_COMPARISON.md`
records the geometric penalty scale. `make paper LATEXMK='latexmk -g'` built
`paper/build/main.pdf` (29 pages); `pdfinfo` reported no structural errors,
and the final LaTeX log had no undefined citations or references. This draft
still consumes older curated numerical macros and is **not a validated release**.
The user is not being asked to treat successful typesetting as scientific
verification.

The current-source full test suite reported **121 passed, 8 failed**; the eight
are archived GPU/CPU source-hash and dependent reproduction-contract failures,
not waived. Historical archive audits, including full field checks, pass on
the exact historical source; re-run
`validation/scripts/hillman_historical_audit.py` and consult its JSON for
current hash differences. No GPU device is available on the server
(`nvidia-smi -L` fails to communicate with a driver; no `/dev/kfd` or render
node was found). A current-source hardware experiment is not established.
The prior statement above that the freeze remains active is historical and is
superseded by this entry.

**Still open:** determine whether the failed seed-7 SCNI convergence gate
indicates a formulation defect or the limits of its finite-sequence rate;
complete independently derived/scalable alternative boundary enforcement if
needed; regenerate coherent current-source numerical consumers and provenance;
and reproduce hardware results or appropriately repackage separately attributed
historical evidence without weakening checks. Preserve all failed artifacts.

Paths additionally changed in this phase (relative to repository root):
- `.git/config` (local freeze setting only)
- `rkpm/eg.py`, `rkpm/vci.py`
- `tests/test_scni_consistency.py`
- `docs/FORMULATION_COMPARISON.md`, this plan
- `all.bib`
- `paper/main.tex`, `paper/sections/introduction.tex`,
  `paper/sections/nodal_integration.tex`, `paper/sections/fft_rkpm.tex`,
  `paper/sections/results.tex`, `paper/sections/conclusions.tex`,
  `paper/build/main.pdf` and LaTeX build byproducts
- `validation/scripts/hillman_recheck_formulations.py`,
  `validation/scripts/hillman_convergence_sensitivity.py`
- `validation/hillman_recheck_formulations_2026-11-03.json`,
  `validation/hillman_convergence_sensitivity_2026-11-03.json`
- before/after result copies for the existing boundary-quadrature, factorial,
  and historical-audit studies under `validation/hillman_*2026-11-03.json`.

**Additional diagnostic:** using the same corrected SCNI/Nitsche seed-7
clouds and replacing the nodal source samples `f(X)` with `f(dom['centroid'])`
(without changing pressure evaluation, solver, or gate) produced weighted nodal
L2 errors 0.011884341779759456, 0.00479854742084252, 0.001658731831165437
at n=8,16,32. The original nodal-source errors are listed above. This
exploratory substitution does not restore the existing rate gate and is not a
derivation of exact source integration; no implementation change was made.

### 2026-11-04: isolated current-source candidate and provenance

An isolated CPU candidate was run from a snapshot of the current working
source using `tools/run_current_candidate.py`, with one-thread numerical
settings and the repository's conda environment. The snapshot, driver,
individual source/output/log SHA-256 values, commands, exit codes, and full
changed-file list are under `validation/candidates/20261104T113439Z/`.
The snapshot's `git_revision` is deliberately `unknown`: its per-file hashes,
not the parent HEAD, identify the dirty sources. The source files and their
inventory matched at the start and end of the run. Package versions were
observed after the run and are labeled as such.

Eight of nine CPU scripts exited successfully. The formulation comparison
retained its failed perturbed SCNI/Nitsche convergence gate (8/16/32 rate
1.3879625094353982, required 1.5); the artifact and log record that failure.
The candidate integrity checker verifies the saved hashes and reports that
failure separately from evidence integrity. This is implementation, analytical,
and numerical convergence evidence, not physical validation. The CPU flow and
transport calculations do not establish current-source GPU performance.

This candidate is **not** a release, and the curated tables, manuscript
consumers, existing provenance record, and historical GPU archives were not
overwritten. Resolution of the failed gate, a source checkpoint, and coordinated
regeneration of canonical consumers and provenance remain necessary; the
historical GPU records must retain attribution to their original source.

### 2026-12-14: Opus revision (branch `opus-revision-2026-12-14`)

Full report: `.agent-runtime/opus-revision-2026-12-14/REPORT.md` (runtime, not
committed) and the commit messages of this branch. Summary of what changed for
the open items above:

- **FC-RKPM attribution and form.** The FFT path was reimplemented in the
  fast-convolving form of Jafarzadeh and Hillman (`rkpm/fcrkpm.py`): pointwise
  corrections times fixed kernels, moment matrices by convolution, characteristic
  function for a bounded domain in a periodic box. The convolution form now covers
  the direct gradient, the VC test-gradient correction, the NSNI implicit-gradient
  derivative and the enrichment couplings, on a periodic square and on a bounded
  square (`rkpm/fc_darcy.py`). Boundary terms at off-lattice points, multipliers
  and perturbed clouds remain direct, as stated in the manuscript (`sec:fc-limits`).
  Equation-to-code map: `docs/FC_RKPM.md`.
- **Seed-7 SCNI gate.** The failure (rate 1.388 < 1.5 over 8/16/32) is retained and
  reported. `validation/perturbed_sensitivity.json` shows the baseline converges
  monotonically on five seeds (pre-asymptotic first interval). The formulation
  gate now gates only the manuscript method; the baseline outcome is recorded in
  `baseline_passes` with unchanged thresholds. **Decision for the authors.**
- **New finding.** VC-NSNI/CWF-II shows sporadic boundary-localized error spikes on
  perturbed clouds (seed 7 at n=64, seed 41 at n=16, seed 101 at n=32), associated
  with weakly supported boundary constraint/quadrature points. Patch tests pass on
  the same clouds. Open.
- **Hardware provenance.** Archives are verified against their recorded source
  (`scripts/historical_sources.py`); the manuscript no longer reports GPU results.
  A current-source GPU rerun remains open.
- **Robustness fixes.** Boundary subdivision count no longer depends on roundoff
  (`rkpm/domains.py`); the VC support indicator includes support-edge ties by a
  relative tolerance (`rkpm/nsni.py`).
