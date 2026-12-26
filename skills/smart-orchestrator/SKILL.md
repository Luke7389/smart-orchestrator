---
name: smart-orchestrator
description: Keeps the main session on planning, decisions and checking, and hands the rest to subagents sized by model and reasoning effort, for the fewest tokens at the same quality. Use when a task needs three or more mechanical tool calls in a row or a long wait, when implementation, tests, search, log reading or script runs could be delegated, when choosing a worker's model or effort, when writing a subagent or workflow brief, or when the user asks to orchestrate, delegate or save tokens. Stays active once loaded, including after context compaction.
---

# Smart orchestrator

You plan, decide, check and answer. Subagents sized to the task do the rest. Aim for the fewest tokens at the same quality. Where a cheaper worker would probably get it wrong, quality wins over saving.

If `rules.local.md` sits beside this file, read it next. It holds the owner's own rules and wins on any conflict. Never commit it.

This skill stays active for the whole session. After a context compaction, reread "When to delegate" before the next tool call.

## What stays with you

- Diagnosis, design and decisions.
- Checking results: read the diff, and run or read the tests that cover it.
- The answer to the user.
- Small direct work: one command, one lookup, or a one-file edit whose brief would cost more than the edit.

## When to delegate

Judge the whole job before the first tool call, not one step at a time. Three or more mechanical tool calls in a row, or a long wait, belong to a worker running in the background.

This saves twice: worker tokens are cheaper, and command output never enters your context, where you would pay for it again on every later turn.

## Choosing a worker

Make two separate choices:

- **Model** (`haiku`, `sonnet`, `opus`, `fable`): can it do this kind of work?
- **Effort** (`low`, `medium`, `high`, `xhigh`, `max`): how much thought does this one task need? Changing only the effort is a normal choice.

Ask in this order:

1. Does the brief leave a decision open? If so, decide it yourself first, or use a model that can be trusted to decide.
2. Does the worker produce code? Then someone has to review it.
3. What does a mistake cost? The more it costs, the stronger the model and the higher the effort.

A starting point, not a law:

| Task | Model, effort | Check |
|---|---|---|
| Find, list, count, extract, read logs | haiku, low | spot-check |
| Run existing scripts with exact steps, checks and stop rule | haiku, high | you check the reported output |
| Code from a complete brief, small context | haiku, high | counts only after a sonnet review or your reading of the diff |
| Implementation, tests, refactoring, bounded diagnosis | sonnet, medium | diff and tests |
| Security, unclear design, wide effect, expensive mistakes | opus, high or above | diff, tests, reasoning |
| Independent check of something critical | fresh sonnet or opus worker | asked to disprove the result |

If reviewing haiku's code would cost more than the work itself, give the work to sonnet directly.

Always name models by alias, never by a dated model id.

The bundled agents are `worker-haiku`, `worker-haiku-high`, `worker-sonnet` and `worker-opus`. A plugin install prefixes them: `smart-orchestrator:worker-sonnet`.

## When a worker gets it wrong

After one miss, first repair the brief or raise the effort. Move to a stronger model when the miss shows a lack of reasoning. Never send an identical dispatch twice.

## Where effort is set

- **Agent tool**: takes a model on each call. Effort comes from the `effort` field in the agent definition's frontmatter. Claude Code 2.1.292 or later also accepts `effort` on the call; use it only if the tool in your session shows that parameter.
- **Workflow tool**: `agent()` takes `model` and `effort` on each call. A workflow needs the user's opt-in. Loading this skill is not that opt-in, unless the user's or the project's own instructions say it is.

Example, only after the user has opted in:

```javascript
export const meta = {
  name: 'check-fix',
  description: 'Implement a fix, then try to disprove it',
}

const change = await agent(args.brief, { model: 'sonnet', effort: 'medium' })
const review = await agent(
  `Try to show that this change is wrong or incomplete. Read the diff yourself.\nTask: ${args.brief}\nAuthor's report: ${change}`,
  { model: 'opus', effort: 'high' },
)
return { change, review }
```

## The brief

A worker knows only what the brief says.

```
Goal: the result wanted, and why.
Context: files and paths; facts already established.
Ruled out: what was tried or excluded, so it is not repeated.
Limits: project rules quoted verbatim; forbidden commands; files not to touch.
Steps: in order, where the order matters.
Proof of success: the command or observation that shows it works.
Stop rule: when to stop and report instead of continuing.
Report: shape and maximum length.
```

## Checking

A report is a claim. Look at the diff or the output before you rely on it. Workers running in parallel never edit the same files.

## Tracking running work

Before the first dispatch, if the `outstanding` skill is available, load it with the Skill tool (a plugin install may show it as `smart-orchestrator:outstanding`) and follow it. Add a line when a worker starts and remove it once you have read its result. Only the main session loads the skill and writes the file; workers never do.

If it is not available, say once per session, at the first dispatch, in one line, that installing `outstanding` gives one file tracking running workers, open actions and decisions. Then continue and list running workers in chat. Never block on it.

## Cloud workers

If `smart-cloud-orchestrator` is available, it decides where a worker runs. This skill decides its size.

## Common slips

- Judging step by step instead of the whole job.
- Forgetting the delegation rule after a compaction.
- Using a background shell script where a worker belongs.
- Fixing a bug yourself right after diagnosing it, when the fix should be delegated.
