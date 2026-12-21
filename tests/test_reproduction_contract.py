"""Fail-closed reproduction checks using isolated evidence and Git history."""
import importlib.util
import json
from pathlib import Path
import shutil
import os
import subprocess
import sys
import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import update_validation_provenance as provenance
import validate_repository as audit
import build_site as site


def git(root, *args):
    return subprocess.check_output(['git', *args], cwd=root, stderr=subprocess.DEVNULL).decode().strip()


@pytest.fixture
def evidence(tmp_path):
    root = tmp_path
    git(root, 'init')
    git(root, 'config', 'user.email', 'test@example.invalid')
    git(root, 'config', 'user.name', 'Test')
    for name in provenance.REQUIRED:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('fixture\n')
    (root / 'rkpm').mkdir()
    (root / 'validation/scripts/setup_metadata.py').write_text('support_factor = 2.0\n')
    # Include the separately archived hardware evidence now required for publication.
    archive = Path('validation/hardware/hamilton-20260926')
    shutil.copytree(SCRIPTS.parent / archive, root / archive)
    hardware = json.loads((root / archive / 'results/comparison-01/periodic_flow_cpu.json').read_text())
    for name in hardware['source_sha256']:
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SCRIPTS.parent / name, target)
    # Preserve actual archived large-grid evidence; hard-link only immutable binary fields.
    scaling = Path('validation/hardware/hamilton-scaling-20260926')
    def copy_scaling(source, destination):
        if str(source).endswith('.npz'):
            try:
                return os.link(source, destination)
            except OSError:  # tmp_path on another filesystem (e.g. the dev container)
                pass
        return shutil.copy2(source, destination)
    shutil.copytree(SCRIPTS.parent / scaling, root / scaling, copy_function=copy_scaling)
    experiment = Path('experiments/hamilton_scaling')
    for name in ('run.py', 'audit_fields.py'):
        target = root / experiment / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SCRIPTS.parent / experiment / name, target)
    recorded = json.loads((root / scaling / 'pressure-01/protocol.json').read_text())
    for name in recorded['source_sha256']:
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SCRIPTS.parent / name, target)
    full = Path('validation/hardware/hamilton-full-impes-20260928')
    shutil.copytree(SCRIPTS.parent / full, root / full, copy_function=copy_scaling)
    wrapper = Path('experiments/hamilton_full_impes/run.py')
    (root / wrapper).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SCRIPTS.parent / wrapper, root / wrapper)
    git(root, 'add', '.', ':(glob,exclude)**/*.npz')
    git(root, 'commit', '-m', 'fixture source')
    revision = git(root, 'rev-parse', 'HEAD')
    hashes = {name: provenance.sha256(root / name) for name in provenance.numerical_inputs(root)}
    for name, category in provenance.ARTIFACTS.items():
        (root / f'validation/{name}.json').write_text(json.dumps({
            'name': name, 'verification_category': category, 'git_revision': revision,
            'numerical_source_sha256': hashes,
            'results': {'passes': True} if name not in ('manufactured_convergence', 'stabilization_spectrum') else {'measured': 1},
        }))
        (root / f'validation/{name}.csv').write_text('x,error\n1,0\n')
    return root


def test_measurements_not_promoted_to_passes(evidence):
    record = provenance.create_record(evidence)
    assert record['execution_provenance']['manufactured_convergence']['status'] == 'measurement_only'
    assert record['execution_provenance']['stabilization_spectrum']['status'] == 'measurement_only'


def test_changed_numerical_source_rejected(evidence):
    source = evidence / 'rkpm/spectral_pressure.py'
    source.write_text(source.read_text() + '\n# Deliberate provenance corruption.\n')
    with pytest.raises(ValueError, match='stale numerical evidence'):
        provenance.load_evidence(evidence)



