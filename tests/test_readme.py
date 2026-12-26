from pathlib import Path
import re
import subprocess
import unittest


class ClientGuide(unittest.TestCase):
    def test_shell_syntax(self):
        text = Path('README.md').read_text()
        blocks = re.findall(r'```sh\n(.*?)\n```', text, re.S)
        self.assertGreaterEqual(len(blocks), 3)
        for block in blocks:
            subprocess.run(['bash', '-n'], input=block, text=True, check=True)

    def test_repository_settings(self):
        text = Path('README.md').read_text()
        origin = 'https://niruxx.github.io/repository'
        self.assertIn(origin + '/keys/nightowls.asc', text)
        self.assertIn('SigLevel = Required DatabaseRequired\nServer = ' + origin + '/arch/$arch', text)
        self.assertIn(origin + '/fedora/$releasever/$basearch/\nenabled=1\ngpgcheck=1\n'
                      'repo_gpgcheck=1\ngpgkey=file:///etc/pki/rpm-gpg/nightowls.asc', text)
