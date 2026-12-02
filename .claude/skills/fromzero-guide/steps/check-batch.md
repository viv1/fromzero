# fromzero-guide: checking a batch

Part of the `fromzero-guide` skill (read once the batch's pages are written). The rest of the skill's rules still apply.
Paths such as `assets/` and `templates/` are in `.claude/skills/fromzero-guide/`.

   After each batch:
   `./fz build <slug>`, check every mention of another lesson or practical ("lesson 5 covers…") against the
   approved outline (number and title), and link only to pages that exist: a later lesson is named in plain text
   ("**Next:** lesson 2 · Reading a plan, in the next batch") and the next batch turns it into a link.
   Then **check the batch before showing it**:
   1. `./fz lint <slug>` until it's clean (the kit's hooks also run the quick checks after every edit, and the full
      lint when you try to stop).
   2. **A second reader**, unless it's turned off: `reviewer = false` in `[write]` of `my-guides/config.toml`, or
      the user said to skip it (for this batch or the course). Run the `course-reviewer` agent (Agent tool,
      `subagent_type: "course-reviewer"`, and `model:` set to `[write] reviewer_model` when it's set; otherwise it runs on Sonnet) with the
      course folder and the batch's pages. **In the capstone batch** (the course's last), Read `steps/review.md`
      now and do it in place of this step 2: its whole-course review covers the capstone too, so the course needs
      no separate review session. Its steps 2-3 (the final check) run only when `final_check = true` in `[write]`
      or the user asked for it; otherwise do its step 1 and step 4 only. The reviewer starts fresh, reads plan.md, captures/ and the pages, and reports what
      a careful reader would catch. Fix every "must fix" and "should fix" (or say why not), weigh the "consider"s.
      A fix that adds or changes a claim gets the same evidence as the rest: measure it and save the capture
      first. Then, **only when it found a must fix**, recheck: run `course-reviewer` once more with those findings
      and the passages you changed (it checks only those), fix what it reports, and `./fz lint <slug>` again. One
      recheck, no more rounds. Should fixes and considers need no recheck: lint and the final check cover them.
   3. **Record the checkpoint**: `./fz checkpoint <slug> "<what this batch was, e.g. lessons 1-2 + P0>" --lint N
      --evidence N --must N --should N --consider N`, with the problem count of your *first* `./fz lint <slug>` of
      this batch, the lines of your first `--evidence` run, and the reviewer's first-round findings (0 when it was
      skipped: then leave the three out). It saves a version of the course and one line of `./fz stats`, which shows
      whether first drafts get better from course to course. Report the counts honestly; they're for the kit.
   4. STOP and ask the user for feedback, with one short paragraph on what the reviewer found and what you changed
      (or one line saying the review was skipped, and why) (style after the first batch; after later ones, anything
   they flagged while reading: run `/fromzero-fix`'s pull step first)
   Where to read it: run `./fz build <slug>` last and copy its `read it:` line exactly (never type the address
   from memory: the slug may differ from an earlier attempt's). If it also printed that the server isn't running,
   give the user that command exactly, as a block they can paste (`cd <the kit's folder> && ./fz serve`, in
   another terminal); if it didn't, say the server is already running.
   Never say from memory that nothing is left running: `./fz clean` (no argument) lists the course's scratch,
   containers and processes, and `./fz checkpoint` prints the last two. A background notice that an agent is
   "waiting on its own background work" after its report means it left a shell: `./fz clean <slug> --yes` stops it.
   Say what you left running for the next batch (a verification container, its volume, a scratch directory), why,
   and the command that removes it. Progress's `left running:` lists scratch kept on purpose too
   (`.fz/scratch/<slug>/l5w/`, removed with `./fz clean <slug>`); anything not listed there is fair to delete.
   **The next batch goes in a new session.** Once the user's feedback on this batch is dealt with (fixes made here,
   anything that applies to later pages written to `## Progress`), end with: "For the next batch, start fresh:
   `/clear`, then `/fromzero-guide`." (alone: it finds the course and its next batch in Progress; the session
   start message shows it too). Every call in a session re-reads the whole conversation, so a
   batch that starts from `plan.md` instead of carrying every earlier batch's files and outputs costs a fraction as
   much, and nothing is lost to compaction. If the user would rather go on in this session, do.
   After the capstone batch the course is complete: set Progress to `next: none: the course is complete` and end
   instead with where to read it, that they can flag any passage there, and, once, that a course others would find
   useful can be shared with everyone: `./fz share <slug>` checks it and prepares a pull request (CONTRIBUTING.md).
