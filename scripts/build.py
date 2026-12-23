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


def run(*args):
    subprocess.run([engine, *args], check=True)


def prepare(work, name, target):
    app = catalog['apps'][name]
    version = app['version']
    revision = str(app['revision'][target])
    repo, commit = app['repo'], app['commit']
    url = f'https://codeload.github.com/{repo}/tar.gz/{commit}'
    archive = work / 'source.tar.gz'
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
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        prepare(work, name, target)
        deps = Path('packages', name, target + '.deps').read_text().strip()
        tag = f'nxpkg-{name}-{target}'
        (work / 'Dockerfile').write_text(
            f'FROM docker.io/library/{image}\nRUN {deps}\n'
            'RUN useradd -m builder && install -d -o builder -g builder /work\nCOPY --chown=builder:builder . /work/\n'
            'WORKDIR /work\nUSER builder\n')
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
