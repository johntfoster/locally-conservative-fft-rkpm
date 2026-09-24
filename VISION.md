# Vision

This repository develops a reproducible paper on a locally conservative,
nodally integrated reproducing kernel particle method (RKPM) with
FFT-accelerated operators for Darcy and two-phase flow.

The scientific claim of the work is that local mass conservation and
high-order meshfree accuracy need not be traded against each other. A smooth
reproducing-kernel approximation is augmented by one discontinuous constant
($P_0$) degree of freedom per nodal representative domain. Testing the Darcy
problem with the indicator of a nodal domain produces an exact cellwise balance
whose interface flux is single-valued and antisymmetric, so interior fluxes
cancel exactly and every nodal domain satisfies discrete mass balance
independently of the quadrature rule. Variationally consistent nodal
integration and a least-squares gradient stabilization act only on the smooth
block, so they restore consistency and rank without contaminating the jump
physics. The same antisymmetric flux drives an IMPES saturation update, so
phase transport inherits exact pairwise conservation. On a structured particle
lattice the RKPM interpolation and derivative operators are discrete
convolutions and are evaluated with fast Fourier transforms, giving a clean
split into nonlocal smooth-field operators and local conservative flux kernels.

The work has three coupled tracks:

1. **Manuscript and publication.** Present the enriched reproducing-kernel
   space, the mixed weak form and its exact cellwise balance, the antisymmetric
   interface flux, the separated roles of consistency correction and
   stabilization, the conservative pressure-to-transport transfer, and the
   convolutional reformulation of the reproducing-kernel operators.
2. **Implementation and verification.** Maintain a compact, dependency-light
   Python implementation that is deterministic, documented, and reproducible
   from a clean clone, together with the validation scripts that exercise it.
3. **Validation.** Verify linear exactness and the integration constraint,
   manufactured-solution convergence on uniform and perturbed clouds, exact
   cellwise conservation under heterogeneous and anisotropic permeability,
   removal of nodal-integration zero-energy modes, direct-versus-FFT operator
   equivalence, and Buckley-Leverett transport with exact global phase balance.

The repository must build the paper and reproduce its numerical evidence from a
clean clone. Every number in the manuscript is emitted by a validation script
and rendered into the LaTeX sources without manual transcription. It owns its
manuscript workflow and agent skills. The pinned shared workflow lives in
`.agent/shared` and is advanced only through explicit, tested pin updates.
