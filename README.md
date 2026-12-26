# smart-orchestrator

A Claude Code plugin. The main session plans, decides and checks; subagents sized to each task do the rest. The goal is to use fewer tokens without losing quality.

## The three skills

- `smart-orchestrator`: decides what to delegate, which model and reasoning effort each worker gets, how to brief it and how to check its result.
- `smart-cloud-orchestrator`: decides where a worker runs.
- `outstanding`: keeps one file that tracks running workers, open actions and decisions.

`smart-orchestrator` sizes a worker. When `smart-cloud-orchestrator` is present, it places the worker. When `outstanding` is present, the main session records the worker in its file. `smart-orchestrator` also works without the other two.

The plugin ships four agents: `worker-haiku` (read-only lookup), `worker-haiku-high` (exact-brief execution), `worker-sonnet` (implementation) and `worker-opus` (hard reasoning).

## Install as a plugin

In Claude Code, from a local copy of this folder:

```
/plugin marketplace add /path/to/smart-orchestrator
/plugin install smart-orchestrator@smart-orchestrator
```

Skill and agent names then carry the `smart-orchestrator:` prefix.

## Install by copying folders

Copy any folder under `skills/` to `~/.claude/skills/` (all projects) or `.claude/skills/` (one project). `smart-orchestrator` also uses the agents: copy `agents/*.md` to `~/.claude/agents/` or `.claude/agents/`. Restart Claude Code.

## Requirements

- Claude Code with skills and subagents.
- Access to the model aliases the agents name (`haiku`, `sonnet`, `opus`).

## Limits

- Skills are instructions, not enforcement. A session can still drift from them.
- Effort levels depend on the model. A model without effort support ignores the low and high difference between the two haiku workers.
- The `CLAUDE_CODE_EFFORT_LEVEL` environment variable overrides the effort set by any agent.
- Workflows need your explicit opt-in.
- Token savings depend on the task. No figure is claimed.

## Your own rules: `*.local.md`

Put your own rules in `rules.local.md` beside a skill's `SKILL.md`. `smart-orchestrator` reads it after `SKILL.md`, and it wins on conflict. `.gitignore` excludes `*.local.md`, so it is not committed. A plugin update can replace the installed plugin folder, so to keep local rules, install by copying folders.

## License

MIT. See `LICENSE`.
