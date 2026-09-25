# Round 01 response matrix

Simulated AI peer review only; no journal or human-author acceptance is claimed.
Snapshot SHA256: `b814ce9d140e4cdf7b6d6485794d1d2787db2898dbf5f0d0d900aadf3dd94695`.
Candidate: `d2813b01011ad3b7f11130b6f3f994f440df5c3b`.
All three reviewers verified all 255 manifest files. Verdicts: one ACCEPT, two MINOR REVISION. This round does not satisfy acceptance.

| IDs | Finding | Disposition / intended verification |
|---|---|---|
| X1 | Transport setup not self-contained | Accepted: record and emit existing physical/numerical parameters, fractional flow and Welge definition; regenerate BL and inspect PDF. No new experiment. |
| X2 | Missing per-experiment setup | Accepted: record actual per-script support, clouds, geometry, penalties, tensor/heterogeneous setup and diagnostic/timing context; generated setup appendix. |
| X3, E1, E2 | Six versus seven scripts; physical versus analytical benchmark category | Accepted: list named-path check; analytical driver and provenance category, regenerate all artifacts consistently. |
| D1 | Constant-test wording imprecise | Accepted wording clarification: constant coefficient combination, not individual basis tests. |
| D2 | Residual field is bordered-system residual | Accepted documentation clarification; preserve field API and numeric meaning. |
| D3 | Baseline module synopsis direct-sum / round-off overstatement | Accepted docstring correction; no executable algebra change. |
| E3 | Hardware model absent | Accepted portable CPU-model observation, unavailable explicitly where needed. |
| E4 | longdouble varies by platform | Accepted portability note; unchanged gates and documented actual environment. |
| X4 | Abstract omits named extension | Accept a scope-qualified sentence; retain existing title since it says operators and scope is explicit. |
| X5 | FFT appendix conditional tense; DOI punctuation | Accepted present-tense wording and DOI rendering correction; preserve citation identity. |

Verification: source commit 6885d2868d35685734a0a1cf57178143e3bea875; 72 tests pass; complete make reproduce passes. Every pre-existing numerical result matches round 01 exactly, excluding inherently variable timing observations. All seven artifacts have the new common source revision. PDF has 21 pages, no unresolved references, fatal errors or overfull boxes; pages 14, 15 and 19 visually inspected. Fresh independent review remains required; no acceptance carried across edits.
