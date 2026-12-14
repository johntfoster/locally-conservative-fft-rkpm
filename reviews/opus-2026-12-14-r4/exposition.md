# Simulated peer review, round 4: exposition, notation and claims (prefix X)

This is a simulated AI peer review. It is not journal acceptance.

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman)

## Snapshot verification

- `sha256(MANIFEST.json)` = `8634fb24842e46a6755b99ac0dbbc2c4d366f377ac56d6322c8e5b2260ff412f`, which equals `SNAPSHOT_ID`.
- I re-hashed all 161 files listed in `MANIFEST.json` under `snapshot/source/`. There were 0 mismatches and 0 missing files. The manifest gives parent commit `fc61b0a`, round `opus-r4`.
- I read only the snapshot. My scratch analyses ran in `/tmp/xrev4` and `/tmp/xrev4-src`.

## Summary

The paper follows a clear line. It starts from the physical need: transport conserves only if every control volume balances. It then gives the enriched RK construction, shows how the cell-indicator rows become balances, and adds the boundary reaction. After that come the transport transfer, the fast-convolving form and its limits, and the evidence, ordered by four stated questions. Most sections say what they are for before the formalism starts. Notation is defined near first use. The paper reports negative results openly: the failed SCNI rate gate, the non-monotone perturbed-cloud error, earlier failed runs and the changed balance bound. This is unusually honest, and the abstract carries the main negative result. I spot-checked the cited claims about Jafarzadeh and Hillman: the stabilization remark at the end of their §4.2.4, the non-uniform FFT remark in their §3 and the boundary terms in their §5.4.2. All match the source.

Some problems remain. (i) The conclusions credit the solver-level speedup to the convolution form, although the paper's own data show that an assembled product is about 10× cheaper per application and that no assembled-matrix Krylov run was made. (ii) The headline conservation number in the conclusions is the residual that the refinement itself drives to zero. The balance of the double-precision solution that transport would actually use is not reported. (iii) A balance bound was loosened after a failure, and the result is still presented as a satisfied bound. (iv) One table label and two figure legends mislead or hide data. (v) One diagnostic sentence relies on patch tests that were never run on the failing configuration. (vi) Two generated sentences in §6.10 read as unedited macro output. All of these are local fixes.

## REQUIRED changes

**X-01: The conclusions credit the convolution form with a gain that belongs to the solver.**
`paper/sections/conclusions.tex:39–40`: "The convolution form gains mainly because its FFT-preconditioned Krylov solvers avoid factorization, and in part by avoiding assembly, and the bounded and periodic solves at the larger tested sizes show that gain."

Section 6.6 shows the opposite for the operator itself. One application of the full enriched operator takes 0.0199 s by convolution and 0.00198 s as an assembled sparse product at n = 128. The paper states that an assembled-matrix Krylov run with the same FFT preconditioner was not made. Such a run is the natural competitor, and its products would be about 10× cheaper. So the measured solve-time advantage is an advantage of preconditioned Krylov over SuperLU, not of the convolution form.

The periodic comparison (Table 7, Figure 6) also uses SciPy SuperLU with its default ordering. Section 6.9 correctly says this is "not the best available sparse direct solver", but the conclusions drop that caveat.

Concrete fix: in the conclusions, say that the convolution-specific gains measured here are in setup/assembly (2.26–25.3× cheaper, Table 3), memory and neighbor-list-free operation. Say that the solve-time gain against SuperLU comes from the Krylov/FFT-preconditioner pairing, which an assembled operator could also use. Restate the SuperLU-default-ordering caveat. The abstract is already close ("not from a cheaper single operator product"), and the conclusions should match it.

**X-02: The headline balance number is self-referential, and the double-precision balance is not reported.**
`paper/sections/nodal_integration.tex:200–201` (Solution paragraph), `results.tex:151` (§6.3), `conclusions.tex:10`.

The paper says correctly that for direct solves the iterative refinement drives exactly the balance residual (25) to zero. It also says that the reported 4.53 × 10⁻¹⁶ is evaluated on the extended-precision vector, and that "after rounding that solution to double precision, cancellation limits the balance to double-precision accuracy relative to the face fluxes". The conclusions nevertheless lead with 4.53 × 10⁻¹⁶ as the conservation result.

A transport code consumes double-precision fluxes. The quantity a reader needs is the flux-relative balance of the rounded solution, or of the double-precision face fluxes actually handed to transport, at the same contrast-1000 and tensor cases. That quantity is not reported anywhere. The earlier double-precision implementation reached 4.79 × 10⁻⁹, which shows the size of the effect being controlled.

Concrete fix: report the double-precision balance through a generated macro, and quote that number (or both numbers, clearly labelled) in the conclusions. Otherwise, rephrase the conclusions so that 4.53 × 10⁻¹⁶ is described as convergence of the refinement, not as a conservation measurement.

**X-03: A balance bound was relaxed after a failure and is then reported as met.**
`paper/sections/results.tex:483` (§6.9), forward reference at `results.tex:397` (§6.8).

