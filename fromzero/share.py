"""./fz share <slug>: get a guide of yours ready to contribute to community/, by pull request.

Checks (all must pass):
  - guide.toml says who wrote it (and their GitHub username: filled in from `gh` when you're logged in), CC-BY-4.0,
    what it was tested with and when
  - it was written with evidence: plan.md, captures/, and ./fz lint is clean
  - a checkpoint with the reviewer's findings was recorded (./fz checkpoint)
  - at most MAX_MB, and nothing personal: home paths, this machine's name, e-mail addresses, LAN addresses, keys
Warns (doesn't fail) when guide.toml's machine, the machine it was written and tested on, is empty.
Then copies it to community/<slug>/ (without plan.md's Progress section: the writer's working notes and your feedback)
and prints the git commands for the pull request. It never commits or pushes.
"""
import getpass
import subprocess
import re
import shutil
import socket
import sys
import time

from . import build

MAX_MB = 10
LICENCE = "CC-BY-4.0"
SKIP = shutil.ignore_patterns(".git", "node_modules", ".venv", "__pycache__", "*.pyc", ".state", "dist", "*.log", ".DS_Store")
TEXT = {".md", ".txt", ".html", ".js", ".css", ".py", ".toml", ".json", ".yml", ".yaml", ".sh", ".sql", ".conf", ""}
OK_MARK = "share-ok"                                 # on a line: a deliberate example, not personal data

TEMPLATE = '''# About this guide: shown on the start page and under the front page's title.
author = "{author}"              # your name, as you'd like to be credited
github = "{github}"              # your GitHub username: the account that opens the pull request (the checks compare them)
language = ""                    # what the practicals are written in, e.g. "Python", "Go", "SQL", "shell"
licence = "CC-BY-4.0"            # community guides are CC BY 4.0 (see LICENSE-content)
tested = []                      # what its commands ran on, e.g. ["PostgreSQL 18.1", "Docker 27.3", "macOS 15"]
machine = ""                     # the machine it was written and tested on: OS, hardware, anything that changes
                                 # the numbers (Docker/VM CPUs and memory); never a hostname, username or IP, e.g.
                                 # "macOS 14.1, Apple M3 Pro; Docker Desktop 4.27.2 (Engine 25.0.3), 11 CPUs and 8 GB for the Docker VM"
date = "{date}"                  # when they were last run (./fz checkpoint sets it)
'''


def gh_login():
    """The GitHub username `gh` is logged in as, or ''."""
    if not shutil.which("gh"):
        return ""
    try:
        r = subprocess.run(["gh", "api", "user", "--jq", ".login"], capture_output=True, text=True, timeout=20)
        return r.stdout.strip() if r.returncode == 0 and build.GITHUB_USER.match(r.stdout.strip()) else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def set_field(g, key, value):
    """Set one string field in guide.toml, keeping the rest of the file as it is."""
    f = g / "guide.toml"
    text = f.read_text()
    line = f'{key} = "{value}"'
    if re.search(rf"^{key}\s*=", text, re.M):
        text = re.sub(rf'^{key}\s*=\s*"[^"\n]*"', line, text, count=1, flags=re.M)
    else:
        text = re.sub(r"^(author\s*=.*)$", lambda m: m.group(1) + "\n" + line, text, count=1, flags=re.M) \
            if re.search(r"^author\s*=", text, re.M) else line + "\n" + text
    f.write_text(text)


def without_progress(plan):
    """plan.md without its ## Progress section (the writer's working notes and the author's feedback)."""
    return re.sub(r"\n## Progress\n.*?(?=\n## |\Z)", "\n", plan, flags=re.S).rstrip() + "\n"


def set_date(g):
    """./fz checkpoint: the guide's commands were just run, so guide.toml's date is today."""
    f = g / "guide.toml"
    if not f.is_file():
        return
    today = time.strftime("%Y-%m-%d")
    t = f.read_text()
    t2, n = re.subn(r'(?m)^date\s*=\s*"[^"]*"', f'date = "{today}"', t)
    f.write_text(t2 if n else t.rstrip("\n") + f'\ndate = "{today}"\n')


