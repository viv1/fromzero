# Commands and layout

[← README](../README.md)

## Commands

```
./fz serve [--port N] [--host H] [--no-build]
./fz build [slug ...]
./fz export [--out DIR] [--repo URL] [--site URL]
./fz flags [list [slug] | set <id> <status> ["resolution"] | counts]
./fz shot <anim.html> <step> <out.png>
./fz lint <slug> [--no-anims] | <slug> --evidence | --file <path> | --dir <folder>
./fz history <slug> [page]  |  diff <slug> [version]  |  save <slug> "message"  |  restore <slug> <version>  |  undo <slug> <version>
./fz checkpoint <slug> "label" [--lint N --evidence N --must N --should N --consider N]
./fz stats [slug]
./fz share <slug> [--check] [--update]
./fz clean [slug ... | --all] [--yes]
./fz test  |  eval [case ...]
./fz install-mdbook
./fz autostart on [--port N] | off | status
./fz config
./fz doctor [--fix]
./fz --version
```

## How it's put together

```
 you, in Claude Code            you, in the browser (http://localhost:8800)
 /fromzero-guide postgres      read · select text → Flag / Ask · "Fix now" → review the diff → Approve · Mark as done
          │                                │
          ▼                                ▼
   my-guides/<slug>/  ◀── approved fixes ── ./fz serve  (builds the books, runs Ask and the fix worker)
   (your own git repo)
```

| Path | What it is |
|---|---|
| `my-guides/<slug>/` | your guides: markdown lessons, animation files, practicals, a checker. Fixes change files here |
| `samples/<slug>/` | the sample guides that come with the kit |
| `community/<slug>/` | guides people shared (`./fz share`), each with a `guide.toml` |
| `.claude/skills/` | the two Claude Code skills (`fromzero-guide`, with its step files in `steps/`, and `fromzero-fix`), the animation engine and the lab templates they use. They're project skills: available only when `claude` runs in this folder |
| `.claude/agents/`, `.claude/settings.json`, `.claude/hooks/` | the agents the writer hands work to (`measurer`, `lab-walker`, `course-reviewer`), and the hooks and permissions that apply in this folder |
| `fromzero/`, `fz` | the build, the local server (FastAPI), the fix worker and the command line |
| `theme/` | the Flag / Ask / Fix / progress code added to every book page |
| `.fz/` | generated and local state, not in git: built books, flags, Ask threads, fix jobs and their logs, and `scratch/<slug>/`, where Claude verifies commands (`./fz clean` lists or deletes leftovers) |
