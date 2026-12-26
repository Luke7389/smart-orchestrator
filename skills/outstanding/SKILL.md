---
name: outstanding
description: >
  Keeps the user's open actions and decisions in one side file per
  session, <project root>/.claude/OUTSTANDING-<session>.md, grouped by topic, instead of repeating them in
  chat. Use EVERY time work produces something only the user can do (deploy, database change,
  script, command, secret, console click) or a decision they owe, every time they
  report one done or decide one, whenever background work starts or ends, and at the
  end of any turn that changed the list. Also use when they ask "what's pending / what
  do I need to do". The file is also Claude's own notepad: anything Claude must remember
  only for this session (branch heads, agreements with other sessions, a decision that
  covers only the current work) goes into its last section, never into memory.
---

# Outstanding: one file, every topic, nothing lost

If `rules.local.md` exists beside this file, read it right after this file. It holds the owner's own rules and wins on conflict. Never commit or share it.

File: `<project root>/.claude/OUTSTANDING-<session>.md`. `<session>` is the first 8 characters of `$CLAUDE_CODE_SESSION_ID` (get it with `echo ${CLAUDE_CODE_SESSION_ID:0:8}`); a scheduled task uses its task name instead, so its runs share one file. Project root is the session's primary working directory, also when working from a worktree. One file per session, so sessions never race on the same file. Edit only your own session's file; you may read the others (`ls .claude/OUTSTANDING-*.md`) to avoid duplicating an item, never edit them. Subagents never write it: they report back, the main session writes. Before creating it in a git repo, run `git check-ignore -q` on it; if not ignored, append `.claude/OUTSTANDING-*.md` to `.git/info/exclude` (local only, never commit it). Read it before every edit.

## Shape

````markdown
# Outstanding (session <session>)

Updated <YYYY-MM-DD HH:MM>. Claude keeps this current and deletes it when empty.

## Running locally

- <task name> — MODEL: <exact model id> @ <effort> — <local subagent | shell process> — <what it does, one line>. Started <HH:MM>; <agent id>; <how Claude learns it finished>.

## Running in cloud

- <task name> — MODEL: <exact model id> @ <effort> — <cloud task name> — <what it does, one line>. Started <HH:MM>; [<run id>](<run page URL>); <how Claude learns it finished>.

## <Topic name> (<PR/issue link if any>)

Actions:
1. <What to do, one sentence.> [after: <other topic, step n>]
   ```bash
   <command, ready to paste, with the directory to run it from>
   ```

**Risks:**
- <One line: what is broken, risky or unproven, and what it costs the user.>

**Decisions:**
- <Question as a full sentence.> <At stake, one line.> Recommend <yes/no>. Yes: <what Claude then does>. No: <what Claude then does>.

## Claude's notes (you can skip this)

- <One fact Claude needs later in this session.>
````

## What goes in

- **Only what the user must do or decide.** Above Claude's notes, the file holds Running locally, Running in cloud, Actions, Risks and Decisions, nothing else. **No informational content anywhere**: before saving, delete every sentence that reports something going as expected, explains a mechanism, or restates findings the user does not need to act or decide; what Claude checked or measured goes in only as the one fact the decision turns on. Never write status or history: no "merged", "deployed", "live", "fixed", "built" or "in progress" paragraphs, no PR or commit hashes as news, no revision names, gate or test counts, no answers to their questions (those go in chat), no notes on what Claude did. The `Updated` line carries only the time. When an item is done, delete it; never rewrite it as done.
- Topic = one feature, bug or PR, named with its real name (PR title or issue title), never an invented label.
- Actions are numbered in run order inside the topic. A dependency across topics is written `[after: <topic>, step <n>]`.
- A decision carries only the practical context needed to decide it, in at most 3 short lines: what is at stake (what someone would SEE or lose), the recommendation, and what Yes and No each trigger. No findings narrative, no list of what was checked.
- A **Risk** is something broken, failed, unproven or dangerous that can cost the user (lost data, money, security, downtime, a wrong result) and that they can act on or must decide about. One short line each, under its topic. Risks go in the file and chat does not carry their text. An open engineering unknown with no action for the user stays out, and Claude tracks it in its own work. Remove a risk when nothing is left to do about it.

