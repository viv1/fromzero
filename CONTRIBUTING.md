# Contributing

Thanks for helping. fromzero is small on purpose: a build script, a local server, two Claude Code skills and a bit of
browser code. Changes that keep it that way are the easiest to accept.

## Reporting a problem

[Open an issue](../../issues/new/choose) and pick the kind:

- **Bug**: the kit misbehaves (`./fz`, the book, Flag, Ask, Fix, progress). Include your OS, `./fz doctor` output
  and what you saw. Leave out anything private: your guides, Ask threads and settings never need to be attached.
- **A guide in the kit is wrong or unclear** (a sample or a community guide): quote the passage and say what's wrong. Easiest: flag it in the book,
  press **Fix now**, and on the proposal press **Report upstream**, which opens this form already filled in.
- **Idea**: what you wanted to do and couldn't. Check ROADMAP.md first.

Security problems (for example a way for a web page to reach the local server): please don't open a public issue.
Use GitHub's private vulnerability reporting on this repository.

## Changing the code

```bash
git clone <your fork> && cd fromzero
./fz doctor && ./fz serve      # http://localhost:8800
```

| You're changing | Where | Check it with |
|---|---|---|
| the build, server, fix worker, CLI | `fromzero/` (Python 3.9+, standard library plus FastAPI and uvicorn) | `./fz build`, then use the book: Flag, Ask, Fix, Mark as done |
| what the book looks like, Flag / Ask / progress in the page | `theme/` (plain CSS and JavaScript, no build step) | light and dark theme, and a phone-width window |
| the animation engine | `.claude/skills/fromzero-guide/assets/` | copy it into `samples/binary-search-intro/chapters/_shared/`, rebuild, step through every animation; `./fz shot` for screenshots |
| how courses are written or fixed | `.claude/skills/*/SKILL.md`, `.claude/skills/fromzero-guide/steps/`, `templates/`, the agents in `.claude/agents/` | `./fz eval` (see `evals/README.md`; add a case for what you fixed), then write a short course with the changed skill and read it |
| what's checked automatically | `fromzero/lint.py`, the hooks in `.claude/settings.json` and `.claude/hooks/fz-hook.py` | `./fz lint` on all three samples (they must stay clean), then a course batch with the hooks on |
| a setting | `fromzero/config.py` (`SPEC`): every setting is defined there, with its default and a line on what it does | `./fz config`, `./fz doctor` |

Some ground rules:

- **No new dependencies** without a good reason: the kit installs only into `.fz/`, and nothing system-wide.
- **macOS and Linux both**: no GNU-only flags, no Linux-only paths, and test on both if you can (say if you couldn't).
- **The safety model stays**: the server listens on 127.0.0.1, Ask is read-only, Fix works in a sandboxed copy and
  only an approved diff is applied. A change that weakens one of these needs to say so plainly.
- Plain, short prose in docs and in the skills; tables where they help.

## Adding or changing a sample course

Samples are the courses that ship with the kit, so they're a first impression. A new sample should:

- be written with `/fromzero-guide` and then corrected by reading it in the book;
- have every command and every output in it actually run, and its checker pass against a correct solution and fail
  against broken ones;
- run on a lab setup most people have (just their computer, or Docker), and say how long it takes.

Open an issue first to discuss the topic before writing a whole course.

## Share a guide you wrote

Wrote a course with `/fromzero-guide` that others would find useful? Share it in `community/`. You keep the credit;
the guide is under CC BY 4.0 (`LICENSE-content`), so others may use and adapt it as long as they name you.

1. Finish the course and read it in the book. Do every practical yourself.
2. Fork this repository and work in your fork's folder (your guides are in its `my-guides/`).
3. Run `./fz share <slug>`. The first time it creates `my-guides/<slug>/guide.toml`: fill in `author` (your name, as
   you want to be credited), `tested` (what its commands ran on, e.g. `["PostgreSQL 18.1", "Docker 27.3"]`) and
   `language` (what the practicals are written in), then run it again. `github`, your GitHub username, is filled in
   from the GitHub CLI when you're logged in (`gh auth login`); otherwise add it yourself. The course's card and front
   page credit you with it, and the repository's checks make sure it's the account that opens the pull request. It
   checks that:
   - `./fz lint <slug>` is clean, with `plan.md`, `captures/` and `evidence.md` (so every output and number on a
     page comes from a real run);
   - the reviewer's findings were recorded at a checkpoint, and the course passed the final check (a whole-course
     review and a walk of every practical exactly as published: `/fromzero-guide review <slug>` runs it);
   - it's at most 10 MB;
   - nothing personal is left: home-folder paths, your machine's name or username, e-mail addresses, home-network
     addresses, keys or tokens. A line that is a deliberate example can carry `share-ok`.
4. When it passes, it copies the guide to `community/<slug>/` and prints the git commands: a branch, a commit, a push
   to your fork. Then open a pull request and fill in its checklist. The copy leaves out `plan.md`'s Progress
   section, the writer's working notes and your feedback in your own words; your `my-guides/` copy keeps it.

The maintainer reads every guide before merging, and may ask for changes. To update your guide later, fix it in
`my-guides/`, run `./fz share <slug> --update`, and open a new pull request.

What makes a good community guide: a topic you know and can check, a lab setup most people have (their computer or
Docker), and a "tested with" that's recent.

## Pull requests

One change per pull request, with what you changed, why, and how you checked it (which OS, which guide). Screenshots
help for anything visible in the book.

## Releases

For maintainers. Most commits aren't releases: they collect under **Unreleased** in `CHANGELOG.md`. When there's
something worth announcing:

1. In `CHANGELOG.md`, rename **Unreleased** to the new version and date it, and start a new empty **Unreleased**
   above it. Say what users must do, if anything (run `./fz doctor`, re-copy a lab script).
2. Set the same version in `fromzero/version.py` (`VERSION`) and `pyproject.toml` (`./fz test` checks they agree).
3. Commit ("release 0.2.0"), then tag that commit and publish it:
   ```bash
   git tag -a v0.2.0 -m "fromzero 0.2.0"
   git push origin main v0.2.0
   gh release create v0.2.0 --title "fromzero 0.2.0" --notes "<that version's CHANGELOG section>"
   ```

