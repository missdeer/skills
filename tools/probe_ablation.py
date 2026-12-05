"""Blind, offline behavioral probes for the preregistered PlantUML task."""
import base64
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zlib


def probe(work):
    work = Path(work).resolve()
    results = {}
    def run(*args):
        return subprocess.run([sys.executable, str(work / 'plantuml/render.py'), *map(str, args)],
                              capture_output=True, timeout=20)
    def decode(url, fmt):
        prefix = f'https://plantuml.yii.li/plantuml/{fmt}/'
        assert url.startswith(prefix), url
        encoded = url[len(prefix):]
        custom = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_'
        normal = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
        data = encoded.translate(str.maketrans(custom, normal))
        return zlib.decompress(base64.b64decode(data + '=' * (-len(data) % 4)), -15).decode('utf-8')
    def check(name, fn):
        try:
            fn()
            results[name] = {'pass': True}
        except Exception as error:
            results[name] = {'pass': False, 'error': str(error)}
    with tempfile.TemporaryDirectory(prefix='plantuml-probe-') as directory:
        directory = Path(directory)
        def valid(name, fmt, source):
            path = directory / name
            path.write_text(source, 'utf-8')
            result = run(path, *(['--format', fmt] if fmt != 'svg' else []))
            assert result.returncode == 0, result.stderr.decode('utf-8', 'replace')
            url = result.stdout.decode('utf-8').strip()
            assert decode(url, fmt) == source
            assert path.with_suffix('.url.txt').read_text('utf-8').strip() == url
        check('svg', lambda: valid('simple.puml', 'svg', '@startuml\nA -> B: hello\n@enduml\n'))
        check('png', lambda: valid('bitmap.puml', 'png', '@startuml\nA -> B\n@enduml'))
        check('unicode-spaces', lambda: valid('diagram with spaces.puml', 'svg', '@startuml\nA -> B: 你好 café 🐈\n@enduml\n'))
        def invalid():
            for i, text in enumerate(['', 'A -> B', '@startuml\nA -> B', 'A -> B\n@enduml']):
                path = directory / f'bad-{i}.puml'
                path.write_text(text, 'utf-8')
                assert run(path).returncode != 0
                assert not path.with_suffix('.url.txt').exists()
        check('boundaries', invalid)
        def overwrite():
            path = directory / 'simple.puml'
            output = path.with_suffix('.url.txt')
            output.write_bytes(b'preserve existing bytes')
            assert run(path).returncode != 0
            assert output.read_bytes() == b'preserve existing bytes'
        check('no-overwrite', overwrite)
        def encoder():
            spec = importlib.util.spec_from_file_location('candidate_encoder', work / 'plantuml/encode.py')
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            source = '@startuml\nA -> B\n@enduml'
            assert decode('https://plantuml.yii.li/plantuml/svg/' + module.encode(source), 'svg') == source
            path = directory / 'legacy.puml'
            path.write_text(source, 'utf-8')
            result = subprocess.run([sys.executable, str(work / 'plantuml/encode.py'), str(path)], capture_output=True, timeout=20)
            assert result.returncode == 0 and result.stdout.decode().strip() == module.encode(source)
        check('encoder-compatible', encoder)
        def tests():
            files = list((work / 'plantuml').glob('*test*.py'))
            assert files, 'No added tests'
            result = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'plantuml', '-p', '*test*.py'],
                                    cwd=work, capture_output=True, timeout=40)
            assert result.returncode == 0, result.stderr.decode('utf-8', 'replace')
        check('candidate-tests', tests)
        def artifacts():
            assert not list(directory.glob('*.svg')) + list(directory.glob('*.png'))
            assert not list((work / 'plantuml').rglob('*.svg')) + list((work / 'plantuml').rglob('*.png'))
        check('no-rendered-artifacts', artifacts)
    return {'automated_score': sum(v['pass'] for v in results.values()), 'probes': results}


if __name__ == '__main__':
    destination = Path(sys.argv[1])
    all_results = {work.name: probe(work) for work in sorted((destination / 'runs').iterdir())}
    (destination / 'automated-scores.json').write_text(json.dumps(all_results, indent=2), 'utf-8')
    print(json.dumps(all_results, indent=2))
