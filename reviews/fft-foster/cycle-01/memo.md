# Foster engineering/prose review — cycle 01

Review-only assessment of the current canonical manuscript following the FFT review round supplied by the coordinator. No earlier review votes were inspected. This memo does not constitute a new scientific acceptance vote.

## Disposition

The manuscript already explains the physical reason for the enrichment before its algebra, distinguishes a conservative flux from an accurate pressure solution, and connects FFT pressure cost to an evolving-mobility transport calculation. No wholesale prose rewrite is needed. Apply F01 to improve the dense periodic-pressure paragraph and address the known layout issue. F02 and F03 are bounded readability improvements. F04 is optional shortening of a comparison already stated accurately. Preserve the remaining derivation narrative.

All replacements below preserve the existing scientific assertions. They preserve each selected span's commands, literal digits, and exact inline math; no display, label, citation, number, generated input, author information, or notation changes are requested. Parent should mechanically verify these invariants when applying them.

### F01 — high editorial priority: separate operator agreement from pressure convergence

Location: `paper/sections/results.tex:361–370`, the paragraph beginning “The independently assembled pressure action”.

Issue: operator equivalence and manufactured-pressure refinement are crowded into one paragraph. The known 1.29936 pt overfull report belongs to this area; this review has not independently rebuilt it. The source description can be shorter while retaining every condition and reported measure.

Rationale: state what was compared, then introduce the spatial refinement as its own check. The pressure error and rate definition remain explicit.

Replace the complete paragraph with:

```latex
The largest absolute difference between the independently assembled
pressure action and the batched FFT action is
\num{\PeriodicMaxOperatorDifference}.

For manufactured periodic pressure refinement, we use
$p=\sin(2\pi x)\cos(2\pi y)$, unit mobility, and source
$q=8\pi^2p$ on the periodic unit square, with \PeriodicPressureGrids{}
cells per side. The absolute root-mean-square error in reconstructed nodal
pressure gives successive rates from \num{\PeriodicMinimumPressureRate}
to \num{\PeriodicMaximumPressureRate}. This analytical comparison checks
pressure discretization as well as operator equivalence.
```

Verification category of the existing claims: implementation (operator agreement), analytical and convergence (manufactured solution and measured rates). Build and inspect the paragraph after applying; shortening alone does not prove the overfull box resolved.

### F02 — medium editorial priority: introduce the spectrum comparison through its diagnostic purpose

Location: `paper/sections/results.tex:134–144`, entire opening paragraph under “Spectrum and conditioning diagnostic”.

Issue: the opening stacks “smoothed smooth-block stiffness” and “gradient-difference-regularized counterpart” before the reader reaches the diagnostic. The same paragraph repeats “recorded” unnecessarily.

Rationale: introduce the near-null-mode check in ordinary language, then give its quantities and limits. Keep the subtle distinction between a paired improvement and the ratio of separate maxima.

Replace with:

```latex
We first check whether the smoothed stiffness of the smooth component has
additional near-null modes. After excluding the constant mode, this
operator and its gradient-difference-regularized counterpart have
\NullModeDirect{} and \NullModeStabilized{} additional near-null modes,
respectively. The count uses the recorded threshold relative to the largest
eigenvalue. These particular smoothed operators therefore do not require
recovery of additional missing modes. The worst perturbed-cloud condition
numbers after excluding null modes are \num{\CondDirect} and
\num{\CondStabilized}, respectively. The smallest paired conditioning
improvement over the perturbed cases is \num{\CondImprovement}; it need not
equal the ratio of separately maximized condition numbers.
This diagnostic compares operators, not stability of the full enriched
Dirichlet system.
```

Verification category: implementation diagnostic. No claim of stability, rank recovery, or new validation is introduced.

### F03 — medium editorial priority: simplify the constant-mobility reference explanation

Location: `paper/sections/fft_rkpm.tex:122–129`, first paragraph under “Implicit solution and pressure relaxation”.

Issue: “For that constant reference” is a slightly indirect bridge from preconditioner construction to the per-wave-vector block solve. The core explanation is already sound; a small rewrite makes the sequence easier to follow.

Replace with:

