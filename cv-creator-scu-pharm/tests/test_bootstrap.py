from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import bootstrap


class BootstrapTests(unittest.TestCase):
    def test_platforms(self):
        for key in ('Darwin-arm64', 'Darwin-x86_64', 'Windows-x86_64', 'Linux-x86_64'):
            for minor in range(10, 15):
                items = bootstrap.packages(key, minor)
                self.assertEqual(len(items), 4)
                for url, digest in items + [bootstrap.LOCK['office'][key]]:
                    self.assertTrue(url.startswith('https://'))
                    self.assertRegex(digest, r'^[0-9a-f]{64}$')

    def test_bad_download_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/'bad'
            with patch.object(bootstrap, 'transfer', side_effect=lambda url, out: out.write_bytes(b'bad')):
                with self.assertRaisesRegex(ValueError, 'SHA-256'):
                    bootstrap.fetch(('https://example.invalid', '0'*64), dest)
                self.assertFalse(dest.exists())

    def test_no_download_with_existing_tools(self):
        with patch.object(bootstrap.rt, 'find_office', return_value='soffice'), \
             patch.object(bootstrap, 'fetch', side_effect=AssertionError):
            bootstrap.prepare('make', [])
