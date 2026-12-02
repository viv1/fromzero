# Security

## Reporting a problem

Please report security problems privately, not in a public issue: on this repository's GitHub page, open
**Security → Report a vulnerability**, or email **hello@wewake.dev**. Say what an attacker could do, and how to
reproduce it. We'll reply as soon as we can, and credit you in the fix unless you'd rather not be named.

## What the kit is meant to guarantee

A report is most useful when something breaks one of these:

- **The server is local.** `./fz serve` listens on `127.0.0.1` and has no login. It refuses requests whose `Host`
  isn't local, so a web page you visit can't use it. Listening on another address (`--host`) is a choice
  `docs/safety.md` warns about, not a vulnerability.
- **Ask can't change anything.** It answers with read-only tools.
- **Fix works in a sandboxed copy.** It runs in a copy of the course, with its commands inside Claude Code's
  sandbox (Seatbelt on macOS, bubblewrap on Linux) and network access only to a short list of hosts, and changes
  nothing until you approve its diff in the book.
- **The lab scripts touch only their own course.** `./lab reset` removes only containers and volumes carrying the
  course's label (`fromzero.course=<slug>`), and refuses anything without it.
- **The kit installs into its own folder.** Anything outside `.fz/` (Claude Code's installer, Docker, system
  packages) is offered by `./fz doctor`, marked, and done only after you say yes.

## Outside the kit's control

- A course's practicals run software you install (Docker images, packages, release downloads); their security is
  theirs. Read a community course's `tools/lab` before running it, like any script.
- Ask and Fix use your own Claude Code login and your plan's usage.
