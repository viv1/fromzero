# Changelog

What changed in each release of the kit. A release is a tagged commit (`v0.1.0`); the commits between releases
collect under **Unreleased** until the next one. `./fz --version` says which release you have, and how many commits
after it. Courses aren't versioned here: each one has its own "tested with" date and history.

Versions are `MAJOR.MINOR.PATCH`: a patch fixes things, a minor release adds features or changes the course format or
commands (anything that needs you to do something is said in its notes), and 1.0.0 will mark the format as stable.

## Unreleased

## 0.1.0 · first release · 2026-12-02

- `/fromzero-guide`: Claude Code writes a hands-on course on any topic, for your starting point, your goal and your
  machine: lessons with step-through animations, and practicals you build yourself, with a `lab` script that sets
  each one up and checks it. It's written in batches, a fresh session each, and stops after each for your feedback.
  Every output on a page comes from a saved run (`./fz lint` fails a page that quotes anything else), a second
  agent reviews each batch, another does each practical from scratch, and the last batch ends with a whole-course
  review. An optional final check (`final_check`, or `/fromzero-guide review <slug>`) walks every practical once
  more exactly as published; `./fz share` requires it.
- The book (`./fz serve`, on `127.0.0.1` only): read courses and track progress; select a passage to **Ask** about
  it or **Flag** it; **Fix** it from the page, one flag at a time or all together, as a sandboxed proposal you
  review (summary, checks, diff, preview) and approve. Every change is a version: **Changes** in the book, and
  `./fz history`, `diff`, `undo` and `restore`.
- `/fromzero-fix` for many flags or bigger changes; `./fz doctor` (what's missing, and the fix for each, asked
  first); `./fz clean` (the writer's leftovers); `./fz share` (prepare a course for `community/`); `./fz export`
  (the samples and community courses as a static site, e.g. on Cloudflare Pages).
- Three sample courses (Binary Search in Python, Linux Networking in the shell, Redis Persistence in Go) and five
  community courses (Git Internals, Postgres EXPLAIN, LLM inference with llama.cpp, Kafka consumer groups in Java,
  HTTP caching with nginx).
- Runs on macOS and Linux, with your own Claude Code login.
