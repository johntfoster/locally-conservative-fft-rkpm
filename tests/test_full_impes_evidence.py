"""Reject incomplete or altered full-trajectory evidence before publication."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from check_full_impes_evidence import ARCHIVE, EXPERIMENT, check
from historical_sources import historical_bytes, historical_tree


def test_missing_full_trajectory_archive_rejected(tmp_path):
    with pytest.raises(FileNotFoundError):
        check(tmp_path)


def test_actual_full_impes_fields(tmp_path):
    recorded = json.loads((ROOT/ARCHIVE/'run-01/protocol.json').read_text())
    protocol, rows, comparisons = check(historical_tree(tmp_path, recorded['source_sha256']),
                                        verify_fields=True)
    assert protocol['nodes'] == 1_000_000
    assert len(rows) == len(comparisons) == 4


@pytest.fixture
def evidence(tmp_path):
    def copy(source, destination):
        if str(source).endswith('.npz'):
            try:
                return os.link(source, destination)
            except OSError:  # tmp_path on another filesystem (e.g. the dev container)
                pass
        return shutil.copy2(source, destination)
    shutil.copytree(ROOT/ARCHIVE, tmp_path/ARCHIVE, copy_function=copy)
    target = tmp_path/EXPERIMENT/'run.py'
    target.parent.mkdir(parents=True)
    shutil.copy2(ROOT/EXPERIMENT/'run.py', target)
    protocol = json.loads((tmp_path/ARCHIVE/'run-01/protocol.json').read_text())
    for name in protocol['source_sha256']:
        target = tmp_path/name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(historical_bytes(name))
    return tmp_path


def rehash_archive(root):
    archive = root/ARCHIVE
    manifest = {str(p.relative_to(archive)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in archive.rglob('*') if p.is_file() and p.name != 'SHA256.json'}
    (archive/'SHA256.json').write_text(json.dumps(manifest))


@pytest.mark.parametrize('corruption', [
    'source', 'field', 'missing_field', 'missing_case', 'failed',
    'truncated_history', 'final_time', 'residual', 'mass_error', 'timing',
    'iterations', 'summary_disagrees', 'final_difference',
])
def test_full_impes_rejects_corruption(evidence, corruption):
    raw = evidence/ARCHIVE/'run-01'
    if corruption == 'source':
        (evidence/'rkpm/fft.py').write_text('changed numerical source\n')
    elif corruption in ('field', 'missing_field'):
        path = raw/'fields_cuda_fft-cg.npz'
        path.unlink()  # Preserve the original inode behind the fixture hardlink.
        if corruption == 'field':
            path.write_bytes(b'corrupt field')
    else:
        path = raw/'summary.json'
        summary = json.loads(path.read_text())
        row = summary['rows'][0]
        if corruption == 'missing_case':
            summary['rows'].pop()
        elif corruption == 'failed':
            summary['passed'] = False
        elif corruption == 'truncated_history':
            row['history'].pop()
        elif corruption == 'final_time':
            row['history'][-1]['time'] -= .001
        elif corruption == 'residual':
            row['max_pressure_residual'] = 1.e-8
        elif corruption == 'mass_error':
            row['history'][0]['water_mass_error'] = 1.e-5
        elif corruption == 'timing':
            row['runtime_seconds'] = row['pressure_seconds']/2
        elif corruption == 'iterations':
            row['pressure_iterations'] += 1
        elif corruption == 'summary_disagrees':
            row['setup_seconds'] += 1
        elif corruption == 'final_difference':
            summary['comparisons'][0]['saturation_difference'] = 1.e-4
        path.write_text(json.dumps(summary))
        if corruption != 'summary_disagrees':
            # Deliberately keep duplicate records consistent to exercise the
            # scientific checks independently of record and transport hashes.
            (raw/f"result_{row['device']}_{row['solver']}.json").write_text(json.dumps(row))
            (raw/'completed-cases.json').write_text(json.dumps(summary['rows']))
        rehash_archive(evidence)
    with pytest.raises((AssertionError, FileNotFoundError)):
        check(evidence)


def test_consistently_changed_problem_rejected(evidence):
    raw = evidence/ARCHIVE/'run-01'
    summary = json.loads((raw/'summary.json').read_text())
    for row in summary['rows']:
        row['parameters']['cfl'] = .25
        (raw/f"result_{row['device']}_{row['solver']}.json").write_text(json.dumps(row))
    (raw/'summary.json').write_text(json.dumps(summary))
    (raw/'completed-cases.json').write_text(json.dumps(summary['rows']))
    rehash_archive(evidence)
    with pytest.raises(AssertionError, match='displacement parameters changed'):
        check(evidence)
