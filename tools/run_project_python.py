#!/usr/bin/env python3
"""Run with the existing environment named by environment.yml; never install one."""
from pathlib import Path
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ENV_NAME = 'locally-conservative-fft-rkpm'


def project_python():
    override = os.environ.get('RKPM_PYTHON')
    if override:
        path = Path(override).expanduser()
        if not path.is_file():
            raise RuntimeError(f'RKPM_PYTHON does not exist: {path}')
        return str(path)
    if os.environ.get('CONDA_DEFAULT_ENV') == ENV_NAME and os.environ.get('CONDA_PREFIX'):
        path = Path(os.environ['CONDA_PREFIX']) / 'bin/python'
        if path.is_file():
            return str(path)
    for parent in ('miniconda3', 'miniforge3', 'anaconda3', 'mambaforge'):
        path = Path.home() / parent / 'envs' / ENV_NAME / 'bin/python'
        if path.is_file():
            return str(path)
    conda = shutil.which('conda')
    if conda:
        import json
        payload = json.loads(subprocess.check_output([conda, 'env', 'list', '--json']))
        for prefix in payload['envs']:
            if Path(prefix).name == ENV_NAME:
                return str(Path(prefix) / 'bin/python')
    raise RuntimeError('Create the committed environment with conda env create -f environment.yml, '
                       'or set RKPM_PYTHON to its Python executable.')


if __name__ == '__main__':
    try:
        python = project_python()
    except RuntimeError as error:
        raise SystemExit(str(error))
    environment = os.environ.copy()
    for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
        environment.setdefault(key, '1')
    raise SystemExit(subprocess.call([python, *sys.argv[1:]], cwd=ROOT, env=environment))
