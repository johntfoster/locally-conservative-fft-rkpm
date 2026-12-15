#!/usr/bin/env python3
"""Record the RKPM reproduction inputs without inventing execution observations."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = {
    'patch_test': 'analytical',
    'manufactured_convergence': 'convergence',
    'cellwise_conservation': 'implementation',
    'stabilization_spectrum': 'implementation',
    'fft_equivalence': 'implementation',
    'buckley_leverett': 'analytical',
    'formulation_comparison': 'implementation',
    'perturbed_sensitivity': 'convergence',
    'fc_darcy_equivalence': 'implementation',
    'fc_darcy_convergence': 'convergence',
    'periodic_flow_cpu': 'implementation',
    'periodic_transport_refinement': 'convergence',
    'pressure_scaling': 'implementation',
    'nitsche_penalty': 'implementation',
}
REQUIRED = (
    'README.md', 'CITATION.cff', 'LICENSE', 'docs/SUPPLEMENT.md',
    'scripts/check_hamilton_evidence.py', 'docs/HAMILTON_GPU.md',
    'scripts/check_scaling_evidence.py', 'scripts/check_full_impes_evidence.py',
    'scripts/historical_sources.py', 'scripts/package_supplement.py',
    'provenance/conda-environment.yml', 'provenance/execution-environment.json',
    'Makefile', 'requirements.txt', 'environment.yml', 'research-project.yml',
    'paper/main.tex', 'paper/defs.tex', 'all.bib', 'docs/FORMULATION.md',
    'paper/generated/results_macros.tex', 'paper/generated/convergence_table.tex',
    'paper/generated/fft_timing_table.tex',
    'paper/generated/formulation_comparison_table.tex',
    'paper/generated/conservation_table.tex', 'figure-style.json',
    'paper/build/main.pdf', 'paper/build/main.log', 'paper/build/main.fls',
    'scripts/plot_validation.py', 'scripts/plot_periodic_flow.py',
    'docs/PERIODIC_FFT_FLOW.md', 'validation/scripts/emit_paper_macros.py',
    'scripts/update_validation_provenance.py', 'scripts/validate_repository.py',
    'scripts/build_site.py', 'provenance/ai_use_statement.tex',
    'tools/update_ai_disclosure.py', 'provenance/ai-use.yml', 'provenance/AI_USE.md',
)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def numerical_inputs(root):
    return sorted({'requirements.txt', 'environment.yml'} | {
        p.relative_to(root).as_posix() for pattern in ('rkpm/*.py', 'validation/scripts/*.py')
        for p in root.glob(pattern)
        if p.relative_to(root).as_posix() != 'validation/scripts/emit_paper_macros.py'})


def publication_inputs(root):
    names = set(REQUIRED)
    names.update(p.relative_to(root).as_posix() for p in (root / 'validation/hardware/hamilton-20260926').rglob('*') if p.is_file())
    for directory in ('validation/hardware/hamilton-scaling-20260926', 'experiments/hamilton_scaling',
                      'validation/hardware/hamilton-full-impes-20260928', 'experiments/hamilton_full_impes',
                      'validation/hardware/hamilton-fc-20261214', 'experiments/hamilton_fc'):
        names.update(p.relative_to(root).as_posix() for p in (root/directory).rglob('*')
                     if p.is_file() and '__pycache__' not in p.parts)
    if (root / 'LICENSES.md').is_file():
        names.add('LICENSES.md')
    names.update(f'validation/{name}.{ext}' for name in ARTIFACTS for ext in ('json', 'csv'))
    for pattern in ('rkpm/*.py', 'validation/scripts/*.py', 'paper/sections/*.tex',
                    'paper/generated/*.tex', 'tests/*.py', 'figures/*.png', 'figures/*.pdf', 'figures/*.pgf'):
        names.update(p.relative_to(root).as_posix() for p in root.glob(pattern))
    return sorted(names)


def load_evidence(root):
    records = {}
    for name, category in ARTIFACTS.items():
        value = json.loads((root / f'validation/{name}.json').read_text())
        if value.get('name') != name or value.get('verification_category') != category:
            raise ValueError(f'{name}: artifact identity/category mismatch')
        revision = value.get('git_revision', '')
        if len(revision) != 40 or any(c not in '0123456789abcdef' for c in revision):
            raise ValueError(f'{name}: missing source revision')
        results = value.get('results')
        if not isinstance(results, dict) or not results:
            raise ValueError(f'{name}: empty results')
        if ('passes' in results and results['passes'] is not True) or ('passed' in results and results['passed'] is not True):
            raise ValueError(f'{name}: recorded scientific check failed')
        if name in ('patch_test', 'cellwise_conservation', 'fft_equivalence', 'buckley_leverett', 'formulation_comparison',
                    'fc_darcy_equivalence', 'fc_darcy_convergence', 'nitsche_penalty') and results.get('passes') is not True:
            raise ValueError(f'{name}: missing required pass criterion')
        if name in ('periodic_flow_cpu', 'periodic_transport_refinement', 'pressure_scaling') and results.get('passed', results.get('passes')) is not True:
            raise ValueError(f'{name}: missing required pass criterion')
        records[name] = value
    revisions = {v['git_revision'] for v in records.values()}
    if len(revisions) != 1:
        raise ValueError('mixed artifact source revisions; rerun the full validation suite')
    revision = revisions.pop()
    tree = subprocess.run(['git', 'cat-file', '-e', f'{revision}^{{commit}}'],
                          cwd=root, text=True, capture_output=True)
    if tree.returncode:
        raise ValueError(f'unknown artifact parent revision: {revision}')
    # Evidence identity is the exact content of every numerical input at run
    # time, recorded by rkpm.artifacts. The parent revision is informational:
    # it lets a run of uncommitted sources be committed with its evidence.
    digests = {json.dumps(v.get('numerical_source_sha256'), sort_keys=True) for v in records.values()}
    if len(digests) != 1:
        raise ValueError('mixed artifact source revisions; rerun the full validation suite')
    recorded = json.loads(digests.pop())
    if not isinstance(recorded, dict) or not recorded:
        raise ValueError('stale numerical evidence: artifacts lack numerical source hashes')
    if set(recorded) != set(numerical_inputs(root)):
        raise ValueError('stale numerical evidence: numerical source inventory changed')
    for name in numerical_inputs(root):
        if sha256(root / name) != recorded[name]:
            raise ValueError(f'stale numerical evidence: {name} differs from the recorded source hash')
    return records


def create_record(root, check_staged=False):
    records = load_evidence(root)
    # The Hamilton CPU/HIP archives are historical evidence of revision
    # 1b1493a and are not reported by the manuscript. They are hashed below as
    # immutable inputs and audited against their recorded source by
    # tests/test_*_evidence.py and validation/scripts/hillman_historical_audit.py.
    names = publication_inputs(root)
    for name in names:
        if not (root / name).is_file():
            raise ValueError(f'missing provenance input: {name}')
    if check_staged:
        tracked = set(subprocess.check_output(['git', 'ls-files', '-z'], cwd=root).decode().split('\0'))
        for name in names:
            if name in tracked:
                staged = subprocess.run(['git', 'show', ':' + name], cwd=root, capture_output=True)
                if staged.returncode or staged.stdout != (root / name).read_bytes():
                    raise ValueError('stage complete publication input before committing: ' + name)
    return {
        'schema_version': 3,
        'project': 'locally-conservative-fft-rkpm',
        'required_environment': {'requirements': 'requirements.txt', 'conda': 'environment.yml'},
        'commands': {name: 'make ' + name for name in ('test', 'validate', 'figures', 'paper', 'provenance', 'validate-repository', 'reproduce', 'site')},
        'execution_provenance': {name: {
            'git_revision': value['git_revision'],
            'verification_category': value['verification_category'],
            'numpy': value.get('numpy', 'not_recorded'),
            'status': 'passed' if value['results'].get('passed', value['results'].get('passes')) is True else 'measurement_only',
            'environment_observation': (
                'The artifact envelope records the driver NumPy version; additional driver '
                'observations, if present, remain in the artifact. The separately recorded '
                'execution environment is provenance/execution-environment.json, included '
                'in this record\'s source hashes; it is not inferred from the NumPy version.'
            ),
        } for name, value in records.items()},
        'sha256': {name: sha256(root / name) for name in names},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-staged', action='store_true')
    args = parser.parse_args()
    record = create_record(ROOT, args.check_staged)
    output = ROOT / 'validation/provenance.yml'
    output.write_text(json.dumps(record, indent=2, sort_keys=True) + '\n')
    print(output.relative_to(ROOT))


if __name__ == '__main__':
    main()
