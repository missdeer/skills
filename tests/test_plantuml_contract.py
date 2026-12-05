import base64
import importlib.util
from pathlib import Path
import unittest
import zlib

spec = importlib.util.spec_from_file_location('encoder', Path(__file__).resolve().parents[1] / 'plantuml/encode.py')
encoder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(encoder)


class PlantUMLContract(unittest.TestCase):
    def test_service_keeps_required_path_prefix(self):
        # All three minimal-context trials lost this server-specific path.
        self.assertEqual(encoder.SERVICE, 'https://plantuml.yii.li/plantuml')

    def test_raw_deflate_and_custom_alphabet_round_trip(self):
        alphabet = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_'
        normal = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
        for text in ['', '@startuml\nA -> B\n@enduml', '你好 café 🐈' * 1000]:
            encoded = encoder.encode(text)
            self.assertFalse(set(encoded) - set(alphabet))
            translated = encoded.translate(str.maketrans(alphabet, normal))
            data = base64.b64decode(translated + '=' * (-len(translated) % 4))
            self.assertEqual(zlib.decompress(data, -15).decode('utf-8'), text)
