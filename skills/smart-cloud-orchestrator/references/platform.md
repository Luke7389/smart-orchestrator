# Platform facts, limits and evidence

The platform changes. Every fact here carries its source or observation date; verify with a probe run or re-read the documentation when it matters.

## What a cloud VM is (observed in December 2026)

- Ubuntu 24.04, 4 vCPU, about 16 GB RAM, user `root`. Common tools are present; a shell or CLI the project needs may be missing until the environment's setup script installs it.
- Idle: after a few minutes without activity the session's VM pauses with its files saved, and a paused VM can later be reclaimed (documented, cloud environments and Claude Code on the web). After a reclaim the conversation history is restored, but shell commands, subagents and session-scoped scheduled tasks that were still running are not (documented); a thread that resumes from a fresh clone can lose uncommitted changes, so a long task commits and pushes work in progress (documented, Claude Projects). A run therefore finishes inside one busy turn.
- Command time limits: see `time-limits.md`.
- Documented (cloud environments): approximate resource ceilings that may change over time, 4 vCPUs, 16 GB of RAM and 30 GB of disk; the VM may stop tasks that need significantly more memory. Observed: at the 16 GB ceiling the kernel kills the biggest process. `CLAUDE_CODE_TOOL_MEMORY_LIMIT` (documented, tools reference) caps the memory of one command.
- Browser test suites needed 1 worker per VM; shard a big suite over several runs instead of raising parallelism. Sharded shape, proven on a browser suite: one run per shard, each on its own cloud VM, using the test runner's own shard flag (for example `--shard=N/3` with `--workers=1`), all fired in one message; one timer sized above the slowest observed shard, because the wall time of one shard varied by a factor of about 2 between rounds depending on how many cloud VMs ran at once.
- Documented (cloud environments, settings): a session with exactly 1 repository loads that repository's `.claude/settings.json` hooks, its `deny` and `ask` permission rules and its `.mcp.json` servers. The repository's `allow` rules and `additionalDirectories` do not load in an Anthropic-hosted environment. A session with several repositories starts above the clones, gets them side by side, and reads only the `enabledPlugins` and `extraKnownMarketplaces` keys from each repository's `.claude/settings.json`: no hooks, permission rules or `env`. Observed: skills, agent definitions and `CLAUDE.md` load in both cases.
- `gh` commands that use GraphQL fail (`gh pr create`, `gh pr close`); `gh api repos/...` (REST) works.
- Documented (Claude Code on the web): watching a pull request created in a cloud session is an opt-in switch, Auto-fix, in the menu next to the pull request's title; it needs the Claude GitHub App. Observed December 2026: a cloud session that opened a pull request was subscribed to that pull request's activity and woke on later events (pushes, comments, checks).
- `CLAUDE_EFFORT` holds the stored effort; `CLAUDE_CODE_REMOTE` is `true`.
- A cloud session may show a platform Stop hook that asks it to commit and push untracked files. If the task forbids pushing, the brief says to leave them.

## The cloud VM is not the developer's machine

The first run of a test suite on the cloud VM shows which tests depend on the host. Real examples:

- The VM's SQLite was older than the developer machine's, so a test double built on SQLite lacked an SQL function that the newer SQLite has.
- Linux `ps -o args=` cuts its output at 80 columns when the output is piped, so code that reads a process's command line needs `ps -ww`.
- The VM's system Python was an older patch release of the same minor version and behaved differently in one library corner.
- The VM's default `python3` can be a different minor version than the project uses. The project's setup script must build the virtual environment itself, with the right minor version, from the lock file.

The recommended fix is to make the tests and scripts independent of the host, not to change the VM, because a VM-side fix adds a download and a version pin to maintain.

Size the parallelism from measurements, not from the developer machine. Record the RAM and CPU count of the cloud VM in the first run (`free -m`, `nproc`). Sample used memory every 15 seconds during the first whole-suite run. Keep the peak well under the total.

## Proving a fix on the cloud VM

Use a before/after pair in one run: run the failing test file 3 times at the old commit and 3 times at the new commit, with the same command, and report failed/passed for each of the 6 runs. A test that fails only in a parallel run must be reproduced in parallel (same worker count flag), not alone.

## Documented limits and behaviour

From the Claude Code documentation, read on 2026-12-17: cloud environments, Claude Code on the web, cloud scheduled tasks, tools reference.

