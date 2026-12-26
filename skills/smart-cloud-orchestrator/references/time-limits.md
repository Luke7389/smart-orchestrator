# The time-limit rule

## The limits

Claude Code documents these limits for a cloud session (tools reference, "Time limit for background commands"; cloud environments, "Time limits"). A foreground command gets 2 minutes by default and at most 10. A command the worker starts with `run_in_background: true` gets 30 minutes by default, or the `timeout` the worker passes with it, up to a maximum of 2 hours (`timeout: 7200000`, in milliseconds). At its limit Claude Code stops the command with the notice `Background command "<description>" was stopped after reaching its background time limit`. The limit applies to one command, not to a run, and no maximum length of a cloud session is documented. The limit exists from Claude Code v2.1.285 (documented, tools reference).

Measured on 2026-12-17 with Claude Code 2.1.351, as documented: a background command without `timeout` was stopped at 30 minutes; a background command with `timeout: 9600000` was accepted, cut to 2 hours with a notice at its start, and stopped at 2 hours.

## Choosing the `timeout`

Choose the `timeout` of every background command: it is a judgement per command, not a constant. The time limit is the only thing that stops a command that hangs. It counts wall-clock time from the moment the command enters the background, not idle time, and it does not look at output: a hung command with a 2-hour `timeout` keeps its VM and its polling worker busy for 2 hours. So the brief gives each command the shortest limit that a healthy run cannot reach.

- No `timeout` (the 30-minute default) when the command's slowest measured time is 15 minutes or less.
- Otherwise twice its slowest measured time, rounded up to the next 10 minutes, and never more than `7200000`; twice, because the same command varied by a factor of about 2 between rounds.
- Examples: slowest measured 8 minutes, no `timeout`; 25 minutes, `timeout: 3000000` (50 minutes); 50 minutes, `timeout: 6000000` (100 minutes); 70 minutes, `timeout: 7200000`.

The `timeout` goes with `run_in_background: true`; a long command without either is stopped at the 10-minute foreground ceiling or moved to the background with 30 minutes. A foreground command that reaches its timeout is moved to the background and gets 30 minutes from the move (documented, tools reference). `BASH_DEFAULT_TIMEOUT_MS` above `1800000` in the cloud environment's environment variables replaces the 30-minute default, but it also lengthens the foreground default (documented, cloud environments, "Time limits"). So set the `timeout` per command in the brief, and use `BASH_MAX_TIMEOUT_MS` only to raise the 2-hour maximum.

## Eligibility, per command, before firing

Take the command's slowest measured time, never a guess; a command with no measured time is fired first on a small part, to get one.

- 60 minutes or less: eligible as one background command.
- 60 to 100 minutes: eligible, but the 2-hour maximum leaves less than the factor-2 margin, so break it down when that is cheap.
- Above 100 minutes: not eligible as one command. It must be broken down or be able to resume after a stop. If neither is possible, it does not go to a cloud VM as it is.

## Two shapes for the parts

- **Parallel**: one run per part, each on its own cloud VM, all fired in one message; fastest, and the default for a test suite.
- **Sequence**: one run executes the parts one after the other on the same VM, each part as its own background command with its own `timeout`, each polled to its end and its exit code recorded before the next one starts. Use it when the parts need the same state on the VM (a build output, installed dependencies, a local database) or when fewer VMs should run at once. The limit counts per command, so a sequence may last longer than 2 hours in total; the longest cloud run measured lasted 157 minutes (2026-12-17, a worker that polled every 5 minutes), and no maximum length of a cloud session is documented, so treat a longer sequence as a trial and verify it fully. The brief of a sequence asks for one result per part, so that a run that ends early still shows which parts finished.

## Resume after a stop

The platform saves no running process: at the limit the process is ended, and only the files on the VM's disk remain (documented: a reclaimed VM does not restore shell commands, and the environment cache stores files, not running processes). When a background command reaches its limit, Claude Code tells the worker why, and the worker can start the command again (documented; the stop and its notice were measured on 2026-12-17, the restart was not tested). The notice of a command that had less than the maximum tells the worker to start it again with a longer `timeout`; the notice of a command that already had the maximum tells it to restart only to carry on from where the command stopped. So every brief says what the worker does at a stop: report it and go on, or relaunch at most a stated number of times. Without that sentence a worker may restart a hung command with a longer limit.

Whether a relaunch continues the work or starts it over is a property of the command, not of the platform. A resumable command writes its progress to a file as it goes and, when started again, skips what that file marks as done. Before relying on a relaunch, the orchestrating session checks that the command does this: it reads the script, or it stops the command once on purpose in a trial and starts it again. For a test suite, resumable means chunks: a fixed list of chunks (shards or file groups), one result file written when a chunk ends, and a start that skips every chunk whose result file exists; the chunk that was cut off runs again from its start. The brief says how to relaunch and at most how often. A command that starts over from zero gains nothing from a relaunch: break it down, or keep it on the user's machine.

## When it does not fit

If the command cannot be broken down and cannot continue after a stop, do not fire it. Tell the user that it does not fit the 2-hour maximum, give the estimate, and ask whether to run it on their machine or to raise the maximum: the user sets `BASH_MAX_TIMEOUT_MS` above `7200000` in the cloud environment's environment variables (documented, tools reference and cloud environments; not tested). For workloads past the limits of a cloud session, the documentation points to Remote Control on the user's own hardware or a self-hosted environment.

A third choice exists, and you do not pick it yourself. Observed on 2026-12-17: a process that the worker's command itself sends to the background with the shell (`&`, `nohup`) is not the tracked background command, and the time limit did not stop it. A test run started that way went on for 78 minutes after its tracked command had ended, and a probe process started with `nohup setsid` ran its full 150 minutes, past the 2-hour maximum, while the worker polled with foreground calls every 5 minutes; that cloud session lasted 157 minutes. None of this is documented, so it can change without notice, and nothing stops such a process when it hangs. Name it to the user beside their machine and a raised maximum; if they choose it, the brief gives a deadline after which the worker ends the process itself, and the run is a trial that is verified fully.