The paper discloses that the declared absolute bound of 1 × 10⁻¹² failed: a preliminary GPU run gave 2.44 × 10⁻¹¹, and the recorded studies reach 8.36 × 10⁻¹². It discloses that the bound was replaced by 2 rtol‖b‖₂, which is looser at every lattice, and it then reports "the largest recorded ratio ... to this bound is 0.334" as if that were a pass.

The new bound is well motivated. The repository rule, however, is that tolerances must not be weakened to pass. A bound chosen after seeing a failure cannot serve as a passing gate.

Concrete fix: state plainly that the §6.9/§6.10 balance results fail the originally declared gate. Present 2 rtol‖b‖₂ as a post hoc, solver-consistent diagnostic, not as a gate. Make sure no summary sentence (abstract, conclusions) treats it as a pass.

The §6.8 sentence "(a bound that, unlike those of section 6.9, was not changed)" points forward to a change the reader has not yet seen. It should be moved after §6.9 or removed. The paper should also explain why the IMPES drivers assert an absolute bound of 1 × 10⁻⁹ while the single-solve study first declared 1 × 10⁻¹² for the same solver and residual tolerance. As written, the two absolute bounds look arbitrary.

**X-04: The "Trace error" column of Table 1 is misleading.**
`paper/sections/results.tex:47` (Table 1 header). §6.1 explains that this value (1.30 × 10⁻¹⁸) is "the largest error at the constrained boundary points". The total-pressure constraint is enforced exactly at those points, so the value only shows that the constraint rows are satisfied. It says nothing about the boundary trace between constraint points, which is what "trace error" means to a reader.

Concrete fix: rename the column to "Constraint residual" (or similar) and say in the caption that it is evaluated only where the constraint is imposed. Alternatively, also report the trace error at the boundary quadrature points between constraint points.

**X-05: Figure legends hide key data points.**
In Figure 2, right panel (`fig:fc-cost`, `results.tex:305`), the legend covers the n = 128 direct (assembly + LU) point at 66.4 s. That is the one point at which the paper compares FC with direct, and the dashed curve disappears under the legend.

In Figure 6 (`fig:pressure-scaling`, `results.tex:505`), the legend covers the sparse-LU curve between 10⁴ and 6.5 × 10⁴ particles, including the n = 256 point (549 s) quoted in the text.

Concrete fix: move both legends outside the axes or to an empty corner, and confirm in the rendered PDF that every plotted marker is visible. (I checked page 20 at 200 dpi and page 25 at 80 dpi.)

**X-06: An affine-consistency argument relies on patch tests that were not run on the failing configuration.**
`paper/sections/results.tex:~108–110` (§6.2): "The affine patch tests of section 6.1 pass on perturbed clouds of the same construction, which suggests that linear consistency is not the issue; we did not repeat them on every cloud of this study."

According to C.4 (`reproduction_appendix.tex:85`, macros `ComparisonPatchSizesTwo` = 8, 16), the 2D perturbed patch tests ran only at n ≤ 16. The anomalous case is the gate cloud (seed 7) at n = 64. The recorded evidence therefore does not support the inference for the case that matters.

I ran the VC–NSNI/CWF–II affine patch test (p = 1 + 2x + 3y, η = 4) on seed 7 at n = 32 and n = 64 using the snapshot code (see Checks). It passes, with errors 1.95 × 10⁻¹⁴ and 1.38 × 10⁻¹². That supports the authors' suggestion, but the error grows by two orders of magnitude.

Concrete fix: add the seed-7, n = 64 patch test (ideally all 15 sensitivity configurations) to a validation driver and quote it through a generated macro. Otherwise, remove the inference. Under the repository rule, a hand-run result from a reviewer cannot be cited.

**X-07: Generated sentences in §6.10 read as unedited macro output.**
- `results.tex:520`: "One CPU thread remains faster on the lattices with 64 (CG) and 64 (relaxation) particles per side." When the two lists coincide, the emitter should produce one sentence: "on the 64 × 64 lattice, one CPU thread is faster for both solvers".
- `results.tex:512` and `reproduction_appendix.tex:63`: "AMD RYZEN AI MAX+ 395 w/ Radeon 8060S with an integrated AMD Radeon 8060S Graphics GPU" repeats the GPU name and keeps the vendor's "w/" string.

Concrete fix: write "an AMD Ryzen AI Max+ 395 processor and its integrated Radeon 8060S GPU", or render the macros so that the GPU appears once. These are sentences a copy editor or referee would send back.

## OPTIONAL notes

