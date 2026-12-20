# Companion-site review goal

Let the author read the current accepted paper, open every implemented numbered equation at its Python evaluation lines, and trace every figure and table back to recorded evidence and the driver that produced it. This is a local HTML review preview. No deployment or journal submission is authorized.

## Authority and protected contents

Work lives directly in the canonical checkout on main. The scientific authority remains AGENTS.md, VISION.md and paper/main.tex. The accepted starting revision is 3bebeee. Manuscript, bibliography, figures and implementation behavior are protected. The site does not change them. Generated site/manuscript/ is rendered by the pinned tools, never edited by hand. Owner files extensions/, the workspace file, rkpm/domains.py.orig and stash entries remain untouched.

The workflow core is pinned at v0.8.1 (8ec5801); its files remain clean. The local research.manuscriptFreeze configuration is preserved. Ordinary commit hooks run without bypasses. No Pages workflow was added and nothing was pushed.

On 2026-12-14 the author clarified that the figure/artifact timestamp mismatch came from the fast-forward checkout resetting tracked mtimes, not from a defective accepted result. The listed figure PGF/PDF timestamps were restored, the canonical PDF rebuilt and the provenance generator rerun. This changes no protected tracked content and is not a numerical rerun.

## Equation coverage and review limits

The PDF has 51 numbered displays; the HTML has 51 equation blocks with identical numbers and labels. All have entries in site/data/equation-anchors.json. 48 equations have 134 implementation anchors; 3 have explicit no-implementation explanations. 18 equations contain at least one medium-confidence mapping; zero have low-confidence mappings. There are 107 high-confidence and 27 medium-confidence implementation anchors. These are traceability confidence levels, not scientific acceptance grades.

The three no-implementation entries are eq:darcy (continuous strong PDE), eq:space (abstract sum of spaces), and eq:pzero (continuous cell-indicator definition). Their discrete weak forms, sampled selectors, reconstructions and fluxes are mapped separately. Mapping them to declarations would imply an evaluator that does not exist.

Medium-confidence equations for author review:

- `eq:reproducing`: Polynomial reproduction identity.
- `eq:partition`: Conforming nodal cells.
- `eq:nsni-volume`: VC–NSNI volume matrix.
- `eq:mixed-weak`: Enriched weak form and source.
- `eq:antisymmetry`: Opposite outward pressure fluxes.
- `eq:saturation-balance`: Conservative saturation update.
- `eq:phase-flux`: Fractional-flow upwinding.
- `eq:phase-global`: Water inventory versus supply and discharge.
- `eq:cfl`: Fractional-flow CFL restriction.
- `eq:fc-shape`: Corrected shape and convolution moment.
- `eq:fc-interpolation`: Convolution interpolation.
- `eq:fc-gradient`: Direct gradient from corrected kernels.
- `eq:fc-implicit`: Corrected-kernel implicit gradient derivative.
- `eq:fc-adjoint`: Reflected-kernel transposed operators.
- `eq:fc-flow`: VC-corrected volume flow in FC form.
- `eq:fc-face-flux`: Lattice conservative pressure flux.
- `eq:nodal-pressure-error`: Volume-weighted nodal pressure error.
- `eq:bl-welge`: Welge shock saturation and speed.

Each anchor includes the source file, evaluation range, object, method, role and confidence, plus exact anchor_text and a manuscript source locator. Independent sparse/direct, bounded FC and periodic NumPy/CuPy paths become tabs. A role states when a mapping only covers a special case, an operator action containing additional terms, or a numerical identity check. Code identifiers c/o in the direct solver mean smooth/cell coefficients, respectively.

No current symbolic-check script was found. derivation-checks.json therefore has an empty scripts list and no SymPy notes. Numerical reproduction/consistency tests are not advertised as symbolic proofs. Verification categories remain infrastructure, implementation, analytical and convergence; physical validation was not performed.

## Reproduction recipes

All 6 figures and 9 tables have RUN notes through these 10 recipes. Every recipe except buckley-leverett is **pending**: the chain and existing evidence were inspected, but full numerical, plotting and GPU re-execution were not authorized during this protected-content setup. The existing numerical records and generated macros passed the repository audit; the 134-test suite passed. A pending recipe is not a missing published artifact.

- `bounded-fc` — fig:fc-cost, tab:fc-darcy; pending.
- `buckley-leverett` — fig:bl; complete (rerun 2026-12-14 with the VC–NSNI pressure solve).
- `fft-operators` — tab:fft-timing; pending.
- `formulation` — tab:formulation; pending.
- `hamilton-impes` — tab:hamilton-impes; pending.
- `hamilton-pressure` — tab:hamilton-fc; pending.
- `periodic-impes` — fig:periodic-displacement, fig:periodic-timing, tab:periodic-timing; pending.
- `periodic-refinement` — tab:periodic-refinement; pending.
- `pressure-scaling` — fig:pressure-scaling, tab:scaling; pending.
- `sensitivity` — fig:sensitivity, tab:sensitivity; pending.