- Fire text (web UI "Run now" and the API fire endpoint): it reaches the worker wrapped in a `<routine-fire-payload>` block that labels it as untrusted data, and Claude is told not to follow instructions inside it unless the stored prompt says to. Observed for `RemoteTrigger` `run`: it delivered the brief as instructions under the stored prompt in `setup.md`.
- Firing limits (cloud scheduled tasks): "Run now", API fires and setting a one-off task to run again count together 30 per hour for each task, and the action fails until the limit resets. Scheduled runs, including one-off runs, are limited to 100 per hour for the account and the run waits; API fires are also limited to 100 per hour for the account. A retry loop over shards can hit the per-task limit.
- Concurrency limit (cloud scheduled tasks): a run can be refused with "This didn't run" and the reason that the account was at the limit for tasks Claude can work on at the same time. The task needs no change; fire again later. Firing 3 to 6 cloud VMs at once can be refused. The documentation gives no number for this limit and does not say whether idle sessions count toward it. Observed on 2026-12-18: a finished run keeps the status `active` (with `worker_status` `idle`) until its session is archived; 199 runs fired over three days on one account were still `active` while only 4 were working, and fires were refused at this limit. Whether archiving frees a slot at once is not yet measured.
- Archiving: the documentation (read 2026-12-18) gives only the ⋯ menu > Archive on claude.ai; no documented API, CLI flag or tool archives a cloud session. Measured 2026-12-18: `get_run_log` still returns the whole log of an archived run. Documented: a scheduled task's run archived after it succeeded shows as Cancelled; nothing in the task needs to change.
- Run log: `get_run_log` returns the newest 200 events of the run (about 15,000 tokens for a browser-test shard).
- Usage limits (cloud scheduled tasks): scheduled tasks draw down subscription usage the same way interactive sessions do, and without usage credits additional runs are rejected until the usage window resets. A refused run looks like a missing log.
- Permission prompts (cloud scheduled tasks, web quickstart): a run can stop and wait for an answer, for example after repeated blocks, when a permission prompt appears in the run's session. The session begins in auto mode unless auto mode is unavailable, and cloud sessions do not offer Manual or Bypass permissions.
- Environment cache (cloud environments): when the setup script completes within roughly 5 minutes, the filesystem is snapshotted and reused as the starting point of later sessions; the cache expires after roughly 2 days, and a setup that takes longer is not cached. So heavy installs belong in the environment's setup script and not in every brief.
- Setup script (cloud environments): a non-zero exit makes the session fail to start or start without what the script failed to install. The script runs before the environment's variables are set, so it cannot read their values. It does not run again when a session's VM is restored after being idle.
- Environment variables (cloud environments): a session reads the values when it is created and again each time Claude Code starts in the session's VM, so an edit does not reach a worker that is running. In an unquoted value `#` starts a comment, so quote a value that contains one. `OTEL_*` variables and model provider credentials such as `ANTHROPIC_API_KEY` are kept from commands.
- Network secrets (cloud environments): a network secret is stored outside the session's VM and the agent proxy adds it to requests only for the hosts listed, so it does not appear in the session's environment variables; it never attaches to GitHub, `api.anthropic.com` or the public package registries.
- Reclaimed VM (Claude Code on the web): shell commands still running when the VM was reclaimed are not restored, and Claude Code tells Claude which commands stopped. A shard that was paused and then reclaimed loses its running test command; relaunch it.
- Steering a running session (Claude Code on the web): `claude -p "<message>" --cloud <session-id>` queues a message into the session and exits without waiting for a reply; documented, not tested. An archived session answers `cloud session <id> is archived and cannot accept new messages`. It could nudge a stalled worker from the orchestrating machine.
- Network access (cloud environments): the levels are None (no outbound network access), Limited (the default allowlist plus the domains the user lists) and Full (any domain). A blocked host fails with `CONNECT tunnel failed, response 403`. A change of network access reaches existing sessions within about a minute.
- Claude API calls (cloud environments): from the week of 2026-12-14, some Claude API calls made with another organization's credential fail in Anthropic-hosted sessions with None or Limited network access, including Messages, Files, Managed Agents requests and scheduled task triggers. The error reads `Access restricted by network policy. Contact IT Administrator.` A test that calls the Claude API with a Console key can fail in a worker, and a worker cannot fire another task by its endpoint.
- Disk (cloud environments): 30 GB. Browsers, virtual environments and container images share it.
- GitHub proxy (cloud environments): it rejects branch deletions and pushes of anything other than a branch, such as a tag. A request for a repository that is not attached gets a 403 whose message starts with `GitHub access to` and contains `is not enabled for this session`.
- GitHub connection (cloud scheduled tasks): if the connection is missing or expired when a run is due, the task skips runs for up to 72 hours and turns off after 72 hours without a connection.
- Archiving an environment (cloud environments): it turns off the cloud scheduled tasks that use it. Point the tasks at another environment first.
- Output limits (tools reference): a command's output is inline up to roughly 30,000 characters by default; past that the worker gets the path of a saved file and a preview of up to 2,000 characters. A failing command is shown inline up to roughly 10,000 characters, as a head-and-tail excerpt. `BASH_MAX_OUTPUT_LENGTH` changes the default.
- Installed tools (cloud environments): Chrome for Testing at `/usr/bin/google-chrome` (with `CHROME_PATH`), PostgreSQL 16 and Redis 7.0 (installed, not running by default), docker with docker compose, and Node.js 22 (default) and 24.
- Memory cap per command (tools reference): `CLAUDE_CODE_TOOL_MEMORY_LIMIT`, set to a size such as `4G`, caps the memory that Bash and Monitor tool commands can use, so one runaway command does not take what the session needs.
- Monitor deadlines (tools reference): every watch Claude starts has a deadline, 5 minutes by default and at most 30 minutes. Monitor is not a way to wait out a 40-minute shard.
- Session identity (cloud environments): the session reads its own ID from `CLAUDE_CODE_REMOTE_SESSION_ID`, and Claude Code instructs Claude to add a `Claude-Session: <url>` git trailer to commits made in a cloud session.
- Run status (cloud scheduled tasks): the status of a run says how the session ended, not whether Claude completed the work the prompt describes. `Succeeded` is not a pass; read the run's transcript.
- Past the limits (cloud environments): for workloads past the resource limits, the documentation names Remote Control on the user's own hardware, or a self-hosted environment on compute the organization operates.

