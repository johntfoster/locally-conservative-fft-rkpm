"""Fail-closed audit of the archived same-host million-node pressure study."""
from pathlib import Path
import hashlib
import json
import statistics
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = Path('validation/hardware/hamilton-scaling-20260926')
EXPERIMENT = Path('experiments/hamilton_scaling')


def check(root=ROOT, verify_fields=False):
    raw = root / ARCHIVE / 'pressure-01'
    read = lambda name: json.loads((raw / name).read_text())
    protocol, summary, audit = (read(n) for n in ('protocol.json', 'summary.json', 'field-audit.json'))
    assert summary['passed'] is True and audit['passed'] is True
    assert protocol['runtime'] == 'HIP/ROCm'
    assert protocol['verification_category'] == summary['verification_category'] == 'implementation'
    assert protocol['pressure_rtol'] == 1.e-10
    assert protocol['repeats'] == 3 and protocol['grids'] == [64, 128, 256, 512, 1000]
    assert all(v == '1' for v in protocol['threads'].values())
    assert hashlib.sha256((root / EXPERIMENT / 'run.py').read_bytes()).hexdigest() == protocol['wrapper_sha256']
    assert hashlib.sha256((root / EXPERIMENT / 'audit_fields.py').read_bytes()).hexdigest() == audit['audit_source_sha256']
    for name, digest in protocol['source_sha256'].items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, name
    for name, digest in audit['sha256'].items():
        path = raw / name
        # Fields are required in the publication archive; hashes establish identity.
        assert path.is_file(), name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, name
    rows = {(r['n'], r['device'], r['method']): r for r in summary['rows']}
    expected = {(n, device, method) for n in protocol['grids']
                for device in ('cpu', 'cuda') for method in ('cg', 'relaxation')}
    assert set(rows) == expected and len(summary['rows']) == len(expected)
    field_checks = {(r['n'], r['method']): r for r in audit['checks']}
    assert set(field_checks) == {(n, m) for n in protocol['grids'] for m in ('cg', 'relaxation')}
    for n in protocol['grids']:
        reference = None
        if verify_fields:
            with np.load(raw / f'fields_{n}_cpu_cg.npz') as arrays:
                reference = arrays['pressure']
        for method in ('cg', 'relaxation'):
            c, g = [rows[n, d, method] for d in ('cpu', 'cuda')]
            fields = []
            for row in (c, g):
                assert row['passed'] is True and row['nodes'] == n*n and row['pressure_coefficients'] == 2*n*n
                assert len(row['runtime_samples']) == protocol['repeats']
                assert all(np.isfinite(t) and t > 0 for t in row['runtime_samples'])
                assert statistics.median(row['runtime_samples']) == row['runtime_median']
                assert max(row['residuals']) <= protocol['pressure_rtol']
                assert row['balance_max'] < protocol['balance_tolerance']
                assert row['operator_relative_error'] < protocol['operator_relative_tolerance']
                assert row['pressure_difference_from_cpu_cg'] < protocol['field_tolerance']
                if verify_fields:
                    with np.load(raw / f"fields_{n}_{row['device']}_{method}.npz") as arrays:
                        pressure = arrays['pressure']
                    assert pressure.shape == (n, n) and np.all(np.isfinite(pressure))
                    assert float(np.max(abs(pressure-reference))) == row['pressure_difference_from_cpu_cg']
                    fields.append(pressure)
            assert c['iterations'] == g['iterations']
            entry = field_checks[n, method]
            assert entry['passed'] is True
            assert entry['cpu_gpu_pressure_difference'] == g['cpu_gpu_pressure_difference'] < protocol['field_tolerance']
            if verify_fields:
                assert float(np.max(abs(fields[0]-fields[1]))) == entry['cpu_gpu_pressure_difference']
    return protocol, rows


if __name__ == '__main__':
    from historical_sources import check_historical
    recorded = json.loads((ROOT / ARCHIVE / 'pressure-01/protocol.json').read_text())
    check_historical(check, recorded['source_sha256'], verify_fields=True)
    print('PASS million-node pressure evidence, raw field hashes and independently recomputed field differences')
