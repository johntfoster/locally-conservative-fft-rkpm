#!/usr/bin/env python3
"""Audit diagnostic-candidate integrity separately from scientific success."""
import hashlib
import json
from pathlib import Path
import sys
try:
    from .run_current_candidate import SCRIPTS
except ImportError:
    from run_current_candidate import SCRIPTS


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(candidate):
    candidate = Path(candidate).resolve()
    manifest = json.loads((candidate / 'manifest.json').read_text())
    if manifest['status'] not in ('passed', 'failed'):
        raise ValueError('candidate run did not finish')
    snapshot = candidate / 'source'
    if [Path(row['command'][-1]).stem for row in manifest['checks']] != list(SCRIPTS):
        raise ValueError('candidate did not run the complete expected check list')
    actual_sources = {p.relative_to(snapshot).as_posix() for directory in ('rkpm', 'validation/scripts')
                      for p in (snapshot / directory).glob('*.py')} | {'requirements.txt', 'environment.yml'}
    if actual_sources != set(manifest['source_hashes']):
        raise ValueError('source inventory does not match manifest')
    actual_outputs = {p.relative_to(snapshot).as_posix()
                      for p in (snapshot / 'validation').rglob('*')
                      if p.is_file() and 'scripts' not in p.parts}
    if actual_outputs != set(manifest['output_hashes']):
        raise ValueError('output inventory does not match manifest')
    for field in ('source_hashes', 'output_hashes'):
        for name, expected in manifest[field].items():
            path = (snapshot / name).resolve()
            if not path.is_relative_to(snapshot) or digest(path) != expected:
                raise ValueError(f'{field}: missing, unsafe or modified {name}')
    for row in manifest['checks']:
        path = (candidate / row['log']).resolve()
        if not path.is_relative_to(candidate) or not path.is_file():
            raise ValueError(f'missing or unsafe log: {row["log"]}')
        if digest(path) != manifest['log_hashes'].get(row['log']):
            raise ValueError(f'log digest mismatch: {row["log"]}')
    if set(manifest['log_hashes']) != {row['log'] for row in manifest['checks']}:
        raise ValueError('log inventory does not match checks')
    failures = [row['command'][-1] for row in manifest['checks'] if row['exit_code'] != 0]
    if manifest['status'] == 'passed' and (failures or manifest['working_source_changed_during_run']
                                          or not manifest['snapshot_matches_working_source_at_start']):
        raise ValueError('inconsistent passed status')
    if manifest.get('runner_sha256') and digest(candidate / 'runner.py') != manifest['runner_sha256']:
        raise ValueError('runner digest mismatch')
    return failures


if __name__ == '__main__':
    failed = verify(sys.argv[1])
    print('Candidate hashes verified; failed scientific commands:', failed)
