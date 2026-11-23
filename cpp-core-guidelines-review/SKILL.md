---
name: cpp-core-guidelines-review
description: "Review new or changed C++ code, staged changes, or specified C++ files using project rules first and C++ Core Guidelines as a fallback. Use for C++ Core Guidelines reviews or requests to review C++ by guideline chapter or topic."
---

# C++ Core Guidelines review

Perform a read-only review. Start with the [chapter checklist](references/checklist.md) to identify review questions and fallback rule IDs. To verify a rule's wording, exceptions, or rationale, or to review a user-requested rule, search the [bundled C++ Core Guidelines](references/CppCoreGuidelines.md) by rule ID (for example, `I.2:`) and read the relevant section. If the bundled copy is unavailable, use the checklist and disclose any resulting limitation on a conclusion.

## Select the review scope

- **New or changed code.** Default to `git diff HEAD --` plus untracked files from `git ls-files --others --exclude-standard`. In a repository with no commits, review existing tracked and untracked files from `git ls-files --cached --others --exclude-standard` as additions. For staged-only review, use `git diff --cached --` and read the index version where it differs from the working tree. For an explicit commit or range, use its diff, base and target versions. Include C++ headers, sources, template implementation files, and Objective-C++ sources where the changed code uses C++. Inspect deletions and renames for effects on surviving code.
- **Specified files.** Review the entire requested files by default, including unmodified lines. Honor any narrower range or topic in the request. Read associated declarations, definitions, callers and tests as needed to verify behavior.
- When paths and a diff scope are both given, apply both. In diff mode, report issues introduced or exposed by the change, including consequences in unchanged callers. Anchor each finding to the changed code that causes it. Read context outside the target to establish evidence.

## Apply project rules first

Read the `AGENTS.md` files that govern the target, along with relevant project coding standards, formatter and linter configuration, and documented build, architecture or platform contracts. Resolve precedence among project rules using their stated scope and applicable repository instructions.

For each review question, apply an explicit project rule wherever it governs that point. Use the C++ Core Guidelines only for points the project leaves open, including other questions within the same chapter. An upstream preference superseded by a project rule yields no finding. A pattern in nearby code or a copy of upstream guidance alone does not establish a project rule.

For example, this repository's `AGENTS.md` governs casing and the `m_` and `g_` prefixes. Apply those rules before the upstream naming suggestions and still check uncovered questions such as confusingly similar names. Apply Qt-first APIs where appropriate, and inspect QObject parent ownership, thread affinity, connection type and receiver context when judging lifetime.

## Run four parallel read-only reviews

The main agent starts four subagents, one per chapter group. Start all four before waiting for results. If concurrency is limited, start as many as possible and launch the remaining reviews as slots free up.

1. `P / I / F`
2. `C / R / GSL`
3. `ES / Con / T / SL / CPL`
4. `Per / CP / E / SF / NL / Pro`

Give each subagent the same target paths and Git versions, applicable project rules, paths to the checklist and bundled guidelines, and any user-specified focus. Each subagent reviews its assigned chapters within that scope without modifying files or launching other agents. Trace affected contracts, success and failure paths, ownership and lifetime, and shared state. For headers and public APIs, inspect representative consumers and relevant build or platform constraints. Apply type, bounds, and lifetime checks across groups.

Have each subagent return candidate findings with a code location, rule source, concrete scenario and consequence, and suggested fix. Record each assigned chapter as checked, inapplicable, or limited by missing evidence. The main agent covers `Enum`, `A`, and `NR` where applicable while the subagents work. For a topic-only review, apply the requested focus to all assignments and coverage.

## Verify and consolidate findings

After collecting the four results, the main agent merges duplicates and independently verifies each candidate against the reviewed source version, affected callers or execution paths, and the applicable project rule or guideline. Include only verified findings in the final report. If a subagent review cannot be obtained, the main agent checks that group where possible and reports any remaining coverage gap.

Optional compiler diagnostics or static analysis can corroborate a finding when the target's build flags are available and the checks can run without modifying the repository. Verify diagnostics against the source and project rules. Document the checks actually run.

## Report

Order findings by impact. Give each distinct issue a severity, code location, applicable rule source, the concrete scenario and consequence, and the smallest effective fix. Cite the project rule by path and section, or the fallback by Core Guidelines chapter and rule ID when available. Link the local source when possible. Group overlapping rules under the same finding.

- **Must fix** for demonstrated defects such as undefined behavior, a race, a resource leak, data loss, or a broken contract.
- **Should fix** for a concrete maintainability, portability, robustness, or performance cost.
- **Nit** for a clear violation of an applicable style convention.

Close with the review scope, chapters checked or inapplicable, and material gaps. A compact coverage line is enough. If there are no findings, say so for the reviewed scope.

Example requests:

- `$cpp-core-guidelines-review 审查当前新增或修改的 C++ 代码`
- `$cpp-core-guidelines-review 审查暂存区的 C++ 变更`
- `$cpp-core-guidelines-review 按章节审查 path/to/example.cpp 和 path/to/example.h`
