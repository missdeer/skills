---
name: multi-agent-discuss
description: Host a two- or three-agent discussion on a difficult user-supplied topic with existing Claude Code, Codex, and Antigravity sessions through Herdr. Use when the user asks these agents to discuss, challenge competing explanations or proposals, and reach a concrete decision.
---

# Multi-agent discussion

The agent in the user's conversation opens and moderates the discussion. Invite up to one existing session of each of the other supported agent kinds. The moderator contributes its own judgment and is the sole relay for participant messages.

If you received a round from a moderator, answer in your current pane and end your turn there.

## Find participants

1. Read and follow the `herdr` skill. If it is unavailable as a loaded skill, run `herdr --skill` to read the installed CLI's copy. Use its caller-context check and CLI discovery instructions.
2. Resolve the moderator's pane with `herdr pane current --current`. Match `herdr agent list` against `herdr pane list --workspace <workspace-id>`, using the caller's workspace by default and honoring sessions the user explicitly identifies elsewhere in Herdr. Use the recognized kind (`claude`, `codex`, `agy`) and exclude the moderator's pane and kind. If multiple sessions match a kind, prefer the sole match in the moderator's tab, otherwise ask which pane to use if the choice is still ambiguous. Address each participant by its resolved pane ID or unique live agent name.
3. Check that each target still hosts the intended agent and is ready (`idle` or `done`) before sending. Work with ready participants while a busy candidate finishes, within the discussion budget. Follow `herdr` guidance for blocked or unknown states. With one participant, hold a two-agent discussion. With none available, report the blocker. Keep the existing pane layout and sessions.

## Moderate the discussion

1. Send each participant the user's question, the constraints and cost limits, the relevant evidence or absolute workspace path, and what the group needs to decide. Ask for an independent judgment, its strongest supporting evidence, and the uncertainty or objection most likely to change the decision. Tell each participant to reply to the moderator in the current pane and keep the work within the discussion's scope. For discussion-only requests, ask for read-only inspection and analysis. The moderator handles any separately authorized execution.
2. Use `herdr agent prompt <target> <prompt> --wait --timeout <milliseconds>`, passing the prompt as one literal argument. Start independent prompts concurrently when there are two ready participants. Give each request a distinct identifier and ask the participant to include it in its final reply so you can recognize the current answer in terminal output. Tell participants that they are responding to a moderated round and should answer directly without recruiting agents or starting another discussion.
3. Read each reply with `herdr agent read <target> --source recent-unwrapped --lines 120`. Match the identifier in the participant's actual response and distinguish it from echoed input and older output. If the wait times out, stalls, or reports a blocked state, inspect `herdr agent get <target>` and recent output before deciding whether to wait, retry a confirmed failed delivery, or proceed with the replies already collected. Follow the `herdr` recovery guidance for truncated output. Attribute missing replies accurately.
4. Compare the replies with your own assessment. Check the evidence, assumptions, costs, and the strongest objection to the leading option. When two participants differ on a point that could change the decision, promptly use Herdr to relay each participant's position, key evidence, and objections to the other, with clear attribution. Ask both to address the same disputed point and say whether the other participant's evidence changes their position. Relay substantive rebuttals or new evidence in time for the other participant to respond within the discussion budget. In a two-agent discussion, bring your own counterargument or verification question to the participant.
5. At each follow-up, restate what the group needs to decide, briefly summarize what is settled, and limit the prompt to the open questions that could change the outcome. Set aside tangents and redirect replies that drift beyond the user's topic or constraints. Reopen a settled point when new evidence could change it.
6. Close once the evidence supports a decision or no concrete follow-up is likely to change it within the user's constraints. Honor any user-supplied budget. In its absence, use 30 minutes as the default time allowance for the discussion, including follow-ups, and keep each wait within the remaining allowance. Reassess when a round adds no material evidence or repeats a settled point.

## Deliver the decision

Give the user a clear outcome in their language. State the feasible option, the evidence and trade-offs behind it, and the next validation or execution step. If proceeding is infeasible within the stated constraints, the budget expires with a decisive uncertainty, or a user decision is required, state what currently blocks progress, what evidence or condition would reopen it, and the cheapest useful next check if there is one. Mention who contributed and any remaining disagreement that affects the decision. Base the conclusion on the evidence and explain the moderator's judgment when positions differ.
