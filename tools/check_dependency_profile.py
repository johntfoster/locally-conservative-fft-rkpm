#!/usr/bin/env python3
"""Check this paper's actual toolchain, without provisioning unrelated profiles."""
import argparse
import shutil
import subprocess
from pathlib import Path
from run_project_python import project_python

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile', choices=['manuscript', 'research', 'publication', 'python'])
    profile = parser.parse_args().profile
    if profile == 'python':
        try:
            python = project_python()
        except RuntimeError as error:
            print(error)
            return 1
        return subprocess.call([python, '-c',
            'import numpy, scipy, matplotlib, pytest; print("numerical environment: OK")'], cwd=ROOT)
    binaries = {
        'manuscript': ('pdflatex', 'latexmk', 'bibtex'),
        'research': ('pdftotext', 'pdfinfo'),
        'publication': ('git', 'tar'),
    }[profile]
    missing = [name for name in binaries if not shutil.which(name)]
    if missing:
        print(f'{profile}: missing ' + ', '.join(missing))
        return 1
    print(f'{profile}: OK ({", ".join(binaries)})')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
