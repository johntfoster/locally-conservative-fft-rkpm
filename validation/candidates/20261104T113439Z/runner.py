#!/usr/bin/env python3
"""Run CPU validation on an isolated, fingerprinted working-source snapshot.

This is diagnostic evidence, not a release or a substitute for make reproduce.
Outputs are never copied over curated artifacts and failed gates are retained.
"""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ('check_patch_test', 'check_manufactured_convergence',
           'check_cellwise_conservation', 'check_stabilization_spectrum',
           'check_fft_equivalence', 'check_buckley_leverett',
           'check_formulation_comparison', 'check_periodic_flow',
           'check_periodic_transport_refinement')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    target = ROOT / 'validation' / 'candidates' / stamp
    target.mkdir(parents=True, exist_ok=False)
    snapshot = target / 'source'
    for directory in ('rkpm', 'validation/scripts'):
        for src in sorted((ROOT / directory).glob('*.py')):
            dst = snapshot / src.relative_to(ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    for name in ('requirements.txt', 'environment.yml'):
        shutil.copy2(ROOT / name, snapshot / name)
    (snapshot / 'validation' / 'failed').mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
               MKL_NUM_THREADS='1', PYTHONHASHSEED='0',
               GIT_CEILING_DIRECTORIES=str(snapshot.parent))
    sources = {p.relative_to(snapshot).as_posix(): sha(p)
               for p in sorted(snapshot.rglob('*')) if p.is_file()}
    before = {name: sha(ROOT / name) for name in sources}
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    results = []
    manifest = dict(kind='isolated current-source diagnostic; not a release',
                    parent_head=head, source_hashes=sources, python=sys.version,
                    platform=platform.platform(), executable=sys.executable,
                    environment={k: env[k] for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS',
                                                       'MKL_NUM_THREADS','PYTHONHASHSEED')},
                    started_utc=stamp, checks=results,
                    status='running', historical_gpu='not rerun; separately attributed',
                    physical_validation='not performed')
    manifest_path = target / 'manifest.json'
    def save():
        manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
    save()
    for name in SCRIPTS:
        command = [sys.executable, 'validation/scripts/' + name + '.py']
        with (target / (name + '.log')).open('w') as log:
            result = subprocess.run(command, cwd=snapshot, env=env, stdout=log,
                                    stderr=subprocess.STDOUT, check=False)
        results.append(dict(command=command, exit_code=result.returncode,
                            log=name + '.log'))
        save()
    after = {name: sha(ROOT / name) if (ROOT / name).is_file() else None for name in sources}
    manifest['working_source_changed_during_run'] = before != after
    manifest['snapshot_matches_working_source_at_start'] = sources == before
    manifest['output_hashes'] = {p.relative_to(snapshot).as_posix(): sha(p)
                                 for p in sorted((snapshot / 'validation').rglob('*'))
                                 if p.is_file() and 'scripts' not in p.parts}
    manifest['status'] = ('passed' if all(c['exit_code'] == 0 for c in results)
                          and before == after and sources == before else 'failed')
    manifest['finished_utc'] = datetime.now(timezone.utc).isoformat()
    save()
    print(target.relative_to(ROOT), manifest['status'], flush=True)
    return 0 if manifest['status'] == 'passed' else 1


if __name__ == '__main__':
    sys.exit(main())
