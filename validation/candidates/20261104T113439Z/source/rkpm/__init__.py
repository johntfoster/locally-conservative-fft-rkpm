"""Locally conservative, nodally integrated RKPM with FFT-accelerated operators.

This package implements the formulation specified in ``docs/FORMULATION.md``,
which is the theory-to-code traceability anchor for the accompanying
manuscript.  The module layout follows Section 1 of that document.
"""

from .window import cubic_spline, cubic_spline_grad
from .cloud import uniform_1d, uniform_2d, perturbed_1d, perturbed_2d
from .domains import build_domains

__all__ = [
    "cubic_spline",
    "cubic_spline_grad",
    "uniform_1d",
    "uniform_2d",
    "perturbed_1d",
    "perturbed_2d",
    "build_domains",
]

__version__ = "0.1.0"
