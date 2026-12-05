"""Unblind only completed, audited trials and apply the registered selection rule."""
import hashlib
import json
from pathlib import Path
import statistics
import sys

from audit_ablation import audit


def summarize(destination):
    exposure = audit(destination)
    assert not any(row['failures'] for row in exposure.values()), 'Invalid exposure audit'
    scores = json.loads((destination / 'automated-scores.json').read_text('utf-8'))
    judged = json.loads((destination / 'judge.json').read_text('utf-8'))
    events = [json.loads(line) for line in (destination / 'judge-transcript.jsonl').read_text('utf-8').splitlines()]
    assert not any(e.get('item', {}).get('type') in ('command_execution', 'mcp_tool_call') for e in events), 'Judge used tools'
    assert set(judged) == set(scores) == set(exposure)
    groups = {condition: [] for condition in 'ABC'}
    for label, row in exposure.items():
        status = json.loads((destination / f'{label}.status.json').read_text('utf-8'))
        assert status['exit'] == 0
        assert 0 <= judged[label]['score'] <= 2
        groups[row['condition']].append({'label': label, 'automated': scores[label]['automated_score'],
            'judge': judged[label]['score'], 'total': scores[label]['automated_score'] + judged[label]['score'],
            'seconds': status['seconds'], 'usage': row['usage'], 'explicit_doc_reads': row['explicit_doc_reads']})
    medians = {condition: statistics.median(row['total'] for row in rows) for condition, rows in groups.items()}
    winner = 'B' if medians['B'] >= medians['C'] + 2 else 'C'
    if medians['A'] >= medians[winner] + 2:
        winner = 'A'
    return {'groups': groups, 'medians': medians, 'selected': winner,
            'preregistration_sha256': hashlib.sha256((destination / 'preregistered.json').read_bytes()).hexdigest()}


if __name__ == '__main__':
    destination = Path(sys.argv[1])
    result = summarize(destination)
    (destination / 'scorecard.json').write_text(json.dumps(result, indent=2), 'utf-8')
    print(json.dumps(result, indent=2))
