# Independent exposition, notation, and claim-scope review

This is simulated AI peer review, not journal acceptance or author approval. Review round: full-impes-01. Candidate identified by REVIEW_SCOPE.md: 6ac1cb0f553920b8fcb4ab0a2d71db312811be87, numerical solver source 1b1493a. I reviewed only the immutable candidate and did not consult prior review reports, other reviewers, verdicts, or acceptance counts. I did not modify the snapshot or manuscript.

## Snapshot integrity

Declared and independently computed SHA-256 of SNAPSHOT.sha256:
`a120e5e163da9bfa2beb1a936827cad73ca50f3de1f1109b4e006568ed04a463`.

Before reviewing, I computed the manifest digest and rehashed every one of its 260 listed files: zero mismatches and zero missing files. After reviewing, I repeated both checks over all 260 entries: the same manifest digest, zero mismatches, and zero missing files. This is infrastructure/integrity evidence, not numerical validation.

## Assessment

The paper gives a coherent engineering motivation before its algebra: a pressure approximation used for transport needs a shared flux that balances the source in each cell. It explains why the cell constants provide those equations, why their constant redundancy differs from the physical pressure datum, and why conservation alone does not establish pressure accuracy. The baseline boundary-smoothed/Nitsche route, separate gradient-difference diagnostic, and VC–NSNI/CWF–II extension are clearly distinguished. The reaction contribution to boundary flux is identified as part of the enriched construction rather than attributed wholesale to the smooth-space literature.

The FFT discussion includes the complete pressure blocks, heterogeneous mobility multiplication in physical space, implicit-gradient stabilization, and both couplings to the correction field. The restriction to translated operators on a uniform periodic lattice is explicit. The paper does not imply that fixed-support FFT evaluation is asymptotically superior to every direct stencil implementation, nor does it describe pressure relaxation as a different physical transport model.

The new complete million-node study is clearly separated from the initial-pressure scaling experiment. In source/paper/sections/results.tex:464–534, the latter holds saturation fixed, starts pressure from zero, reports three-repeat medians and sample ranges, and explicitly excludes complete IMPES trajectories. In results.tex:536–603, the full study updates mobility, initializes pressure from the preceding solution, and reports one trajectory for each solver/device combination after a separate one-step warmup. Its table caption, figure caption, main text, abstract, and conclusions consistently identify the single-run scope. The stated timing interval includes pressure, flux, transport, checks, synchronization, and logging, and excludes setup and final reconstruction/transfer. The manuscript does not attach variability estimates to those single runs.

The four archived full-run result JSON files and comparison.csv agree with the generated macros and rendered table: each uses 1,000,000 nodes, 1,073 steps, final time 0.02, and pressure tolerance 1e-10. The CPU/GPU total-time ratios calculated from the archived totals are approximately 5.2059 for CG and 5.6452 for relaxation, consistent with the displayed 5.21 and 5.65. Pressure accounts for the overwhelming majority of the recorded cost. The full-run relaxation iteration totals differ by one across devices (121986 versus 121985); the manuscript correctly confines its identical-iteration-count statement to the separate small-grid experiment and makes no erroneous equality claim for the full runs.

The larger-grid agreements and balance checks are described as implementation evidence. Manufactured solutions and Buckley–Leverett supply analytical comparisons; coupled space/time refinement supplies convergence evidence against a numerical reference. Experimental or physical validation is not claimed. The conclusions retain the one-host, single-run limitation and identify repeated measurements and additional devices as future evidence needed to generalize runtime results.

## Required changes

None identified within this review's exposition, notation, and claim-scope remit.

## Optional comments

- **X1 — Name the field-difference norm at the point of use.** Location: source/paper/sections/results.tex:583–590. The phrase “largest final saturation and pressure differences” is consistent with the archived maximum absolute differences. Adding “maximum absolute” would make this paragraph independently interpretable without consulting the data definitions. This is an optional clarity improvement; the existing statements do not misreport the values.
- **X2 — Plural acknowledgement.** Location: source/paper/sections/acknowledgements.tex:3. With two named authors on the title page, consider “The authors acknowledge” if the acknowledgement is intended for both. This is editorial and does not affect any scientific claim.

## Actual checks and limitations

I read the complete manuscript source, including all seven main sections, three appendices, declarations, acknowledgements, and the generated AI-use statement. I extracted text from the 31-page compiled PDF and inspected rendered page contact sheets covering every page, including the pressure-scaling and new full-IMPES figures and timing tables. The layouts are legible with no observed clipping, missing figure panels, or unresolved references in the inspected rendering. The final bibliography page has only one entry; this is harmless draft pagination.

I compared the new study's prose, captions, macros, comparison CSV, and all four archived result summaries, including timing, steps, tolerance, conservation summaries, field differences, and iteration counts. I verified all manifested files by hash before and after the review, including the raw arrays, without treating hash validity as an independent scientific check of their contents.

I did not rerun the million-node trajectories, the GPU experiment, the complete numerical suite, or the supplement restoration; I did not recompute numerical residuals from the raw arrays. I did not perform a full bibliographic-source audit or establish general stability/coercivity beyond the manuscript's explicitly bounded claims. Those limitations do not undermine the narrower conclusion that the manuscript presents its recorded evidence and engineering scope clearly and consistently.

ACCEPT
