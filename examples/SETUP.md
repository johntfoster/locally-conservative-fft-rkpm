# Environment and reproduction

Use Python 3.10+ with the dependencies in environment.yml (NumPy, SciPy, matplotlib and pytest). On this host use the existing `locally-conservative-fft-rkpm` Conda environment through `python3 tools/run_project_python.py`; no extra environment is needed. On a fresh machine:

```sh
conda env create -f environment.yml
conda activate locally-conservative-fft-rkpm
git submodule update --init --recursive
python3 .agent/shared/tools/sync_agent_workflows.py
```

LaTeX requires latexmk, pdfLaTeX, BibTeX, PGF and the manuscript packages. HTML rendering additionally needs tex4ht (`htlatex`), `pdftocairo`, `pdfinfo` and `extractbb`. All browser libraries are vendored by the pinned core; no CDN is needed by the assembled site.

From the repository root, the full scientific reproduction is `make reproduce` in the activated environment. It overwrites validation artifacts, generated TeX and figures. This site-setup session did not rerun that chain, because its authorization protects those contents. The per-example commands are recipes for a future authorized reproduction. Preserve failures; do not loosen gates. CPU timings vary with hardware and shared-host load.

The default reproduction requires no GPU. The two Hamilton examples document archived AMD Radeon 8060S measurements under ROCm/HIP. Fresh execution requires that hardware and a compatible CuPy environment. The legacy `--device cuda` selector does not mean NVIDIA on a HIP runtime. No remote or GPU experiment was run during this site setup.

The site has an opt-in compatibility adapter for v0.8.1. From the repository root:

```sh
make paper
export PYTHONPATH="$PWD/site/compat${PYTHONPATH:+:$PYTHONPATH}"
python3 .agent/shared/tools/preprint_site/render_manuscript.py
python3 .agent/shared/tools/preprint_site/refresh_anchors.py --check
python3 .agent/shared/tools/preprint_site/build_site.py
```

The adapter changes only the in-memory renderer input. See SITE_GOAL.md for the exact limitations and removal conditions. Never edit site/manuscript/ by hand. Scientific formulas and figure assets remain owned by the manuscript; the HTML is a review companion.

For review, read `.agent-runtime/preview/url` and open it using VS Code **Simple Browser: Show**, forwarding the port over Remote SSH if needed. Read preview questions with `python3 .agent/shared/tools/preprint_site/ask_inbox.py`. The `.claude/settings.json` hook adds unread questions to Claude's next prompt. No deployment workflow is installed and no push is authorized.
