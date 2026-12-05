"""Offline repository checks, also used by CI. No optional Python dependencies."""
import ast
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def check(root=ROOT):
    paths = subprocess.check_output(['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=root).decode().split('\0')
    errors = []
    for name in sorted(set(paths)):
        path = root / name
        if not name or not path.is_file() or name.startswith(('tmp/', 'audit-results/')):
            continue
        if name.endswith('.py'):
            try:
                ast.parse(path.read_text('utf-8'), filename=name)
            except (SyntaxError, UnicodeError) as error:
                errors.append(f'{name}: {error}')
        if name.endswith('.mjs'):
            result = subprocess.run(['node', '--check', str(path)], capture_output=True, text=True)
            if result.returncode:
                errors.append(result.stderr)
        if path.name == 'SKILL.md':
            text = path.read_text('utf-8')
            header = text.split('---', 2)
            if len(header) != 3 or header[0].strip():
                errors.append(f'{name}: missing frontmatter')
                continue
            for key in ('name', 'description'):
                if not re.search(rf'^{key}:\s*\S', header[1], re.M):
                    errors.append(f'{name}: missing {key}')
            # Limit links to explicit Markdown local file links, not command examples.
            for target in re.findall(r'\]\(([^)]+)\)', text):
                if re.match(r'^[a-zA-Z]+:|^#', target) or '<' in target:
                    continue
                if not (path.parent / target.split('#')[0]).exists():
                    errors.append(f'{name}: broken local link {target}')
    reference = root / 'cpp-core-guidelines-review/references'
    if reference.exists():
        upstream = (reference / 'CppCoreGuidelines.md').read_text('utf-8')
        checklist = (reference / 'checklist.md').read_text('utf-8')
        rule = r'\b(?:P|I|F|C|Enum|R|ES|Per|CP|E|Con|T|CPL|SF|SL|A|NR|Pro|GSL|NL)\.[0-9]+\b'
        for missing in sorted(set(re.findall(rule, checklist)) - set(re.findall(rule, upstream))):
            errors.append(f'checklist: unknown guideline {missing}')
        if not (reference / 'CppCoreGuidelines.LICENSE').is_file():
            errors.append('guidelines: missing upstream license')
    return errors


if __name__ == '__main__':
    errors = check()
    print('\n'.join(errors) if errors else 'Source syntax, skill metadata and local skill links: OK')
    sys.exit(bool(errors))
