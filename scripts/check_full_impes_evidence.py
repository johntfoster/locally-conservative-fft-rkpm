"""Audit complete million-node IMPES trajectories and archived final fields."""
from pathlib import Path
import hashlib
import json
import math
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = Path('validation/hardware/hamilton-full-impes-20260928')
EXPERIMENT = Path('experiments/hamilton_full_impes')
ORDER = [['cuda', 'fft-cg'], ['cpu', 'fft-cg'],
         ['cuda', 'fft-relaxation'], ['cpu', 'fft-relaxation']]
# Fixed published displacement problem; all devices must solve this same case.
EXPECTED_PARAMETERS = {'porosity': 0.2, 'viscosity_ratio': 5.0, 'initial_saturation': 0.05, 'permeability_amplitude': 3.0, 'well_width': 0.07, 'injection_center': [0.25, 0.5], 'production_center': [0.75, 0.5], 'support_radius_in_spacings': 2.5, 'penalty': 20.0, 'cfl': 0.5, 'dt_max': 0.001, 'pressure_rtol': 1e-10}


def check(root=ROOT, verify_fields=False):
    root = Path(root)
    raw = root / ARCHIVE / 'run-01'
    read = lambda name: json.loads((raw/name).read_text())
    protocol, summary = read('protocol.json'), read('summary.json')
    assert summary['passed'] is True
    assert protocol['verification_category'] == summary['verification_category'] == 'implementation'
    assert protocol['runtime'] == 'HIP/ROCm'
    assert protocol['n'] == 1000 and protocol['nodes'] == 1000000
    assert protocol['pressure_coefficients'] == 2000000
    assert protocol['final_time'] == .02 and protocol['repeats'] == 1
    assert protocol['pressure_rtol'] == 1.e-10 and protocol['warmup_final_time'] == 1.e-6
    assert protocol['order'] == ORDER
    assert set(protocol['threads']) == {'OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'}
    assert all(v == '1' for v in protocol['threads'].values())
    assert hashlib.sha256((root/EXPERIMENT/'run.py').read_bytes()).hexdigest() == protocol['wrapper_sha256']
    expected_sources = {str(p.relative_to(root)) for p in (root/'rkpm').glob('*.py')}
    assert set(protocol['source_sha256']) == expected_sources
    for name, digest in protocol['source_sha256'].items():
        assert hashlib.sha256((root/name).read_bytes()).hexdigest() == digest, name
    manifest = json.loads((root/ARCHIVE/'SHA256.json').read_text())
    expected_files = {str(p.relative_to(root/ARCHIVE)) for p in (root/ARCHIVE).rglob('*')
                      if p.is_file() and p.name != 'SHA256.json'}
    assert set(manifest) == expected_files
    for name, digest in manifest.items():
        assert hashlib.sha256((root/ARCHIVE/name).read_bytes()).hexdigest() == digest, name
    rows = {(r['device'], r['solver']): r for r in summary['rows']}
    expected = {tuple(pair) for pair in ORDER}
    assert len(summary['rows']) == 4 and set(rows) == expected
    comparisons = {(r['device'], r['solver']): r for r in summary['comparisons']}
    assert len(summary['comparisons']) == 4 and set(comparisons) == expected
    reference = None
    if verify_fields:
        with np.load(raw/'fields_cpu_fft-cg.npz') as fields:
            reference = {k: fields[k] for k in fields.files}
    baseline_parameters = rows['cpu', 'fft-cg']['parameters']
    assert baseline_parameters == EXPECTED_PARAMETERS, 'displacement parameters changed'
    for device, solver in ORDER:
        row = rows[device, solver]
        assert row == read(f'result_{device}_{solver}.json')
        assert row['passed'] is True and row['n'] == protocol['n']
        assert row['final_time'] == protocol['final_time']
        assert row['parameters'] == baseline_parameters
        assert row['parameters']['pressure_rtol'] == protocol['pressure_rtol']
        assert 0 <= row['max_pressure_residual'] <= protocol['pressure_rtol']
        assert 0 <= row['max_cell_balance'] < 1.e-9
        assert 0 <= row['max_water_mass_error'] < 1.e-11
        assert 0 < row['pressure_seconds'] <= row['runtime_seconds']
        assert math.isfinite(row['runtime_seconds']) and row['setup_seconds'] >= 0
        history = row['history']
        assert len(history) == row['steps'] and row['steps'] > 1
        previous = 0.
        for step in history:
            assert 0 < step['dt'] <= row['parameters']['dt_max']
            assert abs(step['time'] - previous - step['dt']) < 1.e-14
            assert step['time'] > previous
            assert -1.e-10 <= step['saturation_min'] <= step['saturation_max'] <= 1 + 1.e-10
            assert abs(step['water_mass_error']) < 1.e-11
            assert step['pressure_iterations'] > 0
            previous = step['time']
        assert abs(previous - protocol['final_time']) < 1.e-14
        assert sum(s['pressure_iterations'] for s in history) == row['pressure_iterations']
        assert max(abs(s['water_mass_error']) for s in history) == row['max_water_mass_error']
        warm = read(f'warmup_{device}_{solver}.json')
        assert warm['steps'] == 1 and warm['final_time'] == protocol['warmup_final_time']
        assert warm['max_pressure_residual'] <= protocol['pressure_rtol']
        assert warm['max_cell_balance'] < 1.e-9 and warm['max_water_mass_error'] < 1.e-11
        comparison = comparisons[device, solver]
        assert 0 <= comparison['saturation_difference'] < 1.e-8
        assert 0 <= comparison['pressure_difference'] < 1.e-7
        if verify_fields:
            with np.load(raw/f'fields_{device}_{solver}.npz') as fields:
                assert set(fields.files) == {'saturation', 'pressure', 'permeability', 'source'}
                for name in fields.files:
                    assert fields[name].shape == (1000, 1000) and np.all(np.isfinite(fields[name]))
                for name in ('saturation', 'pressure'):
                    difference = float(np.max(abs(fields[name] - reference[name])))
                    assert difference == comparison[name+'_difference']
                for name in ('permeability', 'source'):
                    assert float(np.max(abs(fields[name]-reference[name]))) < 1.e-12
                assert float(fields['saturation'].min()) == history[-1]['saturation_min']
                assert float(fields['saturation'].max()) == history[-1]['saturation_max']
    assert read('completed-cases.json') == summary['rows']
    assert read('progress.json') == {'phase': 'complete', 'passed': True}
    return protocol, rows, comparisons


if __name__ == '__main__':
    from historical_sources import check_historical
    recorded = json.loads((ROOT / ARCHIVE / 'run-01/protocol.json').read_text())
    check_historical(check, recorded['source_sha256'], verify_fields=True)
    print('PASS full million-node IMPES evidence, histories, source hashes and final fields')
