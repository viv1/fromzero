---
name: fromzero-guide
description: Build a course in this repository's my-guides/ folder — a quick intro, a deep dive on one specific part of a topic (e.g. ACLs in Kafka), or a full "<Topic> from Zero" course — animated step-through SVG lessons (one growing picture), plain-language explanations with optional "Go deeper" depth, and build-it-yourself practicals where the learner sets everything up from scratch on their own machine with hints, hidden solutions and an automated checker. Use when the user wants an introductory yet practical, in-depth course on any technology (Kafka, Postgres, Redis, Linux networking, Terraform...), asks for "a from-zero guide / beginner track / intro with animations and hands-on", or invokes /fromzero-guide <topic> (/fromzero-guide alone carries on with the course in progress; /fromzero-guide continue <slug> for a given course's next batch, /fromzero-guide review <slug> for another whole-course review).
---

# fromzero-guide

Creates a course in `my-guides/<slug>/`, in the format of `samples/binary-search-intro/` (the sample course that
ships with the kit: a finished example, read after the plan is approved, in step 2). The course is read in the
browser through
`./fz serve`, where the reader can flag passages, ask questions and request fixes (see the `fromzero-fix` skill).

## What a from-zero course is (non-negotiable)

1. **Starts where the learner is, never shallow.** In a quick intro or a full course, every lesson starts from zero
   (plain words, analogy, a picture) and then offers collapsible **Go deeper** sections that reach production level
   (mechanisms, gotchas, real numbers), with links to the official documentation or design documents for that
   mechanism. A deep dive goes deeper sooner, but never starts with jargon: its first lesson, and each lesson after,
   opens with **the problem** (a situation the reader recognises, what goes wrong without this) and **the idea of the
   solution** in plain words and a picture; only then the terms, the mechanism and the production-level detail.
   Every new term is explained the first time it's used.
2. **Visual, step by step.** Each lesson has an animated step-through diagram where ONE picture grows a piece at a
   time (Next / Play / step dots / arrow keys), each step with a caption. Not a video: interactive, pausable, phone-ok.
