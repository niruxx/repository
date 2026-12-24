"""Only exact reviewed release tags can enter the build matrix."""
import json
import os
import re
import urllib.request

from build import catalog, release_asset


def version(tag):
    if isinstance(tag, str) and re.fullmatch(r'[0-9]+[.][0-9]+[.][0-9]+-rc[1-9][0-9]*', tag):
        core, rc = tag.split('-rc')
        return version(core)[:3] + (0, int(rc))
    if not isinstance(tag, str) or not re.fullmatch(r'(?:0|[1-9]\d*)(?:\.(?:0|[1-9]\d*)){2}', tag, re.ASCII):
        raise ValueError('Expected a numeric X.Y.Z release')
    return tuple(map(int, tag.split('.'))) + (1, 0)


def api(repo, path):
    request = urllib.request.Request(f'https://api.github.com/repos/{repo}/{path}')
    if os.getenv('GH_TOKEN'):
        request.add_header('Authorization', 'Bearer ' + os.environ['GH_TOKEN'])
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def discover(name='', target='', tag='', fetch=api):
    apps = catalog['apps']
    if name and name not in apps or target and target not in catalog['targets']:
        raise ValueError('Unknown application or target')
    if tag and not name:
        raise ValueError('A tag requires a specific application')
    rows = []
    for key in [name] if name else apps:
        cfg = apps[key]
        repo = cfg['repo']
        if target and target not in cfg['revision'] and not name:
            continue
        version(cfg['version'])
        if cfg.get('local_keyring'):
            if tag or target and target != 'arch':
                raise ValueError('The local keyring is Arch-only and has no release tag')
            rows.append(dict(app=key, target='arch'))
            continue
        if cfg.get('pinned_commit'):
            if tag:
                raise ValueError('A commit-pinned package has no release tag')
            if not re.fullmatch(r'[a-f0-9]{40}', cfg['commit']):
                raise ValueError('Expected a 40-character lowercase commit SHA')
            if fetch(repo, 'commits/' + cfg['commit'])['sha'] != cfg['commit']:
                raise ValueError('Pinned commit mismatch')
            for distro in [target] if target else cfg['revision']:
                if distro not in catalog['targets'] or distro not in cfg['revision']:
                    raise ValueError('Unsupported combination')
                rows.append(dict(app=key, target=distro))
            continue
        expected = cfg.get('tag', cfg['version'])
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,80}', expected) or tag and tag != expected:
            raise ValueError('Only the reviewed tag may be requested')
        preview = cfg.get('preview', False)
        if preview and not tag:
            release = fetch(repo, 'releases?per_page=1')[0]
        else:
            release = fetch(repo, 'releases/tags/' + expected if tag else 'releases/latest')
        actual = release['tag_name']
        if release['draft'] or release['prerelease'] != preview or actual != expected:
            raise ValueError(f'{repo} {actual} differs from reviewed pin. Review and update catalog.')
        if fetch(repo, 'commits/' + actual)['sha'] != cfg['commit']:
            raise ValueError('Tag moved')
        for distro in [target] if target else cfg['revision']:
            if distro not in catalog['targets'] or distro not in cfg['revision']:
                raise ValueError('Unsupported combination')
            asset = release_asset(key, distro)
            if asset:
                hashes = {a['name']: a['digest'] for a in release['assets']}
                if hashes.get(asset['file']) != 'sha256:' + asset['sha256']:
                    raise ValueError('Release asset missing or changed')
            rows.append(dict(app=key, target=distro))
    return rows


if __name__ == '__main__':
    rows = discover(*(os.getenv(k, '') for k in ('APP', 'TARGET', 'TAG')))
    print('matrix=' + json.dumps({'include': rows}, separators=(',', ':')))
