"""Record one cloud run's token usage in ~/.claude/cloud-worker-tokens.csv.

Usage: record_worker_tokens.py <run id> <created_at from list_runs> <task name> "<tokens= value>"
One row per run and model. Recording a run again replaces its rows. Rows whose run
started more than 3 months (92 days) ago are removed on every write.
"""
import csv, fcntl, os, re, sys
from datetime import datetime, timedelta, timezone

PATH = os.environ.get("WORKER_TOKENS_CSV") or os.path.expanduser("~/.claude/cloud-worker-tokens.csv")
HEAD = ["started_utc", "run_id", "task", "model", "uncached_input", "cache_write_5m",
        "cache_write_1h", "cache_read", "output", "requests"]
ENTRY = re.compile(r"([^:,\s]+):in(\d+)/w5m(\d+)/w1h(\d+)/read(\d+)/out(\d+)/req(\d+)")


def when(text):
    d = datetime.fromisoformat(re.sub(r"\.\d+", "", text).replace("Z", "+00:00"))
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)


def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    run, start, task, tokens = sys.argv[1:]
    run = re.sub(r"^(cse|session)_", "", run)
    start = when(start).strftime("%Y-%m-%dT%H:%M:%SZ")
    tokens = tokens.removeprefix("tokens=").strip()
    parts = [ENTRY.fullmatch(p.strip()) for p in tokens.split(",")]
    if all(parts):
        new = [[start, run, task, *p.groups()] for p in parts]
    elif tokens.startswith(("failed", "none", "missing")):
        new = [[start, run, task, "not reported"] + [""] * 6]
    else:
        sys.exit(f"cannot read the token line, nothing written: {tokens}")
    with open(PATH + ".lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        old = []
        if os.path.exists(PATH):
            with open(PATH, newline="") as f:
                old = list(csv.reader(f))
            if old and old[0] != HEAD:
                sys.exit(f"unexpected header in {PATH}, nothing written")
        limit = datetime.now(timezone.utc) - timedelta(days=92)
        kept = [r for r in old[1:] if r[1] != run and when(r[0]) >= limit]
        rows = sorted(kept + new)
        with open(PATH + ".tmp", "w", newline="") as f:
            csv.writer(f).writerows([HEAD, *rows])
        os.replace(PATH + ".tmp", PATH)
    print(f"recorded {len(new)} row(s) for {run}; {len(rows)} row(s) in {PATH}")


main()
