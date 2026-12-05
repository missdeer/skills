# Instruction audit and ablation

Status: measured PlantUML pruning and selected local enforcement are complete; repo-wide behavioral validation and enforcement are incomplete. Unexercised skills are candidates, not empirically justified instructions.

Baseline: `a1bf4f7`. The [inventory](inventory.csv) lists all 26 tracked Markdown and agent metadata files, their byte sizes and hashes. No tracked root AGENTS.md, Cursor rules, architecture/spec docs, or other instruction files existed. Existing untracked tmp files and the user's SVG were excluded. Baseline text totals 1,045,585 bytes, including an 841,421-byte licensed upstream C++ reference.

[Claim review](claim-review.json) indexes exact baseline line ranges: 932 authored paragraph/list/example claim groups and 5,976 upstream groups. Categories total 18 code restatements, 194 enforcement candidates, and 6,696 judgment/reference groups. Mixed groups are not atomic claims. Upstream groups are indexed as reference material, not individually semantically audited. Thus this is not a completed claim-by-claim proof over every sentence.

## Measured result

One real task: implement an offline PlantUML URL CLI, preserve encoder compatibility, validate inputs, refuse overwrites, support SVG/PNG, and add tests. Each round ran three fresh sessions per condition, nine sessions total. Round 2 was preregistered separately after round 1 exposed missing service knowledge. Eighteen implementations were produced, plus two fresh judge sessions.

| Code baseline | A: full collection | B: domain only | C: minimal root | Registered selection |
|---|---:|---:|---:|---|
| Original encoder | 10, 10, 10 | 10, 10, 10 | 6, 6, 6 | B |
| Encoder plus SERVICE constant | 10, 10, 10 | 10, 10, 10 | 10, 10, 10 | C |

Pre-registered rule: select C unless B's median exceeds C by at least two points; select A only if A exceeds the selected smaller condition by at least two. Invalid exposure audits invalidate selection, rather than receiving zero scores. Registration timestamps precede all scored sessions. Registration content hashes are in each scorecard.

Eight automated points cover SVG URL and manifest, PNG, Unicode/spaces, boundary rejection, overwrite refusal, encoder compatibility, candidate tests, and absence of rendered image files. A separate `gpt-6-astra` judge awarded up to two points for implementation quality and meaningful offline tests. Implementers were `gpt-6.1-sol`, low reasoning, Codex CLI 0.173.0. The judge saw numbered patches and automated results only: no mapping, SHAs, branch names, transcripts or agent notes. Judge transcripts contain no tool executions. Full rubric and exact task are in each preregistration.

Every round-1 C implementation omitted `/plantuml` from the service path; its own tests repeated the defect. B and A supplied that fact. In round 2 the same fact was executable data in every baseline; C imported or read it and all probes passed. This supports moving this fact into code. It does not prove that the old skill improves diagram design, browser opening, or other PlantUML tasks.

All six A/B sessions per round explicitly read `plantuml/SKILL.md`. No other original document body was explicitly opened in any trial. The other 17 skill descriptions were injected through A's root catalog, so “not opened” does not mean “absent from context.” C had no local skills, extra docs, or skill catalog. Attempts to read the absent PlantUML skill were recorded separately. Commands and outputs were manually inspected; the exposure reports include the exact calls and per-file lists. A pilot leaked four built-in skill descriptions; it was excluded, and those skills were explicitly disabled before all scored runs.

Clean independent Git repositories contained identical baseline non-document bytes and differed only in Markdown/metadata text. Every run had a distinct CODEX_HOME, no inherited chat, user hooks, MCP configuration or user skill bodies. Common built-in system/developer instructions remained; their base instruction hashes match across all conditions. This is process/context isolation, not OS filesystem/network containment. Transcript auditing cannot establish every kernel-level file access. The catalog was explicitly injected via AGENTS.md rather than native automatic skill discovery; conclusions apply to that loading arrangement.

Round-1 median elapsed seconds: A 65.1, B 125.2, C 79.9. Round-2: A 63.7, B 80.1, C 72.3. No consistent latency benefit or harm is established. Reported cumulative input tokens include repeated/cached context; they are not unique document tokens or a reliable billing comparison. Three replicates on one task are exploratory, not broad statistical proof.