- **X-O1** (`conclusions.tex:42`): "on the largest lattices it solves the pressure equations about 8.47 times". "About" does not fit a three-significant-figure value. The plural "lattices" does not fit a single-lattice number either: 8.47 is CG at n = 1024, and relaxation gives 9.28. Write "at n = 1024, 8.47 (CG) and 9.28 (relaxation) times". The abstract's "several times faster" for the IMPES run holds only at the largest lattice (ratios 1.88, 5.10, 8.80). Consider "up to about nine times".
- **X-O2** (`results.tex:515`): the paper says the IMPES trajectory record does not store thread settings. The CPU FFT in `rkpm/spectral_pressure.py:51,56` is hard-wired to `workers=1`, so the "one CPU thread" claim for Table 8 is largely supported by the code. Saying so would turn an admitted gap into a stated control.
- **X-O3** (`nodal_integration.tex:178`): "|µ| reaches 5110" has no scale. Give it relative to ‖b∗‖ or to the largest flux, or omit it.
- **X-O4** (`enriched_formulation.tex:84`): "a fixed number of subdivisions of each boundary edge" contradicts C.4, where the count ⌈8L/√(|Ω|/N)⌉ depends on edge length and particle count. Write "a prescribed number".
- **X-O5**: §3.2's Solution paragraph names a commit hash, `validation/failed/` paths and the x87 format in the main text. This is development-record material. A brief statement plus a pointer to Appendix C would read better. The same applies to the Acknowledgements sentence about "agent-workflow infrastructure" and to the session UUID and "metadata inherited from the template paper" in the AI declaration. These are legitimate disclosures, but they are written as internal notes and repeat "simulated AI review does not substitute for author approval" three times.
- **X-O6**: the Table 4 header "GMRES" should read "GMRES its." In §5.3, "both gradients, the implicit gradient and all NSNI derivatives" is ambiguous: say "the direct gradient, the implicit gradient ...". In §5.6, "diagonal in Fourier space, with one 2 × 2 block per frequency" should say "block-diagonal".
- **X-O7**: Figure 5's two panels are almost identical because pressure solves dominate. One panel, or a ratio panel, would carry the same information.
- **X-O8**: the abstract runs to roughly 330 words, and its second paragraph is a long list. Most CMAME/IJNME-style limits are 200–250 words. The implementation details (sparse-LU reproduction, GPU) could be cut first.
- **X-O9**: §6.8 temporal study. The reference step (5 × 10⁻⁵) is only half the finest tested step. This inflates the apparent temporal rate (successive L1 ratios 2.4 and 3.0 for forward Euler). The spatial study runs the coarse lattices at the default maximum step of 0.001, so its errors include temporal error. The paper claims only "both decrease", which is correct. Briefly noting these two points would prevent over-reading.
- **X-O10**: some numbers in §6 carry no verification category: the BL inventory discrepancy, and the gated 1.86 / 2.48 rates in §6.2, which are labelled only through Table 1. §1 promises a label on every result.
- **X-O11**: in Appendix B, "offsets reduced to [−N/2, N/2)" reuses N, which elsewhere is the particle count, for the number of box nodes per direction.
- **X-O12**: the title does not mention the fast-convolving/FFT contribution, which takes a whole section, two-thirds of the evidence and a contribution bullet. Consider adding it.

## Checks I actually executed

1. Verified that the SHA-256 of `MANIFEST.json` equals `SNAPSHOT_ID`, and re-hashed all 161 manifest files (0 mismatches, 0 missing).
2. Read the full compiled PDF (33 pages) with `pdftotext -layout`.
3. Rendered pages 16, 17, 20, 23 and 25 at 80 dpi and a crop of page 20 at 200 dpi, and inspected Tables 1, 2, 4 and 8 and Figures 1, 2, 4, 5 and 6. This is how I found the legend occlusions in X-05.
4. Grepped `paper/sections/*.tex` for literal decimals. Reported results all come through macros. The only literals are parameters (ω = 0.8, h⁴/12) and citation section numbers.
5. Re-derived by hand:
   - the cell moment h⁴/12;
   - the lattice support counts N_s (13, 29, 49, 113, 197 for a/h = 2, 3, 4, 6, 8);
   - the Welge front speed (≈ 2.01 for S_wr = S_or = 0.2, n = 2, unit viscosity ratio);
   - the successive rates in Table 4 (1.88–1.98);
   - the 2.26–25.3 setup ratio range in Table 3;
   - the setup + solve totals at n = 128 (3.43 s and 66.4 s);
   - the sign conventions linking (20), (22), (23), (42) and (50).
   All are consistent.
6. Extracted Jafarzadeh & Hillman (arXiv:2403.19854) with pdftotext and checked the cited remarks: the stabilization/consistency extension at the end of §4.2.4, the non-uniform FFT remark in §3 and direct boundary terms in §5.4.2. They support the manuscript's wording.
7. Copied the snapshot to `/tmp/xrev4-src` and ran `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py` with `OPENBLAS_NUM_THREADS=1`: 12 passed.
8. Ran the VC–NSNI/CWF–II affine patch test with the snapshot's `rkpm.cwf.assemble/solve` (as in `check_formulation_comparison.execute`) on `perturbed_2d(n, n, seed=7)`. The maximum nodal error was 1.95 × 10⁻¹⁴ at n = 32 and 1.38 × 10⁻¹² at n = 64 (X-06).
9. Inspected `validation/hardware/hamilton-fc-20261214/{impes.py, impes.log, summary.json}` and `rkpm/spectral_pressure.py` for thread controls (X-O2). I also checked `validation/pressure_scaling.json` and `validation/failed/` for the preserved failed balance-gate records (X-03).

MINOR REVISION
