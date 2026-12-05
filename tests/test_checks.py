import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('checks', Path(__file__).resolve().parents[1] / 'tools/check.py')
checks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checks)


class ChecksTest(unittest.TestCase):
    def test_rejects_unknown_guidelines_and_missing_license(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(['git', 'init', '-q', str(root)], check=True)
            reference = root / 'cpp-core-guidelines-review/references'
            reference.mkdir(parents=True)
            (reference / 'CppCoreGuidelines.md').write_text('P.1: Example', 'utf-8')
            (reference / 'checklist.md').write_text('P.999', 'utf-8')
            self.assertEqual(len(checks.check(root)), 2)
            (reference / 'CppCoreGuidelines.LICENSE').write_text('License fixture', 'utf-8')
            (reference / 'checklist.md').write_text('P.1', 'utf-8')
            self.assertEqual(checks.check(root), [])

    def test_detects_invalid_code_metadata_and_missing_resources(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(['git', 'init', '-q', str(root)], check=True)
            (root / 'bad.py').write_text('def broken(', 'utf-8')
            (root / 'SKILL.md').write_text('---\nname: sample\n---\n[ref](missing.md)', 'utf-8')
            errors = checks.check(root)
            self.assertEqual(len(errors), 3, errors)
            (root / 'bad.py').write_text('x = 1\n', 'utf-8')
            (root / 'missing.md').write_text('Reference', 'utf-8')
            (root / 'SKILL.md').write_text('---\nname: sample\ndescription: Example\n---\n[ref](missing.md)', 'utf-8')
            self.assertEqual(checks.check(root), [])
