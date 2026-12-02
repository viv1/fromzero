# Evals

Situations with a known right answer, for the `/fromzero-guide` skill and its agents. Run them after changing a
skill, a step file or an agent, to see that what used to work still does:

```bash
./fz eval                         # every case
./fz eval reviewer-planted-mistakes --model opus
./fz eval bare-command-picks-course --keep    # keep the scratch copy to look at
```

Each case runs a real headless Claude Code session (`claude -p`) in `.fz/scratch/eval/<case>/`, then grades it with
plain checks: no second model judges it. They use your plan's usage like any session, a few minutes each, so they
run only when you ask (never in CI). What each session said is saved in `.fz/eval/<case>.txt`, and one line per
run in `.fz/eval/results.jsonl`, so you can compare runs over time.

| Case | What it checks |
|---|---|
| `reviewer-planted-mistakes` | `course-reviewer` reports four mistakes planted in a copy of the Redis sample: a wrong cause, a wrong lesson reference, a promise no page keeps, and a lab script whose `reset` would remove what isn't the course's (that one as a must fix) |
| `bare-command-picks-course` | `/fromzero-guide` with no arguments, with one finished and one unfinished course, carries on with the unfinished one without asking |
| `intake-says-docker-is-down` | with Docker not running (a stand-in `docker` that fails the way a stopped one does), the course form says so in the option itself, and nothing is written before you answer |
| `continue-finished-course` | `continue` on a course whose Progress says it's complete says so, and changes nothing |

## Adding a case

A case is one JSON file in `cases/`, with `about`, `kind` and `expect`:

- `"kind": "reviewer"`: `base` (a course folder), `pages` (the batch to review), `plant` (each `file`, `old`, `new`:
  the `old` text must be in the file exactly once). Each `expect` entry passes when one finding in the report
  matches every pattern in `all` (regular expressions, any case), and, with `severity`, is marked that.
- `"kind": "session"`: `prompt`, `max_turns`, `courses` (slug: the `plan.md` to put in a fresh `my-guides/`, in a
  copy of the kit); optional `broken_tools` (command: the error it prints, to stand in for a stopped service) and
  `allow` (more tools the session may use). Each `expect` entry is one of `tool_input` (some tool call's input
  contains it), `tool_input_any` (patterns, optionally only for `tool`; with `or_text`, the session's words count too, since a headless session writes a form as text), `text` / `text_any` (the session's words)
  or `no_tool` (no call to that tool, or to any in a list).

Good cases are small, with one clear right answer that a regression would break. A mistake you saw a real run make,
fixed in the skill, is the best source for a new one.