def personal_patterns():
    user, host = getpass.getuser(), socket.gethostname().split(".")[0]
    pats = [
        (r"/(?:home|Users)/(?!user\b|you\b|me\b|<)[\w.-]+", "a home folder path (write ~ or $HOME instead)"),
        (r"[\w.+-]+@(?!example\.(?:com|org)\b|localhost\b|users\.noreply\.github\.com\b)[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b", "an e-mail address"),
        (r"\b192\.168\.\d{1,3}\.\d{1,3}\b", "an address on your home network"),
        (r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\bAKIA[0-9A-Z]{16}\b|\bgh[pous]_[A-Za-z0-9]{30,}|\bsk-[A-Za-z0-9_-]{20,}",
         "what looks like a key or token"),
    ]
    if len(host) >= 4 and host.lower() not in ("localhost", "ubuntu", "debian", "raspberrypi"):
        pats.append((rf"\b{re.escape(host)}\b", f"this machine's name ({host})"))
    if len(user) >= 4 and user.lower() not in ("user", "root", "admin", "ubuntu"):
        pats.append((rf"\b{re.escape(user)}\b", f"your username ({user})"))
    return [(re.compile(p, re.I if "machine" in w or "username" in w else 0), w) for p, w in pats]


def scan(g):
    pats, out = personal_patterns(), []
    for f in sorted(g.rglob("*")):
        if not f.is_file() or ".git" in f.parts or f.suffix.lower() not in TEXT:
            continue
        try:
            lines = f.read_text(errors="replace").splitlines()
        except OSError:
            continue
        for n, line in enumerate(lines, 1):
            if OK_MARK in line or (f.name == "guide.toml" and re.match(r"\s*(author|github)\s*=", line)):
                continue                               # the credit is meant to be public
            for p, what in pats:
                m = p.search(line)
                if m:
                    out.append(f"{f.relative_to(g)}:{n}: {what}: {m.group(0)[:60]}")
    return out


def size_mb(g):
    return sum(f.stat().st_size for f in g.rglob("*") if f.is_file() and ".git" not in f.parts) / 2**20


