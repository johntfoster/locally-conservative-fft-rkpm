#!/usr/bin/env python3
"""Build a local RKPM companion site from audited reproduction products.

The inherited Biot HTML is not a source of scientific content for this paper.
No deployment or publication is performed by this command.
"""
from __future__ import annotations
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import shutil
import tempfile
from urllib.parse import unquote, urlsplit
from update_validation_provenance import ROOT, sha256
from validate_repository import audit_artifacts, audit_generated, audit_manuscript, audit_provenance

OUTPUT = ROOT / '.agent-runtime/site'


class Links(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.links = []
        self.anchors = set()
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ('href', 'src') and value:
                self.links.append(value)
            elif key in ('id', 'name') and value:
                self.anchors.add(value)


def check_links(site):
    count = 0
    for page in site.glob('*.html'):
        parsed_page = Links(page.read_text())
        for link in parsed_page.links:
            parsed = urlsplit(link)
            if parsed.scheme or parsed.netloc:
                continue
            if not parsed.path:
                # Same-page fragment: the anchor must exist on this page.
                if parsed.fragment and unquote(parsed.fragment) not in parsed_page.anchors:
                    raise ValueError(f'{page.name}: missing anchor {link}')
                count += 1
                continue
            target = (page.parent / unquote(parsed.path)).resolve()
            if not target.is_relative_to(site.resolve()) or not target.is_file():
                raise ValueError(f'{page.name}: missing or unsafe link {link}')
            count += 1
    return count


def build(root=ROOT, output=OUTPUT):
    for audit in (audit_artifacts, audit_generated, audit_manuscript, audit_provenance):
        audit(root)
    provenance = json.loads((root / 'validation/provenance.yml').read_text())
    project = json.loads((root / 'research-project.yml').read_text())
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='rkpm-site-', dir=output.parent) as temporary:
        stage = Path(temporary)
        for name, digest in provenance['sha256'].items():
            source = root / name
            destination = stage / 'sources' / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
            if sha256(destination) != digest:
                raise ValueError(f'stale packaged source: {name}')
        shutil.copy2(root / 'validation/provenance.yml', stage / 'provenance.json')
        rows = ''.join(
            '<tr><td>' + html.escape(name) + '</td><td>' + html.escape(value['verification_category']) +
            '</td><td>' + html.escape(value['status']) + '</td><td><a href="sources/validation/' +
            name + '.json">JSON</a> · <a href="sources/validation/' + name + '.csv">CSV</a></td></tr>'
            for name, value in provenance['execution_provenance'].items())
        links = ''.join('<li><a href="sources/' + html.escape(name, quote=True) + '">' +
                        html.escape(name) + '</a></li>' for name in provenance['sha256'])
        title = html.escape(project['title'])
        (stage / 'index.html').write_text('''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><title>''' + title + '''</title>
<style>body{font:17px system-ui;max-width:1000px;margin:3em auto;padding:0 1em;line-height:1.6}td,th{text-align:left;padding:.4em}img{max-width:100%}</style>
<h1>''' + title + '''</h1>
<p><a href="sources/paper/build/main.pdf">Manuscript PDF</a> · <a href="provenance.json">SHA-256 provenance</a></p>
<h2>Reproduction</h2><p>Install the recorded Python requirements and LaTeX toolchain, then run <code>make test</code> and <code>make reproduce</code>.</p>
<p>The table distinguishes recorded pass criteria from measurements without a pass threshold. Infrastructure checks do not establish scientific or reviewer acceptance. FFT evidence concerns CPU operator equivalence, not a device-resident solver.</p>
<table><thead><tr><th>Check</th><th>Category</th><th>Recorded status</th><th>Evidence</th></tr></thead><tbody>''' + rows + '''</tbody></table>
<h2>Recorded transport profile</h2><img src="sources/figures/buckley_leverett.png" alt="Buckley–Leverett validation profile; see manuscript for parameters and interpretation">
<h2>Matching reproduction files</h2><ul>''' + links + '</ul></html>')
        (stage / '.nojekyll').touch()
        count = check_links(stage)
        # Replace only this command's generated local output after validation.
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(stage, output)
    print(f'PASS {count} local links and matching hashed reproduction files')
    print(f'Local site: {output}')


if __name__ == '__main__':
    build()