## Tested and not tested

Proven on one account (December 2026): model and effort stored per task reach the session; runs fired from the user's machine with a task text; logs read by API; parallel runs on separate VMs; skills and agent definitions loading from the repository; subagents inside a worker running on their own model. Also proven: a mid-model worker at medium effort that diagnoses failing tests, edits code, pushes a branch, opens a pull request through `gh api` (those runs opened drafts), takes rework as a new run on the same branch, and reports in the pull request body; three such pull requests passed the user's own merge check on their machine afterwards. In one of them the worker found a bug that was also broken on the user's machine and that nothing had caught.

What the review on the user's machine still found in those runs: a first pass that was correct but weaker than the behaviour it ported (a second run closed the gap), and tests that could not fail (an independent test review found them; a third run fixed them). A cloud worker's code needs the same review as a local worker's.

Proven on 2026-12-16 in two cloud runs (1 repository in the session, the repository's Claude Code config on its default branch): the hooks from the repository's `.claude/settings.json` fire in the cloud session. The SessionStart hook's text is in the worker's context; a PreToolUse hook blocked the first Write and let the retry through; a PreToolUse hook blocked a guarded Bash command; the PostToolUse hook wrote its queue file; the Stop hook stopped the end of the turn and asked for the reviewer subagents by name.

The worker session reported the `Agent` tool among its tools although the cloud scheduled task's `allowed_tools` did not list it: `allowed_tools` is not the list of tools the session has.

A fresh cloud VM does not hold the repository's project dependencies (documented, cloud environments: runners that come with the pre-installed toolchains, such as pytest, work without setup; a runner the project declares as a dependency, such as jest, installs with the project's dependencies, and packages that are not pre-installed need a setup script). Observed: a test run started without installing them fails at collection (first seen as 37 errors `ModuleNotFoundError`, 0 tests run).

Borrowing the default branch's setup script on a long-lived feature branch: proven (setup exit 0, test browsers installed, suite ran). The platform Stop hook then asks the worker to commit the untracked file.

The token count script: proven 2026-12-25 with one run of the command runner; a run with subagents is not tested. The request that writes the final message is not in the count. Its line reads `tokens=<model>:in<uncached input>/w5m<5-minute cache writes>/w1h<1-hour cache writes>/read<cache reads>/out<output>/req<requests>`, one entry per model, separated by commas; Haiku requests with a prompt over 100,000 tokens get their own `+over100k` entry, because they cost more. `record_worker_tokens.py` keeps one row per run and model, removes rows older than 3 months (92 days) on every write, replaces the rows of a run that is recorded again, and locks the file, so several sessions can write at once.

Tested on 2026-12-17: a worker with a fresh context and only the skill's instructions plus `workers.local.md` picked the right worker task, wrote a brief that a Haiku-tier cloud worker followed without a question, sized one timer, and verified the result. The orchestrating session had to make the `RemoteTrigger` calls for it, because a subagent does not get that tool. Also tested on 2026-12-17: a mid-model worker at medium effort diagnosed failing tests, edited test files, committed, pushed a `claude/` branch and opened a draft pull request through `gh api`; the orchestrating session then read the diff, proved it on the user's machine, ran the user's merge gate and merged. Not yet tested: a whole new orchestrating session doing the same from the first message, and the setup on a second account.

Still not proven: a cloud worker that completes a forced review inside the cloud session. Treat the first such run on any project as a trial and verify it fully.

## Project hooks on the local machine

Measured on the user's machine (Claude Code 2.1.337): project hooks load only from the settings file of the session's own project directory. A session started in a parent directory does not load the hooks of a repository nested below it, and a session started inside that repository (or one of its worktrees) does not load the parent's. Tracking `.claude/settings.json` in a nested repository therefore cannot make hooks fire twice, and a session started inside a worktree has only the hooks that the repository itself tracks.

## Not covered by this skill

Firing a worker from a GitHub event (a webhook trigger on the task, `RemoteTrigger {action: "create_webhook_trigger"}`) is also possible; it lets a cloud session hand work to another sized cloud session with the user's machine off.
