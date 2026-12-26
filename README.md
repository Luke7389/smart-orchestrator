# smart-orchestrator

A Claude Code plugin. The main session plans, decides and checks; subagents sized to each task do the rest.

- **It aims to keep costs low.** Each task goes to the smallest model and reasoning effort that can do it well, so the expensive model is kept for the hard parts.
- **Important items stay visible and organised.** Your open actions, risks and decisions stand in one file per session, grouped by topic, next to what is running.
- **Noise is cut.** Status reports, recaps and finished items stay out of that file, and chat gets a line or two with a link to it.

## The three skills

- `smart-orchestrator`: decides what to delegate, which model and reasoning effort each worker gets, how to brief it and how to check its result.
- `smart-cloud-orchestrator`: decides where a worker runs.
- `outstanding`: keeps one file that tracks running workers, open actions and decisions. Its last section holds Claude's own notes for the session.

`smart-orchestrator` sizes a worker. When `smart-cloud-orchestrator` is present, it places the worker. When `outstanding` is present, the main session records the worker in its file. `smart-orchestrator` also works without the other two.

The plugin ships four agents: `worker-haiku` (read-only lookup), `worker-haiku-high` (exact-brief execution), `worker-sonnet` (implementation) and `worker-opus` (hard reasoning).

## Install as a plugin

In Claude Code:

```
/plugin marketplace add Luke7389/smart-orchestrator
/plugin install smart-orchestrator@smart-orchestrator
```

Skill and agent names then carry the `smart-orchestrator:` prefix.

## Install by copying folders

Copy any folder under `skills/` to `~/.claude/skills/` (all projects) or `.claude/skills/` (one project). `smart-orchestrator` also uses the agents: copy `agents/*.md` to `~/.claude/agents/` or `.claude/agents/`. Restart Claude Code.

## The hook

The plugin runs one script on your machine: `skills/outstanding/print-after-compact.sh`. After each context compaction it prints the session's outstanding file, so Claude has its notes back. It reads that one file, writes nothing and uses no network. It needs `sh`.

If you installed by copying folders, add the hook to `~/.claude/settings.json` yourself:

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "compact",
        "hooks": [
          { "type": "command", "command": "sh ~/.claude/skills/outstanding/print-after-compact.sh", "timeout": 10 }
        ]
      }
    ]
  }
}
```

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
