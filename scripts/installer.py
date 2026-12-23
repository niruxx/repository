"""Publish the reviewed setup script under its content digest."""
import hashlib
from pathlib import Path
import re

from build import catalog


def source(base):
    if not re.fullmatch(r'https://[A-Za-z0-9./-]+', base):
        raise ValueError('Invalid setup origin')
    text = Path('scripts/setup.sh').read_text()
    text = text.replace('https://niruxx.github.io/repository', base)
    key = Path('keys/nightowls.asc').read_bytes()
    checksum = hashlib.sha256(key).hexdigest()
    if checksum != catalog['apps']['nightowls-keyring']['sha256'] or f'checksum={checksum}\n' not in text:
        raise ValueError('Update the installer certificate checksum before releasing')
    data = text.encode()
    return hashlib.sha256(data).hexdigest(), data


def publish(site, base, fingerprint):
    digest, data = source(base)
    if fingerprint and f'fingerprint={fingerprint}\n'.encode() not in data:
        raise ValueError('Installer fingerprint differs from signing configuration')
    path = site / 'setup' / (digest + '.sh')
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(data)


def command(target, base):
    if target not in catalog['targets']:
        raise ValueError('Unknown distribution')
    digest, _ = source(base)
    return (f"""bash -c 'h={digest}; """
            f's=$(curl -fsSL {base}/setup/$h.sh) && '
            'printf "%s\\n" "$s" | sha256sum | grep -q "^$h " || '
            '{ echo "NightOwls setup verification failed" >&2; exit 1; }; '
            f"""bash -c "$s" nightowls {target}'""")
