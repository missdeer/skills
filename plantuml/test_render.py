import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("encoder_under_test", HERE / "encode.py")
encoder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(encoder)


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.source = Path(self.temp.name) / "diagram.puml"
        self.text = "@startuml\nAlice -> Bob: café 世界\n@enduml\n"
        self.source.write_text(self.text, encoding="utf-8")

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(HERE / "render.py"), str(self.source), *args],
            capture_output=True, text=True, encoding="utf-8",
        )

    def test_formats(self):
        for fmt in ("svg", "png"):
            with self.subTest(format=fmt):
                result = self.run_cli(*(["--format", fmt] if fmt == "png" else []))
                self.assertEqual(result.returncode, 0, result.stderr)
                expected = f"{encoder.SERVICE}/{fmt}/{encoder.encode(self.text)}\n"
                self.assertEqual(result.stdout, expected)
                output = self.source.with_suffix(".url.txt")
                self.assertEqual(output.read_text(encoding="utf-8"), expected)
                output.unlink()

    def test_refuses_overwrite(self):
        output = self.source.with_suffix(".url.txt")
        output.write_text("keep", encoding="utf-8")
        self.assertNotEqual(self.run_cli().returncode, 0)
        self.assertEqual(output.read_text(), "keep")

    def test_invalid_boundaries(self):
        for source in ("hello", "@startuml\nhello", "hello\n@enduml", "@enduml\n@startuml"):
            with self.subTest(source=source):
                self.source.write_text(source, encoding="utf-8")
                self.assertNotEqual(self.run_cli().returncode, 0)
                self.assertFalse(self.source.with_suffix(".url.txt").exists())

    def test_missing_and_invalid_utf8(self):
        self.source.unlink()
        self.assertNotEqual(self.run_cli().returncode, 0)
        self.source.write_bytes(b"\xff")
        self.assertNotEqual(self.run_cli().returncode, 0)

    def test_encoder_cli_unchanged(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "encode.py"), str(self.source)],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), encoder.encode(self.text))


if __name__ == "__main__":
    unittest.main()