def check(slug):
    """(problems, notes) for sharing my-guides/<slug>."""
    from . import lint
    from .cli import read_stats
    g = build.MINE / slug
    probs, notes = [], []
    meta = build.read_meta(g)
    if not (g / "guide.toml").is_file():
        (g / "guide.toml").write_text(TEMPLATE.format(author="", github=gh_login(), date=time.strftime("%Y-%m-%d")))
        probs.append("guide.toml: created it for you; fill in author and tested, then run ./fz share again")
    else:
        if not str(meta.get("author", "")).strip():
            probs.append('guide.toml: author is empty (your name or GitHub handle, as you want to be credited)')
        gh = str(meta.get("github") or "").strip().lstrip("@")
        if not gh and gh_login():
            set_field(g, "github", gh_login())
            notes.append(f'guide.toml: github = "{gh_login()}" (from your GitHub login, `gh`): the account that should '
                         "open the pull request")
        elif not gh:
            probs.append('guide.toml: github is empty: your GitHub username, the account that will open the pull '
                         "request (the repository's checks compare the two), so the guide is credited to you")
        elif not build.GITHUB_USER.match(gh):
            probs.append(f'guide.toml: github = "{gh}" isn\'t a GitHub username (letters, digits and single hyphens)')
        if not str(meta.get("language") or "").strip():
            notes.append('warning: guide.toml: language is empty; say what the practicals are written in ("Python", '
                         '"shell"), so the card shows it')
        if meta.get("licence") != LICENCE:
            probs.append(f'guide.toml: licence = "{LICENCE}" (community guides are CC BY 4.0, see LICENSE-content)')
        if not meta.get("tested"):
            probs.append('guide.toml: tested is empty (what its commands ran on, e.g. ["PostgreSQL 18.1", "Docker 27.3"])')
        if not str(meta.get("machine", "")).strip():
            notes.append('warning: guide.toml: machine is empty; say which machine it was written and tested on (OS, hardware, '
                         'Docker/VM sizes; no hostname or username), so readers know where its numbers came from')
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", meta.get("date", "")):
            probs.append('guide.toml: date should be YYYY-MM-DD (when its commands were last run)')
    if not (g / "plan.md").is_file() or not any((g / "captures").glob("*")):
        probs.append("no plan.md or captures/: community guides are written with /fromzero-guide, so every output on "
                     "a page comes from a saved run")
    lw = []
    lp = lint.check_guide(slug, warns=lw)
    lp += [w for w in lw if "animations not rendered" in w[2]]    # sharing needs them rendered: in your own terminal
    if lp:
        probs.append(f"./fz lint {slug}: {len(lp)} problem(s); it must be clean:\n" + lint.fmt(lp[:15])
                     + (f"\n  ... {len(lp) - 15} more" if len(lp) > 15 else ""))
    rows = [r for r in read_stats() if r["slug"] == slug]
    if not rows:
        probs.append("no checkpoint recorded (./fz checkpoint): community guides go through the reviewer at every batch")
    elif not any("must" in r for r in rows):
        probs.append("the checkpoints record no reviewer findings: run the reviewer on the course (it's off in "
                     "[write] or was skipped), fix what it finds, then ./fz checkpoint with --must/--should/--consider")
    if rows and not any("final check" in (r.get("label") or "") for r in rows):
        probs.append("no final check recorded: a course others will use is walked once more exactly as published "
                     f"first. Run /fromzero-guide review {slug} in Claude Code, then ./fz share again")
    mb = size_mb(g)
    if mb > MAX_MB:
        probs.append(f"{mb:.1f} MB: a community guide is at most {MAX_MB} MB (big captures or images?)")
    found = scan(g)
    if found:
        probs.append("personal details (remove them, or add share-ok to a line that is a deliberate example):\n"
                     + "\n".join("  " + x for x in found[:25]) + (f"\n  ... {len(found) - 25} more" if len(found) > 25 else ""))
    if (build.SAMPLES / slug).is_dir():
        probs.append(f"samples/ already has a guide called {slug}: rename yours (a new folder name in my-guides/)")
    notes.append(f"{mb:.1f} MB, {len(rows)} checkpoint(s) recorded")
    return probs, notes


def main(args):
    slugs = [a for a in args if not a.startswith("--")]
    if len(slugs) != 1 or not build.VALID_SLUG.match(slugs[0]):
        sys.exit("usage: ./fz share <slug> [--check] [--update]")
    slug = slugs[0]
    g = build.MINE / slug
    if not g.is_dir():
        sys.exit(f"no my-guides/{slug}: only your own guides can be shared")
    dest = build.COMMUNITY / slug
    if dest.exists() and "--update" not in args and "--check" not in args:
        sys.exit(f"community/{slug} exists: ./fz share {slug} --update replaces it (when it's your guide, updated)")
    probs, notes = check(slug)
    for n in notes:
        print(n)
    if probs:
        print(f"\n{slug} isn't ready to share:\n\n" + "\n\n".join("- " + p for p in probs))
        sys.exit(1)
    print(f"{slug}: ready to share.")
    if "--check" in args:
        return
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(g, dest, symlinks=False, ignore=SKIP)
    if (dest / "plan.md").is_file():
        (dest / "plan.md").write_text(without_progress((dest / "plan.md").read_text()))
    title = build.page_title(g / "README.md", slug)
    print(f"""
copied to community/{slug}/. Next, in {build.ROOT} (your fork of the kit):

  git checkout -b guide/{slug}
  git add community/{slug}
  git commit -m "community: {title}"
  git push -u origin guide/{slug}

then open a pull request on GitHub and fill in its checklist. The maintainer reviews it before it's merged.
Your own copy in my-guides/{slug} stays yours, with its Progress (and hides the community copy on your start page).""")
