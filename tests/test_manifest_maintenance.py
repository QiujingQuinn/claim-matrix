"""Regression tests for maintainer-only manifest refresh."""
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location('cm_manifest_refresh', Path(__file__).resolve().parents[1] / 'scripts/refresh_manifest.py')
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


class ManifestMaintenanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.a = self.root / 'a.txt'
        self.b = self.root / 'b.txt'
        self.a.write_bytes(b'a')
        self.b.write_bytes(b'b')
        self.manifest = self.root / 'manifest.sha256'
        self.original = ''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  ./{p.name}\n' for p in (self.a, self.b)).encode()
        self.manifest.write_bytes(self.original)

    def test_reviewed_change_only(self):
        self.a.write_bytes(b'new')
        self.assertEqual(MOD.refresh(self.root, ['a.txt']), ['a.txt'])
        self.assertIn(hashlib.sha256(b'new').hexdigest().encode(), self.manifest.read_bytes())
        self.assertEqual(self.manifest.read_bytes().splitlines()[1], self.original.splitlines()[1])

    def test_unreviewed_change_blocks_without_write(self):
        self.a.write_bytes(b'new')
        self.b.write_bytes(b'also new')
        with self.assertRaises(ValueError):
            MOD.refresh(self.root, ['a.txt'])
        self.assertEqual(self.manifest.read_bytes(), self.original)

    def test_unlisted_path_blocks(self):
        with self.assertRaises(ValueError):
            MOD.refresh(self.root, ['c.txt'])
        self.assertEqual(self.manifest.read_bytes(), self.original)

    def test_missing_file_blocks(self):
        self.a.unlink()
        with self.assertRaises(ValueError):
            MOD.refresh(self.root, ['a.txt'])
        self.assertEqual(self.manifest.read_bytes(), self.original)

    def test_duplicate_entries_block(self):
        bad = self.original + self.original.splitlines(keepends=True)[0].replace(b'./a.txt', b'a.txt')
        self.manifest.write_bytes(bad)
        with self.assertRaises(ValueError):
            MOD.refresh(self.root, ['a.txt'])
        self.assertEqual(self.manifest.read_bytes(), bad)

    def test_path_escape_blocks(self):
        with self.assertRaises(ValueError):
            MOD.refresh(self.root, ['../outside'])

    def test_noop_preserves_bytes(self):
        self.assertEqual(MOD.refresh(self.root, ['a.txt']), [])
        self.assertEqual(self.manifest.read_bytes(), self.original)

    def test_duplicate_review_request_blocks(self):
        with self.assertRaises(ValueError):
            MOD.refresh(self.root, ['a.txt', './a.txt'])

    def test_symlink_blocks(self):
        self.a.unlink()
        try:
            self.a.symlink_to(self.b)
        except (OSError, NotImplementedError):
            self.skipTest('Symlink creation unavailable on this platform')
        with self.assertRaises(ValueError):
            MOD.refresh(self.root, ['a.txt'])
        self.assertEqual(self.manifest.read_bytes(), self.original)
