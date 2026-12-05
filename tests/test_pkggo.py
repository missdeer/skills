"""Run the real shell helper against a recording curl stub, without network access."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


def bash_path():
    if os.name != 'nt':
        return shutil.which('bash')
    candidates = [os.environ.get('CLAUDE_CODE_GIT_BASH_PATH'),
                  r'C:\Program Files\Git\bin\bash.exe',
                  r'D:\Tools\PortableGit\bin\bash.exe']
    return next((p for p in candidates if p and Path(p).is_file()), None)


def shell_path(path):
    value = path.resolve().as_posix()
    return '/' + value[0].lower() + value[2:] if os.name == 'nt' else value


class PkggoTests(unittest.TestCase):
    def setUp(self):
        self.bash = bash_path()
        if not self.bash:
            self.skipTest('Git Bash is required on Windows; set CLAUDE_CODE_GIT_BASH_PATH')
        temporary = tempfile.TemporaryDirectory(prefix='pkggo-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.trace = self.root / 'curl-args'
        curl = self.root / 'curl'
        curl.write_text('''#!/usr/bin/env bash
printf 'CALL\\0' >> "$PKGGO_TRACE"
printf '%s\\0' "$@" >> "$PKGGO_TRACE"
while (( $# )); do
  if [[ $1 == -o ]]; then output=$2; shift; fi
  shift
done
printf '%s' "$PKGGO_BODY" > "$output"
printf '%s' "$PKGGO_STATUS"
''', encoding='utf-8', newline='\n')
        curl.chmod(0o755)
        self.env = os.environ.copy()
        self.env.update(PKGGO_TRACE=shell_path(self.trace), PKGGO_BODY='{"items":[]}', PKGGO_STATUS='200')

    def invoke(self, *arguments):
        self.trace.unlink(missing_ok=True)
        return subprocess.run([
            self.bash, '-c', 'export PATH="$1:$PATH"; exec bash "$2" "${@:3}"', '_',
            shell_path(self.root), shell_path(ROOT / 'pkg-go-dev/scripts/pkggo.sh'), *arguments,
        ], env=self.env, capture_output=True, text=True, timeout=10)

    def curl_arguments(self):
        fields = self.trace.read_bytes().decode().split('\0')
        self.assertEqual(fields.count('CALL'), 1, 'exactly one request per helper invocation')
        return fields[1:-1]

    def test_help_is_offline_and_lists_supported_flags(self):
        result = self.invoke('--help')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('pkggo.sh <command>', result.stdout)
        self.assertIn('--token=T', result.stdout)
        self.assertIn('--symbol=X', result.stdout)
        self.assertFalse(self.trace.exists())

    def test_search_and_pagination_values_are_literal_curl_encoding_arguments(self):
        query = '中文 space &symbol=injected?x=1#fragment'
        token = '@/private/file+abc/==&limit=999'
        regex = '^(go|rust) & [a-z]+$'
        result = self.invoke('search', query, '--token=' + token, '--filter=' + regex)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {'items': []})
        arguments = self.curl_arguments()
        self.assertIn('--get', arguments)
        self.assertEqual(arguments[-1], 'https://pkg.go.dev/v1beta/search')
        encoded = [arguments[i + 1] for i, arg in enumerate(arguments) if arg == '--data-urlencode']
        self.assertEqual(encoded, ['q=' + query, 'token=' + token, 'filter=' + regex])
        self.assertNotIn('?', arguments[-1])

    def test_endpoint_mapping_and_docs_default_remain_unchanged(self):
        for command in ('package', 'module', 'packages', 'versions', 'symbols', 'imported-by', 'vulns', 'docs'):
            with self.subTest(command=command):
                result = self.invoke(command, 'github.com/example/pkg')
                self.assertEqual(result.returncode, 0, result.stderr)
                arguments = self.curl_arguments()
                endpoint = 'package' if command == 'docs' else command
                self.assertEqual(arguments[-1], f'https://pkg.go.dev/v1beta/{endpoint}/github.com/example/pkg')
                self.assertEqual('--data-urlencode' in arguments, command == 'docs')
                if command == 'docs':
                    self.assertIn('doc=md', arguments)

    def test_explicit_query_override_is_not_duplicated(self):
        result = self.invoke('search', 'ignored', 'q=a&b', '--limit=2')
        self.assertEqual(result.returncode, 0, result.stderr)
        arguments = self.curl_arguments()
        self.assertEqual(arguments.count('q=a&b'), 1)
        self.assertNotIn('q=ignored', arguments)

    def test_http_error_is_nonzero_and_surfaces_response_body(self):
        self.env.update(PKGGO_STATUS='429', PKGGO_BODY='rate limit fixture')
        result = self.invoke('versions', 'example.com/pkg')
        self.assertEqual(result.returncode, 1)
        self.assertIn('HTTP 429', result.stderr)
        self.assertIn('rate limit fixture', result.stderr)
        self.assertEqual(result.stdout, '')
        self.curl_arguments()


if __name__ == '__main__':
    unittest.main()
