# Install and keep up to date

[← README](../README.md)

## Requirements

| What | Why | Notes |
|---|---|---|
| macOS or Linux | everything | tested on macOS (Apple silicon) and Linux. Windows is not supported |
| Python 3.9+ | the server and the build | its two packages are installed into `.fz/venv` on first run. A Mac without Apple's developer tools has no usable `python3`: install Python, or [uv](https://docs.astral.sh/uv/), which `./fz` uses to get one |
| git | keeps the versions of your guides (checkpoints, history, undo of a fix); without it, versions won't be saved | on a Mac, from Apple's command line tools (`xcode-select --install`, at the Mac's screen; `./fz doctor` offers it); on Linux, your package manager |
| [mdbook](https://rust-lang.github.io/mdBook/guide/installation.html) | renders the books | `./fz install-mdbook` downloads it into `.fz/bin`, nothing system-wide |
| [Claude Code](https://claude.com/claude-code), logged in | writing guides, Ask, Fix | uses your own plan's usage |
| `bubblewrap` and `socat` (Linux only) | "Fix now" runs commands in a sandbox | `sudo apt install bubblewrap socat` |
| Lab tools (optional) | extra support: practicals that run a server or a Linux VM | Docker (Desktop, OrbStack, Colima, or Podman with the `docker` command) or Lima. Not needed to read, nor for courses that run on this computer (Git, SQLite, a language). `./fz doctor` lists what it finds; when there's no Docker it offers a choice (Docker Desktop, OrbStack or Colima on a Mac; your distribution's Docker, Docker's own Engine or Podman on Linux), and Enter picks none. See [Where the labs run](writing.md#where-the-labs-run) |
| Chrome or Chromium (optional) | lets Claude check animation layouts by screenshot | |

`./fz doctor` checks all of this, shows each problem with the fix it proposes, and asks before every fix.
Nothing changes unless you say yes. Fixes inside this folder (the server's packages, mdbook) default to yes.
Fixes that change your system (the Claude Code installer, the Linux sandbox packages with sudo, Apple's command
line tools) are marked `[changes your system]` and default to no. `./fz doctor --fix` pre-approves only the
in-folder fixes; it still asks about system changes.

It also checks one thing that's easy to miss. If you already have a personal Claude Code skill called
`fromzero-guide` or `fromzero-fix` (in `~/.claude/skills/`), Claude Code runs that one instead of the kit's. Rename or
remove it.

## Start

```bash
git clone https://github.com/viv1/fromzero && cd fromzero
./fz doctor               # shows what's missing + the fix for each, asks before fixing
./fz serve                # builds the books, then serves http://localhost:8800
```

Clone rather than fork. Your guides don't live in this repository (see [Where your guides live](#where-your-guides-live)), so there's nothing of
yours to push here, and **a fork of a public repository is always public**.

Leave `./fz serve` running while you read: Ask and the fix worker are part of it. Nothing else needs to run in the
background, and nothing is installed outside this folder. Optional: `./fz autostart on` starts the server whenever
you log in (a per-user systemd unit on Linux, a launchd agent on macOS; no sudo). `./fz autostart off` removes it.

Open http://localhost:8800 and open *Binary Search: a Quick Intro*. Select some text to see the Flag and Ask buttons.

## Where your guides live

| Folder | What | In git |
|---|---|---|
| `my-guides/` | **your** guides, plus `progress.json` (what you've marked done) | its **own** git repository, created on first run. The kit ignores it |
| `samples/` | the guides that ship with the kit | the kit's repository: `git pull` updates them |
| `community/` | guides other people wrote and shared | the kit's repository: `git pull` brings new ones and updates |

Everything you write or fix ends up in `my-guides/`. If you approve a fix to a sample or a community guide, it is first
copied into `my-guides/`, and your copy replaces the kit's from then on. So `git pull` of the kit never conflicts with your work.
To keep your guides safe and on other machines, push `my-guides/` to a private repository of yours:

```bash
cd my-guides
git add -A && git commit -m "my guides"
git remote add origin <your private repository> && git push -u origin HEAD
```

On another machine, clone the kit, then clone your guides into `my-guides/`. To keep them somewhere else entirely,
set `FZ_GUIDES=/path/to/your/guides` before `./fz serve`.

## Keep the kit up to date

```bash
git pull                  # updates the kit and the samples; my-guides/ is never touched
./fz doctor               # if the requirements changed
```

`./fz --version` says which release you have. [CHANGELOG.md](../CHANGELOG.md) lists what each release changed, and
anything it needs you to do.

## Settings

Every setting is in one file, `my-guides/config.toml`. It's created on the first run, listing every setting with
its default and a line on what it does, commented out; uncomment a line to change it. It sits with your guides, so it
travels with them. `./fz config` shows the settings in effect, and `./fz doctor` reports a typo or a wrong value.

| Section | What's in it |
|---|---|
| `[server]` | port and listen address |
| `[ask]` | the model that answers questions, the one for "think harder", time limit, how many at once |
| `[fix]` | the model that proposes fixes, time limit, how long finished jobs are kept, minimum free disk, the hosts a fix may download from |
| `[write]` | while a course is written: how many lessons per batch (where it stops for you), whether the second reader checks each batch (on by default), its model, and how long a lesson, the first lesson, a practical and a paragraph may be (in words) |
| `[tools]` | where Chrome is, if it isn't found |
| `[learner]` | your answers for writing courses: language (default Python), OS, memory, Docker, where labs run, your machines, what you know |

Every setting, with its default and what it does: [docs/settings.md](settings.md).

The one exception is where `my-guides/` itself is: `FZ_GUIDES=/path` (an environment variable, since the file lives
there).

## Read from another device

The server listens only on `127.0.0.1` (it has no login). To read on a laptop or tablet next to the machine running
it, use an ssh tunnel from that device:

```bash
ssh -N -L 8800:localhost:8800 <you>@<machine running ./fz serve>
```

and open `http://localhost:8800` there. `./fz serve --host 0.0.0.0` also works, but then anyone on your network can
use Ask and Fix with your account.
