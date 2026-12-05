"""Verify code equality and summarize actual instruction exposure from rollouts."""
import hashlib
import json
from datetime import datetime
from pathlib import Path
import re
import subprocess
import sys


def audit(destination):
    manifest = json.loads((destination / 'baseline-manifest.json').read_text('utf-8'))
    mapping = json.loads((destination / 'private-mapping.json').read_text('utf-8'))
    docs = [f['path'] for f in manifest if Path(f['path']).suffix in ('.md', '.mdc', '.yaml')]
    code = [f for f in manifest if f['path'] not in docs]
    result = {}
    for label, metadata in mapping.items():
        work = destination / 'runs' / label
        failures = []
        for file in code:
            data = subprocess.check_output(['git', 'show', 'HEAD:' + file['path']], cwd=work)
            if hashlib.sha256(data).hexdigest() != file['sha256']:
                failures.append('Baseline code differs: ' + file['path'])
        rollouts = list((destination / 'homes' / label / 'sessions').rglob('*.jsonl'))
        if len(rollouts) != 1:
            failures.append('Expected exactly one fresh rollout')
        rows = [json.loads(line) for path in rollouts for line in path.read_text('utf-8').splitlines()]
        initial = next(row['payload'] for row in rows if row['type'] == 'session_meta')
        registered = json.loads((destination / 'preregistered.json').read_text('utf-8'))['created']
        if registered >= datetime.fromisoformat(initial['timestamp'].replace('Z', '+00:00')).timestamp():
            failures.append('Registration did not precede session start')
        injected = []
        opened, attempted = set(), set()
        commands = []
        for row in rows:
            payload = row.get('payload', {})
            if payload.get('role') == 'developer':
                for part in payload.get('content', []):
                    if part.get('text', '').startswith('<skills_instructions>'):
                        injected.append(part['text'])
            if payload.get('type') == 'function_call':
                commands.append(payload.get('arguments', ''))
        if injected:
            failures.append('Unexpected built-in skill catalog injected')
        events = [json.loads(line) for line in (destination / f'{label}.jsonl').read_text('utf-8').splitlines()]
        for event in events:
            item = event.get('item', {})
            if event.get('type') != 'item.completed' or item.get('type') != 'command_execution':
                continue
            commands.append({'command': item.get('command', ''), 'exit': item.get('exit_code')})
            command = item.get('command', '').replace('\\\\', '/')
            # These trials use explicit Get-Content/cat reads. Searches are retained
            # separately for review; they may expose snippets without opening files.
            for path in docs:
                pattern = r'(?:Get-Content(?:\s+-\w+)*|cat|type)\s+[\x27\x22]?' + re.escape(path)
                if re.search(pattern, command, re.I):
                    attempted.add(path)
                    if (work / path).exists() and item.get('aggregated_output', ''):
                        opened.add(path)
        usage = next((e.get('usage') for e in events if e.get('type') == 'turn.completed'), None)
        result[label] = {**metadata, 'failures': failures, 'explicit_doc_reads': sorted(opened),
                         'base_instructions_sha256': hashlib.sha256(initial['base_instructions']['text'].encode()).hexdigest(),
                         'attempted_doc_reads': sorted(attempted), 'not_explicitly_opened': sorted(set(docs) - opened),
                         'usage': usage, 'commands_for_manual_audit': commands,
                         'exposure_note': 'AGENTS catalog descriptions are prompt-injected; body reads listed separately. Search output can expose snippets. This is not OS-level file tracing.'}
    if len({entry['base_instructions_sha256'] for entry in result.values()}) != 1:
        raise AssertionError('Different base instructions across conditions')
    (destination / 'exposure-audit.json').write_text(json.dumps(result, indent=2), 'utf-8')
    return result


if __name__ == '__main__':
    result = audit(Path(sys.argv[1]))
    for label, entry in result.items():
        print(label, entry['failures'], entry['explicit_doc_reads'])
    sys.exit(any(entry['failures'] for entry in result.values()))
