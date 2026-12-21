# Paper authority

This independent paper repository owns its scientific authority. It is not a
monorepo: the manuscript, the implementation, the validation evidence, and the
provenance records live here and nowhere else.

## Scope

The repository develops a locally conservative, nodally integrated reproducing
kernel particle method with FFT-accelerated operators for Darcy and two-phase
flow. `VISION.md` states the scientific claim; `paper/main.tex` is the
manuscript root; `research-project.yml` is the project manifest.

## Authority

- Scientific and editorial authority: this file, `VISION.md`, and
  `paper/main.tex`.
- The pinned shared workflow lives in `.agent/shared`
  (`research-agent-workflows`). Advance the pin only through an explicit,
  tested commit in this repository.
- Routed skills and repository checks: `agent-profile.json`.
- Manuscript freeze state: `research.manuscriptFreeze` in the project
  manifest.

## Reproduction contract

- `make reproduce` runs the full chain: numerical checks, figures, manuscript
  build, provenance, and repository validation.
- `make validate` runs the numerical validation scripts and emits the
  machine-readable artifacts under `validation/`.
- `make paper` builds `paper/build/main.pdf`.
- Every number in `paper/sections/results.tex` comes from
  `paper/generated/results_macros.tex`, which is emitted by
  `validation/scripts/emit_paper_macros.py` from the JSON artifacts in
  `validation/`. Do not hand-edit generated files; rerun the generator.

## Rules

- Never fabricate, transcribe by hand, or round a reported number away from the
  recorded artifact.
- Preserve failed validation results alongside passing ones.
- Fix demonstrated correctness or reproducibility defects even when a reviewer
  already accepted.
- Do not weaken a tolerance or a required test to obtain a pass.
- Report the verification category of every claim: infrastructure,
  implementation, analytical, convergence, or physical validation.
- Manuscript edits are explicit tasks. Preserve the manuscript freeze and
  unrelated work.
- Keep paper-specific skills local and distinctly named.

## Environment

### Editor handoff

- Work from the repository root through OpenCode; edit `paper/main.tex`,
  never a generated file under `paper/build/`.
- Build with `make paper` (latexmk); see the shared `latex-build` skill for
  continuous builds (`latexmk -pvc`) and the HTML preview in `preprint-preview`.
- A manuscript delivered from an isolated worktree must be reconciled into the
  user's canonical checkout before declaring the editor handoff complete.
  Preserve local edits, especially author names and affiliations.
- Keep immutable review snapshots unchanged. Reviews, task records and
  uncited runs are not tracked on `main` (shared `LAYOUT.md`); those made
  before the cleanup are in history at the tag `archive/pre-cleanup`, later
  ones belong under `.agent-runtime/`. Title/author edits made after
  acceptance belong to the working manuscript, not the original frozen PDF.

- Python 3.10+ with NumPy and SciPy; see `environment.yml`.
- LaTeX via `latexmk`; see the `Makefile`.
- Default reproduction requires no GPU. Archived same-host CPU/HIP comparisons
  on AMD Radeon 8060S are implementation evidence; see docs/HAMILTON_GPU.md.
  GPU re-execution is an optional hardware experiment. Do not call the legacy
  `--device cuda` option an NVIDIA measurement when the runtime is HIP.

<!-- shared-research-workflow:start -->
## Shared research workflow

Read this repository's `AGENTS.md` and `.agent/shared/AGENTS.shared.md`.
Local scientific scope, source authority, author decisions and acceptance rules
remain controlling. Shared skills are canonical in `.agent/shared/skills/`;
project-specific skills remain in `agent_local/skills/`. OpenCode loads both in
place through `opencode.json`; no copies are made.
Route substantive work with `python3 .agent/shared/tools/agentctl route "<task>"`.
Use the four conditional collaboration checkpoints in `AGENTS.shared.md` when
resuming, applying author corrections, diagnosing numerics or repeating reviews.
After cloning and initializing the pinned submodule, run
`python3 .agent/shared/tools/sync_agent_workflows.py`; use `--check` to audit.
Installation does not authorize manuscript edits, simulations or publication.
<!-- shared-research-workflow:end -->

## Compute: use Slurm

All heavy research compute goes through Slurm; read `~/projects/research/COMPUTE.md` in full
before running anything. Heavy means more than 2 cores, more than ~2 GB, or longer than ~5 min
(MOOSE runs, sweeps, convergence studies, MPI, large Python, `make -j` builds). Submit it with
`sbatch` or `srun` and always give `-J`, `-c`/`-n`, `--mem` (past `sacct` MaxRSS + 25%), `-t` and
`-o` (with `%j`). Never use `nohup`, `&`, `setsid`, `systemd-run`, `tmux` or chain/poll-launch
scripts: use job arrays with `%N` for sweeps and `--dependency` for chains. Never size work to
`nproc`; Krige keeps 2 cores and 28 GB reserved for the harnesses. Krige builds are arm64.
Do not submit jobs until a "compute resumed" notice follows the Krige UID maintenance.