def test_changed_validation_helper_rejected(evidence):
    # The committed helper is accepted, but changing an imported setup value
    # must invalidate numerical evidence even when check_*.py is unchanged.
    provenance.load_evidence(evidence)
    (evidence / 'validation/scripts/setup_metadata.py').write_text('support_factor = 4.0\n')
    with pytest.raises(ValueError, match=r'stale numerical evidence: validation/scripts/setup_metadata\.py differs'):
        provenance.load_evidence(evidence)


@pytest.mark.parametrize('change', ['add', 'delete'])
def test_validation_helper_inventory_change_rejected(evidence, change):
    if change == 'add':
        (evidence / 'validation/scripts/extra_setup.py').write_text('seed = 7\n')
    else:
        (evidence / 'validation/scripts/setup_metadata.py').unlink()
    with pytest.raises(ValueError, match='source inventory changed'):
        provenance.load_evidence(evidence)


def test_mixed_revisions_rejected(evidence):
    path = evidence / 'validation/patch_test.json'
    data = json.loads(path.read_text())
    data['git_revision'] = '0' * 40
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match='mixed artifact'):
        provenance.load_evidence(evidence)


def test_failed_scientific_gate_rejected(evidence):
    path = evidence / 'validation/patch_test.json'
    data = json.loads(path.read_text())
    data['results']['passes'] = False
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match='scientific check failed'):
        provenance.load_evidence(evidence)


def test_missing_required_input_rejected(evidence):
    (evidence / 'figure-style.json').unlink()
    with pytest.raises(ValueError, match='missing provenance input'):
        provenance.create_record(evidence)


def test_manifest_cannot_omit_hashed_file(evidence):
    record = provenance.create_record(evidence)
    del record['sha256']['paper/main.tex']
    (evidence / 'validation/provenance.yml').write_text(json.dumps(record))
    with pytest.raises(ValueError, match='provenance drift'):
        audit.audit_provenance(evidence)


def test_modified_artifact_rejected_by_hash(evidence):
    record = provenance.create_record(evidence)
    (evidence / 'validation/provenance.yml').write_text(json.dumps(record))
    (evidence / 'validation/patch_test.csv').write_text('x,error\n1,999\n')
    with pytest.raises(ValueError, match='provenance drift'):
        audit.audit_provenance(evidence)


def test_site_rejects_missing_or_escaping_links(tmp_path):
    (tmp_path / 'index.html').write_text('<a href="missing.pdf">PDF</a>')
    with pytest.raises(ValueError, match='missing or unsafe link'):
        site.check_links(tmp_path)
    (tmp_path / 'index.html').write_text('<a href="../outside">escape</a>')
    with pytest.raises(ValueError, match='missing or unsafe link'):
        site.check_links(tmp_path)


def test_emitter_refuses_explicit_failure(monkeypatch):
    path = SCRIPTS.parent / 'validation/scripts/emit_paper_macros.py'
    spec = importlib.util.spec_from_file_location('contract_test_emitter', path)
    emitter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(emitter)
    monkeypatch.setattr(emitter.artifacts, 'load', lambda name: {
        'results': {'passes': name != 'patch_test'}})
    with pytest.raises(SystemExit, match='failed validation artifacts: patch_test'):
        emitter.load_all()


def test_emitter_does_not_invent_measurement_thresholds(monkeypatch):
    path = SCRIPTS.parent / 'validation/scripts/emit_paper_macros.py'
    spec = importlib.util.spec_from_file_location('contract_test_emitter', path)
    emitter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(emitter)
    monkeypatch.setattr(emitter.artifacts, 'load', lambda name: {'results': {'measurement': 1}})
    assert set(emitter.load_all()) == set(emitter.REQUIRED_ARTIFACTS)


def test_deleted_numerical_source_rejected(evidence):
    (evidence / 'rkpm/spectral_pressure.py').unlink()
    with pytest.raises(ValueError, match='source inventory changed'):
        provenance.load_evidence(evidence)


