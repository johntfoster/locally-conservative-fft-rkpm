"""Offline restoration retains source revision identity and detects damaged payloads."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tarfile

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/package_supplement.py'
spec = importlib.util.spec_from_file_location('package_supplement', SCRIPT)
packager = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packager)


def git(root, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME='Package test', GIT_COMMITTER_NAME='Package test',
               GIT_AUTHOR_EMAIL='test@example.invalid', GIT_COMMITTER_EMAIL='test@example.invalid')
    return subprocess.check_output(['git', '-C', str(root), *args], env=env, stderr=subprocess.DEVNULL).decode().strip()


def test_offline_roundtrip_history_and_corruption(tmp_path):
    workflow = tmp_path / 'workflow'
    workflow.mkdir()
    git(workflow, 'init')
    (workflow / 'LICENSE').write_text('test workflow license')
    git(workflow, 'add', '.')
    git(workflow, 'commit', '-m', 'workflow')
    source = tmp_path / 'source'
    source.mkdir()
    git(source, 'init')
    (source / 'solver.py').write_text('old numerical source\n')
    git(source, 'add', '.')
    git(source, 'commit', '-m', 'numerical source')
    evidence_revision = git(source, 'rev-parse', 'HEAD')
    (source / 'solver.py').write_text('current numerical source\n')
    (source / 'dangling-link').symlink_to('deliberately-absent')
    git(source, '-c', 'protocol.file.allow=always', 'submodule', 'add', str(workflow), '.agent/shared')
    git(source, 'add', '.')
    git(source, 'commit', '-m', 'release')
    (source / 'untracked-private.txt').write_text('must not ship')
    git(source, 'config', 'test.private', 'must not ship')
    build = source / 'paper/build'
    build.mkdir(parents=True)
    for name in packager.BUILD_FILES:
        (build / name).write_text('build payload ' + name)
    archive = tmp_path / 'release.tar'
    revision, checksum = packager.package(source, archive)
    assert packager.digest(archive) == checksum
    with tarfile.open(archive) as stream:
        # This archive was just created from this test's controlled fixture.
        stream.extractall(tmp_path / 'unpacked')
    package = next((tmp_path / 'unpacked').iterdir())
    restored = tmp_path / 'restored'
    subprocess.run([sys.executable, str(package / 'restore.py'), str(restored)], check=True, capture_output=True)
    assert git(restored, 'rev-parse', 'HEAD') == revision
    assert git(restored, 'show', evidence_revision + ':solver.py') == 'old numerical source'
    assert not (restored / 'untracked-private.txt').exists()
    assert (restored / 'dangling-link').is_symlink()
    assert (restored / '.agent/shared/LICENSE').read_text() == 'test workflow license'
    assert subprocess.run(['git', '-C', str(restored), 'config', '--get', 'test.private'], capture_output=True).returncode == 1
    assert (restored / 'paper/build/main.pdf').read_bytes() == (build / 'main.pdf').read_bytes()
    with pytest.raises(ValueError, match='replace existing archive'):
        packager.package(source, archive)
    (package / 'source.bundle').write_bytes(b'corrupted bundle')
    rejected = tmp_path / 'rejected'
    result = subprocess.run([sys.executable, str(package / 'restore.py'), str(rejected)], capture_output=True, text=True)
    assert result.returncode != 0 and 'digest mismatch' in result.stderr
    assert not rejected.exists()
