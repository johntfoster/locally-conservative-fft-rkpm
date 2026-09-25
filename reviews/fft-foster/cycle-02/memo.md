# Foster engineering/prose review — cycle 02

## Disposition

Two bounded just-in-time definition edits are worthwhile. The whole-paper narrative otherwise needs no additional rewrite in this pass. These suggestions do not change a model, equation, symbol, value, label, citation, result, or verification claim. This is an editorial assessment, not a scientific acceptance vote.

### F02-01 — medium editorial priority: connect the water balance to its phase-flux definition

Location: `paper/sections/transport.tex:16`, the sentence immediately following the water-balance display and introducing the phase-flux display.

Issue and rationale: the source term is recognizable from context but is not named immediately after the balance. The next display introduces total versus water flow and fractional flow before the latter's algebraic definition later in the section. A plain-language bridge states the role of both equations without adding notation or repeating the later mobility formula.

Replace exactly:

```latex
For the gravity-free, zero-capillarity model considered in the benchmark,
```

with:

```latex
The right-hand side is the water source rate in the cell. For the
gravity-free, zero-capillarity model considered in the benchmark, the water
flow rate is the total flow rate multiplied by the upstream water fraction:
```

Retain the display and all following prose. Verification category: description of the existing implementation and analytical benchmark model; no new verification claim.

### F02-02 — low editorial priority: name the parameters when their values are supplied

Location: `paper/sections/results.tex`, immediately after the Corey-law display, paragraph starting “Here”.

Issue and rationale: values are provided promptly, but naming the residual saturations and exponents lets a reader outside multiphase-flow notation understand their roles without parsing the subscripts. This is a small clarification of the existing law, not an added constitutive assumption.

Replace exactly:

```latex
Here $S_{wr}=\num{\BLSwr}$, $S_{or}=\num{\BLSor}$,
$n_w=\num{\BLNw}$, and $n_o=\num{\BLNo}$. Initially
```

with:

```latex
Here the residual water and oil saturations are
$S_{wr}=\num{\BLSwr}$ and $S_{or}=\num{\BLSor}$, respectively.
The Corey exponents are $n_w=\num{\BLNw}$ and $n_o=\num{\BLNo}$. Initially
```

Retain the remainder of the initial/boundary-condition paragraph. Verification category: analytical benchmark setup. All parameter macros and exact inline mathematics remain unchanged.

## Whole-paper assessment and retained passages

The abstract and introduction establish the control-volume problem and engineering consequence before the enriched approximation. The enriched-formulation section explains the pressure correction, redundant constant, shared-face orientation, two-way coupling, and boundary balance in a readable order. The nodal-integration section introduces the integration constraint through a uniform pressure gradient, explains the separate baseline and VC–NSNI paths, and gives the reaction's role before transferring it to the boundary flux. The immediate post-display definitions are appropriate; moving all of them ahead of their displays would impede the argument.

The FFT section now explains the complete pressure operator, variable-mobility multiplication, constant-reference inverse, and iterative solution with adequate purpose and implications. No additional preconditioner edit is needed. The results distinguish operator agreement, analytical comparisons, and convergence, with the separate periodic-action paragraph now a useful transition. The conclusions connect the demonstrated flux construction and measured computational benefit to the stated scope. The appendices retain useful reproduction and residual details. No shortening of these technical qualifications is recommended.

The first cycle's edits were read as current source; its memo was consulted only after this pass's contextual assessment to avoid duplicating suggestions. The present pass finds no need to force further integration/flux or conclusion changes. No private writing samples were accessed; the embedded profile in the Foster technical-prose skill supplies the author-style guidance.

## Coverage, triage, and unchanged-source verification

Read `AGENTS.md`, `VISION.md`, `agent-profile.json`, the maintenance policy and manifest, root and definitions, all twelve section files, generated macro/table inputs, the generated AI disclosure, the three requested skills, and the narrative checklist. The scope was review-only throughout.

