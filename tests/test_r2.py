import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class Publish(unittest.TestCase):
    def test_pointer_last(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            aws = root / 'aws'
            aws.write_text('#!/bin/bash\necho "$*" >> "$LOG"\nexit "$STATUS"\n')
            aws.chmod(0o755)
            (root / 'snapshot.json').write_text('{}')
            (root / 'snapshot.json.sig').write_text('fixture')
            log = root / 'calls'
            for code in ('1', '0'):
                log.write_text('')
                env = dict(PATH=folder + ':/usr/bin:/bin', R2_ACCOUNT='example',
                           R2_BUCKET='test', LOG=str(log), STATUS=code)
                result = subprocess.run(['scripts/r2', folder], env=env)
                self.assertEqual(result.returncode, int(code))
                lines = log.read_text().splitlines()
                self.assertIn('/snapshots/', lines[0])
                self.assertEqual(len(lines), 1 if code == '1' else 2)
                if code == '0':
                    self.assertIn('/current', lines[-1])
