"""Check the companion-site link audit in scripts/build_site.py."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('build_site', ROOT/'scripts/build_site.py')
site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)


class SiteTests(unittest.TestCase):
    def check(self, text, extra=()):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'index.html').write_text(text)
            for name in extra:
                (root/name).write_text('ok')
            return site.check_links(root)

    def test_missing_local_anchor_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'missing anchor'):
            self.check('<a href="#absent">broken</a>')
        self.assertEqual(self.check('<a href="#present">valid</a><h2 id="present">Here</h2>'), 1)

    def test_missing_or_escaping_file_is_rejected(self):
        for link in ('missing.pdf', '../outside.html', '/etc/passwd'):
            with self.subTest(link=link), self.assertRaisesRegex(ValueError, 'missing or unsafe link'):
                self.check(f'<a href="{link}">x</a>')

    def test_existing_file_and_external_links_pass(self):
        text = '<a href="main.pdf#page=2">pdf</a><a href="https://example.com/">ext</a>'
        self.assertEqual(self.check(text, extra=('main.pdf',)), 1)


if __name__ == '__main__':
    unittest.main()
