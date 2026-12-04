---
name: resolve-github-issue
description: Resolve GitHub issues end to end, using two subagents when available, through implementation, validation, PRs, and merging. Use for requests to resolve a specific GitHub issue or work through all open issues; not for issue lookup alone or standalone code reviews.
---

# GitHub Issue Resolution Workflow

The primary agent manages the queue, assigns work, and coordinates merges. Each issue has one owner through implementation and delivery or a documented disposition without code changes.

Skip independent review channels by default, except for the mandatory C++ pre-commit checks below. Do not start other cross-checks or multi-agent reviews, but address actual GitHub review comments and CI failures. Checks explicitly requested by the user for the current run take precedence.

## Scope and Authorization

- Before implementation, assess whether the issue is valid and reasonable based on the reported behavior, relevant code, and project scope. If evidence establishes that it is invalid, a duplicate, already resolved, or outside project scope, explain the disposition and close it without creating a PR. If information is insufficient, keep it open and report the blocker instead of implementing or closing it blindly.
- After processing each issue, use `gh issue comment` to reply to its creator, mentioning their GitHub handle. Summarize the outcome and rationale, link any PR, and report validation results or remaining blockers. Post this reply even when no code change is made.
- When specific issues are requested, resolve only those issues. When asked to clear the queue, keep claiming actionable open issues in the current repository. If only blocked or externally owned issues remain, report them and stop; do not claim the queue is clear. Pull requests do not count as issues.
- A request to execute this workflow authorizes code changes, commits, pushes, PR creation, necessary discussion replies, merges, and cleanup of remote branches, local worktrees, and local branches after merging, within the specified repository and task scope. Do not repeatedly ask for confirmation at each step. Requests only to inspect or plan do not authorize these actions.
- Do not interpret clearing the queue as closing unresolved issues, or merge unrelated bot PRs along the way.
- When requirements are ambiguous, first read the issue body, comments, attachments, and linked tasks. Continue unaffected work. If a user decision is necessary, ask only about the blocking point.
- If authentication, permissions, external services, or missing required information block progress, report the specific blocker and unfinished work. Do not bypass branch protection, required checks, or approvals, or retry the same failure indefinitely.

## Claiming Work and Isolation

1. Read the repository's `AGENTS.md`, project scope, and build conventions. Check remotes, the default branch, workspace status, and existing worktrees. Protect the user's uncommitted and untracked files.
2. Always use `gh` to access GitHub resources, including issues, PRs, comments, reviews, and CI. Use `gh api` for direct API calls; do not use GitHub plugins, browsers, or other HTTP clients. Identify the repository from its remote; do not hard-code a repository, branch, or issue number from a previous run.
3. List open issues and PRs with pagination. Check for existing branches, PRs, or assignees already working on them to avoid duplicate implementation. Identify dependencies and prioritize tasks that can be completed independently.
4. Use two subagents when available, each claiming a different actionable issue. If only one issue is actionable, one implements it while the other only monitors the queue and PR. If fewer subagents are available, use the available capacity; without subagents, the primary agent performs the delivery cycle sequentially. If no tasks remain, do not invent work.
5. Use a separate branch and worktree for each issue requiring code changes. Create every worktree under the current project's root `.worktree/` directory, for example `<project-root>/.worktree/issue-<number>`, with build directories and temporary files inside that worktree. Do not share build caches or write code concurrently in the primary workspace.
6. The primary agent keeps a brief status record: issue, owner, worktree, branch, PR, disposition, blockers, and next step. Assign the next actionable issue immediately after a task finishes. Do not reclaim blocked issues during the same run unless new information or a state change resolves the blocker. Sequence work when shared files or dependencies would conflict.

Each assignment must specify the issue URL, isolated workspace location, repository rules, acceptance criteria, authorization to commit, push, and merge, the instruction to skip independent reviews and cross-checks except for the mandatory C++ pre-commit checks below, and who will perform the merge. Require the subagent to complete the entire cycle below autonomously, without waiting for the primary agent at every step.

## Subagent Delivery Cycle

