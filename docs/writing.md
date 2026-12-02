# Write a course

[← README](../README.md)

## Write your own guide

In a second terminal, in this folder:

```bash
claude
> /fromzero-guide postgres            # or something specific: /fromzero-guide kafka acls
```

The skills belong to this folder: run `claude` here (or in a folder inside it). Started anywhere else,
`/fromzero-guide` and `/fromzero-fix` don't exist, and nothing is installed globally. A personal skill of the same name
in `~/.claude/skills/` would take priority, even here: `./fz doctor` warns about it.

1. Claude Code asks once whether to trust the folder. Say yes: that's what makes the folder's skills available.
2. **A short form**, each question with a recommended answer already picked:

   | Question | Choices |
   |---|---|
   | What kind of course | **Quick intro** (3 lessons) · **Deep dive on one part** (4 lessons: the problem and the idea of its solution first, then production depth) · **Standard full course** (8 lessons, from zero). One more or fewer when the topic needs it (the plan says why); ask for more and you get them |
   | Where are you starting | new to it · used it a bit · use it at work |
   | Language for the practicals | Python unless you choose another; any language works, as long as its tools are installed |
   | Where the labs run | what suits the topic (see [Where the labs run](#where-the-labs-run)) |

   Then a second short form asks what you want to be able to do at the end. You can pick one of three goals Claude
   suggests for the topic, write your own sentence ("debug slow queries at work"), or choose no particular goal.
   Your answer shapes the final project and what gets the most room. The same form asks a few more questions only
   when they're needed (how many machines, which part).
3. **The plan, before anything is written**: title, the number of lessons and of sessions it takes, outline (every
   lesson and practical), the final project, the lab setup, the language. **Create it**, change something (more or
   fewer lessons, say), or cancel. Your answers can be saved in the `[learner]`
   section of `my-guides/config.toml`, so the next course asks less.
4. It researches current versions and asks before running anything outside the folder. Then it writes the course
   into `my-guides/<slug>/` **in batches** (lessons 1–2 and the first practical, then four lessons at a time, a practical after each two: `batches` in
   `[write]` changes that) and **stops after each** for your feedback. Before it stops, each batch is checked twice:
   - **`./fz lint <slug>`**, by a program: links that go nowhere, output that doesn't match a real run saved in the
     course's `captures/`, a number on a page that neither a saved run nor the course's `evidence.md` accounts for
     (it redoes the arithmetic there), counts and lesson numbers that don't match the plan, a machine named wrongly, animation
     text that spills out of its box. The kit's hooks run it for Claude after every edit and when it tries to stop,
     so it can't skip it.
   - **A second reader** (optional, on by default): a fresh Claude agent that didn't write the batch reads it
     against the plan and the saved outputs, the way a careful expert would (numbers that disagree, claims nothing
     supports, pictures that don't match the real output). Claude fixes what it finds (when it found something that
     would mislead a reader, the reviewer checks those fixes once more), and only then shows you. It adds a few minutes per batch: turn it off with `reviewer = false` in the `[write]` section of `my-guides/config.toml`,
     pick its model with `reviewer_model`, or just say "skip the review" for one batch.

   Each practical is also walked from a fresh setup by a separate agent, `lab-walker` (Sonnet by default:
   `walker_model`), with exactly the commands its page gives; it saves every output and reports only what differs.
   A lesson's measurements go the same way, to `measurer` (`measurer_model`), which reports only the key numbers.
   A timing that a conclusion or a check rests on is measured in at least three separate runs, so the page gives
   what you can expect rather than one lucky run; a number that's only an example is said to be one run on this
   machine. Every program written to measure something is kept in the course's `tools/measure/`.

   Claude itself writes on the model your Claude Code session uses: pick it with `/model` before
   `/fromzero-guide` (or `claude --model` for a run with nobody at the keyboard). Opus is recommended for writing;
   the agents above run on Sonnet unless you change their settings.
5. You read them at `http://localhost:8800/<slug>/`, flag what's off, and reply; it applies your flags. Then it
   asks you to start the **next batch in a fresh session** (`/clear`, then `/fromzero-guide` alone; a new session shows what's next): the
   course's `plan.md` records where it is and your feedback, so nothing is lost, and each batch costs a fraction of
   carrying the whole course in one session. The capstone gets a batch of its own, and it ends with a review of the
   whole course (Opus) that reads the pages before the plan and checks the course reaches its goal. The **final
   check** goes further and tests the course exactly as you'll read it, after every fix: a last walk of every
   practical (Opus: `final_walker_model`) that follows the text literally, reports steps that contradict each other
   and tests `setup`, `reset` and `update` too, plus a rerun of any timing a conclusion rests on that was measured only once. It adds 20-60 minutes
   on a course with a heavy lab, so it's off by default (`final_check` in `[write]`); `/fromzero-guide review
   <slug>` runs it on a finished course any time, and `./fz share` requires it. Each batch is saved as a
   version (see [See what changed](reading.md#see-what-changed)).

**Why a fresh session for each batch.** Every time Claude takes a step, it re-reads the whole conversation so far. By
the end of a batch that's a lot: its pages, the outputs it captured, the reviewer's report. Carried into the next
batch, all of it would be re-read on every step again, so each batch would cost more than the one before, and a long
session eventually gets compacted (summarised), which can drop details. A fresh session starts small and reads only
what the next batch needs: the plan (outline, promises, your feedback, what's left running) and the pages it builds
on.

So after each stop: give your feedback, wait until it says your notes are in the plan, then type `/clear` and
`/fromzero-guide` (nothing after it). The new session shows "Next for <course>: ..." and carries on from there.
Nothing you said is lost as long as it's in the plan's Progress section: if in doubt, ask "is that in Progress?"
before you clear.

**Is the kit getting better?** At each checkpoint Claude records how the first draft did: problems on its first
`./fz lint`, numbers without evidence, and the reviewer's findings. `./fz stats` shows them per course and batch,
so you can see whether a change to the skill made first drafts better.

fromzero is for things you can practise on a computer: technologies, algorithms, programming languages, data. A whole
topic, or one specific part of it.

New and changed guides appear in the browser after `./fz build <slug>`, which Claude runs for you.

**Several courses at once.** Open one terminal per course, run `claude` in each, and start `/fromzero-guide` with a
different topic. One `./fz serve` shows them all. Each session checks only the course it changed, and names whatever
it starts to verify commands (containers, ports, a scratch folder) after its own course, so sessions don't trip over
each other's work. Keep one session per course: if a second session edits a course another one changed in the last
15 minutes, Claude is told to stop and ask you which one should carry on.

## Where the labs run

When you start a course, Claude asks where you want to do its practicals, recommends one, and writes the course for
your choice. Every practical uses the same `./on <machine>` command (a small script you write in the first
practical), so the course text reads the same on every setup.

| Setup | Good for | You need |
|---|---|---|
| **Containers: app containers** | the software itself: SQL, Redis commands, an API | Docker or a compatible tool |
| **Containers: machine-like containers** | several Linux "machines" with services: clustered software installed by hand | Docker or a compatible tool |
| **VMs** | anything that needs a real kernel: kernel settings, firewalls, disks, Kubernetes nodes | Lima (macOS or Linux) |
| **Your own machines** | the real thing, on N spare PCs, Raspberry Pis or cloud VMs | `ssh` to each, `rsync` |

Containers are the default wherever they're enough: they're lighter and quicker to reset. "Docker" here means
anything that gives you a working `docker` command: Docker Desktop or Docker Engine, OrbStack, Colima, or Podman with
its `docker` alias. The courses' commands are written for `docker`. With your own machines, you edit in
one folder on your computer and copy it to every machine with `./push` (rsync). The course's checker tells you when a
machine has an old copy.
