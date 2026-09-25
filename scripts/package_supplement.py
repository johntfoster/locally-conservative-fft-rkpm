#!/usr/bin/env python3
"""Create an offline, revision-preserving reproduction supplement (stdlib + git)."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BUILD_FILES = ('main.pdf', 'main.log', 'main.fls', 'main.aux', 'main.bbl')


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args])


def digest(path):
    return hashlib.sha256(os.readlink(path).encode() if path.is_symlink() else path.read_bytes()).hexdigest()


def inventory(root):
    names = {p for p in git(root, 'ls-files', '-z').decode().split('\0') if p}
    shared = root / '.agent/shared'
    names.update('.agent/shared/' + p for p in git(shared, 'ls-files', '-z').decode().split('\0') if p)
    names.update('paper/build/' + p for p in BUILD_FILES)
    return {p: digest(root / p) for p in sorted(names) if (root / p).is_symlink() or not (root / p).is_dir()}


RESTORE = r'''#!/usr/bin/env python3
"""Verify this supplement and restore an offline checkout; never overwrites a path."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

base = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('destination', type=Path)
a = parser.parse_args()
for name, expected in json.loads((base / 'PAYLOAD.sha256.json').read_text()).items():
    if hashlib.sha256((base / name).read_bytes()).hexdigest() != expected:
        raise SystemExit('Supplement digest mismatch: ' + name)
meta = json.loads((base / 'release.json').read_text())
target = a.destination.resolve()
if target.exists():
    raise SystemExit('Destination must not exist: ' + str(target))
subprocess.run(['git', 'clone', str(base / 'source.bundle'), str(target)], check=True)
subprocess.run(['git', '-C', str(target), 'checkout', '--detach', meta['revision']], check=True)
# Configure only this newly created checkout; never change global protocol policy.
subprocess.run(['git', '-C', str(target), 'config', 'submodule..agent/shared.url', str(base / 'workflow.bundle')], check=True)
subprocess.run(['git', '-C', str(target), '-c', 'protocol.file.allow=always', 'submodule', 'update', '--init'], check=True)
build = target / 'paper/build'
build.mkdir(parents=True, exist_ok=True)
for item in (base / 'build').iterdir():
    shutil.copyfile(item, build / item.name)
manifest = json.loads((base / 'SOURCE.sha256.json').read_text())
for name, expected in manifest.items():
    path = target / name
    content = os.readlink(path).encode() if path.is_symlink() else path.read_bytes()
    if hashlib.sha256(content).hexdigest() != expected:
        raise SystemExit('Restored source digest mismatch: ' + name)
# Git does not preserve checkout mtimes. Equal, documented release timestamps
# prevent spurious freshness failures; byte hashes, not these times, prove identity.
for name in manifest:
    os.utime(target / name, (meta['timestamp'], meta['timestamp']), follow_symlinks=False)
print('Restored and verified', len(manifest), 'files at', meta['revision'])
print('Next: create the conda environment, then make test && make reproduce (see docs/SUPPLEMENT.md).')
'''


def package(root, output):
    root = root.resolve()
    output = output.resolve()
    if output.exists():
        raise ValueError('Refusing to replace existing archive: ' + str(output))
    if git(root, 'status', '--porcelain', '--untracked-files=no').strip():
        raise ValueError('Commit tracked changes before packaging a release')
    revision = git(root, 'rev-parse', 'HEAD').decode().strip()
    timestamp = int(git(root, 'show', '-s', '--format=%ct', 'HEAD').decode())
    shared = root / '.agent/shared'
    pin = git(root, 'rev-parse', 'HEAD:.agent/shared').decode().strip()
    if git(shared, 'rev-parse', 'HEAD').decode().strip() != pin:
        raise ValueError('Initialized workflow does not match the committed submodule pin')
    if git(shared, 'status', '--porcelain', '--untracked-files=no').strip():
        raise ValueError('Workflow has tracked modifications')
    for name in BUILD_FILES:
        if not (root / 'paper/build' / name).is_file():
            raise ValueError('Missing release build file: ' + name)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='rkpm-supplement-') as temporary:
        stage = Path(temporary) / ('rkpm-supplement-' + revision[:12])
        stage.mkdir()
        git(root, 'bundle', 'create', str(stage / 'source.bundle'), 'HEAD')
        git(shared, 'bundle', 'create', str(stage / 'workflow.bundle'), 'HEAD')
        (stage / 'build').mkdir()
        for name in BUILD_FILES:
            shutil.copyfile(root / 'paper/build' / name, stage / 'build' / name)
        (stage / 'restore.py').write_text(RESTORE)
        (stage / 'release.json').write_text(json.dumps({
            'schema_version': 1, 'revision': revision, 'workflow_revision': pin,
            'timestamp': timestamp,
            'scope': 'Committed reachable project/workflow history plus exact manuscript build outputs; no local configuration, credentials, runtime, or downloaded reference PDFs.',
            'freshness': 'Restoration normalizes payload mtimes; SHA-256 establishes byte identity. Rerun make reproduce to establish execution on the receiving machine.'
        }, indent=2) + '\n')
        (stage / 'SOURCE.sha256.json').write_text(json.dumps(inventory(root), indent=2, sort_keys=True) + '\n')
        (stage / 'README.txt').write_text(
            'Offline RKPM reproduction supplement\n\n'
            'Verify the separately supplied archive SHA-256 before extracting.\n'
            'Then: python3 restore.py /absolute/path/to/new-checkout\n'
            'restore.py verifies all package and restored payload bytes.\n'
            'See new-checkout/docs/SUPPLEMENT.md and README.md for environment,\n'
            'reproduction order, numerical parameters, data and licenses.\n'
            'Git bundles retain reachable version history to preserve the exact\n'
            'artifact source revisions. Historical results are not current evidence.\n'
            'Dependency downloads and system LaTeX are not bundled.\n')
        if git(root, 'rev-parse', 'HEAD').decode().strip() != revision or git(root, 'status', '--porcelain', '--untracked-files=no').strip():
            raise ValueError('Candidate changed during packaging; retry on an immutable snapshot')
        payload = {p.relative_to(stage).as_posix(): digest(p) for p in sorted(stage.rglob('*')) if p.is_file()}
        (stage / 'PAYLOAD.sha256.json').write_text(json.dumps(payload, indent=2, sort_keys=True) + '\n')
        # Uncompressed tar is small here and avoids gzip timestamp ambiguity.
        with tarfile.open(output, 'w') as archive:
            for path in [stage] + sorted(stage.rglob('*')):
                info = archive.gettarinfo(str(path), arcname=str(path.relative_to(stage.parent)))
                info.uid = info.gid = 0
                info.uname = info.gname = ''
                info.mtime = timestamp
                info.mode = 0o755 if path.is_dir() else 0o644
                if path.is_file():
                    with path.open('rb') as stream:
                        archive.addfile(info, stream)
                else:
                    archive.addfile(info)
    checksum = digest(output)
    output.with_suffix(output.suffix + '.sha256').write_text(checksum + '  ' + output.name + '\n')
    return revision, checksum


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT, help='Clean committed checkout or frozen snapshot')
    parser.add_argument('--output', type=Path, required=True, help='New tar file, outside tracked publication paths')
    args = parser.parse_args()
    revision, checksum = package(args.root, args.output)
    print(json.dumps({'revision': revision, 'archive': str(args.output.resolve()), 'sha256': checksum}, indent=2))


if __name__ == '__main__':
    main()
