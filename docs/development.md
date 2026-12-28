## Reproduce from a fresh checkout

Use Linux x86_64, Bash, Python 3.11+, Podman and network access to official distribution images, repositories and GitHub. Set `ENGINE=docker` in the environment for Docker. Start with an empty .work directory. Store any output you need before rerunning in a fresh checkout.

```sh
set -eu
python3 -m unittest discover -s tests
python3 scripts/plan.py
python3 - <<'PYTHON'
import sys
sys.path.insert(0, "scripts")
from build import build, catalog
for name, config in catalog["apps"].items():
    for distro in config["revision"]:
        build(name, distro)
PYTHON
scripts/assemble stage </dev/null
tests/staging
python3 -m http.server 8000 --bind 127.0.0.1 --directory .work/site
```

For Orbits on Arch alone, run `python3 scripts/build.py orbits arch` and set the matrix on assembly.

```sh
MATRIX='{"include":[{"app":"orbits","target":"arch"}]}' scripts/assemble stage </dev/null
tests/staging
```

Arch maintainers with devtools can substitute `scripts/chroot "$HOME/.cache/niruxx-chroot" orbits` for the OCI build. This requires chroot privileges. Recipes are templates rendered with the pinned archive hash and version before makepkg runs.

## Extend

Add a reviewed catalog entry with a reviewed version and optional exact tag, commit, SHA-256 and per-target revision. Provide templates in packages/NAME, one dependency command per target in TARGET.deps and tests. For binary imports add release.json with the exact upstream file, SHA-256, native version and revision. When upstream commits its packages instead of attaching them to a release, set pinned_commit in the catalog and add the repository path of each file as path. Set machine_code for x86_64 builds. Release candidates use an -rc suffix in the catalog, which becomes `1.0.0rc1` on Arch and `1.0.0~rc1` on Fedora. Add changes.json with the same version to list highlights on the website. They are hidden when the version differs from the published one. Only reviewed tags with preview set explicitly can track prereleases. The optional TARGET.fetch command fetches locked dependencies before the build container loses network access. Add an adapter for other layouts or version schemes. Keep target identifiers stable across published suites. Review generated packages before enabling production. Never silently replace a release at the same version and revision.

Infrastructure is licensed under GPL-3.0-or-later. Orbits recipes adapt the upstream 1.0.0rc2 packaging under its GPL-3.0-or-later terms. Upstream licenses remain unchanged.

## Signed feed smoke test

After deployment run `tests/install-live arch` and `tests/install-live fedora`. These create disposable containers. They do not change the host login manager.
