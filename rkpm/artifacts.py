"""Deterministic artifact writing for the validation checks.

Implements the artifact contract of ``docs/FORMULATION.md`` Section 7: every
check writes ``validation/<name>.json`` plus a CSV beside it, and every artifact
records its verification category so the manuscript can state which kind of
evidence each reported number is (Section 8).

Serialisation of an identical payload is byte-stable: keys are sorted, floats
use their round-trip representation, and no timestamp is embedded. Numerical
portability is tolerance-based; measured timings are informational and can vary
even on the same commit and machine.
"""

from __future__ import annotations

import csv
import json
import os
import subprocess

import numpy as np

#: Allowed verification categories, ``docs/FORMULATION.md`` Section 8.
CATEGORIES = ("implementation", "analytical", "convergence", "physical")

#: Repository root, derived from this file's location.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: Default output directory for artifacts.
VALIDATION_DIR = os.path.join(ROOT, "validation")


def _encode(value):
    """JSON fallback for NumPy scalars and arrays."""
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, bool):
        return bool(value)
    raise TypeError(f"cannot serialise {type(value).__name__}")


def git_revision():
    """Current commit hash, or ``"unknown"`` outside a repository."""
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        return out.stdout.strip()
    except Exception:
        return "unknown"


def numerical_source_hashes(root=ROOT):
    """SHA-256 of every numerical input, the identity of a validation run.

    The inventory matches ``scripts/update_validation_provenance.py``: the
    package, the validation drivers other than the macro emitter, and the two
    environment specifications.
    """
    import glob
    import hashlib
    names = {'requirements.txt', 'environment.yml'}
    for pattern in ('rkpm/*.py', 'validation/scripts/*.py'):
        for path in glob.glob(os.path.join(root, pattern)):
            rel = os.path.relpath(path, root).replace(os.sep, '/')
            if rel != 'validation/scripts/emit_paper_macros.py':
                names.add(rel)
    out = {}
    for name in sorted(names):
        with open(os.path.join(root, name), 'rb') as stream:
            out[name] = hashlib.sha256(stream.read()).hexdigest()
    return out


def artifact(name, category, results, **extra):
    """Build an artifact payload with its provenance envelope."""
    if category not in CATEGORIES:
        raise ValueError(f"unknown verification category {category!r}")
    payload = {
        "name": name,
        "verification_category": category,
        "generated_by": "validation/scripts",
        "git_revision": git_revision(),
        "numerical_source_sha256": numerical_source_hashes(),
        "numpy": np.__version__,
        "results": results,
    }
    payload.update(extra)
    return payload


def write_artifact(name, category, results, directory=None, **extra):
    """Write ``validation/<name>.json`` and return its path."""
    payload = artifact(name, category, results, **extra)
    directory = directory or VALIDATION_DIR
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, f"{name}.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, sort_keys=True, indent=2, default=_encode)
        fh.write("\n")
    return path


def write_csv(name, header, rows, directory=None):
    """Write ``validation/<name>.csv`` and return its path."""
    directory = directory or VALIDATION_DIR
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, f"{name}.csv")
    cells = [[v.item() if isinstance(v, np.generic) else v for v in row] for row in rows]
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(cells)
    return path


def load(name, directory=None):
    """Read back ``validation/<name>.json``."""
    directory = directory or VALIDATION_DIR
    with open(os.path.join(directory, f"{name}.json"), encoding="utf-8") as fh:
        return json.load(fh)


def fetch(payload, path):
    """Look up a dotted path in an artifact, failing loudly when absent.

    The macro emitter must never invent or round a value, so a missing field is
    an error rather than a default.
    """
    node = payload
    for key in path.split("."):
        if not isinstance(node, dict) or key not in node:
            raise KeyError(
                f"artifact {payload.get('name')!r} has no field {path!r}"
            )
        node = node[key]
    return node