Ran `python3 .agent/shared/tools/review_scan.py SOURCE` separately on root, definitions, all twelve sections, and the included disclosure. All fifteen scans exited successfully. Only `fft_rkpm.tex:50` was flagged, twice for manual `\big` delimiters in display math. These are outside this prose-only scope and do not establish a defect; dismiss them for this pass. All other scanned files had no flags. Generated numerical input is read-only context, not an editorial target.

SHA-256 values captured before the contextual review were compared with the current files immediately before writing this memo: all twenty manuscript, generated-input, and disclosure files were byte-identical. This is infrastructure/source-preservation evidence, not numerical verification. Both proposed replacement pairs were also checked in memory for unique source matches and invariant LaTeX-command, digit, and inline-math multisets; they pass. Parent should still apply the full per-file invariants and build/render checks after any edits.

Only this memo was written. No manuscript build, PDF inspection, simulation, numerical test, derivation audit, or external citation verification was performed by this reviewer. Existing implementation, analytical, and convergence claims remain unchanged; no physical validation is asserted.

Verified source SHA-256 record:

```text
paper/main.tex 22085d88de4274c54679dba06b7af545bcd0e3efb409048cfb99e6b1f5ca26c1
paper/defs.tex e85d5bf9482be91c5b27a27c4b03fe1aa395938d4bae1c2dbb76600ea4da0be3
paper/sections/acknowledgements.tex 72f0a7aa4d8f0aa33acf852da6272de847bd70b2331c2e0d397f6daf77d76a74
paper/sections/conclusions.tex 85c73c2da9770007b82c399cb89c95991e906f47e9858e371ef04ff95dd1fca7
paper/sections/conservation_appendix.tex 06cc9da6a49cf9021c78292ff75718deecfcfe74693fb3e72d98cd7d381a4dc6
paper/sections/declarations.tex f820838f4b6c137624834e17767f20343e52c6b54217d7186424496e997f2d5e
paper/sections/enriched_formulation.tex be14297494cb2cda3c9ee24f5b52f79a8c9c4d19f9a2bafec66d9979d51ecff1
paper/sections/fft_appendix.tex 154fc7394faa9397be7b473e44c924028061d6b7f6c66d58dabebe2f6f2a626e
paper/sections/fft_rkpm.tex 398f6c54f747fc15e32e825c1053415d1ae89ae3037bf96495daf3b31491821b
paper/sections/introduction.tex ddf748e3f942cdf7c98ddb01825aa42efedeee3dc14bd1777c281c45c3894120
paper/sections/nodal_integration.tex 8a0926d256bb97bc0c661a5d22736109b69de3c9d2201f6a0be6de22797033e4
paper/sections/reproduction_appendix.tex 0c58a8e5a6a7bb132e4afabf72cc20d1f4ab8bf0a416f7cc288ebfd9be0639e0
paper/sections/results.tex faeadc972839102f0cef9218b23cfb4cdffaa53008eebf9ba2da7bf2a42124fc
paper/sections/transport.tex 8e7185e20426e6e73d37570223759a007e77fa636882a08b5a94220e5b2707eb
paper/generated/conservation_table.tex 5a4c6f4b85ff8e1eca8458be1eacbd2d3f4a049d0dd4af8bfe0cac92465a49c4
paper/generated/convergence_table.tex 50dd472d4824905428dec5647f4cbf47a66fe698e780c001bf845f1bd7968ccd
paper/generated/fft_timing_table.tex 9eb14392476299e963b62d84ba6f493e850423920e20bee5c07cc1257e411004
paper/generated/formulation_comparison_table.tex 0152bd654bca5796d3393cd9d058a96d1bd683ba818f194495fbed784f76a736
paper/generated/results_macros.tex 3c44a6f157f8da5c374d76cc65df2cbf1a87da5aee6c8bfdbfcedae939e80901
provenance/ai_use_statement.tex 8039ad338289f0d637224db1284aaa5c01e2cd7744b881c041bb16378ecc62e1
```
