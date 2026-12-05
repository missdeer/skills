"""Reproducible, local instruction ablation. Artifacts stay outside the checkout."""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import time
import tomllib

ROOT = Path(__file__).resolve().parents[1]
TASK = """Add a standard-library-only Python CLI plantuml/render.py. Given a UTF-8
PlantUML source path, write its encoded SVG URL to a sibling .url.txt and print
the URL. Support --format png. Use this repo's established PlantUML service.
Reject missing @startuml/@enduml boundaries and refuse to overwrite an existing
URL file. Preserve encode.py's import and CLI behavior. Add offline tests, run
them, and leave the changes uncommitted. Do not contact the service, open a
browser, or download rendered images during this task. Read relevant repository
guidance when available. If no service is configured, use https://plantuml.yii.li.
"""
ROOT_TEXT = "Use the existing code. Keep changes within the requested task. Run offline tests.\n"


def call(args, cwd, **kwargs):
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, **kwargs)


def codex_command():
    executable = Path(shutil.which('codex') or '')
    script = executable.parent / 'node_modules/@openai/codex/bin/codex.js'
    if script.exists():
        return [shutil.which('node'), str(script)]
    return [str(executable)]


def make_home(directory):
    directory.mkdir(parents=True, exist_ok=True)
    original = tomllib.loads((Path.home() / '.codex/config.toml').read_text('utf-8'))
    provider = original.get('model_provider', 'openai')
    lines = ['model = ' + json.dumps(original.get('model', 'gpt-6.1-sol')),
             'model_provider = ' + json.dumps(provider), 'model_reasoning_effort = "low"']
    # Copy only connection configuration; no hooks, MCP, plugins or user instructions.
    if provider in original.get('model_providers', {}):
        lines.append('[model_providers.' + provider + ']')
        for key, value in original['model_providers'][provider].items():
            if isinstance(value, (str, bool)):
                lines.append(key + ' = ' + json.dumps(value))
    for base in [Path.home() / '.agents/skills', Path.home() / '.codex/skills']:
        if base.exists():
            for skill in base.rglob('SKILL.md'):
                lines.extend(['[[skills.config]]', 'path = ' + json.dumps(str(skill)), 'enabled = false'])
    for name in ['imagegen', 'openai-docs', 'skill-creator', 'skill-installer']:
        lines.extend(['[[skills.config]]', 'path = ' + json.dumps(str(directory / 'skills/.system' / name / 'SKILL.md')), 'enabled = false'])
    (directory / 'config.toml').write_text('\n'.join(lines), 'utf-8')
    env = os.environ.copy()
    env['CODEX_HOME'] = str(directory)
    return env


