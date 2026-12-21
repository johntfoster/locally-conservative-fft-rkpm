#!/usr/bin/env python3
"""Fail-closed RKPM evidence, generated-output and manuscript audit.

This infrastructure audit does not replace scientific review or turn ungated
convergence/spectrum measurements into scientific acceptance.
"""
from __future__ import annotations
import csv
from decimal import Decimal, ROUND_HALF_UP
import importlib.util
import json
from pathlib import Path
import re
import sys
import tempfile
from update_validation_provenance import ROOT, ARTIFACTS, create_record, load_evidence


#: Manuscript figures (PGF) and the artifact each one plots.
FIGURE_SOURCES = (('buckley_leverett', 'buckley_leverett'), ('fc_cost', 'fc_darcy_convergence'),
                  ('perturbed_sensitivity', 'perturbed_sensitivity'),
                  ('pressure_scaling', 'pressure_scaling'),
                  ('periodic_displacement', 'periodic_flow_cpu'),
                  ('periodic_solver_timing', 'periodic_flow_cpu'))


def audit_artifacts(root=ROOT):
    records = load_evidence(root)
    for name in ARTIFACTS:
        with (root / f'validation/{name}.csv').open(newline='') as stream:
            rows = list(csv.reader(stream))
        if len(rows) < 2 or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
            raise ValueError(f'{name}: missing or malformed CSV measurements')
    return records


# This fitted rate can vary by a few ulps across BLAS implementations.
# Its only consumer uses \\num with the paper's three-significant-figure
# siunitx setting. Leave all other generated content byte-exact.
WEAK_TRACE_RATE = re.compile(
    r'(?m)^(\\providecommand\{\\SensitivityWeakTraceRate\}\{)'
    r'([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)(\})$'
)


def generated_equivalent(expected, recorded):
    def printed(match):
        value = Decimal(match[2])
        rounded = value.quantize(Decimal(1).scaleb(value.adjusted() - 2),
                                 rounding=ROUND_HALF_UP)
        return f'{match[1]}{rounded.normalize()}{match[3]}'

    return WEAK_TRACE_RATE.sub(printed, expected) == WEAK_TRACE_RATE.sub(printed, recorded)


def audit_generated(root=ROOT):
    path = root / 'validation/scripts/emit_paper_macros.py'
    spec = importlib.util.spec_from_file_location('paper_emitter', path)
    emitter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(emitter)
    payloads = {name: json.loads((root / f'validation/{name}.json').read_text()) for name in ARTIFACTS}
    with tempfile.TemporaryDirectory() as directory:
        for filename, function in (
            ('results_macros.tex', emitter.emit_scalars),
            ('convergence_table.tex', emitter.emit_convergence_table),
            ('conservation_table.tex', emitter.emit_conservation_table),
            ('fft_timing_table.tex', emitter.emit_fft_timing_table),
            ('formulation_comparison_table.tex', emitter.emit_formulation_comparison_table),
        ):
            destination = Path(directory) / filename
            function(payloads, str(destination))
            if filename == 'results_macros.tex':
                emitter.emit_periodic_results(str(destination), payloads)
                emitter.emit_fc_results(str(destination), payloads)
                emitter.emit_hamilton_fc(str(destination))
            if not generated_equivalent(destination.read_text(),
                                        (root / 'paper/generated' / filename).read_text()):
                raise ValueError(f'stale generated manuscript data: {filename}')


def audit_manuscript(root=ROOT):
    pdf = root / 'paper/build/main.pdf'
    log = root / 'paper/build/main.log'
    if not pdf.is_file() or not pdf.read_bytes().startswith(b'%PDF-'):
        raise ValueError('missing or invalid manuscript PDF')
    for figure, source in FIGURE_SOURCES:
        pgf = root / f'figures/{figure}.pgf'
        artifact = root / f'validation/{source}.json'
        if not pgf.is_file() or pgf.stat().st_mtime_ns < artifact.stat().st_mtime_ns:
            raise ValueError(f'figure {figure} is missing or older than its source artifact')
    text = log.read_text(errors='replace')
    if re.search(r'^!|undefined|Fatal error|Emergency stop', text, re.M | re.I):
        raise ValueError('manuscript log contains an error or unresolved reference')
    if 'Output written on' not in text:
        raise ValueError('manuscript log lacks successful PDF output')
    # TeX recorder lists the actual transitive local inputs, including bibliography
    # products; timestamps additionally catch a source edited since the build.
    recorder = root / 'paper/build/main.fls'
    local_inputs = []
    for line in recorder.read_text().splitlines():
        if line.startswith('INPUT '):
            path = Path(line[6:])
            path = (root / path).resolve() if not path.is_absolute() else path.resolve()
            if path.is_relative_to(root.resolve()) and path.is_file():
                local_inputs.append(path)
    if (root / 'paper/main.tex').resolve() not in local_inputs:
        raise ValueError('TeX recorder does not identify this manuscript')
    for path in local_inputs:
        if path.suffix in ('.tex', '.bib', '.png', '.pdf', '.sty', '.pgf') and path.stat().st_mtime_ns > pdf.stat().st_mtime_ns:
            raise ValueError(f'manuscript PDF is older than its input: {path.relative_to(root)}')


def audit_provenance(root=ROOT):
    recorded = json.loads((root / 'validation/provenance.yml').read_text())
    expected = create_record(root)
    if recorded != expected:
        changed = set(recorded.get('sha256', {})) ^ set(expected['sha256'])
        changed.update(name for name, digest in expected['sha256'].items() if recorded.get('sha256', {}).get(name) != digest)
        raise ValueError('provenance drift; regenerate after reproduction: ' + ', '.join(sorted(changed)))


def main():
    for audit in (audit_artifacts, audit_generated, audit_manuscript, audit_provenance):
        audit()
        print('PASS ' + audit.__name__)
    print('PASS RKPM reproduction infrastructure; scientific acceptance is a separate review gate')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError) as error:
        print('FAIL ' + str(error), file=sys.stderr)
        raise SystemExit(1)
