"""Exercise repo-add twice in private scratch space, without any signing keys."""
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, 'scripts')
from metadata import arch, digest


def marker(path):
    # Exercise signature file handling only. Real GPG verification runs in production.
    Path(str(path) + '.sig').write_text(digest(path))


def check(source):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for pkg in source.glob('*.pkg.tar.zst'):
            shutil.copyfile(pkg, root / pkg.name)
        packages = sorted(root.glob('*.pkg.tar.zst'))
        assert packages
        for batch in (packages[:1], packages):
            arch(root, batch, marker)
            for kind in ('db', 'files'):
                alias = root / ('nightowls.' + kind)
                real = root / (alias.name + '.tar.gz')
                for suffix in ('', '.sig'):
                    a, b = Path(str(alias) + suffix), Path(str(real) + suffix)
                    assert not a.is_symlink() and not b.is_symlink()
                    assert not a.samefile(b) and a.read_bytes() == b.read_bytes()
                    for file in (a, b):
                        legacy = root / file.name.replace('nightowls.', 'niruxx.')
                        assert not legacy.is_symlink() and file.read_bytes() == legacy.read_bytes()
                assert Path(str(alias) + '.sig').read_text() == digest(alias)


if __name__ == '__main__':
    check(Path(sys.argv[1]))