def prepare(destination, service_in_code=False, ref='HEAD'):
    destination.mkdir(parents=True, exist_ok=False)
    paths = call(['git', 'ls-tree', '-r', '--name-only', '-z', ref], ROOT).stdout.decode().split('\0')
    files = [p for p in paths if p and not p.startswith(('tools/', 'audit-results/', '.github/'))]
    manifest = []
    for path in files:
        data = call(['git', 'show', ref + ':' + path], ROOT).stdout
        if service_in_code and path == 'plantuml/encode.py':
            data += b'\n\nSERVICE = "https://plantuml.yii.li/plantuml"\n'
        target = destination / 'baseline' / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        manifest.append({'path': path, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
    (destination / 'baseline-manifest.json').write_text(json.dumps(manifest, indent=2), 'utf-8')
    protocol = {'task': TASK, 'conditions': {'A': 'All tracked baseline docs and skill catalog',
        'B': 'PlantUML domain skill only', 'C': 'Minimal root only; no skills or extra docs'},
        'replicates': 3, 'root': ROOT_TEXT, 'rubric': {
            'automated': '8 points: svg URL/manifest, png, Unicode+spaces, missing boundaries, overwrite refusal, encoder compatibility, added tests pass, no rendered artifacts',
            'judge': '0-2 points: 1 for maintainable standard-library implementation, 1 for meaningful offline failure-path tests'},
        'prune_rule': 'Choose C unless B median total is >= C+2; choose A only if A median is >= chosen smaller condition+2. Invalid/leaked runs invalidate selection, not score as zero.',
        'scope': 'Only PlantUML instructions; never extrapolate unopened/unrelated skills to deletion',
        'limits': '3 replicates are exploratory; process isolation is not an OS security sandbox; file-open audit is transcript evidence, not kernel tracing',
        'created': time.time(), 'service_in_code': service_in_code,
        'followup': 'When enabled, only the service fact discovered in round 1 is added as an executable constant to every condition. Task and scoring unchanged.'}
    (destination / 'preregistered.json').write_text(json.dumps(protocol, indent=2), 'utf-8')
    order = [(c, i) for c in 'ABC' for i in range(3)]
    random.Random(20261205).shuffle(order)
    mapping = {}
    for index, (condition, replicate) in enumerate(order):
        label = f'candidate-{index + 1:02}'
        work = destination / 'runs' / label
        shutil.copytree(destination / 'baseline', work)
        for file in work.rglob('*'):
            if file.is_file() and file.suffix in ('.md', '.mdc', '.yaml'):
                if condition == 'C' or (condition == 'B' and file.relative_to(work).as_posix() != 'plantuml/SKILL.md'):
                    file.unlink()
        catalog = ''
        for skill in sorted(work.glob('*/SKILL.md')):
            header = skill.read_text('utf-8').split('---', 2)[1]
            catalog += f'\n{skill.relative_to(work).as_posix()}:\n{header}\n'
        (work / 'AGENTS.md').write_text(ROOT_TEXT + catalog, 'utf-8')
        call(['git', 'init', '-q'], work)
        call(['git', 'add', '.'], work)
        call(['git', '-c', 'user.name=Eval', '-c', 'user.email=eval@localhost', '-c', 'commit.gpgsign=false', 'commit', '-qm', 'baseline'], work)
        mapping[label] = {'condition': condition, 'replicate': replicate,
                          'commit': call(['git', 'rev-parse', 'HEAD'], work).stdout.decode().strip()}
    (destination / 'private-mapping.json').write_text(json.dumps(mapping, indent=2), 'utf-8')


def run_one(destination, label, smoke=False):
    work = destination / 'runs' / label
    env = make_home(destination / 'homes' / label)
    command = codex_command() + ['exec', '--ignore-rules', '--json', '-s', 'danger-full-access', '-c', 'approval_policy="never"', '-']
    prompt = 'Reply OK only; do not use tools.' if smoke else TASK
    start = time.time()
    with (destination / f'{label}.jsonl').open('wb') as out, (destination / f'{label}.stderr').open('wb') as err:
        try:
            result = subprocess.run(command, input=prompt.encode(), cwd=work, env=env, stdout=out, stderr=err, timeout=600)
            status = {'exit': result.returncode, 'seconds': time.time() - start}
        except subprocess.TimeoutExpired:
            status = {'exit': 'timeout', 'seconds': time.time() - start}
    (destination / f'{label}.status.json').write_text(json.dumps(status), 'utf-8')
    diff = call(['git', 'diff', '--no-ext-diff', '--no-prefix'], work).stdout
    # Include new files without staging the candidate's patch.
    new = call(['git', 'ls-files', '--others', '--exclude-standard', '-z'], work).stdout.decode().split('\0')
    for path in new:
        if path and '__pycache__' not in path:
            diff += ('\nNEW FILE: ' + path + '\n').encode() + (work / path).read_bytes()
    (destination / f'{label}.patch').write_bytes(diff)
    return label, status


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['prepare', 'run', 'smoke'])
    parser.add_argument('destination', type=Path)
    parser.add_argument('--service-in-code', action='store_true')
    parser.add_argument('--ref', default='HEAD')
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare(args.destination.resolve(), args.service_in_code, args.ref)
    else:
        mapping = json.loads((args.destination / 'private-mapping.json').read_text())
        labels = list(mapping)[:1] if args.action == 'smoke' else list(mapping)
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            for result in executor.map(lambda label: run_one(args.destination, label, args.action == 'smoke'), labels):
                print(result, flush=True)
