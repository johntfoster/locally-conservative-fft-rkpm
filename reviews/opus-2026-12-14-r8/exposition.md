# Simulated peer review (round 8): exposition, notation and claims

Manuscript: "Locally Conservative Reproducing Kernel Particle Methods with Nodal Integration" (Foster; Hillman).
This is simulated AI peer review, not journal acceptance. Report-ID prefix: X.

## Snapshot verification

- `SNAPSHOT_ID` = `479d6610f987ca96b42be2303d178b8ddad971d4fafd47de57b4f5aa01d9c273`; `sha256(MANIFEST.json)` gives the same value. **Match.**
- I re-hashed all 310 files listed in `MANIFEST.json` under `snapshot/source/`. There were **0 mismatches and 0 missing files**.
- I read only the snapshot. My analyses ran on a scratch copy in `/tmp/xr8-src`.

## Summary

The paper adds a cellwise constant correction to an RK pressure field. It uses these corrections as test functions, so each cell-indicator equation is a fluid balance. Prescribed-pressure boundaries close through constraint reactions. The smooth operator is VC–NSNI with CWF–II boundary terms, extended to the enriched space. The paper then derives the Jafarzadeh–Hillman fast-convolving form for every volume term of the enriched, stabilized operator.

The narrative runs in a clear order: problem (sec. 1), approximation (sec. 2), operator and cell balance (sec. 3), transport transfer (sec. 4), convolution form (sec. 5), evidence (sec. 6) and conclusions (sec. 7). Most sections state their purpose before the formalism. Examples are the opening of sec. 3, sec. 5, sec. 6.2 ("The patch tests show exactness ... but not how fast") and sec. 6.6 ("The operator checks do not test the boundary terms ..."). The prose is direct and explains the physical point before the term.

Claims in the abstract, introduction and conclusions are stated with appropriate limits:
- The non-monotone perturbed-cloud error (1 of 5 clouds) appears in the abstract, sec. 6.2 and sec. 7. Its cause is stated as unidentified.
- The inflated 2.48 perturbed rate is flagged in Table 1 (double dagger) and in the text.
- The failed SCNI baseline rate is retained.
- The source of the speed-up is attributed to avoiding factorization, not to a cheaper operator product, and the remaining confound with assembly is acknowledged.
- The GPU result is limited to one device and the periodic operator.
- The reaction-to-transport transfer is explicitly not exercised by a coupled example.
- Buckley–Leverett uses the baseline pressure, and this is stated three times.
- Two metric or bound changes made after failures are disclosed, with the failed runs retained (sec. 6.5 normalization, sec. 6.9 balance bound).

Verification categories are attached throughout, and no physical validation is claimed.

I spot-checked numbers against tables, artifacts and independent recomputation. The successive FC rates (1.88–1.98), the setup-cost ratios (2.60–29.1), the Buckley–Leverett front speed (2.012), the check-cloud successive rates (1.23, 1.54), the setup+solve sums (2.34 s, 46.5 s) and the CSR/FC ratio claims all agree. All reported numbers in the abstract, results and conclusions come through generated macros or tables. Hand-typed numerals are limited to setup values and formulas. I checked several of these against the drivers and they match (ω = 0.8 k̄/max k, p = 1+2x+3y, p = 1−x, the periodic manufactured field).

I checked the mathematics of eqs. (12)–(23), (35)–(42) and appendix A for sign and index consistency and found no errors:
- the (j, i) convention for H;
- the symmetry of the stabilization term;
- the sign path of the reaction flux from (21) to (22), (23) and (50);
- (41) and (42), including τ and h_e on the lattice;
- Z_I = (h⁴/12) I.

The citations to specific places in [9] are accurate in the local copy: §4.2.4 (stabilization left to future work), §5.4.2 (direct boundary quadrature permitted), §3 (non-uniform FFT remark), and the statement that [9] used implicit gradients.

I found no defect that would mislead a careful reader about the method, a computed result, its verification status or its limits. The items below are optional.

## REQUIRED changes

None.

## OPTIONAL notes

- **X-O1 (Table 4 caption vs. sec. 6.6 text, `sections/results.tex`, Table 4).** The text quotes a preconditioner setup of 7.02 s at n = 256. The table's "FC setup" column shows 7.98 s, because it also includes operator construction. The caption's "quoted in the text" lets a reader reconcile the two, but the numbers look contradictory at first glance. Suggested fixes:
  - report operator construction and preconditioner setup as separate columns; or
  - in the text, say "of the 7.98 s total setup, 7.02 s is the preconditioner".
