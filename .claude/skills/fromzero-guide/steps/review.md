# fromzero-guide: the whole-course review and the final check

Part of the `fromzero-guide` skill. The rest of the skill's rules still apply.
Paths such as `assets/` and `templates/` are in `.claude/skills/fromzero-guide/`.

The end of a course. Step 1, the whole-course review, always runs at the end of the capstone batch (in place of that
batch's review in `check-batch.md`). Steps 2-3, the **final check**, test the course exactly as it will be read,
after every fix: in the capstone batch only when `final_check = true` in `[write]` or the user asked for it (they
take 20-60 minutes more on a course with a heavy lab). `/fromzero-guide review <slug>` runs all of it, in its own
session: that's how a finished course gets its final check, which `./fz share` requires. Read `plan.md`'s `## Progress` and only what the findings need.
Every agent here runs in the foreground (see "Headless runs" in the skill).

1. **Whole-course review**: `course-reviewer` with the course folder and "whole course: every page", and
   `model: "opus"` (or `[write] reviewer_model` when it's set). It reads the pages before the plan and checks the
   course reaches its goal. Fix every must fix and should fix (or say why not): a fix that adds or changes a claim
   is measured first, as in the batches. Then a recheck of the changed passages, once, and `./fz lint <slug>` until clean.
2. **Rerun only the load-bearing results that need it.** Only a load-bearing timing, or count that depends on
   timing (a conclusion, comparison or check rests on it: "Spend measuring effort" in the skill), is rerun here;
   an illustrative one never is (if the review found it stated as exact, the fix is wording). A load-bearing one
   is already measured three times while writing; rerun it here only when:
   - its captures show a single run (a course written before that rule), or
   - its program in `tools/measure/`, or the setup it ran on, changed after it was measured, or
   - its capture runs a program `tools/measure/` doesn't hold (save the program first).

   When none does, skip this step and say so in the end report. Otherwise, one `measurer` run (`model:`
   `[write] measurer_model` when set) with just those, three separate runs each, as its instructions say. Compare
   with the page, not with the old capture: a value outside what the page tells the reader to expect is a fix
   (give the range, or what to compare instead).
3. **Final walk of every practical, after all the fixes above**: `lab-walker` for each practical, told "final
   walk", `model: "opus"` (or `[write] final_walker_model` when it's set), with the usual capture prefix and scratch
   names (`<kit>/.fz/scratch/<slug>/final-pN/`, `fzv-<slug>-final<N>-<what>`). Practicals that share nothing can
   walk in parallel: start them in one message. Fix every FAILED, CONFLICT and DIFFERS, then walk again **at most
   once each**, and only the practicals where a fix changed a command, an expected output, a file the reader uses, a
   check or the lab script (a fix to `tools/lab` touches every practical whose verbs it changes). A wording-only fix
   needs no rewalk (lint covers it), and neither does putting this walk's own captured output on the page. (A walk done wrong doesn't count: repeat it once.) If the rewalk still finds
   something, fix it, then run and capture only the affected steps and what depends on them on a fresh setup, as
   in `practical.md`. No third walk: say in the end report and in `## Progress` which practical wasn't walked in full after its last fix.
4. `./fz lint <slug>` until clean, then the checkpoint, with the first lint's count and the reviewer's first-round
   findings: `./fz checkpoint <slug> "<label>" --lint N --must N --should N --consider N`. The label says what
   ran: "final check" when steps 2-3 ran (in the capstone batch, "<the batch> + final check"), otherwise
   "whole-course review" (in the capstone batch, "<the batch> + whole-course review"). `./fz share` looks for
   "final check" there. In the capstone batch this is the batch's checkpoint, so `check-batch.md`'s step 3 needs
   no other. Set Progress to `next: none: the course is complete`.

Clean up with `./fz clean <slug> --yes`, then `./fz clean` must list nothing for this course: say so only when it does.

End with what the review (and the final check, when it ran) found and changed, in one short paragraph, where to
read it (`./fz build <slug>`'s `read it:` line), that they can flag any passage there, and, once, that a course
others would find useful can be shared with everyone: `./fz share <slug>` checks it and prepares a pull request
(CONTRIBUTING.md); when the final check didn't run, add that sharing needs it first: `/fromzero-guide review <slug>`.
