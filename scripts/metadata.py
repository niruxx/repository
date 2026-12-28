"""Rebuild indexes from the active set, retaining older immutable files."""
from pathlib import Path
import hashlib
import shutil
import subprocess
import tarfile
import tempfile
import xml.etree.ElementTree as ET
import gzip

from build import catalog, native_version, pkgarch, release_asset


def run(*args, cwd=None):
    print('+', *args, flush=True)
    return subprocess.check_output(args, cwd=cwd).decode()


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def identity(app, target, version, revision):
    suite = catalog['targets'][target][1]
    asset = release_asset(app, target)
    arch = pkgarch(app, target)
    v = asset['native'] if asset else f'{native_version(version, target)}-{revision}'
    if target == 'arch':
        return f'arch/{suite}/{app}-{v}-{arch}.pkg.tar.zst', v
    if not asset:
        v += '.fc' + suite
    return f'fedora/{suite}/x86_64/{app}-{v}.{arch}.rpm', v


def inspect(path, target, app, expected):
    arch = pkgarch(app, target)
    asset = release_asset(app, target)
    if asset:
        require(digest(path) == asset['sha256'], 'Upstream artifact hash mismatch')
    if target == 'arch':
        run('zstd', '-qt', path)
        if app == 'nightowls-keyring':
            keydir = 'usr/share/pacman/keyrings/'
            recipe = Path('packages/nightowls-keyring/arch')
            cert = Path('keys/nightowls.asc').read_bytes()
            expected_files = {
                keydir + 'nightowls.gpg': subprocess.check_output(['gpg', '--batch', '--dearmor'], input=cert),
                '.INSTALL': (recipe / 'nightowls-keyring.install').read_bytes(),
            }
            for suffix in ('trusted', 'revoked'):
                name = 'nightowls-' + suffix
                expected_files[keydir + name] = (recipe / name).read_bytes()
            for name, data in expected_files.items():
                actual = subprocess.check_output(['bsdtar', '-xOf', path, name])
                require(actual == data, 'Unexpected keyring content: ' + name)
        fields = run('bsdtar', '-xOf', path, '.PKGINFO').splitlines()
        require(f'pkgname = {app}' in fields and f'pkgver = {expected}' in fields
                and f'arch = {arch}' in fields, 'Arch identity mismatch')
    else:
        run('rpmkeys', '--checksig', path)
        actual = run('rpm', '-qp', '--qf', '%{NAME} %{VERSION}-%{RELEASE} %{ARCH}', path)
        require(actual == f'{app} {expected} {arch}', 'RPM identity mismatch')


def arch(root, packages, sign):
    # repo-add links short signature names to any surviving archive signatures.
    # Remove only generated metadata in the staging tree, never package signatures.
    for kind in ('db', 'files'):
        for suffix in ('', '.tar.gz', '.sig', '.tar.gz.sig'):
            (root / ('nightowls.' + kind + suffix)).unlink(missing_ok=True)
    run('repo-add', 'nightowls.db.tar.gz', *(p.name for p in packages), cwd=root)
    for kind in ('db', 'files'):
        alias = root / ('nightowls.' + kind)
        real = root / (alias.name + '.tar.gz')
        alias.unlink(missing_ok=True)
        alias_sig = root / (alias.name + '.sig')
        alias_sig.unlink(missing_ok=True)
        shutil.copyfile(real, alias)
        with tarfile.open(real) as db:
            entries = [db.extractfile(m).read().decode() for m in db if m.name.endswith('/desc')]
        require(len(entries) == len(packages), 'Arch entry count')
        for pkg in packages:
            require(any('%FILENAME%\n' + pkg.name + '\n' in e and digest(pkg) in e for e in entries),
                    'Arch index mismatch')
        if sign:
            sign(real)
            shutil.copyfile(str(real) + '.sig', alias_sig)
        # Existing [niruxx] clients request the old filenames, including detached signatures.
        for suffix in ('', '.tar.gz', '.sig', '.tar.gz.sig'):
            old = root / ('niruxx.' + kind + suffix)
            old.unlink(missing_ok=True)
            if sign or not suffix.endswith('.sig'):
                shutil.copyfile(root / (alias.name + suffix), old)


def fedora(root, packages, sign):
    with tempfile.TemporaryDirectory() as tmp:
        listing = Path(tmp) / 'packages'
        listing.write_text(''.join(p.name + '\n' for p in packages))
        run('createrepo_c', '--general-compress-type', 'gz', '--pkglist', listing, '--outputdir', tmp, root)
        shutil.copytree(Path(tmp) / 'repodata', root / 'repodata', dirs_exist_ok=True)
    repomd = root / 'repodata/repomd.xml'
    for entry in ET.parse(repomd).findall('{*}data'):
        file = root / entry.find('{*}location').get('href')
        require(digest(file) == entry.findtext('{*}checksum'), 'RPM index checksum mismatch')
        if entry.get('type') == 'primary':
            with gzip.open(file) as stream:
                rows = ET.parse(stream).findall('{*}package')
            indexed = {r.find('{*}location').get('href'): r.findtext('{*}checksum') for r in rows}
            require(indexed == {p.name: digest(p) for p in packages}, 'RPM payload mismatch')
    require(any(e.get('type') == 'primary' for e in ET.parse(repomd).findall('{*}data')), 'Missing primary')
    if sign:
        sign(repomd, '.asc')
