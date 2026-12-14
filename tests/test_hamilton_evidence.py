"""Reject corrupted archived hardware evidence without requiring GPU access."""
import json
from pathlib import Path
import shutil
import sys
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from check_hamilton_evidence import ARCHIVE, check
from historical_sources import historical_bytes


@pytest.fixture
def archive(tmp_path):
    shutil.copytree(ROOT / ARCHIVE, tmp_path / ARCHIVE)
    metadata = json.loads((tmp_path / ARCHIVE / 'results/comparison-01/periodic_flow_cpu.json').read_text())
    for name in metadata['source_sha256']:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        # Archived runs are verified against their recorded historical source.
        target.write_bytes(historical_bytes(name))
    return tmp_path


def test_recorded_cpu_hip_fields_agree(archive):
    assert check(archive)[3] < 1.e-14


@pytest.mark.parametrize('corruption', ['failed', 'source', 'runtime', 'field', 'median', 'missing'])
def test_corrupt_evidence_rejected(archive, corruption):
    directory = archive / ARCHIVE / 'results/comparison-01'
    path = directory / 'periodic_flow_cuda.json'
    data = json.loads(path.read_text())
    if corruption == 'failed':
        data['results']['passed'] = False
    elif corruption == 'source':
        data['source_sha256']['rkpm/fft.py'] = '0' * 64
    elif corruption == 'runtime':
        path = directory / 'hardware-environment.json'
        data = json.loads(path.read_text())
        data['runtime'] = 'CUDA'
    elif corruption == 'field':
        data['results']['comparisons'][-1]['saturation'][0][0] += .01
    elif corruption == 'median':
        data['results']['comparisons'][0]['runtime_median'] *= 2
    else:
        path.unlink()
    if corruption != 'missing':
        path.write_text(json.dumps(data))
    with pytest.raises((AssertionError, FileNotFoundError)):
        check(archive)
