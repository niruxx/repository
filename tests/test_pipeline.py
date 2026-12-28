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
    return dict(draft=False, prerelease=False, tag_name=cfg.get('tag', cfg['version']))


class Pipeline(unittest.TestCase):
    def test_allowlist(self):
        self.assertEqual(len(discover('orbits', fetch=fetch)), 2)
        for args in [('bad',), ('orbits', '../'), ('orbits', 'arch', '1;id'),
                     ('orbits', '', '01.0.0'), ('', '', '1.2.3')]:
            with self.assertRaises(ValueError):
                discover(*args, fetch=fetch)

    def test_moved_tag(self):
        with self.assertRaises(ValueError):
            discover('orbits', fetch=lambda r, p: dict(fetch(r, p), sha='0' * 40))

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
                assemble(discover('orbits', fetch=fetch), {})

    def test_trust(self):
        page = render({t: {'orbits': dict(version='1.2.3', revision=4, commit=cfg['commit'])}
                       for t in cfg['revision']}, 'https://example.org', 'A' * 40)
        for text in ('1.2.3-4', 'DatabaseRequired', 'repo_gpgcheck=1', 'gpgcheck=1'):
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

    def test_restore_drops_retired_targets(self):
        import hashlib
        import json
        import tempfile
        import snapshot
        payload = b'package'
        sha = hashlib.sha256(payload).hexdigest()
        names = ['arch/x86_64/a.pkg.tar.zst', 'debian/pool/a.deb', 'ubuntu/dists/resolute/InRelease', 'index.html']
        state = json.dumps(dict(active={t: {'orbits': {}} for t in ('arch', 'debian', 'ubuntu', 'fedora')},
                                files={n: sha for n in names})).encode()
        requested = []
        def download(name, dest):
            requested.append(name)
            dest.write_bytes(state if name == 'snapshot.json' else payload)
        with tempfile.TemporaryDirectory() as folder, patch('snapshot.site', Path(folder).resolve()), \
                patch('snapshot.run'), patch('snapshot.download', side_effect=download):
            self.assertEqual(set(snapshot.restore()), {'arch', 'fedora'})
        self.assertEqual(requested, ['snapshot.json', 'snapshot.json.sig', names[0], names[3]])

    def test_preview_pin_and_artifact(self):
        from build import release_asset
        app = catalog['apps']['flamenco-shell']
        asset = release_asset('flamenco-shell', 'arch')
        record = dict(draft=False, prerelease=True, tag_name=app['tag'],
                      assets=[dict(name=asset['file'], digest='sha256:' + asset['sha256'])])
        def lookup(repo, path):
            return [record] if path.startswith('releases') else {'sha': app['commit']}
        self.assertEqual(len(discover('flamenco-shell', 'arch', fetch=lookup)), 1)
        record['assets'][0]['digest'] = 'wrong'
        with self.assertRaises(ValueError):
            discover('flamenco-shell', 'arch', fetch=lookup)
        self.assertLess(version('1.0.0-rc1'), version('1.0.0'))

    def test_release_candidate_versions(self):
        from metadata import identity
        self.assertEqual(identity('orbits', 'arch', '1.0.0-rc2', 1),
                         ('arch/x86_64/orbits-1.0.0rc2-1-any.pkg.tar.zst', '1.0.0rc2-1'))
        self.assertEqual(identity('orbits', 'fedora', '1.0.0-rc2', 1),
                         ('fedora/45/x86_64/orbits-1.0.0~rc2-1.fc45.noarch.rpm', '1.0.0~rc2-1.fc45'))

    def test_changes_match_version(self):
        from landing import changes
        for app in ('athena', 'channex', 'flamenco-shell', 'orbits'):
            self.assertIn('All changes', changes(app, catalog['apps'][app]['version']))
            self.assertEqual(changes(app, '0.0.1'), '')
        self.assertEqual(changes('biri', catalog['apps']['biri']['version']), '')

    def test_package_browser(self):
        from metadata import identity
        active = {}
        for name, app in catalog['apps'].items():
            for target, revision in app['revision'].items():
                item = dict(version=app['version'], revision=revision, commit=app['commit'])
                active.setdefault(target, {})[name] = item
                self.assertIn(name, identity(name, target, app['version'], revision)[0])
        page = render(active, 'https://example.org', 'F' * 40)
        self.assertEqual(page.count('<article data-panel='), 19)
        self.assertEqual(page.count('class="shots"'), 14)
        self.assertEqual(page.count('alt="Athena — Discover software"'), 2)
        self.assertEqual(page.count('class="changes"'), 8)
        self.assertIn('What’s new in 5.0.0 RC2', page)
        self.assertEqual(page.count('RPM built for Fedora'), 1)
        self.assertIn('Keyring files', page)
        self.assertIn('sudo pacman -Syu nightowls/athena', page)
        self.assertIn('sudo dnf --refresh install athena', page)
        self.assertIn('KDE Rounded Corners', page)
        self.assertIn('sudo pacman -Syu nightowls/kwin-effect-rounded-corners', page)
        self.assertIn('sudo dnf --refresh install kwin-effect-rounded-corners', page)
        self.assertIn('kwin-effect-rounded-corners-git', page)
        self.assertIn('kwin-effect-roundcorners', page)
        self.assertIn('sudo pacman -Syu nightowls/plasma6-wallpapers-kinora', page)
        self.assertIn('sudo dnf --refresh install plasma6-wallpapers-kinora', page)
        self.assertIn('id="i-plasma6-wallpapers-kinora"', page)
        self.assertIn('Conflicts with Niri', page)
        self.assertEqual(page.count('href="https://github.com/barrulus/biri"'), 2)
        self.assertEqual(page.count('niruxx’s fork of Biri'), 2)
        self.assertIn('sudo pacman -Syu nightowls/tokamak-kde-session-self-contained<', page)
        self.assertIn('sudo dnf --refresh install tokamak-kde-session<', page)
        self.assertEqual(page.count('alt="Tokamak — Tokamak dark"'), 2)
        for retired in ('debian', 'ubuntu', 'sudo apt'):
            self.assertNotIn(retired, page.lower())
        self.assertIn('sudo pacman -Syu nightowls/biri', page)
        self.assertNotIn('@@', page)

    def test_keyring(self):
        from landing import bootstrap
        from hashlib import sha256
        app = 'nightowls-keyring'
        self.assertEqual(discover(app, fetch=self.fail), [dict(app=app, target='arch')])
        with self.assertRaises(ValueError):
            discover(app, 'fedora', fetch=self.fail)
        with self.assertRaises(ValueError):
            discover(app, tag='1.0.0', fetch=self.fail)
        key = Path('keys/nightowls.asc').read_bytes()
        fp = Path('packages/nightowls-keyring/arch/nightowls-trusted').read_text().split(':')[0]
        block = bootstrap('https://niruxx.github.io/repository', fp)
        self.assertIn(sha256(key).hexdigest(), block)
        self.assertIn(block, Path('README.md').read_text())

    def test_pinned_commit(self):
        app = 'kwin-effect-rounded-corners'
        cfg_app = catalog['apps'][app]
        def lookup(repo, path):
            self.assertEqual(path, 'commits/' + cfg_app['commit'])
            return {'sha': cfg_app['commit']}
        self.assertEqual(
            discover(app, fetch=lookup),
            [dict(app=app, target=t) for t in ('arch', 'fedora')],
        )
        with self.assertRaises(ValueError):
            discover(app, 'ubuntu', fetch=lookup)
        with self.assertRaises(ValueError):
            discover(app, tag='0.11.0', fetch=lookup)
        with self.assertRaises(ValueError):
            discover(app, fetch=lambda r, p: {'sha': '0' * 40})

    def test_pinned_commit_import(self):
        import tempfile
        from build import build, release_asset
        app = 'plasma6-wallpapers-kinora'
        pin = catalog['apps'][app]['commit']
        rows = discover(app, fetch=lambda r, p: {'sha': pin})
        self.assertEqual([r['target'] for r in rows], ['arch', 'fedora'])
        for row in rows:
            asset = release_asset(app, row['target'])
            with tempfile.TemporaryDirectory() as tmp, \
                    patch('build.Path', side_effect=lambda *a: Path(tmp, *a) if a[0] == '.work/build' else Path(*a)), \
                    patch('build.subprocess.run') as curl, patch('metadata.digest', return_value='wrong'):
                with self.assertRaisesRegex(ValueError, 'digest mismatch'):
                    build(app, row['target'])
            self.assertIn(f"https://raw.githubusercontent.com/niruxx/Kinora/{pin}/dist/{asset['file']}",
                          curl.call_args.args[0])
