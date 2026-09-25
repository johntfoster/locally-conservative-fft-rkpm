# Historical failed comparison

These diagnostic artifacts were preserved during development before the
numerical source checkpoint `56be81357b237219ff607ae5168493588f9bc4ff`.
Their `git_revision` identifies the then-current HEAD, not a clean source tree:
prototype source edits were uncommitted. They document observed failures but
must not be treated as reproducible results for that historical commit.

The high-contrast cases failed the unchanged balance/trace gates before sparse
equilibration and extended-precision residual refinement. Current acceptance
evidence is the complete regenerated `validation/formulation_comparison.json`,
whose recorded numerical inputs are checked against its committed revision.