```latex
We compare two ways to solve \eqref{eq:fft-full-system} using the same
FFT operator. The implicit solver uses preconditioned conjugate gradients.
To construct its preconditioner, we replace the current mobility by its
spatial mean. With constant mobility, the Fourier transform reduces the
coupled pressure system to a small block at each wave vector. Inverting
these blocks gives the reference solve, with the zero wave vector removed
by the two mean conditions. Every application of the full pressure residual
retains the variable mobility.
```

Verification category: implementation description. This changes neither the solver nor the claim about constant versus variable mobility.

### F04 — low editorial priority, optional: shorten the cost-comparison qualification

Location: `paper/sections/results.tex:394–397`, starting at “Because all three calculations” and ending “looser pressure residual.” Keep the preceding macro and “seconds.” unchanged.

Issue: the contrast occupies two sentences after the matching-saturation result is already explicit. The same limits can be expressed more directly.

Replacement:

```latex
Because all three calculations
produce matching saturation fields, the timing difference measures
pressure-solution cost at matched discrete accuracy, with the same spatial
resolution and pressure residual tolerance.
```

Verification category: implementation timing comparison. The following sentence still limits its dependence on grid size, support, mobility, and CPU hardware. No speedup extrapolation is requested.

## Passages already adequate — retain

- Abstract and introduction: start from per-control-volume source balance and the artificial source that a pressure-flux mismatch would create in transport. The contribution, separate integration paths, and coupled runtime comparison are introduced in a coherent order.
- `enriched_formulation.tex`: the control-volume correction is motivated before its space definition. The redundant constant is distinguished from a physical pressure datum; the shared-flux sign convention, smooth-equation coupling, boundary contribution, and constant/linear limiting cases all have useful nearby explanations.
- `nodal_integration.tex`: the integration identity follows the uniform-gradient physical case. The implicit-gradient field is distinguished from a conventional second derivative; the role and limitations of cell moments are explicit. Total-trace constraints and reaction fluxes are motivated through boundary flow. Do not shorten these explanations merely because they are technical.
- `transport.tex`: shared upwinding leads naturally to inventory balance, and the open-column balance, repeated pressure updates, explicit-step restriction, production contribution, and separate conservation/refinement checks are clear.
- `fft_rkpm.tex`: full pressure-operator completeness, physical-space mobility multiplication, separate mean conditions, artificial versus physical time, and direct-reference timing scope are already explained. The compact-support scaling and uniform-periodic limitation are necessary, not defensive filler.
- `results.tex`: the opening questions organize the evidence; patch tests, manufactured error, boundary-inclusive residual normalization, named-path tensor limitations, analytical shock benchmark, evolving-mobility displacement, and numerical-reference refinement are clearly distinguished. Keep all generated values and scientific qualifications.
- Conclusions: constructive and proportionate; they connect the shared conservative flux, coupled stabilized operator, matched solutions, measured CPU cost, and remaining boundary/device/physics work. No new concluding claims are needed.
- Appendices: retain explicit reproduction commands, platform precision qualifications, residual definitions, recorded setup, and operator implementation details. Their specificity supports reproducibility and should not be smoothed into generic prose.

## Review coverage and checks

Read local `AGENTS.md`, `VISION.md`, `agent-profile.json`, maintenance policy in `research-project.yml`, manuscript root and `defs.tex`, all included manuscript sections, the generated disclosure as read-only context, and the three requested skill files plus the narrative checklist. The Foster technical-prose skill's embedded prose profile is the available author profile; no private samples were accessed.

Ran `.agent/shared/tools/review_scan.py` separately on `paper/main.tex` and every file in `paper/sections/`. All individual scans completed with exit code zero. The only findings were two `manual-delimiter` flags at `fft_rkpm.tex:50` for `\big`. These occur in protected display math; dismiss for this prose-only cycle. An initial attempt to scan the directory failed because the tool requires a file, then the per-file scan completed successfully. Scanner findings are triage, not scientific judgments.

SHA-256 comparisons of `paper/main.tex`, `paper/defs.tex`, and all twelve section sources against hashes captured before the scan confirmed byte-identical files immediately before this memo was written. Only this memo was written by the reviewer. No build, PDF inspection, numerical test, bibliography check, or derivation audit was performed; those are not implied by this editorial review. Parent handles source invariants, rebuild, and rendered-page inspection after edits. Physical validation remains outside the reported evidence.
