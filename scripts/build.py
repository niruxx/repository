import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request

catalog = json.loads(Path('manifests/catalog.json').read_text())
engine = os.environ.get('ENGINE', 'podman')


def release_asset(name, target):
    path = Path('packages', name, 'release.json')
    if path.exists():
        return json.loads(path.read_text()).get(target)


def pkgarch(name, target):
    if catalog['apps'][name].get('machine_code'):
        return 'amd64' if target in ('debian', 'ubuntu') else 'x86_64'
    return dict(arch='any', debian='all', ubuntu='all', fedora='noarch')[target]


def run(*args):
    subprocess.run([engine, *args], check=True)


def prepare(work, name, target):
    app = catalog['apps'][name]
    version = app['version'].replace('-rc', '~rc')
    revision = str(app['revision'][target])
    repo, commit = app['repo'], app['commit']
    url = f'https://codeload.github.com/{repo}/tar.gz/{commit}'
    archive = work / 'source.tar.gz'
    if app.get('local_keyring'):
        archive = work / 'nightowls.pub'
        shutil.copyfile('keys/nightowls.asc', archive)
    else:
        urllib.request.urlretrieve(url, archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != app['sha256']:
        raise ValueError('Source digest differs from reviewed manifest')
    family = 'debian' if target == 'ubuntu' else target
    recipes = Path('packages', name, family)
    if family == 'debian':
        shutil.copytree(recipes, work / 'debian')
        suite = catalog['targets'][target][1]
        (work / 'debian/changelog').write_text(
            f'{name} ({version}-{revision}+{suite}1) {suite}; urgency=medium\n\n'
            '  * Build reviewed upstream release.\n\n'
            ' -- niruxx <niruxx@users.noreply.github.com>  Tue, 22 Dec 2026 12:00:00 +0000\n')
    else:
        for file in recipes.iterdir():
            data = file.read_text().replace('@VERSION@', version).replace('@REV@', revision)
            root = repo.split('/')[1] + '-' + commit
            (work / file.name).write_text(data.replace('@ROOT@', root).replace('@HASH@', app['sha256']))
    shutil.copy('scripts/native', work)


def build(name, target):
    image, _ = catalog['targets'][target]
    app = catalog['apps'][name]
    revision = app['revision'][target]
    asset = release_asset(name, target)
    if asset:
        from metadata import identity, digest
        if revision != asset['revision']:
            raise ValueError('Upstream asset needs a matching native revision')
        rel, _ = identity(name, target, app['version'], revision)
        if app.get('pinned_commit'):
            # Prebuilt package committed upstream, fetched at the reviewed commit.
            url = "https://raw.githubusercontent.com/{}/{}/{}".format(
                app['repo'], app['commit'], asset['path'])
        else:
            url = "https://github.com/{}/releases/download/{}/{}".format(
                app['repo'], app['tag'], asset['file'])
        out = Path('.work/build', name, target)
        out.mkdir(parents=True, exist_ok=True)
        if any(out.iterdir()):
            raise ValueError(f'Clear previous output in {out}')
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            file = Path(tmp, 'asset')
            subprocess.run(['curl', '-fsSL', '--retry', '4', '--proto', '=https',
                            url, '-o', file], check=True)
            if digest(file) != asset['sha256']:
                raise ValueError('Release digest mismatch')
            file.rename(out / Path(rel).name)
        print('Verified', asset['file'], asset['sha256'])
        return
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        prepare(work, name, target)
        deps = Path('packages', name, target + '.deps').read_text().strip()
        fetch = Path('packages', name, target + '.fetch')
        prefetch = 'RUN ' + fetch.read_text() if fetch.exists() else ''
        tag = f'nxpkg-{name}-{target}'
        (work / 'Dockerfile').write_text(
            f'FROM docker.io/library/{image}\nRUN {deps}\n'
            'RUN useradd -m builder && install -d -o builder -g builder /work\nCOPY --chown=builder:builder . /work/\n'
            'WORKDIR /work\nUSER builder\n' + prefetch)
        run('build', '--pull' if engine == 'docker' else '--pull=always', '--no-cache', '-t', tag, tmp)
        cid = subprocess.check_output([engine, 'create', '--network=none', tag,
                                       'bash', 'native', target], text=True).strip()
        try:
            run('start', '-a', cid)
            status = subprocess.check_output([engine, 'inspect', '-f', '{{.State.ExitCode}}', cid])
            if int(status):
                raise RuntimeError('Native build failed')
            out = Path('.work', 'build', name, target)
            out.mkdir(parents=True, exist_ok=True)
            if any(out.iterdir()):
                raise ValueError(f'Clear previous output in {out}')
            run('cp', cid + ':/work/output/.', str(out))
            if len(list(out.iterdir())) != 1:
                raise ValueError('Expected one package')
        finally:
            run('rm', '-f', cid)


if __name__ == '__main__':
    build(*sys.argv[1:])
