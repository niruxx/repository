import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, 'scripts')
from build import catalog
from plan import discover, version
from snapshot import advance, assemble
from landing import render

cfg = catalog['apps']['orbits']


def fetch(repo, endpoint):
    if endpoint.startswith('commits/'):
        return {'sha': cfg['commit']}
    return dict(draft=False, prerelease=False, tag_name=cfg['version'])


class Pipeline(unittest.TestCase):
    def test_allowlist(self):
        self.assertEqual(len(discover(fetch=fetch)), 4)
        for args in [('bad',), ('orbits', '../'), ('orbits', 'arch', '1;id'),
                     ('orbits', '', '01.0.0'), ('', '', '1.2.3')]:
            with self.assertRaises(ValueError):
                discover(*args, fetch=fetch)

    def test_moved_tag(self):
        with self.assertRaises(ValueError):
            discover(fetch=lambda r, p: dict(fetch(r, p), sha='0' * 40))

    def test_release_order(self):
        self.assertGreater(version('1.10.0'), version('1.9.9'))
        item = dict(version='1.0.0', revision=2, commit='abc')
        self.assertFalse(advance(item, item))
        self.assertTrue(advance(item, dict(item, revision=3)))
        for update in [dict(revision=1), dict(commit='xyz')]:
            with self.assertRaises(ValueError):
                advance(item, dict(item, **update))

    def test_missing(self):
        with patch('snapshot.site', Path('/absent')), patch('pathlib.Path.is_file', return_value=False):
            with self.assertRaises(ValueError):
                assemble(discover(fetch=fetch), {})

    def test_trust(self):
        page = render({t: {'orbits': dict(version='1.2.3', revision=4, commit=cfg['commit'])}
                       for t in cfg['revision']}, 'https://example.org', 'A' * 40)
        for text in ('1.2.3-4', 'DatabaseRequired', 'Signed-By:', 'repo_gpgcheck=1', 'gpgcheck=1'):
            self.assertIn(text, page)

    def test_pins(self):
        for path in Path('.github/workflows').glob('*.yml'):
            for line in path.read_text().splitlines():
                if 'uses: actions/' in line:
                    self.assertRegex(line, r'@[a-f0-9]{40}( |$)')

    def test_restore_retries_reset(self):
        import io
        import tempfile
        from snapshot import download
        with tempfile.TemporaryDirectory() as directory, patch('snapshot.time.sleep'), \
                patch('snapshot.urllib.request.urlopen',
                      side_effect=[ConnectionResetError(), io.BytesIO(b'complete')]) as fetch:
            dest = Path(directory, 'snapshot.json')
            download(dest.name, dest)
            self.assertEqual(fetch.call_count, 2)
            self.assertEqual(dest.read_bytes(), b'complete')