Each recipe traces figure/table → plot script or macro emitter → validation JSON → driver and parameters → rkpm code. The examples inventory contains environment and source files, recorded JSON/CSV, generated macro sources and existing figure assets; no ignored input copies were needed. Hamilton recipes retain recorded HIP/device observations and source hashes. They require designated hardware for new execution and do not reinterpret the legacy cuda selector as NVIDIA evidence. See examples/SETUP.md.

## Rendering and compatibility

Run the standard shared tools from the root with `PYTHONPATH="$PWD/site/compat"`; the preview service has that same environment. site/site.json retains paper/main.tex, paper/defs.tex, all.bib and paper/build as the authoritative inputs. exact_line_breaks is false because this paper builds with pdfLaTeX; PDF line-break matching is not claimed. The tested preamble needs no dropped package lines, so html_drop_preamble_lines is empty.

The v0.8.1 configuration alone cannot handle all of this paper's wrappers on the installed TeX Live 2022 stack. site/compat/sitecustomize.py is opt-in and only activates for the pinned preprint tools. It adapts in-memory input expansion, leaving the submodule and every TeX source unchanged:

- Lexical traversal follows both branches of generatedmacros' IfFileExists and otherwise tries a nonexistent root generated/results_macros.tex. Normalize that fallback to the same real paper/generated file.
- figureimport adds a .pgf suffix to its argument, while input_macros only prefixes paths. Recognize those calls as imports for figure extraction.
- tex4ht fails while collecting the macro-expanded siunitx S timing table. Use ordinary right-aligned HTML-stage cells with the same siunitx number formatting, preserving every input digit. This changes HTML alignment machinery, not data or precision.
- natbib emits bare bibliography links on this tex4ht version. Wrap citation calls in the citation span expected by the shared hover-popup code.
- tex4ht leaves math in raw TeX, while the renderer exports only defs.tex newcommands to MathJax. Expand generated scalar macros inside math and apply the paper's three-significant-figure numeric presentation automatically. Prose/table numbers still go through siunitx. No number is transcribed by hand.

These are upstream limitations to report, not patches to the pinned core. Remove the adapter after a later explicitly authorized core update handles these cases. The watcher imports these same functions and its rendering subprocess inherits the adapter environment. The shared stylesheet is referenced by a symlink; only two equation font-size adjustments are overlaid locally.

## Local verification and preview

Use `make paper`, then the render, refresh_anchors.py --check and build_site.py commands in examples/SETUP.md. build_site.py must report zero missing example files. Renderer metadata must report zero TeX errors, zero unresolved references and 51 equation blocks. The generated site uses the core's local vendored MathJax/highlight/marked assets.

site/tools/check_preview.py exercises the real Chromium UI: equation widths and MathJax, every source tab's highlighted evaluation line, Python/RUN notes, timed equation/citation/section and keyboard-focus popups, six SVG figure viewers with zoom/close, and the reproduction inspector. It needs Selenium only for review checks, not for the site or the scientific implementation. With headless snap Chromium, build under ~/snap/chromium/common, allow file access and attach to an existing debug port; automatic ChromeDriver launch through /snap/bin/chromium is not supported by this installation. Screenshots and JSON results go under .agent-runtime/site-setup-2026-12-14/.

The user service lcfrkpm-preview runs the shared watch.py with the compatibility environment. Its current address is written to .agent-runtime/preview/url. Open it in any browser, forwarding its port over SSH or using the tailnet. It runs independently of the writer session. Ask questions are queued in the checkout's OpenCode session by the preview server; ask_inbox.py shows the queue. No request is automatically sent to a remote service by the site setup.

## Reproducibility page

On 2026-12-14 the author moved the manuscript's Reproducibility appendix (formerly Appendix C, with its setups, residual definitions and two-dimensional displacement setup, including the former eq:periodic-permeability) to the site. Its text lives in site/reproducibility/SETUP.md.in; site/tools/emit_setup.py fills parameter values from paper/generated/results_macros.tex and section/equation numbers from site/manuscript/meta.json, refuses any missing macro or label, and writes examples/SETUP.md, served as reproduce/setup.html. Run it after rendering and before build_site.py. The manuscript points to https://johntfoster.github.io/locally-conservative-fft-rkpm/reproduce/setup.html, which is live only once Pages deployment is authorized.

## Requests to the paper

No manuscript edits were made. At 714 px text width, the unmodified MathJax versions of eq:mixed-weak and eq:bl-corey measured about 758 px and 731 px. The HTML applies .93em and .96em equation fonts, respectively. If consistent equation font size is preferred, the author can authorize line splits in the working TeX and a new PDF/render cycle; that is outside this task. The formula content and tags are unchanged.

Review the medium-confidence mappings above, especially the continuous/general versus periodic/special-case transport equations and operator calls that combine several weak-form terms. Keep any substantive correction in the working paper's authority record; never alter immutable review snapshots. Numerical recipes remain pending until an authorized full rerun, and optional hardware reruns need the designated HIP host.
