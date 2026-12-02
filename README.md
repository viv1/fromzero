# fromzero

Preparing for an interview, or learning something new for work? **Claude Code writes you a hands-on course** on any
technology, for your level, your goal and your machine. Read it as a book in your browser and talk to it as you go:
**ask** about a passage, **flag** what's wrong, or have it **fixed**, with a diff you approve before anything changes.

Everything runs on your own machine (macOS or Linux), with your own Claude Code login. Free and open source (MIT).

**See it first:** the sample and community courses are online at [fromzero.wewake.dev](https://fromzero.wewake.dev).
Ask and Fix work in your own copy, on your machine.

![An animation from Linux Networking from Zero, lesson 5: ping a machine nobody has, and see ARP fail step by step](docs/img/animation.gif)

*Lesson 5 of the sample course Linux Networking from Zero: every step of the picture shows what the real commands
printed while the course was written.*

## Start

You need Python 3.9+, git and [Claude Code](https://claude.com/claude-code), logged in. `./fz doctor` finds what's
missing and asks before every fix. Docker (or a compatible tool such as OrbStack, Colima or Podman) is optional, but
some courses' labs need it.

```bash
git clone https://github.com/viv1/fromzero && cd fromzero
./fz doctor               # shows what's missing + the fix for each, asks before fixing
./fz serve                # builds the books, then serves http://localhost:8800
```

Open http://localhost:8800, pick *Binary Search: a Quick Intro*, and select some text to see Flag and Ask.

### Write your own course

1. In a second terminal, in this folder (the skills only exist here), start Claude Code. Say yes when it asks whether
   to trust the folder. Opus is recommended for writing: pick it with `/model`.

   ```bash
   claude
   > /fromzero-guide postgres            # or something specific: /fromzero-guide kafka acls
   ```

2. **Answer a short form**: what kind of course (quick intro, deep dive on one part, or full course), where you're
   starting, the language for the practicals, and where the labs run. Then what you want to be able to do at the end.
3. **Approve the plan**: outline, final project, lab setup. Change anything before it starts.
4. **It writes the first batch**, runs the real software for every output, has it checked by a reviewer and by an
   agent that does the practicals, then stops. It asks before running anything outside this folder.
5. **Read the batch** at `http://localhost:8800/<course>/`, flag what's off, and reply with your feedback.
6. **When it says your notes are in the plan, type `/clear`, then `/fromzero-guide`** with nothing after it. The
   fresh session shows "Next for <course>: ..." and writes the next batch. A fresh session per batch keeps each one
   cheap, and nothing is lost: the course's `plan.md` holds where it is and what you said.
7. Repeat until the last batch: the final project, then a review of the whole course.

Each batch takes roughly 10 minutes to an hour. To write several courses at once, use one terminal per course.

### Use a course

- **Lessons:** step through each animation with its buttons or the arrow keys, then read on. **Mark as done** at
  the end of a page tracks your progress.
- **Practicals:** practical 0 has you make a working folder and download the course's `lab` script into it. Then,
  for each practical: `./lab setup p1`, build what the page asks, and `./lab check p1` until it passes. Stuck in a
  state you don't trust? `./lab reset p1` moves your files aside (nothing is deleted).
- **A doubt:** select a passage → **Ask**.
- **Something wrong, unclear or too long:** select it → **Flag** → **Save flag** to note it, or **Save + fix now**.
  Open the ⚑ pill to follow the fix and review it: what changes, what was checked, the diff. **Approve & apply** or
  reject it. **Undo this fix** takes it out again, and **Changes** (top bar) lists every version.
- **Many flags or a bigger change:** in Claude Code, `/fromzero-fix <course>`.

Your courses are in `my-guides/`, a git repository of its own. A fix to a sample or community course copies it there
first. To stop, press Ctrl-C in the `./fz serve` terminal.

More detail, if you want it: [install](docs/install.md) · [write a course](docs/writing.md) ·
[read, flag, ask and fix](docs/reading.md).

## What you get

| Your courses, the samples and community courses | A lesson with step-through animated explanations |
|---|---|
| ![The start page: your own courses, the samples that come with the kit, and community courses](docs/img/home.png) | ![A lesson with its animation](docs/img/lesson.png) |
| **A practical: you build it, then `./lab check` says when it's right** | **Select a passage and ask about it: "why not start `hi` at `len(a) - 1`?"** |
| ![A practical's goal and first task](docs/img/practical.png) | ![The Ask panel: the selected passage, the question and the answer](docs/img/ask.png) |
| **Select a passage, say what's wrong** | **Review the proposed fix: what changes, what was checked, the diff** |
| ![The flag form on a selected sentence](docs/img/flag.png) | ![A fix proposal with its summary, its checks and the diff](docs/img/fix.png) |

- **Fitted to you.** A quick intro (3 lessons), a deep dive on one part (4) or a full course (8), from where you are,
  with practicals in your language.
- **Every output is real.** Each command output and number on a page comes from a run made while the course was
  written, saved next to it. `./fz lint` fails a page that quotes output no run produced.
- **Checked by others than the writer.** A second agent reviews every batch, and another does each practical from
  scratch, as you will.
- **You build it yourself.** Hints, hidden solutions, a "break it" step, and a checker that says when you're done.
- **You can correct it.** Ask, flag or fix on the page. Every change is a version you can undo.
  [How it works](docs/reading.md).
- **Yours.** Courses live on your computer, in a git repository of their own. Nothing is hosted.

Three sample courses come with it, plus community courses that people shared:

| Sample | Shape |
|---|---|
| *Binary Search: a Quick Intro* | 3 lessons, 2 practicals in Python |
| *Redis Persistence in Depth* | 4 lessons, 2 practicals in Go |
| *Linux Networking from Zero* | 8 lessons, 4 practicals in the shell |

## Start from where you are

| You say | You get |
|---|---|
| "I've never used Kafka: get me to a working producer and consumer" | a quick intro or a full course, from zero |
| "I use git every day: show me what it stores when I commit" | a deep dive that starts from what you know |
| "I tune Postgres queries all day, but replication is a black box" | a deep dive on that part only |

It suits something you need at work, an interview (you'll have run it, broken it and fixed it, so you can explain it;
it isn't a question bank), a team you teach, or plain curiosity.

## What it costs

It uses your own Claude plan. On the **$20 plan**, a deep dive with labs (5 lessons, 3 practicals) takes a little over
two hours to write and about 70% of a 5-hour window, so **about one per window**: very roughly 8 to 12 a week if you
use the plan for nothing else. After that, an Ask answer takes 5 to 11 seconds and a fix under a minute.

## Why not learn directly with Claude Code?

You can, and fromzero is built on it. Claude Code can already research a topic, run real software and build whole
experiments. What fromzero adds is a way to turn that into a course you learn from, with the same plan and login:

- **A method:** goal → plan → lessons → practicals, written in batches you read and steer.
- **Proof:** every output comes from a saved run, a linter rejects any that doesn't, a reviewer agent reads each
  batch, and another agent does the practicals from scratch.
- **Real labs:** you build it on your own machine, and a checker tests what you built.
- **A book that's yours:** ask, flag, fix and undo on the page; plain files in git on your computer.
- **Open to change:** the skills, agents, checks and theme are plain Markdown and Python. Change how it teaches.

## Limits and safety

- **Built to be accurate, easy to correct.** Every course is checked against real runs before you see it. If
  something still looks off, Ask about it, Flag it or Fix it on the page. Timings will differ on your machine.
- **Local only.** The server listens on `127.0.0.1` and refuses requests from other websites. Ask is read-only. Fix
  works in a sandboxed copy, and only the diff you approve is applied.
- **No analytics in the kit.** Only the hosted demo site, [fromzero.wewake.dev](https://fromzero.wewake.dev), counts
  visits (Cloudflare Web Analytics).
- **A course is code.** Its practicals run scripts and software on your machine. Look at a community course's
  `tools/lab` before you run it, like any script you download.
- Windows is not supported. Tested on macOS (Apple silicon) and Linux.

In full: [safety](docs/safety.md).

## Documentation

| | |
|---|---|
| [Install and keep up to date](docs/install.md) | requirements, where your guides live, backups, updates, reading from another device |
| [Write a course](docs/writing.md) | the questions, the batches, the checks, why each batch starts a fresh session, where labs run |
| [Read, flag, ask and fix](docs/reading.md) | corrections, versions and undo, progress, community guides |
| [Settings](docs/settings.md) | every setting in `my-guides/config.toml` |
| [Commands and layout](docs/reference.md) | every `./fz` command, and what's in each folder |
| [Safety](docs/safety.md) | what the kit can and can't do on your machine |
| [Roadmap](ROADMAP.md) | what may come later |

## Share your course

Wrote a course others would like? Share it: once merged, it appears under **Community** on everyone's start page, with your
name on it. Do every practical yourself first, then run `./fz share <course>`: it checks the course (clean lint, the
final check, nothing personal left in it) and copies it to `community/`, ready for a pull request. Step by step:
[Share a guide you wrote](CONTRIBUTING.md#share-a-guide-you-wrote).

## Contributing

Bug reports, fixes to the samples and pull requests are welcome: see
[CONTRIBUTING.md](CONTRIBUTING.md).

## License

The code is MIT: see [LICENSE](LICENSE). The guides in `samples/` and `community/` are
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): see [LICENSE-content](LICENSE-content). Use and adapt
them freely, crediting the author named in each guide's `guide.toml`. The bundled fonts, Source Serif 4 and JetBrains
Mono (`theme/fonts/`), are under the SIL Open Font License; their licence files are next to them.
