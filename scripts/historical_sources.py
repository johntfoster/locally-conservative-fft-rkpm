"""Materialize the recorded historical numerical source of archived hardware runs.

The Hamilton CPU/HIP archives (validation/hardware/) were produced by the
collapsed-stencil FFT implementation at revision ``HISTORICAL_REVISION``. The
current source replaced that implementation with the fast-convolving form, so
the archives are verified against the exact historical files, read from Git
history, and are never attributed to the current source.
"""
from __future__ import annotations

from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
HISTORICAL_REVISION = '1b1493a880621f83b1dac4b8dc2e7d516112ebf1'


def historical_bytes(name, root=ROOT, revision=HISTORICAL_REVISION):
    """Exact bytes of ``name`` at ``revision``."""
    return subprocess.check_output(['git', 'show', f'{revision}:{name}'], cwd=root)


def write_historical(names, destination, root=ROOT, revision=HISTORICAL_REVISION):
    for name in names:
        target = Path(destination) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(historical_bytes(name, root, revision))


def historical_tree(destination, source_names, root=ROOT, revision=HISTORICAL_REVISION):
    """Tree with linked archives/experiments and historical numerical sources."""
    destination = Path(destination)
    (destination / 'validation').mkdir(parents=True, exist_ok=True)
    (destination / 'validation' / 'hardware').symlink_to(root / 'validation' / 'hardware',
                                                          target_is_directory=True)
    (destination / 'experiments').symlink_to(root / 'experiments', target_is_directory=True)
    write_historical(source_names, destination, root, revision)
    return destination


def current_drift(source_names, root=ROOT, revision=HISTORICAL_REVISION):
    """Recorded source files whose current bytes differ from ``revision``."""
    root = Path(root)
    return sorted(name for name in source_names
                  if not (root / name).is_file()
                  or (root / name).read_bytes() != historical_bytes(name, root, revision))


def check_historical(check, source_names, root=ROOT, *, revision=HISTORICAL_REVISION, **kwargs):
    """Run an archive audit against the historical source and report current drift.

    The audit passes or fails on the archive and the exact source that produced
    it. Whether the current tree still carries that source is reported
    separately; drift is expected and never makes archived evidence pass or fail.
    """
    import tempfile
    with tempfile.TemporaryDirectory() as directory:
        result = check(historical_tree(directory, source_names, root, revision), **kwargs)
    drift = current_drift(source_names, root, revision)
    if drift:
        print(f'NOTE archive verified against {revision[:12]}; current source differs in: '
              + ', '.join(drift))
    else:
        print(f'NOTE current source is identical to {revision[:12]} for the recorded files')
    return result
