# Round opus-r3 response matrix

Snapshot `opus-r3`, SNAPSHOT_ID `bb251469a14ee36918305e93aba7fb3bcc021e3198affbeabf640edeb16e527b`
(commit da80a66). Simulated AI peer review. Verdicts: derivation MINOR REVISION, evidence MINOR
REVISION, exposition MINOR REVISION. Reports unchanged. No reviewer found a defect in a computed result.

| IDs | Finding | Disposition |
|---|---|---|
| X-01, E-04 | Original fixed balance bound not stated; change followed a failure | Fixed. The value is emitted from validation/failed/balance_bound_history_2026-12-14.json; the text says the change followed the failure and loosens the bound everywhere. |
| X-02, E-04 | IMPES absolute bound not stated | Fixed: the value is emitted and its unchanged status noted. |
| X-03 | Iterative balance "to the solver tolerance" | Fixed: "a level set by the solver tolerance and the problem scale", with the finest value. |
| X-04, E-01 | 15 clouds; hand-typed "one of five" | Fixed: "cloud-resolution pairs"; the abstract uses macros. |
| X-05 | "heterogeneous" too broad | Fixed: spatially varying scalar mobility on uniform lattices. |
| X-06 | GPU claims scope | Fixed: periodic operator only; the bounded solver was CPU-only. |
| X-07 | Verification category for timings | Fixed: timing measurements labeled implementation; the sensitivity study is labeled convergence with no pass/fail criterion. |
| X-08, D-02 | Notation (lambda, M, q) | Fixed: phase mobilities m_w, m_o; cell second moments Z_I; generic jump quantity theta. |
| E-02 | Direct-solve balance presented as independent | Fixed in Sec. 6.3 and the introduction: it confirms that the refinement converged and is measured on the extended-precision solution. Double-rounded values would need a new driver run; not added. |
| E-03 | "Assembly" time is dominated by Voronoi construction; advantage misattributed | Fixed: the direct assembly time includes geometry; the advantage is attributed mainly to avoiding factorization. The reviewer's stage split was not recorded in an artifact, so it is not quoted. |
| E-05 | "otherwise idle"; GPU timing scope; IMPES thread record | Fixed. |
| D-01 | CWF-II terms are symmetric | Fixed: nonsymmetry comes from the test-gradient correction. |
| D-03 | Irregular clouds "by necessity" overstated | Fixed: NUFFT noted as an unexplored route. |
| Optional notes | Figures, precision, wording | Considered; not required. |