- **X-O2 (sec. 6.10 and Table 8 caption, abstract, sec. 7).** The 8.80× trajectory speed-up is stated against "one CPU thread". The text admits that the trajectory record does not log thread settings, and `validation/hardware/hamilton-fc-20261214/impes.py` neither sets nor records them. The CPU path is dominated by NumPy FFTs and elementwise work, so it is very likely effectively single-threaded. Still, the Table 8 caption states the condition as fact. Consider adding "(thread settings not recorded; same environment as Table 9)" to the caption, or recording them in future runs.
- **X-O3 (sec. 3.2, "large enough for stability, see section 5.6").** Sec. 5.6 gives a definiteness threshold argument and a runtime check only for the symmetric periodic operator. The bounded conservation tests use η as low as 0.01, and sec. 6.3 rightly says no minimum stable penalty is established. The cross-reference could suggest a bounded-domain criterion exists. Consider: "(a threshold is checked only for the periodic operator, section 5.6)".
- **X-O4 (sec. 6.8, abstract "with the proposed operator").** On the periodic square, the VC consistency correction vanishes identically (sec. 5.6) and there are no CWF–II terms. The coupled demonstration therefore exercises the enriched NSNI operator but not the test-gradient correction or the boundary treatment. Sec. 6.8 says there are no boundary reactions. One more clause saying the VC correction is inactive there would make the scope of the coupled evidence exact.
- **X-O5 (SCNI baseline setup, sec. 3 "A smoothed baseline" and appendix C.4).** h_b in γ/h_b is not defined. γ is given (20.0) only in the Buckley–Leverett setup, although the pressure comparisons in Tables 1 and 2 use the same default (`rkpm/eg.py: DEFAULT_GAMMA = 20.0`). State γ and h_b once for all baseline runs.
- **X-O6 (sec. 2.3, "a fixed number of subdivisions of each boundary edge").** Appendix C.4 gives ⌈8L/√(|Ω|/N)⌉, which depends on edge length and spacing. "A prescribed number" or "a number set by the edge length (appendix C.4)" avoids implying a constant.
- **X-O7 (sec. 7, "about 8.47 times").** "About" with three significant figures reads oddly, and relaxation reaches 9.28×. Suggested: "8.47 times (CG) and 9.28 times (relaxation) at n = 1024".
- **X-O8 (sec. 6.8 heading "Cost at matched accuracy").** The three solvers match each other (same discrete solution), not an accuracy target. "Cost for the same solution" is more precise. The same paragraph could also note that sparse LU is fastest on the 12 × 12 lattice (Table 5), rather than leaving that only to the table.
- **X-O9 (table and float order).** Table 8 appears before Table 9 but is cited after it. Swapping them, or citing Table 8 first, would help. In sec. 6.10, "(CuPy 14.2.0) (table 9; implementation)" stacks two parentheticals.
- **X-O10 (Table 7).** The relaxation time at 4096 particles prints as "1.1", while neighboring entries have three significant figures. This comes from the `round-mode=none` column format.
- **X-O11 (notation).** Several symbols are overloaded:
  - f is the integrand in (11), a boundary quadrature segment in (12) and (22), a lattice field in (33), and part of f_w.
  - N is both the particle count and, in appendix B, the box dimension ("[−N/2, N/2)").
  - I is both the particle index and the lattice multi-index (this one is acknowledged).

  None of these is ambiguous in context, but renaming the lattice field in (33) and the box size in appendix B would remove two collisions.
- **X-O12 (Figure 3 caption).** "A gradual rise behind a sharp advancing front" describes the profile read from the front back toward the inlet, while the plot reads left to right as a gradual decline then a sharp drop. "A gradually decreasing saturation ending in a sharp front" matches the figure as drawn.
- **X-O13 (abstract length).** The abstract runs to three paragraphs and carries several hedged qualifiers (for example, "we did not separate this effect experimentally from the saving in assembly"). These are accurate, but some could move to sec. 6.6 without loss. "Its speed advantage" has an ambiguous antecedent (the GMRES solve).

## Checks executed

1. Computed SHA-256 of `MANIFEST.json`, compared it with `SNAPSHOT_ID`, and re-hashed all 310 listed files: all match.
2. Ran `pdftotext -layout` on `paper/build/main.pdf` (34 pages) and read it end to end.
3. Rendered pages 18, 21, 22, 23, 24 and 25 at 80 dpi and inspected Figures 1–6 and Tables 4, 5, 6 and 7. All are legible, and legends do not obscure data.
4. Searched the LaTeX sources (`main.tex`, `sections/*.tex`) for literal numerals outside macros. Only setup values and formulas are typed by hand, and the abstract numbers are macros. I checked ω = 0.8 against `rkpm/spectral_pressure.py`, the patch field against `check_formulation_comparison.py`, and the Buckley–Leverett and periodic fields against their drivers.
5. Inspected the solver code. CG uses the arithmetic-mean preconditioner, true-residual acceptance and a nonpositive-curvature check (`rkpm/spectral_pressure.py`). There is a nonpositive Fourier-block check (`rkpm/periodic_flow.py`). The bounded preconditioner uses the geometric mean (`rkpm/fc_darcy.py`). The relaxation damping matches eq. (43). The face-averaged adjoint jump matches the sec. 5.4 description.
6. In `validation/formulation_comparison.json`, the uniform and check-cloud error sequences reproduce the Table 1 rates (1.86, 2.48, 1.97, 1.39), the successive rates of 1.23 and 1.54, and the Table 4 entries at n = 16 and 32.
7. Recomputed numerically:
   - the Buckley–Leverett Welge front speed: 2.012, matching the reported 2.01;
   - the fractional-flow slope bound (m+1)²/(2m) for m = 5: 3.6, a valid upper bound on the true maximum of 2.45;
   - the successive FC rates from Table 4: 1.88–1.98;
   - the CSR/FC ratio monotonicity in support size, and the setup ratios 2.60 and 29.1.
8. Ran `pytest -q tests/test_fcrkpm.py tests/test_periodic_flow.py` with `OPENBLAS_NUM_THREADS=1`: 12 passed in 4.1 s.
9. Read the local copy of Jafarzadeh & Hillman with `pdftotext` and confirmed the cited §4.2.4, §5.4.2 and §3 statements and the use of implicit gradients.
10. Inspected `validation/hardware/hamilton-fc-20261214/{impes.py,run.py}` for thread-setting records (relevant to X-O2).
11. Confirmed that `validation/periodic_flow_cpu.json` stores separate `runtime_samples` and `pressure_samples` for the two panels of Figure 5.

ACCEPT