3. **Practical from scratch.** The learner builds everything themselves (machines, install, config, their own
   files) in **their own terminal**: nothing pre-provisioned (except in a deep dive, where P0 may hand out setup
   files, because the environment isn't the topic). Each practical:
   goal → tasks with requirements (not files to paste) → hint → hidden solution → predict-then-observe →
   break it → `./lab check pN`. The final practical is a capstone app written from an empty folder.
4. **The user is the tester.** Ask before running anything on their machine beyond this repository; never touch
   their lab machines or containers unless they say so. Verify everything you *can* yourself (commands, versions, rendering, links).

## Course shape

New courses always go in `my-guides/` (the user's own git repository; never write into `samples/`, which belongs to
the kit). Each checkpoint saves a version of the course there (`./fz checkpoint`, step 4); the reader sees every
version in the book's **Changes** panel, and `./fz history <slug>` / `./fz diff <slug>` list them.

**A course rests only on its own captures. Never save course content to memory** (no facts, numbers, outputs,
outlines or explanations from this or another course, and don't read an earlier course on the same topic for
them): a later course would quietly reuse them without running anything. Memory is for how the user likes to work.

```
my-guides/<slug>/                      slug e.g. postgres-zero  →  http://localhost:8800/<slug>/
  README.md                            the front page (templates/guide-readme.md): a relatable hook, outcomes, How it works, Path
  chapters/_shared/                    animation engine (copy this skill's assets/ here) — not a lesson
  chapters/NN-<name>/concepts.md       lesson (templates/lesson.md) + anim-<name>.html
  labs/lab-NN-<name>/README.md         practical (templates/practical.md) + any given files (app code)
  tools/lab                            python3 stdlib lab script: ./lab setup|check|reset pN, ./lab update  (templates/lab.example)
                                       (whatever the course's language: it runs the learner's program or tests)
  plan.md                              the approved plan (written at "Create it"); ./fz lint checks the pages against it
  captures/NN-<what>.txt               every real output you ran while verifying; output in the pages is copied from here
  evidence.md                          where each number and claim the captures don't show as written comes from
  guide.toml                           author, licence, tested = [what the commands ran on], machine, date, shape, starting_point (shown in the book)
```

`plan.md`, `captures/`, `evidence.md` and `guide.toml` aren't pages of the book; they stay with the course so `./fz lint`, the reviewer and later
fixes can check against them.

The three shapes, their sizes, the one-practical-per-two-lessons rule and the lab setups are in
`.claude/skills/fromzero-guide/steps/intake.md` (step 1).

## Workflow (checkpoint after step 4)

**No arguments** (`/fromzero-guide` alone, the usual way after `/clear`): find the courses in `my-guides/`
whose `plan.md` `## Progress` has a `next:` other than `none` (the session start message lists them). One: carry
on with it as below, saying which course and batch in one line. Several: ask which with AskUserQuestion. None: ask
what the new course is about (step 1).
A plan written before the skills were renamed says `/from-zero-guide` (and `/guide-fix` or `/from-zero-fix`): the
same commands as `/fromzero-guide` and `/fromzero-fix`. Write today's names when you next update its Progress.
**Continuing a course** (`/fromzero-guide continue <slug>`, or the user names a course in `my-guides/` whose
`plan.md` `## Progress` has a `next:` batch): skip steps 1-3 and go to step 4 for that batch. Read, in this order:
`plan.md` in full (outline, promises, details, progress); `./fz stats <slug>`; the headings of the pages written so
far (`grep -n '^#' chapters/*/concepts.md labs/*/README.md`), and in full only the last lesson (to match its tone)
and any page the next batch's promises or links point into. Run `/fromzero-fix`'s pull step for flags the user left
while reading. Check that what Progress says is left running still is (`docker ps -a --filter name=fzv-<slug>`,
the scratch folder); if not, start it again. Don't re-read the sample course, the captures or evidence.md as a
whole: grep them for what a page needs.
**Reviewing a course again** (`/fromzero-guide review <slug>`): the whole-course review and the final check,
in a fresh session (before sharing, after many fixes, or for a course written without the final check). Skip to step 5.
**Step files.** Each step below says which file to Read when you reach it. A new course reads them all, in order;
a continue session skips `intake.md` and reads the ones step 4 names; a review session reads `review.md` (and `practical.md` only if a fix needs it).
The step files, in `.claude/skills/fromzero-guide/steps/`: `intake.md` (steps 1–2), `write-page.md` (writing any page from
evidence, style, build), `lesson.md` (animations, the front page), `practical.md` (practicals, the lab script,
walking them), `check-batch.md` (checking a batch, the checkpoint, the STOP), `review.md` (the whole-course review, and the final check: reruns, final walks).

1. **Intake: a short form, then the plan, before anything is written.**
   Read `.claude/skills/fromzero-guide/steps/intake.md` now (once per session; don't re-read it later in the same session).
   - **Promises go in the plan.** When a page says a later lesson or practical will cover something ("lesson 2
     covers the other counts", "P2 fixes this"), add it, in the same batch, to a `## Promises` section at the end
     of `plan.md`, one line each: `- lesson 2: what written= means (promised in P0, task 3)`. Before writing a
     lesson or practical, read its promises; it keeps every one, or the promising page changes. Remove a line once
     it's kept.
   - **Progress goes in the plan.** A `## Progress` section at the end of `plan.md`, rewritten at every checkpoint,
     holds everything the next batch needs that the pages don't show, so a new session can carry on from it alone:
     ```markdown
     ## Progress
     - done: lessons 1-2 + P0 (checkpoint 1, version 3b7a036)
     - next: /fromzero-guide continue pg-explain-in-depth (lessons 3-5 + P1, P2)
     - from the user: shorter Go deeper boxes; no emoji in headings; P0's "What setup did" stays collapsed
     - left running: fzv-pg-explain-in-depth-db (container) + fzv-pg-explain-in-depth-data (volume), port 55432,
       loaded with shop.sql; remove: docker rm -f fzv-pg-explain-in-depth-db && docker volume rm fzv-pg-explain-in-depth-data
     - open: P1 task 3's timing varies 584-683 ms between runs; the page gives the range
     ```
     "from the user" keeps every piece of feedback that applies to later pages (style, tone, depth), in their words
     where short. `next:` names the exact command the user runs next, from the very first Progress on (never a
     description such as "lesson 3"): `/fromzero-guide continue <slug>` and what that batch holds; after the capstone batch (which ends with the whole-course review),
     `none: the course is complete`.
2. **Scaffold, then read the sample**: in `.claude/skills/fromzero-guide/steps/intake.md` too (new courses only).
3. **Research before writing**: verify current versions and releases (project release pages, package registries),
   deprecations and removals (WebSearch). Pin exact versions in the practicals with a "newest release:" link.
   Write `guide.toml`: `author = ""` and `github = ""` (the user fills them in, or `./fz share` does, if they share
   the course), `language = "<what the practicals are written in>"` (e.g. "Python", "Go", "SQL", "shell"; shown on
   the course's card), `licence = "CC-BY-4.0"`,
   `tested = [...]` with the exact versions your captures ran on (e.g. `["PostgreSQL 18.1", "Docker 27.3"]`; add one
   when a later batch uses more software), `machine`: one short string for the machine your captures ran on, the
   OS, the hardware and anything that changes the numbers (macOS: `sw_vers`, `sysctl -n machdep.cpu.brand_string`;
   Linux: `/etc/os-release`, `/proc/device-tree/model` or `lscpu`; plus the Docker/VM CPUs and memory when the
   course uses them), e.g. `"macOS 14.1, Apple M3 Pro; Docker Desktop 4.27.2 (Engine 25.0.3), 11 CPUs and 8 GB for
   the Docker VM"`, never a hostname, username, IP or serial (the book shows it as "written and tested on ...": the
   numbers are that machine's), `date` (`./fz checkpoint` keeps it current), and `shape` and
   `starting_point` as the plan has them (e.g. `"deep dive"`, `"new to it"`: the guides page shows them on the card).
4. **Write in batches, with a checkpoint after each**: the batch sizes are `[write] batches` in
   `my-guides/config.toml` (`./fz config` shows the value in effect; default `[2, 4]`), in lessons, the last number
   repeating: `[2, 4]` is lessons 1–2, then 3–6, 7–10, ...; `[1]` stops after every lesson. A practical goes in
   the batch of the lesson it follows (the second of its pair, as in the front page's Path table): lessons 1–2's
   batch includes P0, and a lesson that ends with a pointer ahead adds none. A last batch may be smaller.
   **The capstone gets a batch of its own**, in every shape: the batch that would hold the last lessons and the
   capstone stops after those lessons (and any other practical with them), and the next batch is the capstone alone
   (written, walked, checked like any other). The first batch stays as above. With `[2, 4]`, a full course of 8 is
   lessons 1–2 + P0, 3–6 + P1, P2, 7–8, the capstone, then the review: five sessions; a deep dive of 4 is 1–2 + P0,
   3–4, the capstone, the review.
   Before the first page of a batch: Read `.claude/skills/fromzero-guide/steps/write-page.md` now (once per session; don't re-read it later in the same session).
   Before the batch's first lesson (and the front page): Read `.claude/skills/fromzero-guide/steps/lesson.md` now (once per session; don't re-read it later in the same session).
   Before the batch's first practical: Read `.claude/skills/fromzero-guide/steps/practical.md` now (once per session; don't re-read it later in the same session).
   Once the batch's pages are written: Read `.claude/skills/fromzero-guide/steps/check-batch.md` now (once per session; don't re-read it later in the same session).
   It ends each batch with a STOP for the user's feedback; the next batch goes in a new session.
   Other courses may be written in other sessions at the same time, so everything you start for verification is
   this course's alone: containers, volumes, networks and VMs are named `fzv-<slug>-<what>` (`fzv-pg-explain-deep-db`),
   the scratch directory is `.fz/scratch/<slug>/` in the kit (inside the folder Claude Code runs in, so its
   commands need no permission prompts; give agents its absolute path, `<kit>/.fz/scratch/<slug>/...`), and ports
   are ones nothing listens on yet (check first; never a default port such as 5432). Never stop, remove or reuse
   anything named for another course or not named by you. Work in scratch inside a subshell,
   `(cd <kit>/.fz/scratch/<slug>/x && ...)`, so the shell never stays in it (Claude Code refuses to delete the folder
   the shell is in). Don't delete scratch during a batch: clean it once at the end, from the kit root, with
   `./fz clean <slug> --yes` (it also removes the course's leftover `fzv-<slug>-` containers, volumes and networks,
   and stops the shells and programs left running for it;
   `--yes` because nobody answers its question in your shell). Never `rm -rf` anything else.
5. Each lesson is written with its practical; extend `tools/lab` per practical (its check, and its setup and solution replay when it has them).
   Review mode: Read `.claude/skills/fromzero-guide/steps/review.md` now (once per session; don't re-read it later in the same session): it runs the final check.

## Keep the session small

Every call re-reads the whole session, so output you print stays in the cost of every call after it.

- **No command prints more than about 20 lines into the session.** Send long output to a file and read only what
  you need: `cmd > .fz/scratch/<slug>/out.txt 2>&1; echo "exit $?"; tail -5 .fz/scratch/<slug>/out.txt`. For a quick
  look, pipe it: `| tail -20`, `| head -20`, `| grep -n <what>`. A capture is written the same way, straight to
  `captures/`, not printed first.
- Scratch lives in `.fz/scratch/<slug>/` (the kit's folder, so no permission prompts; build, lint and the hooks
  ignore it). Work there in a subshell, `(cd .fz/scratch/<slug>/x && ...)`, and clean it once at the end with
  `./fz clean <slug> --yes` from the kit root; never `rm -rf`. Nothing goes directly in `.fz/scratch/`, not even a
  one-line output file: always `.fz/scratch/<slug>/`, so `./fz clean <slug>` finds it.
- When Claude Code refuses a command (a deletion, a path outside the kit), don't try it again another way: say
  what was refused and leave it (scratch for `./fz clean <slug>`, anything else for the user).
- **Read a whole file only when you need all of it, and only once a session** (a page you're about to rewrite, the
  lab script before extending it). For one part, find it with `grep -n`, then Read with `offset` and `limit` (or
  `sed -n 'a,bp'`); never `cat` a page, a capture or the lab script to look at one part. Long files (captures over
  ~100 lines, `evidence.md`, `plan.md` after its first read, step files you've read) are always read in parts.
  After an edit, don't read the file back: the edit tool says if it failed.
- A screenshot you Read costs as much as a long page: look only at the steps you're checking, once per round.
- Don't list the tree over and over: the layout is in this skill and `plan.md`.
- `./lab` is quiet by default; add `-v` only to see why a step failed.
- A mismatch between a page and its capture: `./fz lint <slug>` shows the page's line with the closest saved line
  (usually one number differs), so there's no need to open both files to find it.
- **Anything noisy that only needs to come back as a short answer goes to an agent, not your own context**:
  every lesson's measurements to `measurer`, in every batch, the first one included (run a command yourself only
  to check one value you are about to quote; a series of experiments is the measurer's) (`subagent_type: "measurer"`, and `model:` set to `[write] measurer_model`
  when it's set, otherwise it runs on Sonnet; give it the numbered experiments, the setup and versions, the kit's absolute path, a capture
  prefix and its scratch names, `<kit>/.fz/scratch/<slug>/measure-<n>/` written out absolute); walking practicals to `lab-walker`; reviews to `course-reviewer`; reading long docs or source to check a
  claim to a `web-fetch` or general agent asked for the quote and URL only. Keep for yourself only what you must
  see to write: the numbers and the few lines you'll quote. Independent agents can run in parallel (measuring
  lesson 4 while you write up lesson 3's numbers), each with its own scratch folder (`measure-<n>/`, `walk-pN/`)
  and capture prefix. They share nothing, not even a helper script: put a copy in each one's folder.
  Never set a timer to check on them (no wakeups, loops or scheduled runs; the kit's settings deny those tools):
  an agent that finishes wakes you by itself, and a timer that fires later would carry on in this session instead
  of a fresh one, skipping the user's stop.
- **Headless runs (`claude -p`, nobody at the keyboard): agents in the foreground only.** There, nothing wakes you
  when a background agent finishes: the session ends when your turn does, with the batch half done. So never use
  `run_in_background` and never end a turn to wait for an agent. To run agents in parallel, start them all in one
  message and carry on when they have all returned.
- Walking practicals goes to `lab-walker`, reviewing to `course-reviewer`, measuring to `measurer`: each returns a
  short report. Always pass `subagent_type: "lab-walker"`, `"course-reviewer"` or `"measurer"`, even when the list of agent types you were shown
  doesn't name them (after a compaction it may not): they're defined in `.claude/agents/`. Never stand in for them
  with a general-purpose agent told to read their instructions: it starts with every tool and about twice the
  context, on every call.

## Verify, don't trust memory

This is what separates a useful guide from a confident wrong one. On the course this method was first built on it caught about fifteen
wrong claims (deprecated CLI options, a command that hangs, wrong retention semantics, a different error order).

- With the user's OK, run the real software on this machine in a scratch directory outside `my-guides/` and `samples/` (`.fz/scratch/<slug>/`, names and ports as in step 4) (release
  tarball, several instances on different ports) and execute every command a practical gives. Capture the **real**
  error messages for the "break it" parts. Stop everything you started and delete the scratch directory afterwards.
- **Save every output you'll quote** in `captures/NN-<what>.txt` (e.g. `01-plan-before-index.txt`): a first line
  `$ <the command>` exactly as run in a shell (for SQL: `$ docker exec ... psql ... -c "<the SQL>"`, not a made-up
  `shop=#` prompt), then the output exactly as printed (`cmd > file 2>&1`, or paste it unchanged). Never edit a
  capture; run again instead. That first line is a note for lint and the reviewer: a page shows the command in a
  ```` ```bash ```` / ```` ```sql ```` block and only the output in ```` ```text ````. Code blocks in the pages are tagged: ```` ```bash ```` / ```` ```sql ```` (what the
  reader types), ```` ```text ```` (real output: `./fz lint` checks every line of it against `captures/`),
  ```` ```diagram ```` (a drawing). A page may shorten output: leave lines out, replace a run of lines with a line
  `...`, or cut a long line with `...`; never change what's left.
- **Every number in the prose has evidence**: it is in a capture (rounding is fine), or `evidence.md` accounts
  for it, one line each (`./fz lint` fails on a number that is in neither, and recomputes the arithmetic):

  ```text
  # Lesson 1
  - 12,500 = 1,000,000 × (0.01 + 0.0025)              arithmetic on captured numbers: lint checks the result
  - 105 ≈ 1,000,000 / 9,536                          ≈: within 2%
  - 2.4: source: get_parallel_divisor, https://...    a source
  - 62.8 s to load: 00-load-time.txt                 a capture that has it in another form
  - 400 ms: example: the made-up query in Check yourself 1
  - extra pages on a connection's first query: 6 (index 6 vs 3, top 18 vs 12): 01-twice-one-session.txt
  ```

  Timings too: `time ./x` goes in a capture like any other output.
- **An explanation must fit the whole capture.** When the text explains a number or a difference ("the top node
  counts 3 more pages"), check it against every line of the capture it rests on, including the lines the page
  leaves out; `--evidence` lists those. State a cause only when a capture or a source shows it; otherwise say what
  is seen ("the first query in a connection reads 6 extra pages") without the why, or measure until you know.
- **Never guess the machine.** A page that says where a number was measured names the machine you read from the
  system (`cat /proc/device-tree/model`, `lscpu`, `sysctl -n hw.model`), or just says "on the machine this course
  was written on".
- **Spend measuring effort by what a number does on the page.** A time, or a count that depends on timing
  (records lost in a crash, a pause, a rebalance), can come out differently on the next run. How much it needs
  depends on its role:
  - **Load-bearing**: a conclusion, comparison or cause rests on it ("`always` is about 8 times slower than
    `everysec`", "the new protocol moves partitions faster"), or a check, a Predict first or a "you should see"
    needs the reader's value to match. It comes from at least three separate runs that don't all start at the
    same point of a heartbeat, flush or poll (the `measurer` and `lab-walker` instructions say how), and the page
    gives the range, or what to compare instead. One run can't carry a conclusion.
  - **Illustrative**: an example of something the lesson explains on its own terms (a prediction the reader can
    check, a formula, pages read): "467 lost, against 462 predicted", "148 ms on this Pi". One run is enough, and
    the page says it's one run on this machine ("in this run", "here"), ideally with what the reader should
    compare instead. Never re-measure an illustrative value to make it exact: reword it.
  - **Fixed**: the same on any machine (pages read, rows, a default). One run.

  When you brief a `measurer`, mark each value load-bearing or illustrative; if unsure, it's load-bearing.
- **The programs behind the numbers stay with the course.** Every program written to produce a capture (a Java
  class, a script, a load generator) is saved, source only, in `tools/measure/`, so a reader or reviewer can check
  the numbers against it.
- **Say what depends on the machine, and what to compare instead.** Speeds, timings, memory left, a model's exact
  words and anything sampled or floating-point can come out differently on the reader's computer. Where a page
  quotes one, say it's from this machine and what the reader should check instead: the order or the ratio ("prefill
  is several times faster than decode"), the sign of a change, or the value that must match exactly (a size, a
  count). A checker checks only what must match; a value it can't expect to match, it reports without failing.
- **The course is for this learner, on this computer**, with the lab setup they chose. Write, test and report for
  that setup only: don't mention other operating systems, other container tools or setups they didn't choose
  ("I couldn't test it on macOS"), in the pages or to the user. Sharing a course with others is `./fz share`'s
  job, later.
- What you could not verify on this setup, say so in the practical or to the user. Never write "you will see X"
  for output you have not seen.
