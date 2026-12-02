# Roadmap

What may come next. **Planned** is decided and will be built; **ideas** are not promises. Suggestions are welcome: open
an issue with the "idea" template.

## Planned

Nothing decided yet: see the ideas below.

## Ideas

- **Other coding agents.** Everything is built on Claude Code today. The book, flags, progress and the
  diff-and-approve step don't depend on it. Writing guides uses `SKILL.md` skills, a format other agents (Gemini
  CLI, OpenCode, Codex) also read. **Ask** and **Fix** call `claude` directly and use Claude Code's sandbox. The plan:
  - a small adapter per agent for Ask (streamed answers, follow-up questions, read-only);
  - and for Fix (working in a copy of the guide), with Fix commands sandboxed in a Docker container instead of
    Claude Code's sandbox, so it works with any agent.

  Only agents that have actually been tested will be listed as supported. Courses depend on a strong model: it has
  to research, run real software and check its own animations.
- **Hosting, so it doesn't have to run on your laptop.**
  - **A server of your own** (a home server or a small cloud VM) running `./fz serve`, with a login in front of it:
    a VPN such as Tailscale, a reverse proxy with authentication, or client certificates (mTLS). Ask and Fix then
    run on that server with its Claude Code login.

- **Recheck a guide against new releases.** `./fz recheck <slug>` would re-run every saved capture's command on a
  fresh setup and show which outputs, numbers and claims changed, so a guide's "tested with" can be brought up to date
  (and community guides kept current).
- **Challenges made from your weak spots.** Courses are already fitted to you: your level, your goal and your machine,
  with a "break it" step in every practical. This would go further, with short tasks between the practicals: a goal,
  a lab left broken or slow on purpose, hints, and a checker. For example: "this query takes 2 s; get it under 50 ms
  without changing the SQL". After each batch they'd be written from what you flagged, asked about or got wrong, so
  they practise exactly what you found hard.
- **A Check button for each step.** In the book, each task of a practical gets a button that runs that step's
  check from the guide's own checker (never a command typed in) and shows pass or fail on the page. When every
  check of a practical passes, the practical is marked done.
- **Teams and groups.** Several people learning the same course together: each person's progress visible to the
  group, shared flags and Ask discussions, so one person's correction helps everyone, and a cohort view for
  whoever runs the group. This needs a shared server with logins, so it comes after hosting.
- **Run the remaining batches unattended.** After the first batch is approved, a command could run each remaining
  batch as its own headless Claude Code session, each starting fresh, for an overnight run. It would skip the stops
  where you give feedback, and every command would have to be allowed in advance, so it would be opt-in, and only
  for labs that can't touch anything outside their containers.
- **Install with one command.** `uv tool install fromzero` and `fz init <folder>`, instead of cloning the repository,
  if people want the `fz` command available everywhere.
- **Windows.** Not supported. fromzero runs on macOS and Linux.
