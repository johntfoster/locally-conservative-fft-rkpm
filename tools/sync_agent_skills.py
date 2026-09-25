#!/usr/bin/env python3
"""Expose the pinned skill catalog to editor harnesses without divergent copies."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    controller = ROOT / 'tools/agentctl'
    if not controller.is_file():
        raise SystemExit('Initialize the pinned workflow: git submodule update --init --recursive')
    catalog = json.loads(subprocess.check_output([str(controller), 'skills', '--json'], cwd=ROOT))
    profile = json.loads((ROOT / 'agent-profile.json').read_text())
    if not args.check:
        # Exercise the pinned router/installer on an ignored staging directory first.
        command = [str(controller), 'activate', 'codex', '--target', '.agent-runtime/skill-sync']
        for skill in catalog:
            command.extend(['--skill', skill['name']])
        subprocess.run(command, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    failures = []
    for harness, config in profile['harnesses'].items():
        target = ROOT / config['skills_dir']
        for skill in catalog:
            source = (ROOT / skill['path']).parent
            local = ROOT / '.github/skills' / skill['name']
            if local.is_dir() and not local.is_symlink():
                source = local  # Preserve repository-owned overrides of shared guidance.
            destination = target / skill['name']
            if destination == source:
                if not (source / 'SKILL.md').is_file():
                    failures.append(str(source.relative_to(ROOT)))
                continue
            if not args.check:
                target.mkdir(parents=True, exist_ok=True)
                if destination.is_symlink():
                    if destination.resolve() == source.resolve():
                        continue
                    destination.unlink()
                elif destination.exists():
                    # Never replace authored/copied skills without review.
                    failures.append(f'{destination.relative_to(ROOT)} is not a managed symlink')
                    continue
                destination.symlink_to(os.path.relpath(source, target), target_is_directory=True)
            if not (destination / 'SKILL.md').is_file() or destination.resolve() != source.resolve():
                failures.append(str(destination.relative_to(ROOT)))
    if failures:
        raise SystemExit('Skill discovery failures:\n' + '\n'.join(failures))
    subprocess.run([str(controller), 'check'], cwd=ROOT, check=True)
    print(f'{len(catalog)} skills reachable in all {len(profile["harnesses"])} harness directories')


if __name__ == '__main__':
    main()
