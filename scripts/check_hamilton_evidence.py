"""Validate the archived same-host CPU/HIP experiment without rerunning hardware."""
from pathlib import Path
import hashlib
import json
import statistics
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = Path('validation/hardware/hamilton-20260926')


def check(root=ROOT):
    base = root / ARCHIVE
    result = base / 'results/comparison-01'
    read = lambda name: json.loads((result / name).read_text())
    protocol = read('protocol.json')
    hardware = read('hardware-environment.json')
    assert read('completion.json')['passed'] is True
    assert protocol['runtime'] == hardware['runtime'] == 'HIP/ROCm'
    assert protocol['wrapper_sha256'] == hashlib.sha256((base / 'run_comparison.py').read_bytes()).hexdigest()
    assert hardware['device_properties']['gcnArchName'] == 'gfx1151'
    assert all(v == '1' for v in hardware['thread_environment'].values())
    payloads = {device: read(f'periodic_flow_{device}.json') for device in ('cpu', 'cuda')}
    grids = protocol['grids']
    expected = {(n, solver) for n in grids for solver in ('sparse-lu', 'fft-cg', 'fft-relaxation')}
    rows = {}
    for device, payload in payloads.items():
        assert payload['results']['passed'] is True
        assert payload['verification_category'] == 'implementation'
        assert payload['git_revision'] == hardware['source_revision']
        assert payload['final_time'] == protocol['final_time']
        assert payload['repeats'] == protocol['repeats']
        assert payload['pressure_tolerance'] == 1.e-10
        for path, digest in payload['source_sha256'].items():
            assert hashlib.sha256((root / path).read_bytes()).hexdigest() == digest, path
        records = payload['results']['comparisons']
        rows[device] = {(r['n'], r['solver']): r for r in records}
        assert len(records) == len(expected) and set(rows[device]) == expected
        for row in records:
            assert row['max_cell_balance'] < 1.e-9
            assert row['max_water_mass_error'] < 1.e-11
            assert row['max_pressure_residual'] < 2.e-10
            assert row['saturation_difference_from_sparse'] < 1.e-8
            assert len(row['runtime_samples']) == protocol['repeats']
            assert statistics.median(row['runtime_samples']) == row['runtime_median']
    difference = 0.
    for key in expected:
        cpu, gpu = rows['cpu'][key], rows['cuda'][key]
        assert cpu['parameters'] == gpu['parameters']
        assert cpu['steps'] == gpu['steps'] and cpu['pressure_iterations'] == gpu['pressure_iterations']
        for field in ('saturation', 'pressure'):
            error = float(np.max(np.abs(np.asarray(cpu[field]) - np.asarray(gpu[field]))))
            assert error < 1.e-8, (key, field, error)
            if field == 'saturation':
                difference = max(difference, error)
    return protocol, hardware, rows, difference


if __name__ == '__main__':
    from historical_sources import check_historical
    result = ROOT / ARCHIVE / 'results/comparison-01'
    revision = json.loads((result / 'hardware-environment.json').read_text())['source_revision']
    source_names = set()
    for device in ('cpu', 'cuda'):
        payload = json.loads((result / f'periodic_flow_{device}.json').read_text())
        source_names.update(payload['source_sha256'])
    _, _, _, difference = check_historical(check, source_names, revision=revision)
    print('PASS archived CPU/HIP implementation evidence; maximum cross-device saturation difference:', difference)
