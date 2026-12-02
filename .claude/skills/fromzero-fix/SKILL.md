---
name: fromzero-fix
description: Correction mode for the guides in this repository. Reads the passages the user flagged while reading a guide in the book (select text -> Flag, with reasons such as "incorrect / recheck", "too verbose", "unclear", "outdated", "typo", "missing something", "didn't work for me" and a note; or the flag button on an animation step), verifies each one, shows the user a proposed correction for every flag, and only after approval edits the source, rebuilds and marks the flags resolved. Use when the user says "fix my flags", "correction mode", "go through my feedback on <guide>", "I flagged some things", or invokes /fromzero-fix [slug].
---

# fromzero-fix

The user reads guides at `http://localhost:8800/<slug>/` (`./fz serve`) and flags passages as they go. Flags are
stored in `.fz/feedback.jsonl`. This skill turns them into corrections. **The user sees every proposed change
before it is applied.**

Small fixes can also be made straight from the book ("Fix now" on a flag: a background worker proposes a diff and
the user approves it there). This skill is for going through many flags at once, and for changes too big for that
(a new lesson, a restructure, anything that needs a conversation).

## Workflow

1. **Pull**: `./fz flags list [slug]` (default: status open + proposed; `./fz flags counts` gives a per-guide
   overview). Each flag shows the source file and line range it points at, the heading, the reasons, the user's
   note and the flagged text; `--json` gives the full record. Skip flags whose fix state is requested, working,
   approved or applying: the in-book worker has them. A flag with a `thread` line came out of an Ask discussion:
   read that file, it holds the reasoning behind the request.

2. **Investigate each flag** (read the surrounding section, not just the flagged lines):

   | Reason | What to do before proposing anything |
   |---|---|
   | incorrect / recheck, outdated | **Verify, don't guess.** Run the real software in a scratch directory (see "Verify, don't trust memory" in `fromzero-guide`), read the release's own docs, or WebSearch current docs and release notes. The user's doubt, and any Ask answer, is a lead, not proof: the text may be right. Record what you checked. |
   | didn't work for me | Reproduce the step. Check versions, paths, flags, the checker function for that practical, and the earlier steps it depends on. Fix the root cause, and every other place with the same mistake (grep). |
   | too verbose | Tighten that passage only; keep every fact a newcomer needs and the course's voice. |
   | unclear | Rewrite for a newcomer: plain words first, an example, or a small table / ASCII picture. |
   | missing something | Add it where it belongs (maybe a "Go deeper"); keep the lesson's length in check. |
   | typo | Fix; grep for the same typo elsewhere. |
   | animation step | Edit the step in `anim-*.html` (caption, labels, layout); re-screenshot it with `./fz shot` and look at it. |

3. **Show the user first.** One table: `id | where | their flag | what I found | proposed change`, with short
   before → after quotes; longer rewrites in full below the table. If the text was right, say why and propose
   "keep". Record each proposal so the book shows it (amber highlight):
   `./fz flags set <id> proposed "<one line: what will change, or why it stays>"`
   **Stop and wait.** The user may approve all, some, or amend.

4. **Apply what was approved**, with the same evidence rules as writing (`fromzero-guide`: "Verify, don't trust memory" in its SKILL.md, and
   `.claude/skills/fromzero-guide/steps/write-page.md`):
   - A changed or new number, output block or explanation of a cause needs a capture made by running it
     (`captures/NN-what.txt`, first line `$ <the exact command>`) or an `evidence.md` line (arithmetic, a source,
     or `example:`). Can't run it? Don't change the fact; say so in the proposal ("not verified: <why>").
   - Edit the source; for practicals also update the checker and the hidden solution when they are affected; keep
     a lesson's animation, text and practical consistent.
   - First `./fz save <slug> "edits before fixes"` (keeps the user's own unsaved edits apart from your fixes; it
     says when there was nothing to save). Then `./fz lint <slug>` before and after your edits: your edits add
     no new problem. Then `./fz build <slug>`.
   - Save the fixes as one version: `./fz save <slug> "fix: <one line per flag, or a short summary>"`. The reader
     sees it in the book's **Changes** panel; `./fz diff <slug> <version>` shows it,
     **Preview ↗** there shows it rendered, `./fz undo <slug> <version>` takes out only that version, and
     `./fz restore <slug> <version>` puts the whole guide back to a version.

5. **Resolve**: `./fz flags set <id> fixed "<what changed>"` or `./fz flags set <id> kept "<why it's right as is>"`.
   Declined proposals go back to `open` or to `kept`, as the user says.

6. **Report**: fixed / kept / still open, and what you verified by running it. If several flags point at the same
   habit (too wordy everywhere, a recurring kind of error), say so and suggest a change to the `fromzero-guide`
   skill so new guides don't repeat it.

## Notes

- Keep the session small: no command prints more than about 20 lines (pipe it through `head`, `tail` or
  `grep -n`); find a passage with `grep -n`, then Read only that part with `offset` and `limit`; read a file whole
  once at most, and never read it back after an edit.
- Source mapping: `my-guides/<slug>/` (or `samples/<slug>/` / `community/<slug>/` for a guide that comes with the kit: copy it to `my-guides/<slug>/` first, then `./fz save <slug> "copied from the kit"`, and edit the copy, so `git pull` never conflicts); `x.html` → `x.md`; `.../index.html` → `.../README.md`; an animation flag points
  at `anim-*.html` + a step number (1-based: the `steps[]` index + 1).
- A changed sentence no longer matches its old flag's text, so a fixed flag loses its highlight; it stays in the
  page's flag list with its resolution.
- Never mark a flag fixed without rebuilding; never apply a fix the user hasn't seen.
- Never save guide content to memory (facts, numbers, outputs): each guide rests on its own captures.
- A fix to a sample or a community guide helps everyone: in the report, offer to draft an issue for the kit's repository (the "sample is
  wrong" form: where, the passage, what's wrong, the change as a diff). In the book, "Report upstream" does the same.
- The user's lab (containers, VMs, machines) is theirs: for "didn't work for me", say whether you reproduced the
  problem yourself, and if not, what you couldn't run.
