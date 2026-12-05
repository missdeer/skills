"""Grade anonymized code artifacts with a fresh, separate model and no tools."""
import json
from pathlib import Path
import re
import subprocess
import sys

from ablation import codex_command, make_home


def judge(destination):
    packet = 'Grade each numbered candidate independently. You are blinded to experimental conditions. Do not use tools or inspect any files. Judge only the code and automated outcomes below. Award integer 0-2: one point for a maintainable standard-library implementation with explicit errors and preserved encoder compatibility; one point for meaningful offline tests of success and failure paths. Output ONLY a JSON object mapping candidate IDs to {"score": integer, "reason": string}. Do not infer provenance or conditions.\n'
    scores = json.loads((destination / 'automated-scores.json').read_text('utf-8'))
    for label, score in scores.items():
        patch = (destination / f'{label}.patch').read_text('utf-8')
        patch = re.sub(r'^index .*\n', '', patch, flags=re.M)
        packet += '\n' + label + '\n' + patch + '\nAutomated outcomes:\n' + json.dumps(score) + '\n'
    (destination / 'blinded-judge-input.txt').write_text(packet, 'utf-8')
    env = make_home(destination / 'judge-home')
    command = codex_command() + ['exec', '--skip-git-repo-check', '--ignore-rules', '--json', '-s', 'read-only', '-m', 'gpt-6-astra', '-o', str(destination / 'judge.json'), '-']
    with (destination / 'judge-transcript.jsonl').open('wb') as out, (destination / 'judge.stderr').open('wb') as err:
        result = subprocess.run(command, cwd=destination / 'judge-home', env=env, input=packet.encode(), stdout=out, stderr=err, timeout=300)
    print('Judge exit:', result.returncode)
    if result.returncode:
        raise SystemExit(result.returncode)


if __name__ == '__main__':
    judge(Path(sys.argv[1]).resolve())
