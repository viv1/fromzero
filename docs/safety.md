# Safety

[← README](../README.md)

- **Local only by default.** The server listens on `127.0.0.1` and has no login.
- **Other websites can't use it.** A page you visit in the same browser could otherwise send requests to
  `localhost:8800`. The server refuses them: on `127.0.0.1` it answers only to the names `localhost` and
  `127.0.0.1` (which stops DNS rebinding), and anything that changes or starts something (Flag, Ask, Fix,
  progress) must come from one of its own pages, as the browser's `Origin` header shows.
- **Ask is read-only.** It can read files under `my-guides/`, `samples/` and `community/` and nothing else, and has no command,
  edit or web tools and none of your account's connectors.
- **Fix is sandboxed and needs your approval.** The worker edits a copy under `.fz/jobs/`; its commands can write
  only there and download only from the hosts in the `allowed_domains` setting (`[fix]` in `my-guides/config.toml`). What gets applied is exactly the
  diff you approved, checked by hash. Before you see a proposal, the guide's checks (`./fz lint`) run on the
  edited copy: a proposal that breaks them goes back to the worker once, and isn't offered if it still does. A
  changed number or explanation needs a new saved run (a capture) or an `evidence.md` line, like the rest of the
  course. Each applied fix is saved as a version (see [See what changed](reading.md#see-what-changed)).
- **Hooks run on your machine.** `.claude/settings.json` has Claude Code run `.claude/hooks/fz-hook.py` when a
  session starts (what's next, and a warning if a personal skill overrides the kit's), after it edits a guide (the
  quick lint), before it stops (the full lint) and when the session ends. It reads your guides and writes only small
  notes in `.fz/hooks/` (which session is editing which guide). Claude Code asks you to trust the folder first.
- **Guides are checked, and easy to correct.** The skill has Claude run the real software, check current
  documentation and say what it could not verify. If something still looks off, use Ask, Flag or Fix on the page.