1. **Implement.** Read the issue and relevant code, search callers, and identify affected interfaces, resources, and tests. Reuse existing implementations, fix the root cause, and preserve data protection and error handling. Follow the project's performance priorities; do not add unrelated features or dependencies.
2. **Verify.** Complete the build and smoke tests applicable to the change. Add the smallest effective regression test for nontrivial changes. Provide screenshots for visual changes as required by the repository. Keep screenshots captured for testing in an ignored temporary directory; do not stage or commit them to the Git repository. Record manual checks that were not performed.
3. **Commit and push.** Commit immediately after applicable checks, including the mandatory C++ pre-commit checks below, pass. Follow repository conventions and the commit skill when available. Stage your own changes by filename and retain hooks and signing. Push the dedicated branch; never force-push the default branch. Prefer ordinary pushes when updating the PR branch. If rewriting is necessary, use force-with-lease only on your own branch.
4. **Create a PR.** Use one focused PR per issue. Describe the problem and final behavior, include `Closes #<issue-number>`, and report validation results and remaining manual checks. Update an existing PR instead of creating a duplicate. Use structured arguments or `gh --body-file` for multiline bodies, preserving actual newlines.
5. **Monitor the current commit.** Track the PR's latest head, CI, review threads, and merge status. Success on an older head is not evidence that a new commit passes. Poll about every 60 seconds and back off on rate limits or temporary network failures; avoid busy-waiting.
6. **Address reviews.** Read actual review comments, fix confirmed issues within scope, add relevant regression tests, rerun affected checks, and push to the same PR. Reply with how each comment was addressed, and resolve threads only after fixing the issue. Explain with evidence when a comment does not apply; do not ignore valid concerns to get a merge.
7. **Address CI failures.** Read failed job logs and fix the cause. Rerun only clearly transient failures; do not repeatedly rerun to hide consistent failures. You may cancel older runs for the same PR that have been superseded by a new commit and still consume resources. Keep the latest run; do not cancel runs for other PRs or the default branch.
8. **Resolve conflicts.** Sync with the default branch and resolve conflicts in your own worktree, preserving valid behavior from both sides. Rerun affected builds and smoke tests before pushing.
9. **Merge.** Merge immediately using a method allowed by the repository once all expected CI for the current head succeeds, required checks are satisfied, valid review concerns are addressed, and no conflicts remain. Jobs not expected to run because their trigger conditions do not apply may remain skipped. Assign exactly one person or agent to perform the merge to avoid duplicate actions by the primary agent and subagent.
10. **Finish.** Confirm that the PR is actually merged and the issue is closed. Delete the corresponding remote branch, local worktree, and local branch as described below, and report the merge commit, validation, and cleanup results. If automatic closure did not occur, verify that the task is complete before closing the issue. Refresh the queue before claiming another task.

## Mandatory C++ Pre-commit Checks

For every commit that changes C++ code, including headers, complete these checks in the issue's worktree before committing:

1. Run `clang-format` and `clang-tidy` on the affected C++ code using the repository's configuration and build settings. If the project uses Qt, also run `clazy`.
2. After those tools finish, run the [cpp-core-guidelines-review](../cpp-core-guidelines-review/SKILL.md) skill on the C++ changes, including its required review passes.
3. Fix all issues reported by the tools and the review skill. Rerun affected checks and the review after fixes until no issues remain, and rerun affected builds and tests. This gate also applies to follow-up commits for review comments, CI failures, and conflict resolution.

Do not commit with unresolved issues or incomplete required checks. If a required tool, skill, or build configuration is unavailable, report the blocker and preserve the worktree without committing. Record the check results in the PR and final report.

## Cleanup After Merging (Required for Every PR)

- When claiming a task, record the dedicated worktree's absolute path, remote, and branch name. Clean up only this task's resources. Do not delete the default branch, the user's workspace, or other agents' branches or worktrees.
- Confirm that the PR is merged and record its final head SHA. Verify that the local and remote branches to be deleted still point to that SHA. If new commits have appeared, preserve the affected resources and report them; do not delete subsequent work.
- Run cleanup from the primary workspace or another directory that will be retained. Confirm that the implementation agent has stopped using the worktree and that it contains no uncommitted changes or untracked files that must be preserved. Before deleting generated files, verify that their absolute paths are inside the task's worktree. Do not use wildcards or force-remove worktrees.
- Delete the PR's remote head branch, for example with `git push <remote> --delete <branch>`. If the platform already deleted it automatically, consider this step complete. Do not rely on `gh pr merge --delete-branch` to clean up a separate local worktree automatically.
- Remove the worktree with `git worktree remove <absolute-path>`, then delete the local branch with `git branch -d <branch>`. Squash or rebase merges may fail the ancestry check. Use `git branch -D <branch>` only after verifying that the PR is merged, the local branch exactly matches the final PR head, and no additional work exists.
- Finally, verify that the remote branch, local branch, and worktree no longer exist. If permissions, open files, or unsaved work prevent cleanup, preserve the state and report the specific remaining resources. Do not mark cleanup complete.

## Repository Build and Test Conventions

Derive build, configuration, and test commands from the current repository's `AGENTS.md`, project scripts, and CI configuration. Follow applicable build skills and wrappers when required by the project. Keep build outputs inside each worktree. Verify which tests actually run; a successful build alone does not establish that smoke tests passed.

## Queue Completion Criteria

- Every requested issue is either implemented with its PR merged and issue closed, or closed without code changes with an evidence-based explanation. Blocked or externally owned issues remain unfinished and must be reported. In queue-clearing mode, perform another paginated check; the queue is clear only when no open issues remain.
- Finally, check your own PRs for outstanding CI failures, reviews, or conflicts. Explicitly list genuine blockers; do not claim that the queue is clear when it is not.
- Remote branches, local worktrees, and local branches for all merged tasks are cleaned up. Explain any resources that were retained.
- As the final operational step, after all issue processing, merges, and cleanup, switch to the corresponding local default branch and run `git pull --rebase <remote> <default-branch>`. If conflicts occur, inspect both sides and attempt to resolve them while preserving valid behavior and local work. Run applicable checks for the conflict changes, stage only the resolved files, and run `git rebase --continue`; repeat for subsequent conflicts. Verify that the rebase completed and the local branch contains the fetched remote tip before reporting completion. If user changes, a missing local branch, or conflicts that cannot be resolved reliably prevent completion, preserve the state and report the specific blocker; do not force-reset or discard commits to bypass conflicts. Do not delay already verified delivery with a redundant build after syncing unless a new risk appears.
- The final report lists issue dispositions, PRs, merge commits, and build, test, and CI results. End with skipped checks and actual limitations.