def test_manuscript_audit_requires_current_error_free_build(evidence):
    import os
    pdf = evidence / 'paper/build/main.pdf'
    log = evidence / 'paper/build/main.log'
    fls = evidence / 'paper/build/main.fls'
    pdf.write_bytes(b'%PDF-1.5\nfixture')
    log.write_text('Output written on paper/build/main.pdf (1 page).\n')
    fls.write_text('INPUT paper/main.tex\n')
    source = evidence / 'paper/main.tex'
    for name, origin in audit.FIGURE_SOURCES:
        figure = evidence / f'figures/{name}.pgf'
        figure.parent.mkdir(parents=True, exist_ok=True)
        figure.write_text('% fixture\n')
        artifact = evidence / f'validation/{origin}.json'
        os.utime(artifact, ns=(1_000_000_000, 1_000_000_000))
        os.utime(figure, ns=(2_000_000_000, 2_000_000_000))
    os.utime(source, ns=(2_000_000_000, 2_000_000_000))
    os.utime(pdf, ns=(3_000_000_000, 3_000_000_000))
    audit.audit_manuscript(evidence)
    log.write_text('Output written on main.pdf\nLaTeX Warning: Reference X undefined\n')
    with pytest.raises(ValueError, match='unresolved reference'):
        audit.audit_manuscript(evidence)
    log.write_text('Output written on main.pdf\n')
    os.utime(source, ns=(4_000_000_000, 4_000_000_000))
    with pytest.raises(ValueError, match='PDF is older'):
        audit.audit_manuscript(evidence)


def test_direct_emitters_cannot_bypass_failure_guard(tmp_path):
    path = SCRIPTS.parent / 'validation/scripts/emit_paper_macros.py'
    spec = importlib.util.spec_from_file_location('contract_test_emitter', path)
    emitter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(emitter)
    payloads = {'patch_test': {'results': {'passes': False}}}
    for function in (emitter.emit_scalars, emitter.emit_convergence_table, emitter.emit_conservation_table):
        with pytest.raises(SystemExit, match='failed validation artifacts'):
            function(payloads, str(tmp_path / 'must-not-exist.tex'))
    assert not (tmp_path / 'must-not-exist.tex').exists()


def test_failed_comparison_blocks_all_manuscript_outputs(monkeypatch, tmp_path):
    path = SCRIPTS.parent / 'validation/scripts/emit_paper_macros.py'
    spec = importlib.util.spec_from_file_location('contract_test_emitter', path)
    emitter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(emitter)
    payloads = {name: {'results': {'passes': name != 'formulation_comparison'}}
                for name in emitter.REQUIRED_ARTIFACTS}
    monkeypatch.setattr(emitter.artifacts, 'load', lambda name: payloads[name])
    with pytest.raises(SystemExit, match='formulation_comparison'):
        emitter.load_all()
    for function in (emitter.emit_scalars, emitter.emit_convergence_table,
                     emitter.emit_conservation_table, emitter.emit_fft_timing_table,
                     emitter.emit_formulation_comparison_table):
        with pytest.raises(SystemExit, match='formulation_comparison'):
            function(payloads, str(tmp_path / 'forbidden.tex'))
    assert not (tmp_path / 'forbidden.tex').exists()


@pytest.mark.parametrize('name', ['periodic_flow_cpu', 'periodic_transport_refinement'])
def test_failed_periodic_evidence_cannot_enter_manuscript(name, tmp_path):
    path = SCRIPTS.parent / 'validation/scripts/emit_paper_macros.py'
    spec = importlib.util.spec_from_file_location('periodic_contract_emitter', path)
    emitter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(emitter)
    payloads = {name: {'results': {'passed': False}}}
    output = tmp_path / 'forbidden.tex'
    with pytest.raises(SystemExit, match='failed validation artifacts'):
        emitter.emit_scalars(payloads, str(output))
    assert not output.exists()
    complete = {key: {'results': {'passed': key != name}}
                for key in ('periodic_flow_cpu', 'periodic_transport_refinement')}
    with pytest.raises(SystemExit, match='periodic flow/refinement must pass'):
        emitter.emit_periodic_results(str(output), complete)
    assert not output.exists()
