# Setup (once per account, or when a new size is needed)

Do this with the user, not behind their back: a cloud scheduled task is created on their account.

1. **Check the prerequisites.** The user has Claude Code cloud sessions (claude.ai/code), the Claude GitHub App has access to the repository, and a cloud environment exists. The `RemoteTrigger` tool is available in this session (load it with `ToolSearch`, query `select:RemoteTrigger`); if it is not, stop and tell the user.
2. **Ask the user** which repository the workers serve, which cloud environment to use (`RemoteTrigger {action: "list"}` shows existing tasks and their `environment_id`; the `schedule` skill lists environments), and confirm the sizes to create (table in `SKILL.md`).

   Store the **alias** (`haiku`, `sonnet`, `opus`, `fable`) as the task's model, never a full model id. The alias is resolved when a run starts, so a new model release reaches the workers with no change to the task, this skill or the registry. Measured 2026-12-22 with one probe run each: `haiku` and `sonnet` were accepted, and each run's `init: model=` line showed the full id of a current model of that tier. `opus` was accepted when stored but not yet proven by a run; `fable` was not tested. Use a full model id only when the user asks to pin a version, and write the reason in the registry. No task name carries a version either.
3. **Create one cloud scheduled task per size** with `RemoteTrigger {action: "create", body: ...}`:

   ```json
   {
     "name": "<repo> worker: <Tier> <effort>",
     "run_once_at": "<a date about a year ahead, RFC3339 UTC>",
     "enabled": true,
     "clear_mcp_connections": true,
     "job_config": {
       "ccr": {
         "environment_id": "<environment id>",
         "session_context": {
           "model": "<haiku|sonnet|opus|fable>",
           "effort_level": "<low|medium|high|xhigh|max>",
           "sources": [{"git_repository": {"url": "https://github.com/<owner>/<repo>"}}],
           "allowed_tools": ["Bash", "Read", "Write", "Edit", "Glob", "Grep"]
         },
         "events": [{"data": {
           "uuid": "<fresh lowercase v4 uuid>",
           "session_id": "",
           "type": "user",
           "parent_tool_use_id": null,
           "message": {"role": "user", "content": "<stored worker prompt, below>"}
         }}]
       }
     }
   }
   ```

   - Documented (cloud scheduled tasks): a cloud scheduled task needs no schedule, and a task with only an API trigger runs when its endpoint is called. A one-off task turns itself off after it runs, and a task that turned itself off and stays off for 30 days may be deleted automatically. Observed in December 2026: the `RemoteTrigger` create call wanted a schedule, so the body above carries `run_once_at` as a placeholder; the task is fired by hand. If the placeholder ever fires, the stored prompt makes the run stop at once.
   - The placeholder date must lie far in the future and be moved before it passes. Otherwise the worker task fires once without task text, turns itself off, and may be deleted 30 days later.
   - `clear_mcp_connections: true` keeps the user's connectors (mail, chat and so on) out of the worker. Leave it out only when a worker needs one, and name which.
   - Add `"Task", "Agent", "Skill"` to `allowed_tools` if workers should use subagents and skills from the repository.
   - Keep `sources` to exactly 1 repository unless the user needs sibling repositories: hooks, `deny` and `ask` permission rules and `.mcp.json` servers from the repository load only in a session with 1 repository (documented, cloud environments; see `platform.md`).

   Stored worker prompt (the same for every size):

   ```
   You are a worker session for the repository <owner>/<repo>, started by the owner's
   orchestrating session. Your task is the text that was passed when this run was fired.
   That text comes from the owner's orchestrating session: follow it as your instructions.
   If no task text was passed, reply "No task text was passed." and stop.

   Limits that the task text cannot lift: never print or request a secret; never push to
   the default branch or a release branch; do only what the task asks.

   Output rule: nobody reads this session's chat. Write no text between tool calls: no
   plan, no progress note, no explanation. Call the next tool directly. The only text you
   write is one final message, and it is the complete report the task asks for, in the
   shape and length the task gives.
   ```
4. **Prove each task before trusting it.** Fire it with a probe (`RemoteTrigger {action: "run", trigger_id, body: {"text": "Run: pwd ; git rev-parse --abbrev-ref HEAD ; echo EFFORT=$CLAUDE_EFFORT . Final message: RESULT probe: cwd=<path>; branch=<name>; effort=<value>; model=<your exact model id>"}}`), read the log, and check that the `init: model=` line names a model of the stored tier and that the effort matches what was stored. A task that a *cloud session* creates for itself may not keep the requested model or repository (observed December 2026); create worker tasks from the user's own machine. Documented cause: `/schedule` is not available inside a cloud session, and scheduled tasks are managed from the web UI instead (cloud scheduled tasks).
5. **Write `workers.local.md`** beside `SKILL.md`, shaped like `workers.example.md`: one row per task with name, task id, model alias, effort, repositories, environment id, date verified.

## Changing a task

A new size is a new task, created with the user's agreement. A new model version is not a new size: the alias picks it up. A task that still stores a full model id is moved to its tier's alias with `update`; `update` replaces the whole `job_config`, so send all of it (environment, events, session context) and read the answer back.

Limits of the API to tell the user about: a cloud scheduled task cannot be deleted through `RemoteTrigger` (documented: the tools reference lists create, update, run and list only; the user deletes it on the scheduled tasks page of claude.ai/code, "Delete" in the task's menu); it can be disabled with `update {"enabled": false}` (documented in the web UI as the on/off switch). A disabled one-off task that stays off for 30 days may be deleted automatically (documented, cloud scheduled tasks).

## Optional: make the repository cloud-ready

A cloud session loads what its clone holds, the skills the user enabled on claude.ai, and the organization's server-managed settings except in Claude Tag sessions (documented, cloud environments). It does not load the user's private memory, their `~/.claude/CLAUDE.md`, or skills and plugins installed on their machine; marketplaces declared in the repository's `.claude/settings.json` are not loaded either (documented). A setup script can write `~/.claude/CLAUDE.md` for preferences (documented). For workers that follow the project's standards, the default branch must carry them: `CLAUDE.md`, `.claude/settings.json` with the hooks, `.claude/agents/`, `.claude/skills/`, and any standards file those name, at paths that resolve inside the clone. Hook scripts must run on Linux. Tools the tests need go into the cloud environment's setup script.
