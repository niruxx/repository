import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

import installer
from build import catalog, release_asset
from metadata import arch, fedora, identity, inspect, digest, require, run
from plan import version

site = Path('.work/site').resolve()
public = Path('keys/nightowls.asc')
fingerprint = os.getenv('FINGERPRINT', '')
base = (os.getenv('BASE_URL') or 'https://niruxx.github.io/repository').rstrip('/')


def sign(path, suffix='.sig'):
    dest = path.parent / 'InRelease' if suffix == 'inline' else Path(str(path) + suffix)
    mode = ['--clearsign'] if suffix == 'inline' else ['--detach-sign']
    armor = ['--armor'] if suffix == '.asc' else []
    run('gpg', '--batch', '--yes', '-u', fingerprint, '-o', dest, *armor, *mode, path)
    if suffix == 'inline':
        run('gpg', '--verify', dest)
    else:
        run('gpg', '--verify', dest, path)


def download(name, dest):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(base + '/' + name, timeout=45) as response:
                with dest.open('wb') as output:
                    shutil.copyfileobj(response, output)
            return
        except urllib.error.HTTPError as error:
            if error.code < 500 or attempt == 2:
                raise
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)


def restore():
    """Bring back the last signed snapshot, leaving out distributions no longer in the catalog."""
    for name in ('snapshot.json', 'snapshot.json.sig'):
        download(name, site / name)
    run('gpg', '--verify', site / 'snapshot.json.sig', site / 'snapshot.json')
    state = json.loads((site / 'snapshot.json').read_text())
    retired = set(state['active']) - set(catalog['targets'])
    for name, sha in state['files'].items():
        if name.split('/')[0] in retired:
            continue
        dest = site / name
        require(dest.resolve().is_relative_to(site), 'Unsafe path')
        dest.parent.mkdir(exist_ok=True, parents=True)
        download(name, dest)
        require(digest(dest) == sha, 'Previous snapshot damaged')
    return {target: apps for target, apps in state['active'].items() if target not in retired}


def advance(previous, item):
    if not previous:
        return True
    def order(row):
        return version(row['version']), row['revision']
    require(order(item) >= order(previous), 'Refusing downgrade')
    if order(item) == order(previous):
        require(item == previous, 'Changed source requires a revision bump')
        return False
    return True


def assemble(rows, active, signer=None):
    changed = set()
    for row in rows:
        app, target = row['app'], row['target']
        cfg = catalog['apps'][app]
        item = dict(version=cfg['version'], revision=cfg['revision'][target], commit=cfg['commit'])
        rel, expected = identity(app, target, item['version'], item['revision'])
        if 'tag' in cfg or release_asset(app, target):
            item.update(path=rel, native=expected, preview=cfg.get('preview', False))
        current = active.setdefault(target, {})
        if not advance(current.get(app), item):
            print('Already published:', app, target)
            continue
        dest = site / rel
        require(not dest.exists(), 'Immutable path collision')
        src = Path('.work/build', app, target, dest.name)
        require(src.is_file() and not src.is_symlink(), 'Missing package: ' + dest.name)
        inspect(src, target, app, expected)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        if signer and target == 'arch':
            signer(dest)
        if signer and target == 'fedora':
            run('rpmsign', '--define', '_gpg_name ' + fingerprint,
                '--define', '__gpg /usr/bin/gpg', '--addsign', dest)
            report = run('rpmkeys', '-Kv', dest)
            require(re.search(r'Signature.*: OK', report), 'Missing RPM signature')
        current[app] = item
        changed.add(target)
    for target in sorted(changed):
        files = []
        for app, item in active[target].items():
            path, _ = identity(app, target, item['version'], item['revision'])
            files.append(site / item.get('path', path))
        (arch if target == 'arch' else fedora)(files[0].parent, files, signer)
    return changed


def main(production):
    site.mkdir(parents=True)
    active = {}
    signer = None
    if production:
        require(re.fullmatch('[A-F0-9]{40}', fingerprint), 'Set primary fingerprint')
        require(re.fullmatch(r'https://[A-Za-z0-9./-]+', base), 'Invalid base URL')
        run('gpg', '--batch', '--import', public)
        keys = run('gpg', '--with-colons', '--list-keys')
        require(keys.count('pub:') == 1 and keys.split('fpr:::::::::')[1].split(':')[0] == fingerprint,
                'Unexpected trust anchor')
        run('rpmkeys', '--import', public.resolve())
        if os.getenv('BOOTSTRAP') == 'yes':
            try:
                urllib.request.urlopen(base + '/snapshot.json', timeout=20)
            except urllib.error.HTTPError as err:
                require(err.code == 404, 'Cannot confirm empty repository')
            else:
                raise ValueError('Repository already exists')
        else:
            active = restore()
        subprocess.run(['gpg', '--batch', '--import'], input=sys.stdin.buffer.read(), check=True)
        signer = sign
        (site / 'keys').mkdir(exist_ok=True)
        for name in ('nightowls.asc', 'niruxx.asc'):
            shutil.copyfile(public, site / 'keys' / name)
    rows = json.loads(os.environ['MATRIX'])['include'] if 'MATRIX' in os.environ else [
        dict(app=a, target=t) for a, cfg in catalog['apps'].items() for t in cfg['revision']]
    changed = assemble(rows, active, signer)
    from landing import render
    installer.publish(site, base, fingerprint if production else None)
    page = render(active, base, fingerprint if production else 'UNSIGNED STAGING')
    index = site / 'index.html'
    if not changed and index.exists() and index.read_text() == page:
        print('No changes')
        return
    index.write_text(page)
    files = {}
    for path in site.rglob('*'):
        require(not path.is_symlink(), 'Unmaterialized link')
        if path.is_file() and path.name not in ('snapshot.json', 'snapshot.json.sig'):
            files[str(path.relative_to(site))] = digest(path)
    manifest = site / 'snapshot.json'
    manifest.write_text(json.dumps(dict(active=active, files=files), sort_keys=True, indent=2))
    if signer:
        signer(manifest)
        require(sum(p.stat().st_size for p in site.rglob('*')) < 990000000 or
                os.getenv('BACKEND') == 'r2', 'Pages size budget exceeded')
        (site.parent / 'ready').touch()


if __name__ == '__main__':
    require(sys.argv[1:] in (['stage'], ['production']), 'Choose stage or production')
    main(sys.argv[1] == 'production')
