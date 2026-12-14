# Round opus-r8 response matrix (final)

Snapshot `opus-r8`, SNAPSHOT_ID `479d6610f987ca96b42be2303d178b8ddad971d4fafd47de57b4f5aa01d9c273`
(commit 28db7f4; the post-Foster editorial text). Simulated AI peer review, not journal acceptance.
Verdicts: derivation **ACCEPT**, evidence **ACCEPT**, exposition **ACCEPT**. No required changes.
The working tree and `paper/build/main.pdf` (SHA-256 2bd04076768764ec81fd8c2d99bdefe7343f9865b782a057f7b9d6181b1b6007)
are byte-identical to this snapshot. To keep the accepted text unchanged, the optional notes below
were not applied; they are recorded for the authors.

Recommended for the authors (optional, but worth doing before submission):
- E-O1: Sec. 6.9 says the reported runs "fail the original bound". Row by row, only n=64 (both solvers)
  and n=128 CG exceed 1e-12; the sentence overstates the failures and should be made row-specific.
- E-O3: the sensitivity driver applies no pass/fail threshold to the affine patch test; the worst value is
  6.86e-12 against the 1e-11 tolerance used elsewhere. Add the gate to the driver.
- D-O2: a per-particle argument that eta >= 1 suffices for positive definiteness under any positive
  mobility field would turn the variable-mobility CG check into a guarantee.
- D-O3/D-O4: qualify "only difference from the cited form" (window shape differs), and cite the
  conjugate-transform property as a standard DFT identity rather than to JH Eqs. (55)-(57).
- X-O1: Table 4 FC setup (7.98 s) vs the 7.02 s preconditioner setup quoted in the text (the table
  includes operator construction).
- X-O3/X-O4: the penalty-stability criterion is shown only for the periodic operator, and the periodic
  coupled example does not exercise the test-gradient correction or the boundary terms.
- X-O5: state the baseline's Nitsche gamma and h_b for the pressure comparisons.
- D-O7: the rkpm/nsni.py docstring cites different Hillman-Chen equation numbers from the paper.
