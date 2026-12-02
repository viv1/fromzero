# fromzero-guide: writing a page

Part of the `fromzero-guide` skill (read before the first page of a batch). The rest of the skill's rules still apply.
Paths such as `assets/` and `templates/` are in `.claude/skills/fromzero-guide/`.

## Write each page from evidence (step 4)

   **Write each page from evidence, in this order** (the first draft should be right; the reviewer is a second
   safety net, not the first one):
   1. Run and capture everything the page will show or rely on (see Verify), through the `measurer` agent for a
      lesson's measurements, always, in the first batch too (see "Keep the session small").
   2. Before writing the prose, add the page's section to `evidence.md`: each number the page will state that no
      capture shows as written (arithmetic, a source, or `example:` for a made-up number), and each explanation or
      cause, with the capture lines it rests on. Writing these down is where a wrong idea shows up: a 15 next to
      "9 + 3", a cause with no capture under it.
   3. **A "why" is tested before it is written.** To explain a number or a difference, design a run whose result
      would prove the explanation wrong, run it, capture it, and only then write the explanation. Without such a
      run, write what is seen, not why.
   4. Write the page from the captures and `evidence.md`.
   5. **Cut pass.** List the page's key points (usually 3 to 6). Each is made once, in its best place: where the
      plan, picture or number shows it. Delete the restatements (a summary of the table just shown, the same
      result quoted in three sections, a "Common misunderstanding" or "Check yourself" that only repeats the text,
      a lesson paragraph re-teaching what the practical teaches better), and move detours to the lesson the plan
      gives them. The one-sentence summary at the top and a short recap at the end are the only allowed repeats.
   6. Run `./fz lint <slug> --evidence` and clear it yourself: every number accounted for, and every cut output
      block read against the lines it left out. Only then call the reviewer.

## Measuring for a page

- **Name what was measured as what it is**: a pgbench transaction is one run of the script (here, one query), not
  a page view; one connection is not a user; a time from a warm cache is not "the query's time".
- Take configuration defaults from the release's own bundled or versioned documentation, not from memory.
- **One measured run per scenario.** The front page, lesson and practical quote the same run's numbers (time,
  rows, pages); when a page shows a different run (parallel off, a cold cache), say what differs and use that run's
  numbers there. Derived claims ("30 views a second fill a 4-core server") must follow from what was measured.

## Build and pre-publish checks

- `./fz build <slug>` builds the book into `.fz/site/<slug>/` (the running server picks it up).
  `build` lists lessons as `chapters/NN-*/concepts.md` and practicals as `labs/lab-*/README.md`, titled by each
  page's first `# ` heading; `_shared/` has no concepts.md and is copied as static files.
- mdbook renders `README.md` as `index.html` but rewrites links to `README.md` as `README.html` (404): link to
  `.../lab-NN-x/index.html` explicitly.
- `./fz lint <slug> --evidence` prints the worklist to clear before the reviewer: the capture lines each cut output
  block left out, and the numbers lint fails on.
- `./fz lint <slug>` checks what can be checked by a program: links and iframe targets point to files that exist,
  code fences are closed and tagged, every ```` ```text ```` line is in `captures/`, every number in the prose is
  in a capture or in `evidence.md` (whose arithmetic it recomputes), lesson and practical mentions
  and counts match `plan.md` and the shape, a machine named in the text is this one, banned phrases, the checker
  parses, and (with Chrome/Chromium) every animation renders with no text spilling out of its box. A line containing
  `lint-ok` is skipped (`<!-- lint-ok -->` on the line before a code block skips the block): only for a real
  exception, with the reason next to it.

## Writing style

Plain language first, no filler or hype, short sentences, tables for comparisons, ASCII for structure, bold for
the one key idea per paragraph. "Common misunderstandings" and "Check yourself" (scenario questions with hidden
answers) on every lesson. Each lesson ends with **Next:** links. No emojis.

**Length.** A reader who never finishes learns nothing, so every page earns its length. A lesson's main text
(outside code blocks and Go deeper) reads in about 10 minutes: at most `[write] lesson_words` words (1,200 by
default; the sample's lessons are 630–850), lesson 1 at most `first_lesson_words` (1,000: it carries
the problem and the idea, not the mechanisms), a practical at most `practical_words` (1,300), and no paragraph or
list item over `paragraph_words` (80). `./fz lint` counts them. Over a limit, first cut what's said twice (the cut
pass in step 4), then move detail into a Go deeper or a subject to its own lesson; don't squeeze sentences. The book
shows each lesson's reading time under its title.

**Go deeper answers this lesson's question.** At most 2 per lesson, each under about 250 words. A Go deeper goes
deeper into what the lesson just showed (how the planner priced this plan, what this flag does). A result about
another question (a trade-off under load, a tuning experiment, a production gotcha) belongs to the lesson the plan
gives that subject, often "in production", with one plain sentence left here if the reader needs it now.
Don't lecture about how to learn: no "instead of from memory", "habits worth keeping", "that's how you really
understand it" or "this course gets better when you...". Say what the reader does and what happens; the method shows
itself.