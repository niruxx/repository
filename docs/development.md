## Reproduce from a fresh checkout

Use Linux x86_64, Bash, Python 3.11+, Podman and network access to official distribution images, repositories and GitHub. Set `ENGINE=docker` in the environment for Docker. Start with an empty .work directory. Store any output you need before rerunning in a fresh checkout.

```sh
set -eu
python3 -m unittest discover -s tests
python3 scripts/plan.py
for target in arch debian ubuntu fedora; do
  python3 scripts/build.py orbits "$target"
done
scripts/assemble stage </dev/null
tests/staging
python3 -m http.server 8000 --bind 127.0.0.1 --directory .work/site
```

For Arch alone, run only the Arch build and set the matrix on assembly.

```sh
MATRIX='{"include":[{"app":"orbits","target":"arch"}]}' scripts/assemble stage </dev/null
tests/staging
```

Arch maintainers with devtools can substitute `scripts/chroot "$HOME/.cache/niruxx-chroot" orbits` for the OCI build. This requires chroot privileges. Recipes are templates rendered with the pinned archive hash and version before makepkg runs.

## Extend

Add a reviewed catalog entry with an exact numeric release, commit, SHA-256 and per-target revision. Provide templates in packages/NAME, one dependency command per target in TARGET.deps and tests. The current adapters expect one any/all/noarch package matching NAME. Add an adapter for other layouts or version schemes. Keep target identifiers stable across published suites. Review generated packages before enabling production. Never silently replace a release at the same version and revision.

Infrastructure is licensed under GPL-3.0-or-later. Orbits recipes adapt the upstream 0.3.0 packaging under its GPL-3.0-or-later terms. Upstream licenses remain unchanged.
