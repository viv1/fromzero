# Read, flag, ask and fix

[← README](../README.md)

## Correct it as you read

| Select a passage, say what's wrong | Review the proposed fix: what changes, what was checked, the diff |
|---|---|
| ![The flag form on a selected sentence](img/flag.png) | ![A fix proposal with its summary, its checks and the diff](img/fix.png) |

| You want to | Do this |
|---|---|
| note a problem for later | select text → **Flag** → **Save flag** |
| have it fixed now | select text → **Flag** → **Save + fix now**, then open the ⚑ pill to follow progress and review the proposal: what changes and why, what was checked, how long it took, and the diff. **Preview** opens the page as it will look with the change (animations included) before you approve |
| take an applied fix out again | open the flag → **Undo this fix**: only that fix is taken out, later changes stay, and the flag opens again (`./fz undo <slug> <version>` in a terminal) |
| see a change rendered, after it's applied | open the flag → **Preview ↗** (the guide right after that fix), or **Changes** → open a version → **Preview ↗**: the guide as it looked then, animations included, as a separate copy with a banner |
| put the whole guide back to an earlier point | open the flag → **Go to this state** (the guide as it was right after that fix), or **Changes** → open a version → **Go to this state**. Everything after it is taken out and saved as a new version, so you can come back; flags whose fix that takes out open again (`./fz restore <slug> <version>` in a terminal) |
| discuss first | select text → **Ask**; when you've reached a conclusion, **Flag / fix this** and write what should change |
| fix several flags on a page at once | open the ⚑ pill → **Fix all N open flags together**: one fix job for all of them, one proposal to review, one change and one version. Fixing them one by one can fail from the second on, because each proposal is made against the page as it was before the first was applied |
| go through many flags, or make a big change | in Claude Code: `/fromzero-fix [slug]` |

On a sample or a community guide, approving a fix copies it into `my-guides/` (see [Where your guides live](install.md#where-your-guides-live)), and **Report upstream** opens a
pre-filled issue on the kit's repository, so the fix reaches everyone. The fix runs in a sandbox that can't reach your
labs (containers, VMs, your machines): for "didn't work for me", the proposal says whether it could reproduce the
problem.

A fix from the book is meant for wording, corrections and additions within a guide. For a new lesson or a
restructure, save the flag and use `/fromzero-fix`, or just ask Claude in the terminal.

## See what changed

Every change to a guide in `my-guides/` is saved as a version (a git commit in `my-guides/`, of that guide's folder
only): each batch Claude writes, each fix you approve in the book, each `/fromzero-fix` session. Edits you make by
hand are saved on their own, just before the next fix, so a fix's version holds only the fix.

- In the book, **Changes** (top bar) lists the versions, newest first; open one to see its diff. Tick **Only
  changes to this page** to see one page's history.
- A page you marked done that changed afterwards says so under its title, with a link to what changed.
- In a terminal:

```bash
./fz history <slug> [page]         # versions, newest first, with the files each changed
./fz diff <slug> [version]         # what a version changed (no version: changes not saved yet)
./fz save <slug> "message"         # save the guide as it is now
./fz restore <slug> <version>      # put the guide back as it was; saved as a new version, so nothing is lost
./fz undo <slug> <version>         # take out only what that version changed, keeping everything after it
```

A sample's history is the kit's own git history. Without git, guides work the same but have no versions.

## Track your progress

Press **Mark as done** at the end of a lesson or practical (press again to undo). Done pages get a ✓ in the sidebar,
and the start page shows "N/M done" with a bar for each guide. Progress is saved in `my-guides/progress.json`, so it
travels with your guides when you commit them.

## Community guides

`community/` holds guides other people wrote with fromzero and shared; they appear on the start page under
**Community**, with who wrote them and what they were tested with, and when. In each, the outputs come from saved
runs, `./fz lint` was clean and a reviewer read it. The final check (every practical walked again after the last
fix) is newer, so not all of them have had it. Software moves on, so mind the "tested with" date, and flag what's
out of date: **Report upstream** opens an issue on the kit's repository.

Wrote a course others would like? `./fz share <slug>` checks it and gets it ready for a pull request: see "Share a
guide you wrote" in [CONTRIBUTING.md](../CONTRIBUTING.md).

Every guide may have a `guide.toml` (author, licence, `tested = ["PostgreSQL 18.1", ...]`, `date`). The course
skill writes it, `./fz checkpoint` keeps its date current, and the book shows "Tested with ... on ..." under the
front page's title.
