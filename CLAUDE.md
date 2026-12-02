# fromzero

This is the fromzero kit: `/fromzero-guide` writes courses, `./fz serve` shows them as books with Flag, Ask and Fix.

- Courses live in `my-guides/<slug>/` (its own git repository). `samples/` and `community/` ship with the kit: never
  edit them while writing or fixing a course.
- `./fz` is the entry point (`./fz` alone lists the commands): `lint <slug>`, `build <slug>`, `checkpoint`,
  `clean <slug>`, `doctor`.
- Every number and output a page shows comes from a real run, saved in the course's `captures/`.
- Scratch goes in `.fz/scratch/<slug>/`, used inside a subshell; clean it with `./fz clean <slug>`, never `rm -rf`.
- Kit code: `fromzero/` (Python: build, lint, server, fix worker), `theme/` (the book's JS and CSS), `.claude/`
  (skills, agents, hooks). Evals for the skill and its agents: `evals/` (see its README).