## Claude's notes

- Always the last section of the file, so the user's part stays on top. The rule against informational content does not apply here, but every line must be something Claude needs later: branch heads and commits, what is still to be joined or handed over, agreements with other sessions, files or programs Claude must clean up, a decision of the user's that covers only the current work (with their words and the date).
- Memory or notes: a fact goes into memory only if a different session, on different work, needs it. A state, a plan, a hold, a hand-over or a preference about the current piece of work goes into the notes. When unsure, notes.
- Read the notes at the start of a session that continues earlier work and after every context compaction, before the next action. The plugin's `SessionStart` hook (`print-after-compact.sh`) prints the file after a compaction. If it did not (the hook is not installed, or a scheduled task uses its task name in the file name), read the file yourself.
- Change a note when the fact changes and delete it when it is used up; no history. Notes hold nothing that the user must do or decide: that stands in their part.
- Notes alone do not keep the file alive for long: when the work is finished, move what is still valid for other sessions into memory, then delete the file.

## Rules

0. **Running locally** and **Running in cloud** are always the first two sections, in that order, whenever there is background work, so the user sees what is running, and what loads their machine, in the same place as their actions. Running locally holds every local subagent, workflow, background shell command, deploy and long test run on their machine; Running in cloud holds every cloud session. Whoever starts background work adds its line the moment it starts (a subagent reports it and the main session writes it) and removes it in the same turn it finishes, fails or is stopped; write the outcome in chat, not here. An orchestrator skill, if one is used, triggers this; none is needed. Every line carries the exact model id and reasoning effort (a shell process with no model says `MODEL: none`). Link the run's page when it has one, so the user can open or stop it. A section with nothing in it reads `Nothing running.` A local subagent that only waits on a cloud run is listed under Running locally as waiting, not as load. A file holding only the two `Nothing running.` sections, with no notes still needed, counts as empty and is deleted.
1. **Add** an item the moment it exists. Only add a command after verifying it works NOW: the file exists where the user will run it, the API is enabled, the PR is merged. A command that cannot run yet is not an action yet; leave it out or mark it `[after: ...]`.
2. **Remove** every action the user reports completed (they say so, or paste its successful output), in the same turn, before anything else; remove a decision the moment they decide it. Also remove an item you verify is done. Remove a topic when it has no items. **Delete the file** when no topic and no needed note is left.
3. **Never touch** another session's file. If you verify an item there is done, say so in chat with its file link.
4. **Bump** the `Updated` line on every edit.
5. **Chat:** at most 1-2 lines plus the link; no status, no worker recap, no "what I checked", no risk text. A worker hand-back that changes nothing the user must do gets no reply. Never repeat the list. Every reply that touched the file ends with one line holding a clickable link to it, e.g. `Outstanding updated (+1, -2): [OUTSTANDING-<session>.md](.claude/OUTSTANDING-<session>.md)` (path relative to the working directory; absolute path if the session sits in a worktree). When a decision blocks the work you are doing right now, ask only that one question in chat as well, and keep it in the file.
6. Secrets never go in the file (no keys, tokens, passwords), in either part; only the command that produces them.
7. **The user may edit the file directly.** An item they deleted counts as done or decided: never add it back, never ask about it, and act on it as completed. Before every edit, read the file fresh and compare it with your last version, so their removals are noticed.
8. **Change single lines only.** Use targeted replacements (the Edit tool), never a whole-file rewrite, so an edit the user is making at the same moment is never overwritten. The exceptions are creating the file, deleting it once it is empty, and a cleanup the user asks for (read it fresh first).
9. **Paths the user can open.** Every path and command in the file and in the chat link must work for the user as they will run it.
