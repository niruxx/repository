"""Only reviewed, pinned stable tags can enter the build matrix."""
import json
import os
import re
import urllib.request

from build import catalog


def version(tag):
    if not isinstance(tag, str) or not re.fullmatch(r'(?:0|[1-9]\d*)(?:\.(?:0|[1-9]\d*)){2}', tag, re.ASCII):
        raise ValueError('Expected a numeric X.Y.Z release')
    return tuple(map(int, tag.split('.')))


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
        if tag:
            version(tag)
        release = fetch(repo, 'releases/tags/' + tag if tag else 'releases/latest')
        actual = release['tag_name']
        if release['draft'] or release['prerelease'] or tag and actual != tag:
            raise ValueError('Only stable releases are eligible')
        if version(actual) != version(cfg['version']):
            raise ValueError(f'{repo} {actual} differs from reviewed pin. Review and update catalog.')
        if fetch(repo, 'commits/' + actual)['sha'] != cfg['commit']:
            raise ValueError('Tag moved')
        for distro in [target] if target else cfg['revision']:
            if distro not in catalog['targets'] or distro not in cfg['revision']:
                raise ValueError('Unsupported combination')
            rows.append(dict(app=key, target=distro))
    return rows


if __name__ == '__main__':
    rows = discover(*(os.getenv(k, '') for k in ('APP', 'TARGET', 'TAG')))
    print('matrix=' + json.dumps({'include': rows}, separators=(',', ':')))