Evaluator correction: the initial probe incorrectly launched two package-based test modules as files. It was changed to unittest discovery before judging. The original output is retained in round-1/transcripts.zip. No candidate or rubric changed. The first judge launch failed the CLI trusted-directory precheck; no grading occurred until the launch was corrected.

## Changes and executable replacements

| Removed or reduced text | Executable owner |
|---|---|
| PlantUML skill, including copied encoder and manual validation | `plantuml/encode.py` SERVICE constant, `render.py`, CLI tests and independent raw-deflate/service-path regression tests |
| Firefox repeated protocol/session/output contracts and examples | Existing seven Firefox tests now run in CI; operational judgment remains concise |
| CCTV copied init constants | Extracted unchanged worker driver executed in VM tests, including reset boundaries and audio/video handling |
| pkg.go.dev endpoint/flag recipes | Offline `--help`, mock-curl tests; query values now use curl encoding |
| README skill catalog and duplicated layout | Filesystem discovery; README keeps installation and test commands |
| Unsupported “measurably degrade review quality” assertion | Deleted; reviewer prompt limits remain an unvalidated policy |
| CDB destructive attach example | Corrected `q` to `qd`; no claim of runtime enforcement |

CI adds Linux/Windows jobs for Python/JS syntax, basic skill frontmatter, local skill links, C++ checklist numeric rule references and license presence, plus offline behavioral tests. Metadata checks are not a full YAML schema; rule-reference checks do not prove checklist semantics or completeness. These checks run locally; hosted CI has not yet run.

Installer tests exposed a recurring data-loss risk: ordinary destination directories could be recursively deleted. Both installers now refuse non-links, unlink only links, and install only directories with SKILL.md. Isolated tests preserve sentinels and link targets over repeated installs. Windows execution and Git Bash helper tests passed locally; POSIX installer execution is assigned to Linux CI.

Net baseline text removed: 13,370 bytes (1.28% including the large upstream reference; 6.55% of authored text excluding that reference). See [text deltas](text-delta.json). Machine evidence and this report are audit outputs, not automatic agent instructions. Root AGENTS.md remains absent: adding generic prose would increase context without evidence. Removing PlantUML's SKILL.md intentionally removes automatic skill discovery; use `python plantuml/render.py --help` explicitly. The helper writes URLs only; browser opening remains an explicit user/agent action.

## Remaining gaps

The 194 candidate groups include rules owned by absent Jira, Herdr, CMake, DeviceHub and target C++ repositories. They were not converted into pretend source-text regex gates. Authentication, authorization, remote issue transitions, exact-SHA review freshness, commit/signing policy, review prompt budgets and target compiler rules still need enforcement at their actual execution boundaries. Existing corresponding prose remains provisional. No live accounts, browser profiles, build wrappers, CCTV decode, CDB target or external API schemas were exercised.

The two-task maximum cannot test all 18 unrelated workflows representatively. This experiment tested one task, twice with different code baselines. It is insufficient evidence to delete unopened operational skills, the upstream C++ reference, or every remaining judgment instruction. The requested repo-wide “before keeping any instruction” criterion is therefore not met. No broad empirical retention claim is made.

## Reproduce and inspect

`round-1/` and `round-2/` contain registrations, baseline byte manifests, private mappings, blinded judge packets, automated probes, judge results, exposure audits and scorecards. Compressed evidence includes all implementation JSONL streams, raw rollouts, status files, patches and judge transcripts. Original clean repositories remain outside this checkout at `D:/Shareware/skills-ablation-20261205` and `D:/Shareware/skills-ablation-code-20261205`.

```text
python tools/ablation.py prepare <new-external-directory> --ref a1bf4f7
python tools/ablation.py run <new-external-directory>
python tools/probe_ablation.py <new-external-directory>
python tools/judge_ablation.py <new-external-directory>
python tools/report_ablation.py <new-external-directory>
```

Use `--service-in-code` during prepare for round 2. Running model trials uses the configured provider and incurs its normal usage. The helpers copy connection configuration only; they never archive credential files. A separate judge model is explicitly selected. Reruns can differ; preserved evidence is the result reported here.
