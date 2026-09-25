# Working on this paper in VS Code

Open the **repository root**, not `paper/build`, not the research portfolio, and
not an older isolated worktree. On John's server the working repository is:

```sh
code /home/jfoster/projects/research/locally-conservative-fft-rkpm
```

The source is `paper/main.tex`. The only canonical build output is
`paper/build/main.pdf`; there is no source `paper/build/main.tex`. A downloaded
review PDF is an immutable historical snapshot, not the editor's current output.

## Build and preview

Install the workspace-recommended **LaTeX Workshop** extension on the host where
this folder lives (Remote SSH host, when applicable). Open `paper/main.tex`, then
use **LaTeX Workshop: Build LaTeX project**. The checked-in recipe invokes
`make paper` from the repository root, regardless of the active section file.
Use **LaTeX Workshop: View LaTeX PDF file** to open `paper/build/main.pdf`.
`Ctrl+Shift+B` runs the same build as a VS Code task.

If an older PDF tab is still open, close it and reopen the canonical PDF. Reload
the VS Code window after first installing these workspace settings. The runtime
and Git objects are excluded from file watching; `paper/build` remains watched
so PDF and SyncTeX updates can reach the viewer.

Equivalent commands, both verified with this repository:

```sh
# From the repository root (preferred, and used by VS Code):
make paper

# From paper/, for a standalone terminal:
latexmk -pdf -synctex=1 -interaction=nonstopmode -halt-on-error main.tex
```

The paper-directory `.latexmkrc` reuses the root output path and keeps BibTeX in
its source directory to resolve `../all.bib`. The root recipe produces the
root-relative recorder paths expected by the provenance checker; run `make paper`
before a repository audit if you last compiled from `paper/`.

## Python and verification tasks

The numerical environment is defined in `environment.yml`. It is already
installed on John's server as `locally-conservative-fft-rkpm`; do not install a
MOOSE environment or a second agent-specific virtualenv. On a new machine:

```sh
conda env create -f environment.yml
```

The workspace Python default points to the existing Miniconda environment.
If Conda lives elsewhere, use **Python: Select Interpreter**. The task helper
`tools/run_project_python.py` discovers existing standard Conda locations or
accepts `RKPM_PYTHON=/absolute/path/to/bin/python`; it never installs anything.

**Tasks: Run Task** provides canonical PDF build, test suite, numerical environment
check, repository audit, skill check, and skill synchronization. Terminal equivalents:

```sh
python3 tools/run_project_python.py -m pytest -q tests
python3 tools/check_dependency_profile.py python
python3 tools/run_project_python.py scripts/validate_repository.py
```

The repository audit checks existing evidence and its source provenance; it can
properly fail after source or figure changes until affected evidence is regenerated.
It is not a replacement for `make reproduce` in the activated environment.

## Research skills in editor agents

Initialize the exact pinned workflow on a fresh clone, then check discovery:

```sh
git submodule update --init --recursive
python3 tools/sync_agent_skills.py
python3 tools/sync_agent_skills.py --check
./tools/agentctl check --profile manuscript
./tools/agentctl check --profile python
./tools/agentctl check --profile research
./tools/agentctl check --profile publication
```

All 35 catalog names have readable discovery entries for these harnesses:

- Codex IDE/CLI: `.agents/skills/`.
- Claude Code: `.claude/skills/`.
- GitHub Copilot: `.github/skills/`.
- OpenCode: `.opencode/skills/`.

The relative links follow the repository as it moves. Fourteen existing,
repository-owned skill directories under `.github/skills` remain authoritative
for their editor-discovery entries; the others link to the pinned shared
workflow. The synchronization helper preserves those authored directories rather
than replacing their newer instructions. `agentctl skills` and `agentctl route`
list the **shared catalog** and dependency routes, while editor discovery follows
the explicit links (including the existing repository-owned variants). This
is a documented distinction, not a claim that the two bodies are identical.

Use **Paper: sync skills** / `tools/sync_agent_skills.py` for synchronization.
It exercises the pinned `agentctl activate` in an ignored staging directory, then
links the appropriate source. Do **not** run raw `agentctl activate` into the live
harness directories: that installer may overwrite repository-owned variants.
Read the discovered `SKILL.md` before applying a workflow.

Codex officially discovers `.agents/skills` and supports symlinked skill folders;
see [OpenAI's local skill discovery documentation](https://learn.chatgpt.com/docs/build-skills).
Use `/skills` or `$` in Codex to inspect available skills; restart the agent if
changes are not visible. Other harnesses require their own installed extensions
and account setup. Skill discovery does not install optional external tools:
MOOSE-specific skills remain available but MOOSE is neither installed by this
setup nor required by this paper. The research capability check covers text-PDF
extraction (`pdftotext`/`pdfinfo`), not optional OCR services. Publication checks
cover Git and tar; publication still requires an explicitly authorized destination.

These settings and build commands have been checked against installed LaTeX
Workshop 10.19.0 and by command-line builds. Live editor preview reload and agent
skill-menu interaction must be verified in the user's VS Code window; a successful
shell build alone does not demonstrate either interaction.
