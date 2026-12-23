import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, 'scripts')
import installer

BASE = 'https://niruxx.github.io/repository'


class InstallerTests(unittest.TestCase):
    def test_published_commands(self):
        with tempfile.TemporaryDirectory() as folder:
            installer.publish(Path(folder), BASE, '4A552EE585C2C7F2EFA9F8AA152892B8243386BA')
            script, = Path(folder, 'setup').glob('*.sh')
            self.assertEqual(script.stem, hashlib.sha256(script.read_bytes()).hexdigest())
            subprocess.run(['bash', '-n', script], check=True)
            for distro in ('arch', 'debian', 'ubuntu', 'fedora'):
                command = installer.command(distro, BASE)
                self.assertIn(script.stem, command)
                self.assertEqual(len(command.splitlines()), 1)
                subprocess.run(['bash', '-nc', command], check=True)

    def test_reject_modified_script(self):
        with tempfile.TemporaryDirectory() as folder:
            curl = Path(folder, 'curl')
            curl.write_text('#!/bin/sh\necho "touch marker"\n')
            curl.chmod(0o755)
            result = subprocess.run(['bash', '-c', installer.command('arch', BASE)],
                                    cwd=folder, capture_output=True,
                                    env=dict(os.environ, PATH=folder + ':' + os.environ['PATH']))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b'verification failed', result.stderr)
            self.assertFalse(Path(folder, 'marker').exists())
