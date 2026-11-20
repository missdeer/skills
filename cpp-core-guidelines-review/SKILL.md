---
name: cpp-core-guidelines-review
description: "Review new or changed C++ code, staged changes, or specified C++ files using project rules first and C++ Core Guidelines as a fallback. Use for C++ Core Guidelines reviews or requests to review C++ by guideline chapter or topic."
---

# C++ Core Guidelines review

Perform a read-only review. Use the [chapter checklist](references/checklist.md) to identify review questions and fallback rule IDs. When the original `CppCoreGuidelines.md` is present at the repository root, consult it for relevant exceptions, rationale, or individual rules requested by the user. If the original is unavailable, use the checklist and disclose the gap where it limits a conclusion.

## Select the review scope

- **New or changed code.** Default to `git diff HEAD --` plus untracked files from `git ls-files --others --exclude-standard`. In a repository with no commits, review existing tracked and untracked files from `git ls-files --cached --others --exclude-standard` as additions. For staged-only review, use `git diff --cached --` and read the index version where it differs from the working tree. For an explicit commit or range, use its diff, base and target versions. Include C++ headers, sources, template implementation files, and Objective-C++ sources where the changed code uses C++. Inspect deletions and renames for effects on surviving code.
- **Specified files.** Review the entire requested files by default, including unmodified lines. Honor any narrower range or topic in the request. Read associated declarations, definitions, callers and tests as needed to verify behavior.
- When paths and a diff scope are both given, apply both. In diff mode, report issues introduced or exposed by the change, including consequences in unchanged callers. Anchor each finding to the changed code that causes it. Read context outside the target to establish evidence.

## Apply project rules first

Read the `AGENTS.md` files that govern the target, along with relevant project coding standards, formatter and linter configuration, and documented build, architecture or platform contracts. Resolve precedence among project rules using their stated scope and applicable repository instructions.

For each review question, apply an explicit project rule wherever it governs that point. Use the C++ Core Guidelines only for points the project leaves open, including other questions within the same chapter. An upstream preference superseded by a project rule yields no finding. A pattern in nearby code or a copy of upstream guidance alone does not establish a project rule.

For example, this repository's `AGENTS.md` governs casing and the `m_` and `g_` prefixes. Apply those rules before the upstream naming suggestions and still check uncovered questions such as confusingly similar names. Apply Qt-first APIs where appropriate, and inspect QObject parent ownership, thread affinity, connection type and receiver context when judging lifetime.

## Check applicable chapters

1. Read the target and trace affected contracts, success and failure paths, ownership and lifetime, and shared state. For headers or public APIs, inspect representative consumers and build or platform constraints.
2. Work through the checklist chapter by chapter across the target. Apply the type, bounds and lifetime checks across all chapters. Use the checklist prompts to identify applicable rules and verify findings against actual paths and inputs. Track each chapter as checked, inapplicable, or limited by missing evidence. Honor an explicit topic-only review and disclose any incomplete scope.
3. Optional compiler diagnostics or static analysis can corroborate a finding when the target's build flags are available. Verify diagnostics against the source and project rules. Document the checks you actually ran, and keep tentative findings out of the issue list.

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
