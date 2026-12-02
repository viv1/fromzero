"""Build one mdbook per guide, plus a landing page, into .fz/site/.

Guides live in two places: my-guides/ (yours: its own git repository, ignored by this one, so `git pull` of the kit
never touches it; FZ_GUIDES=/path moves it; its config.toml holds every setting, see config.py) and samples/ (the guides that ship with the kit). A guide is a directory
<slug>/ with a README.md and chapters/NN-name/concepts.md. Everything generated lives under .fz/ (not in git).
"""
import html
import json
import os
import re
import shutil
import subprocess
from contextlib import contextmanager
from pathlib import Path

from .config import ROOT, MINE
from . import config
SAMPLES = ROOT / "samples"
COMMUNITY = ROOT / "community"           # guides users contributed (pull requests to the kit)
KIT = (SAMPLES, COMMUNITY)               # guides that come with the kit: git pull updates them, a fix copies them to my-guides/
ROOTS = (MINE, SAMPLES, COMMUNITY)       # a slug in my-guides/ hides the kit's guide with the same slug
THEME = ROOT / "theme"
STATE = ROOT / ".fz"
BOOKS = STATE / "books"          # generated mdbook projects (book.toml, SUMMARY.md, links to the guide)
SITE = STATE / "site"            # what the server serves: index.html + one directory per guide
SCRATCH = STATE / "scratch"      # the writer's and its agents' scratch folders, one per course (never a guide)

CHAPTER_FILES = [("concepts.md", "Concepts"), ("explore.md", "Explore"), ("decision-framework.md", "Decision framework")]
SECTIONS = [("Practicals", "labs", "lab-*"), ("Exercises", "exercises", "*.md"), ("Appendices", "appendices", "*.md")]
LINKED = ["chapters", "labs", "tools", "exercises", "appendices"]      # copied into the book as they are

BOOK_TOML = '''[book]
title = "{title}"
language = "en"
src = "src"

[output.html]
default-theme = "light"
preferred-dark-theme = "navy"
additional-css = ["theme/book.css", "theme/reader.css"]
additional-js = ["theme/reader.js"]
no-section-label = true

[output.html.fold]
enable = true
level = 1

[output.html.playground]
runnable = false

[output.html.search]
enable = true
limit-results = 30
use-boolean-and = true
boost-title = 2
expand = true
heading-split-level = 3
'''


@contextmanager
def locked(name):
    """A lock shared by every process of this kit (the server, ./fz in each Claude session, the hooks)."""
    import fcntl
    (STATE / "locks").mkdir(parents=True, exist_ok=True)
    with open(STATE / "locks" / name, "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


OLD_NAMES = (("/from-zero-guide", "/fromzero-guide"), ("/from-zero-fix", "/fromzero-fix"), ("/guide-fix", "/fromzero-fix"))


def current_names(text):
    """Text written before the skills were renamed (/from-zero-guide, /guide-fix), with today's names."""
    for old, new in OLD_NAMES:
        text = text.replace(old, new)
    return text


def next_steps():
    """[(slug, next)] for each course in my-guides/ whose plan.md Progress has a next: other than none."""
    out = []
    for plan in sorted(MINE.glob("*/plan.md")) if MINE.is_dir() else []:
        try:
            text = plan.read_text(encoding="utf-8")
        except OSError:
            continue
        progress = text.split("## Progress", 1)[1] if "## Progress" in text else ""
        for line in progress.splitlines():
            line = line.strip()
            if line.startswith("- next:"):
                nxt = current_names(line[len("- next:"):].strip())   # a plan written before the rename
                if nxt and not nxt.lower().startswith("none"):
                    out.append((plan.parent.name, nxt))
                break
    return out


def scratch_dirs():
    """[(name, bytes)] for each folder in .fz/scratch/ (symlinks are counted, never followed)."""
    out = []
    for d in sorted(SCRATCH.iterdir()) if SCRATCH.is_dir() else []:
        size = 0
        if d.is_dir() and not d.is_symlink():
            for top, dirs, files in os.walk(d, onerror=lambda e: None):
                for f in files:
                    try:
                        size += os.lstat(os.path.join(top, f)).st_size
                    except OSError:
                        pass
        out.append((d.name, size))
    return out


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


def write_atomic(path, text):
    """Replace a file in one step, so a reader (or another process) never sees half of it."""
    path = Path(path)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text)
    tmp.replace(path)


def mdbook_bin():
    local = STATE / "bin" / "mdbook"                     # ./fz install-mdbook
    if local.is_file():
        return str(local)
    found = shutil.which("mdbook")
    if found:
        return found
    for p in (Path.home() / ".cargo/bin/mdbook", Path.home() / ".local/bin/mdbook"):
        if p.is_file():
            return str(p)
    return None


def slug_title(slug):
    m = re.match(r"^(?:lab-)?(\d+)[-_](.+)$", slug)
    if m:
        return f"{int(m.group(1))} · {m.group(2).replace('-', ' ').replace('_', ' ').capitalize()}"
    return slug.replace("-", " ").replace("_", " ").capitalize()


def page_title(md, fallback):
    """The page's own first heading, so the sidebar says what the page says."""
    try:
        for line in md.read_text(errors="replace").splitlines()[:15]:
            if line.startswith("# "):
                return re.sub(r"[\[\]]", "", line[2:].strip())
    except OSError:
        pass
    return fallback


VALID_SLUG = re.compile(r"^[a-z0-9-]+$")         # a guide's folder name
VALID_ID = re.compile(r"^[a-f0-9]{12}$")          # a flag's id


def source_rel(page, anim=None):
    """Book page (e.g. chapters/02-x/concepts.html, labs/lab-01-x/index.html) -> its source file, relative to the
    guide's folder. An animation flag points at the animation file next to the page."""
    page = page or "index.html"
    d, name = os.path.split(page)
    if anim:
        return os.path.join(d, anim)
    return os.path.join(d, "README.md" if name == "index.html" else name[:-5] + ".md" if name.endswith(".html") else name)


def guide_dir(slug):
    """Where a guide's source lives (my-guides/ first, then samples/, community/), or my-guides/<slug> for a new one."""
    for r in ROOTS:
        if (r / slug).is_dir():
            return r / slug
    return MINE / slug


def real_git():
    """git, unless it's the macOS stub that only opens Apple's installer dialog."""
    g = shutil.which("git")
    if g == "/usr/bin/git" and os.uname().sysname == "Darwin" and \
            subprocess.run(["xcode-select", "-p"], capture_output=True).returncode != 0:
        return None
    return g


MINE_README = """# My guides

Your own guides: `/fromzero-guide <topic>` writes each one into a folder here, and fixes from the book change
files here. This folder is its own git repository (the fromzero kit ignores it), so you can commit your guides and
push them to a private repository of yours:

    git add -A && git commit -m "my guides"
    git remote add origin <your private repository> && git push -u origin HEAD

`progress.json` is what you've marked done in the book; commit it too if you want it on your other machines.
"""


MINE_IGNORE = "# what running a course's scripts leaves behind: never part of a version\n__pycache__/\n*.pyc\n.DS_Store\n"


def ensure_mine():
    """Create my-guides/ (with its own git repository, when git is available) and its config.toml the first time."""
    if MINE.is_dir():
        if not config.FILE.exists():
            config.FILE.write_text(config.template())
        if not (MINE / ".gitignore").exists():               # my-guides/ made by an older kit
            (MINE / ".gitignore").write_text(MINE_IGNORE)
        if not (MINE / ".git").exists():                     # made before git was installed: start versions now
            git = real_git()
            if git:
                subprocess.run([git, "init", "-q"], cwd=MINE)
        readme = MINE / "README.md"                          # the kit wrote it: keep its command names current
        try:
            text = readme.read_text()
            if current_names(text) != text:
                write_atomic(readme, current_names(text))
        except OSError:
            pass
        return
    MINE.mkdir(parents=True)
    config.FILE.write_text(config.template())
    (MINE / "README.md").write_text(MINE_README)
    (MINE / ".gitignore").write_text(MINE_IGNORE)
    git = real_git()
    if git:
        subprocess.run([git, "init", "-q"], cwd=MINE)


def discover(roots=ROOTS):
    guides, seen = [], set()
    dirs = [d for r in roots if r.is_dir() for d in sorted(r.iterdir())]
    for d in dirs:
        ch = d / "chapters"
        if not VALID_SLUG.match(d.name) or not ch.is_dir() or d.name in seen:
            continue
        n = sum(1 for c in ch.iterdir() if (c / "concepts.md").is_file())
        if not n:
            continue
        labs = d / "labs"
        seen.add(d.name)
        guides.append({
            "slug": d.name, "path": d, "title": page_title(d / "README.md", slug_title(d.name)), "lessons": n,
            "practicals": sum(1 for x in labs.iterdir() if (x / "README.md").is_file()) if labs.is_dir() else 0,
            "sample": d.parent in KIT,                    # the kit's (a sample or a community guide), not yours
            "kind": "mine" if d.parent == MINE else "sample" if d.parent == SAMPLES else "community",
            "meta": read_meta(d),
        })
    return guides


META_FIELDS = ("author", "github", "language", "licence", "tested", "machine", "date", "shape", "starting_point")
GITHUB_USER = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$")    # GitHub's rule for usernames


def credit(meta):
    """'Jane Doe (@jane)', '@jane' or 'Jane Doe': who wrote it, with their GitHub username when guide.toml has one."""
    who, gh = str(meta.get("author") or "").strip(), str(meta.get("github") or "").strip().lstrip("@")
    gh = gh if GITHUB_USER.match(gh) else ""
    if gh and who and who.lower() not in (gh.lower(), "@" + gh.lower()):
        return f"{who} (@{gh})"
    return f"@{gh}" if gh else who


def read_meta(d):
    """guide.toml: who wrote the guide, its licence, what it was tested with and when (shown on the start page and
    its front page). {} when there is none or it can't be read."""
    f = d / "guide.toml"
    if not f.is_file():
        return {}
    try:
        from .config import tomllib
        m = tomllib.loads(f.read_text()) if tomllib else {}
    except Exception:
        return {}
    out = {k: m[k] for k in META_FIELDS if k in m}
    if isinstance(out.get("tested"), str):
        out["tested"] = [out["tested"]]
    if "date" in out:
        out["date"] = str(out["date"])
    plan = d / "plan.md"                                # courses written before guide.toml had them: the plan's lines
    if plan.is_file() and not ("shape" in out and "starting_point" in out):
        for key, label in (("shape", "shape"), ("starting_point", "starting point")):
            m = re.search(rf"^{label}:\s*(.+)$", plan.read_text(errors="replace"), re.M | re.I)
            if m and key not in out:
                out[key] = m.group(1).strip()
    return out


def reading_minutes(guide):
    """The lessons' reading time, as the book shows it under each lesson's title (reader.js renderReadTime): main
    text at 200 words a minute, plus 0.3 min per code block and 1.5 per animation; Go deeper not counted."""
    from . import lint
    total = 0
    for p in sorted((guide["path"] / "chapters").glob("*/concepts.md")):
        words, _ = lint.main_words(p)
        lines = p.read_text(errors="replace").splitlines()
        code = len(lint.blocks(lines)[0])
        anims = sum(l.count('class="stage"') for l in lines)
        total += max(2, round(words / 200 + code * 0.3 + anims * 1.5))
    return total


def platform_name(machine):
    """'macOS', 'Linux (Raspberry Pi)', 'Windows', 'WSL' or 'Linux' from guide.toml's machine line, for the guides page card;
    the first part of the line when it names none of these; '' when there's no line."""
    m = str(machine or "").strip()
    low = m.lower()
    for key, name in (("raspberry pi", "Linux (Raspberry Pi)"), ("wsl", "WSL"), ("windows", "Windows"), ("macos", "macOS"),
                      ("mac os", "macOS"), ("linux", "Linux"), ("debian", "Linux"), ("ubuntu", "Linux"),
                      ("fedora", "Linux")):
        if key in low:
            return name
    return m.split(",")[0].split(";")[0].strip()


def where_tested(meta):
    """'tested 2026-11-26 on macOS 14.1, Apple M3 Pro · with Redis 8.10.3, Go 1.26.11': the date, the machine and
    the versions in one phrase (each part only when guide.toml has it), or ''."""
    machine = str(meta.get("machine") or "").strip()
    t = ", ".join(map(str, meta.get("tested") or []))
    if not (machine or t):
        return ""
    s = "tested" + (f" {meta['date']}" if meta.get("date") else "") + (f" on {machine}" if machine else "")
    return s + (f" · with {t}" if t else "")


def tested_line(meta):
    """'Tested 2026-11-24 on macOS 15, Apple M3 · with PostgreSQL 18.1, Docker 27.3 · by Jane · CC BY 4.0', or ''."""
    bits = []
    w = where_tested(meta)
    if w:
        bits.append(w[0].upper() + w[1:])
    if credit(meta):
        bits.append("by " + credit(meta))
    if meta.get("licence"):
        bits.append(str(meta["licence"]).replace("CC-BY-4.0", "CC BY 4.0"))
    return " · ".join(bits)


def tracked_pages(guide):
    """The pages that count for progress: every lesson and every practical, as book paths."""
    root = guide["path"]
    pages = [f"chapters/{c.name}/concepts.html" for c in sorted((root / "chapters").iterdir()) if (c / "concepts.md").is_file()]
    labs = root / "labs"
    pages += [f"labs/{x.name}/index.html" for x in sorted(labs.glob("lab-*")) if (x / "README.md").is_file()] if labs.is_dir() else []
    return pages


def summary(guide):
    root = guide["path"]
    lines = ["# Summary", "", f"[{guide['title']}](README.md)", "", "# Lessons", ""]
    for ch in sorted((root / "chapters").iterdir()):
        present = [(f, t) for f, t in CHAPTER_FILES if (ch / f).is_file()]
        if not ch.is_dir() or not present:
            continue
        first = present[0][0]
        lines.append(f"- [{page_title(ch / first, slug_title(ch.name))}](chapters/{ch.name}/{first})")
        for f, t in present[1:]:
            lines.append(f"  - [{t}](chapters/{ch.name}/{f})")
        for extra in sorted(ch.glob("*.md")):
            if extra.name not in {f for f, _ in CHAPTER_FILES}:
                lines.append(f"  - [{page_title(extra, slug_title(extra.stem))}](chapters/{ch.name}/{extra.name})")
    lines.append("")
    for section, dirname, pattern in SECTIONS:
        d = root / dirname
        entries = []
        for f in sorted(d.glob(pattern)) if d.is_dir() else []:
            if (f / "README.md").is_file():
                entries.append((page_title(f / "README.md", slug_title(f.name)), f"{dirname}/{f.name}/README.md"))
            elif f.is_file() and f.suffix == ".md":
                entries.append((page_title(f, slug_title(f.stem)), f"{dirname}/{f.name}"))
        if entries:
            lines += [f"# {section}", ""] + [f"- [{t}]({p})" for t, p in entries] + [""]
    return "\n".join(lines) + "\n"


def build_preview(guide, src, key):
    """Build a copy of a guide (src: its folder, e.g. with a proposed fix applied) as a separate book at
    /_preview/<key>/, with a banner instead of the reader's buttons. Returns (ok, message)."""
    g = dict(guide, path=src)
    out = SITE / "_preview" / key
    shutil.rmtree(out, ignore_errors=True)
    book = BOOKS / "_preview" / key
    shutil.rmtree(book, ignore_errors=True)
    (book / "theme").mkdir(parents=True)
    try:
        return _build_one(g, book=book, out=out, js="preview.js")
    finally:
        shutil.rmtree(book, ignore_errors=True)


def build_one(guide):
    """Build one guide. Returns (ok, message). Two builds of the same guide wait for each other."""
    with locked(f"build-{guide['slug']}"):
        return _build_one(guide)


def _build_one(guide, book=None, out=None, js="reader.js", js_text=None):
    """book: mdbook's working folder; out: where the site goes; js: the script the pages load (the reader's
    buttons; a preview gets a banner instead); js_text: that script's text instead (an export's reader)."""
    mdbook = mdbook_bin()
    if not mdbook:
        return False, "mdbook is not installed: run ./fz install-mdbook"
    slug = guide["slug"]
    book = book or BOOKS / slug
    out = out or SITE / slug
    src = book / "src"
    shutil.rmtree(src, ignore_errors=True)
    (book / "theme").mkdir(parents=True, exist_ok=True)
    src.mkdir(parents=True)
    (book / "book.toml").write_text(BOOK_TOML.format(title=guide["title"].replace('"', '\\"')))
    readme = guide["path"] / "README.md"
    front = readme.read_text() if readme.is_file() else f"# {guide['title']}\n"
    line = tested_line(guide.get("meta") or {})
    if line:                                           # under the front page's title: what it was tested with, and when
        text = html.escape(line)
        gh = str((guide.get("meta") or {}).get("github") or "").strip().lstrip("@")
        if GITHUB_USER.match(gh):                      # the author's GitHub profile, linked
            text = text.replace(f"@{gh}", f'<a href="https://github.com/{gh}">@{gh}</a>', 1)
        note = f'\n<p class="fz-tested">{text}</p>\n'
        m = re.search(r"^# .*$", front, re.M)
        front = front[:m.end()] + "\n" + note + front[m.end():] if m else note + front
    (src / "README.md").write_text(front)
    for sub in LINKED:
        if (guide["path"] / sub).is_dir():
            (src / sub).symlink_to(guide["path"] / sub)
    (src / "SUMMARY.md").write_text(summary(guide))
    for asset in ("book.css", "reader.css", "favicon.svg", "favicon.png"):   # mdbook uses theme/favicon.* as the tab icon
        shutil.copy2(THEME / asset, book / "theme" / asset)
    if js_text is None:
        shutil.copy2(THEME / js, book / "theme" / "reader.js")
    else:
        (book / "theme" / "reader.js").write_text(js_text)
    r = subprocess.run([mdbook, "build", "-d", str(out)], cwd=book, capture_output=True, text=True)
    if r.returncode != 0:
        return False, (r.stderr or r.stdout)[-1500:]
    pages = tracked_pages(guide)                       # for progress and the front page's Start / Continue buttons
    titles = {p: page_title(guide["path"] / source_rel(p), p) for p in pages}
    write_atomic(out / "progress-pages.json", json.dumps({"pages": pages, "titles": titles}))
    return True, f"{sum('WARN' in l for l in r.stderr.splitlines())} warnings"


LANDING = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Guides · fromzero</title><meta name="color-scheme" content="light dark">
<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="icon" href="/favicon.png" type="image/png">
<script>/* the books' own theme choice (mdbook-theme): one of mdbook's five, or nothing stored for Auto */
(function () { var t = null; try { t = localStorage.getItem("mdbook-theme"); } catch (e) {}
  if (t && t.charAt(0) === '"') t = t.slice(1, -1);
  if (["light", "rust", "coal", "navy", "ayu"].indexOf(t) >= 0) document.documentElement.setAttribute("data-theme", t); })();</script>
<style>
  /* the books' themes (book.css styles light and navy; rust, coal and ayu are mdbook's own colours) */
  :root, :root[data-theme="light"] { --bg: #fbfaf7; --fg: #23262b; --dim: #6b7079; --faint: #9a9ea5; --card: #ffffff;
          --line: #e4e0d8; --bar: rgba(251, 250, 247, .86); --accent: #2156c4; --accent-soft: #e8eefb; --done: #2f9e5b;
          --chip: #f3f1ec; --code: #f4f2ec; --shadow: 0 10px 30px rgba(35, 38, 43, .08); }
  @media (prefers-color-scheme: dark) { :root:not([data-theme]) { --bg: #15171b; --fg: #d8dbe0; --dim: #8a9099; --faint: #646a73; --card: #1b1e23; --line: #2a2e35;
          --bar: rgba(21, 23, 27, .86); --accent: #8db4ff; --accent-soft: #1f2a3d; --done: #4cc38a;
          --chip: #22262c; --code: #1f2329; --shadow: 0 10px 30px rgba(0, 0, 0, .35); } }
  :root[data-theme="navy"] { --bg: #15171b; --fg: #d8dbe0; --dim: #8a9099; --faint: #646a73; --card: #1b1e23; --line: #2a2e35;
          --bar: rgba(21, 23, 27, .86); --accent: #8db4ff; --accent-soft: #1f2a3d; --done: #4cc38a;
          --chip: #22262c; --code: #1f2329; --shadow: 0 10px 30px rgba(0, 0, 0, .35); }
  :root[data-theme="rust"] { --bg: #e1e1db; --fg: #262625; --dim: #5d5b57; --faint: #86837c; --card: #efefea; --line: #c8c4ba;
          --bar: rgba(225, 225, 219, .88); --accent: #2b79a2; --accent-soft: #d3e2ea; --done: #2f8a4f;
          --chip: #d6d5ce; --code: #d8d7cf; --shadow: 0 10px 30px rgba(38, 38, 37, .12); }
  :root[data-theme="coal"] { --bg: #131617; --fg: #98a3ad; --dim: #7b858e; --faint: #5b636a; --card: #1b1e20; --line: #2a2e31;
          --bar: rgba(19, 22, 23, .88); --accent: #4a9cc8; --accent-soft: #1c2a33; --done: #4cc38a;
          --chip: #222629; --code: #1d2023; --shadow: 0 10px 30px rgba(0, 0, 0, .4); }
  :root[data-theme="ayu"] { --bg: #0f1419; --fg: #c5c5c5; --dim: #8a9199; --faint: #5c6773; --card: #151b22; --line: #232b34;
          --bar: rgba(15, 20, 25, .88); --accent: #39bae6; --accent-soft: #12293a; --done: #7fd962;
          --chip: #1a2129; --code: #1a2129; --shadow: 0 10px 30px rgba(0, 0, 0, .4); }
  * { box-sizing: border-box; }
  html { scroll-padding-top: 72px; }
  body { margin: 0; min-height: 100vh; background: var(--bg); color: var(--fg);
         font: 16px/1.6 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Ubuntu, sans-serif;
         -webkit-font-smoothing: antialiased; }
  a { color: var(--accent); }
  code { font: 0.88em/1.4 "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace; background: var(--code);
         border: 1px solid var(--line); padding: 1px 6px; border-radius: 5px; white-space: nowrap; }
  /* top bar */
  .top { position: sticky; top: 0; z-index: 10; background: var(--bar); backdrop-filter: saturate(1.4) blur(10px);
         -webkit-backdrop-filter: saturate(1.4) blur(10px); border-bottom: 1px solid var(--line); }
  .top-in { max-width: 1040px; margin: 0 auto; padding: 0 16px; height: 56px; display: flex; align-items: center; gap: 18px; }
  .brand { display: flex; align-items: center; gap: 9px; color: var(--fg); text-decoration: none; font-weight: 650;
           letter-spacing: -0.01em; white-space: nowrap; }
  .brand i { width: 22px; height: 22px; border-radius: 6px; background: var(--accent); display: grid; place-items: center;
             color: var(--bg); font: 700 12px/1 ui-monospace, Menlo, monospace; font-style: normal; }
  .nav { display: flex; gap: 2px; overflow-x: auto; scrollbar-width: none; min-width: 0; }
  .nav::-webkit-scrollbar { display: none; }
  .nav a { color: var(--dim); text-decoration: none; font-size: 14px; padding: 6px 10px; border-radius: 8px; white-space: nowrap; }
  .nav a:hover { background: var(--chip); color: var(--fg); }
  .nav a span { color: var(--faint); margin-left: 4px; font-variant-numeric: tabular-nums; }
  .tools { margin-left: auto; display: flex; align-items: center; gap: 8px; }
  .themes { position: relative; }
  .tbtn { all: unset; cursor: pointer; width: 34px; height: 34px; display: grid; place-items: center; border-radius: 8px;
          color: var(--dim); }
  .tbtn:hover, .tbtn[aria-expanded="true"] { color: var(--fg); background: var(--chip); }
  .tlist { position: absolute; right: 0; top: 40px; margin: 0; padding: 6px; list-style: none; min-width: 148px;
           background: var(--card); border: 1px solid var(--line); border-radius: 10px; box-shadow: var(--shadow); }
  .tlist button { all: unset; box-sizing: border-box; cursor: pointer; display: flex; justify-content: space-between;
                  width: 100%; padding: 6px 10px; border-radius: 6px; font-size: 14px; color: var(--fg); }
  .tlist button:hover, .tlist button:focus-visible { background: var(--chip); }
  .tlist button[aria-checked="true"]::after { content: "✓"; color: var(--accent); }
  .tbtn:focus-visible, .gh:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .gh { color: var(--dim); display: grid; place-items: center; width: 32px; height: 32px; border-radius: 8px; }
  .gh:hover { color: var(--fg); background: var(--chip); }
  /* page */
  .wrap { max-width: 1040px; margin: 0 auto; padding: 44px 16px 72px; }
  h1 { font-size: 34px; line-height: 1.15; font-weight: 650; letter-spacing: -0.025em; margin: 0 0 10px; }
  .sub { color: var(--dim); margin: 0; max-width: 680px; font-size: 16.5px; }
  section { margin-top: 48px; }
  .head { display: flex; align-items: baseline; gap: 10px; margin: 0 0 6px; }
  h2 { font-size: 21px; line-height: 1.3; font-weight: 640; letter-spacing: -0.015em; margin: 0; }
  .count { font-size: 13px; color: var(--dim); background: var(--chip); border-radius: 999px; padding: 1px 9px;
           font-variant-numeric: tabular-nums; }
  .note { color: var(--dim); margin: 0 0 18px; max-width: 720px; font-size: 15px; line-height: 1.6; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(270px, 1fr)); gap: 16px; }
  /* cards */
  a.card { display: flex; flex-direction: column; padding: 18px 18px 16px; background: var(--card); border: 1px solid var(--line);
           border-radius: 14px; color: inherit; text-decoration: none; transition: border-color .15s, transform .15s, box-shadow .15s; }
  a.card:hover { border-color: var(--accent); transform: translateY(-2px); box-shadow: var(--shadow); }
  a.card:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .title { font-size: 17.5px; line-height: 1.35; font-weight: 640; letter-spacing: -0.01em; margin-bottom: 6px; }
  .meta { font-size: 13.5px; color: var(--dim); font-variant-numeric: tabular-nums; }
  .done { color: var(--done); font-weight: 600; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 12px 0 0; }
  .chip { font-size: 12px; line-height: 1.6; padding: 0 9px; border-radius: 999px; background: var(--chip); color: var(--dim); }
  .about { font-size: 12.5px; color: var(--faint); margin-top: 12px; line-height: 1.45; }
  .spacer { flex: 1; }
  .bar { height: 4px; background: var(--chip); border-radius: 2px; margin-top: 14px; overflow: hidden; }
  .bar i { display: block; height: 100%; width: 0; background: var(--done); transition: width .6s ease; }
  /* write your own (no guides of yours here yet) */
  .own { grid-column: 1 / -1; border: 1px dashed var(--line); border-radius: 14px; padding: 18px 20px; background: transparent; }
  .own p { margin: 0; color: var(--dim); font-size: 14.5px; line-height: 1.65; }
  @media (max-width: 560px) { .wrap { padding-top: 30px; } h1 { font-size: 28px; } .nav { display: none; } }
  @media (prefers-reduced-motion: reduce) { a.card, .bar i { transition: none; } a.card:hover { transform: none; } }
</style></head><body>
<header class="top"><div class="top-in">
  <a class="brand" href="./"><i>fz</i>fromzero</a>
  <nav class="nav" aria-label="Sections">{{NAV}}</nav>
  <div class="tools">
    <div class="themes">
      <button type="button" class="tbtn" aria-haspopup="true" aria-expanded="false" aria-controls="theme-list" title="Change theme" aria-label="Change theme"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 576 512" width="18" height="16" fill="currentColor" aria-hidden="true"><!--! Font Awesome Free 6.2.0 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free (Icons: CC BY 4.0, Fonts: SIL OFL 1.1, Code: MIT License) Copyright 2022 Fonticons, Inc. --><path d="M371.3 367.1c27.3-3.9 51.9-19.4 67.2-42.9L600.2 74.1c12.6-19.5 9.4-45.3-7.6-61.2S549.7-4.4 531.1 9.6L294.4 187.2c-24 18-38.2 46.1-38.4 76.1L371.3 367.1zm-19.6 25.4l-116-104.4C175.9 290.3 128 339.6 128 400c0 3.9 .2 7.8 .6 11.6c1.8 17.5-10.2 36.4-27.8 36.4H96c-17.7 0-32 14.3-32 32s14.3 32 32 32H240c61.9 0 112-50.1 112-112c0-2.5-.1-5-.2-7.5z"/></svg></button>
      <ul id="theme-list" class="tlist" role="menu" aria-label="Themes" hidden>
        <li role="none"><button role="menuitemradio" data-set="auto">Auto</button></li>
        <li role="none"><button role="menuitemradio" data-set="light">Light</button></li>
        <li role="none"><button role="menuitemradio" data-set="rust">Rust</button></li>
        <li role="none"><button role="menuitemradio" data-set="coal">Coal</button></li>
        <li role="none"><button role="menuitemradio" data-set="navy">Navy</button></li>
        <li role="none"><button role="menuitemradio" data-set="ayu">Ayu</button></li>
      </ul>
    </div>{{GITHUB}}
  </div>
</div></header>
<main class="wrap">
  <h1>Guides</h1>
  <p class="sub">{{SUB}}</p>
{{SECTIONS}}
</main>
<script>
(function () {                                   /* the theme menu: the same choice the books use */
  var root = document.documentElement, KEY = "mdbook-theme";
  var btn = document.querySelector(".tbtn"), list = document.getElementById("theme-list");
  function current() { return root.getAttribute("data-theme") || "auto"; }
  function paint() { list.querySelectorAll("button").forEach(function (b) {
    b.setAttribute("aria-checked", String(b.dataset.set === current())); }); }
  function open(v) { list.hidden = !v; btn.setAttribute("aria-expanded", String(v)); if (v) paint(); }
  btn.addEventListener("click", function (e) { e.stopPropagation(); open(list.hidden); });
  document.addEventListener("click", function () { open(false); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") open(false); });
  list.querySelectorAll("button").forEach(function (b) {
    b.addEventListener("click", function () {
      var v = b.dataset.set;
      try { if (v === "auto") localStorage.removeItem(KEY); else localStorage.setItem(KEY, v); } catch (e) {}
      if (v === "auto") root.removeAttribute("data-theme"); else root.setAttribute("data-theme", v);
      open(false);
    });
  });
})();
{{PROGRESS}}.then(p => {
  document.querySelectorAll("a.card[data-slug]").forEach(a => {
    const total = +a.dataset.total, done = Object.keys((p[a.dataset.slug] || {})).filter(k => a.dataset.pages.split(" ").includes(k)).length;
    if (!total) return;
    a.querySelector(".bar i").style.width = (100 * done / total) + "%";
    a.querySelector(".done").textContent = done ? ` · ${done}/${total} done` : "";
  });
}).catch(() => {});
</script></body></html>
"""
GITHUB_ICON = ('<a class="gh" href="{repo}" title="fromzero on GitHub" aria-label="fromzero on GitHub"><svg width="18" '
               'height="18" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 '
               '8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23'
               '-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51'
               '-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18'
               ' 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15'
               ' 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 '
               '0016 8c0-4.42-3.58-8-8-8z"/></svg></a>')
SERVED_SUB = "Select text on any page to flag it or ask about it."
SERVED_PROGRESS = 'fetch("/api/progress").then(r => r.ok ? r.json() : {})'
STATIC_PROGRESS = 'Promise.resolve().then(() => JSON.parse(localStorage.getItem("fz-progress") || "{}"))'   # an export: this browser keeps it
MINE_NOTE = ("Your own courses, only on your computer, personalized to you. To build one, type "
             "<code>/fromzero-guide &lt;topic&gt;</code> in Claude Code and answer a few questions. One that others "
             "would find useful can move to Community: <code>./fz share &lt;slug&gt;</code> checks it and prepares it.")
SECTION_NOTES = {
    "sample": "Maintained with the kit: one of each course shape, kept correct with every kit update.",
    "community": ("Shared by their authors, who look after them. Each was checked against real runs on the machine its "
                  "card names: your numbers will differ, and software moves on, so mind its tested date."),
}


def landing(guides, out=None, repo=None):
    """The start page: a top bar (sections, the theme switch shared with the books, GitHub on an export), then My
    guides, Samples and Community. out: an export's folder (a static site: progress kept in the browser; repo: the
    kit's GitHub page, linked); default the served site."""
    def card(g):
        pages = tracked_pages(g)
        mins = reading_minutes(g)
        read = f"about {mins} min" if mins < 90 else f"about {mins / 60:.1f} h".replace(".0 h", " h")
        meta = f'{g["lessons"]} lessons' + (f' · {g["practicals"]} practicals' if g["practicals"] else "") + f" · {read}"
        return (f'    <a class="card" href="{g["slug"]}/index.html" data-slug="{g["slug"]}" data-total="{len(pages)}" '
                f'data-pages="{html.escape(" ".join(pages))}"><div class="title">{html.escape(g["title"])}</div>'
                f'<div class="meta">{html.escape(meta)}<span class="done"></span></div>' + chips(g) + about(g)
                + '<div class="spacer"></div><div class="bar"><i></i></div></a>')

    def chips(g):
        m = g.get("meta") or {}
        bits = [str(m[k]).strip().capitalize() for k in ("shape", "starting_point") if str(m.get(k) or "").strip()]
        if str(m.get("language") or "").strip():         # what the practicals are written in
            lang = str(m["language"]).strip()
            bits.append(lang[0].upper() + lang[1:])
        return ('<div class="chips">' + "".join(f'<span class="chip">{html.escape(b)}</span>' for b in bits) + "</div>"
                if bits else "")

    def about(g):
        m = g.get("meta") or {}
        if g["kind"] == "mine" or not m:
            return ""
        bits = []
        plat = platform_name(m.get("machine"))
        if plat:                                           # the card stays short: the front page has the full line
            bits.append("Tested on " + html.escape(plat))
        if g["kind"] == "community" and credit(m):        # a community guide says whose it is (no link: the card is one)
            bits.append("by " + html.escape(credit(m)))
        return '<div class="about">' + " · ".join(bits) + "</div>" if bits else ""

    def section(sid, title, note, cards, empty=""):
        return (f'  <section id="{sid}" aria-labelledby="{sid}-h">\n    <div class="head"><h2 id="{sid}-h">{title}</h2>'
                f'<span class="count">{len(cards)}</span></div>\n    <p class="note">{note}</p>\n    <div class="grid">\n'
                + ("\n".join(cards) or empty) + "\n    </div>\n  </section>\n")

    kinds = {k: [g for g in guides if g["kind"] == k] for k in ("mine", "sample", "community")}
    kit = f'<a href="{html.escape(repo)}">get the kit</a>' if repo else "get the kit"
    if out:                                             # on a hosted copy: yours live in your own copy of the kit
        empty = ('      <div class="own"><p>Yours live in your own copy, not on this site: ' + kit + ', run '
                 '<code>claude</code> in its folder and type the command above. They appear here in your copy of the '
                 'book (<code>./fz serve</code>), where you can flag, ask about and fix any passage.</p></div>')
    else:
        empty = ('      <div class="own"><p>None yet: run <code>claude</code> in this folder and type the command '
                 'above.</p></div>')
    parts = [("mine", "My guides", MINE_NOTE, [] if out else [card(g) for g in kinds["mine"]], empty)]
    for kind, sid, title in (("sample", "samples", "Samples"), ("community", "community", "Community")):
        if kinds[kind]:
            parts.append((sid, title, SECTION_NOTES[kind], [card(g) for g in kinds[kind]], ""))
    sections = "".join(section(*p) for p in parts)
    nav = "".join(f'<a href="#{sid}">{title}<span>{len(cards)}</span></a>' for sid, title, _, cards, _ in parts)
    page = LANDING.replace("{{NAV}}", nav).replace("{{SECTIONS}}", sections)
    if out:
        made = (f'<a href="{html.escape(repo)}">fromzero</a>' if repo else "fromzero")
        sub = ("Hands-on courses, each with step-through animations and practicals you build yourself, checked "
               f"against real runs. Made with {made}: Claude Code writes a course for you, on your own machine, "
               "and you correct it as you read.")
        page = (page.replace("{{SUB}}", sub).replace("{{PROGRESS}}", STATIC_PROGRESS)
                .replace("{{GITHUB}}", GITHUB_ICON.format(repo=html.escape(repo)) if repo else ""))
        Path(out).mkdir(parents=True, exist_ok=True)
        write_atomic(Path(out) / "index.html", page)
        icons(Path(out))
        return
    page = page.replace("{{SUB}}", SERVED_SUB).replace("{{PROGRESS}}", SERVED_PROGRESS).replace("{{GITHUB}}", "")
    SITE.mkdir(parents=True, exist_ok=True)
    with locked("landing"):
        write_atomic(SITE / "index.html", page)
    icons(SITE)


def icons(out):
    """The tab icon at the site's root, for the start page and the 404 page (each book has its own copy)."""
    for name in ("favicon.svg", "favicon.png"):
        shutil.copy2(THEME / name, out / name)


def build(slugs=None, log=print):
    """Build the named guides (default: all) and refresh the landing page. Returns True when all built."""
    ensure_mine()
    guides = discover()
    wanted = [g for g in guides if not slugs or g["slug"] in slugs]
    for missing in sorted(set(slugs or []) - {g["slug"] for g in guides}):
        log(f"[skip] {missing}: no my-guides/{missing}/chapters/*/concepts.md (or in samples/ or community/)")
    ok = True
    for g in wanted:
        good, msg = build_one(g)
        log(f"[{'ok' if good else 'FAILED'}] {g['slug']}: {msg}")
        ok = ok and good
    shutil.copytree(THEME / "fonts", SITE / "fonts", dirs_exist_ok=True)      # shared by every book: /fonts/...
    landing(guides)
    return ok


# _headers: read by Cloudflare Pages. One rule for every file (Cloudflare joins the values of rules that
# overlap): a reader's browser keeps each file for 10 minutes, so moving between lessons doesn't ask again for the
# same scripts, styles, fonts and animation engine; a new version shows within 10 minutes of a deploy.
HEADERS = """/*
  Cache-Control: public, max-age=600
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
"""
EXPORT_MARK = ".fromzero-export"          # in an export's folder: what ./fz export may replace


NOT_FOUND = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Page not found · fromzero</title><meta name="color-scheme" content="light dark">
<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="icon" href="/favicon.png" type="image/png"><meta name="robots" content="noindex">
<style>
  body { margin: 0; min-height: 100vh; display: grid; place-content: center; padding: 24px; text-align: center;
         font: 17px/1.6 system-ui, sans-serif; background: #fbfaf7; color: #23262b; }
  h1 { margin: 0 0 8px; font-size: 28px; } p { margin: 0 0 20px; color: #6b7079; } a { color: #2156c4; }
  @media (prefers-color-scheme: dark) { body { background: #15171b; color: #d8dbe0; } p { color: #8a9099; } a { color: #8db4ff; } }
</style></head><body><h1>Page not found</h1><p>There's no page at this address. It may have moved or been renamed.</p>
<div><a href="/">All courses</a></div></body></html>
"""
SOCIAL = ROOT / "docs" / "img" / "social.png"           # 1200x630: the picture a shared link shows
SITE_SUMMARY = ("Hands-on courses written by Claude Code and checked against real runs, with animations and "
                "practicals you build yourself. Read them here, or have one written for you.")


def guide_summary(g, limit=200):
    """For link previews and search results: the front page's "This course ..." paragraph, or its first plain one."""
    try:
        text = (g["path"] / "README.md").read_text()
    except OSError:
        return SITE_SUMMARY
    paras = [p.strip() for p in re.split(r"\n\s*\n", text)]
    for p in sorted(paras, key=lambda p: not re.match(r"This (course|deep dive|quick intro)\b", p)):
        if not p or p[0] in "#<>|!`-*" and not p.startswith("**"):
            continue
        p = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", p)
        p = " ".join(re.sub(r"[*`]|<[^>]+>", "", p).split())
        return p if len(p) <= limit else p[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return SITE_SUMMARY


def add_link_previews(out, guides, site=None):
    """What a link to a page shows when it's shared: its title and a summary, and with the site's address (site) a
    picture too (those need a full address)."""
    site = (site or "").rstrip("/")
    if site and SOCIAL.is_file():
        shutil.copy2(SOCIAL, out / "social.png")

    def tags(title, text):
        e = lambda s: html.escape(s, quote=True)
        t = [f'<meta name="description" content="{e(text)}">', '<meta property="og:type" content="website">',
             '<meta property="og:site_name" content="fromzero">', f'<meta property="og:title" content="{e(title)}">',
             f'<meta property="og:description" content="{e(text)}">']
        if site and (out / "social.png").is_file():
            t += [f'<meta property="og:image" content="{e(site)}/social.png">',
                  '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
                  '<meta property="og:image:alt" content="fromzero: hands-on courses you can ask, flag and fix as you read">',
                  '<meta name="twitter:card" content="summary_large_image">']
        else:
            t.append('<meta name="twitter:card" content="summary">')
        return "".join(t)

    def put(f, title, text):
        s = f.read_text(errors="replace").replace('<meta name="description" content="">', "", 1)
        f.write_text(s.replace("</title>", "</title>" + tags(title, text), 1))

    put(out / "index.html", "fromzero: hands-on courses, checked against real runs", SITE_SUMMARY)
    for g in guides:
        text = guide_summary(g)
        for f in sorted((out / g["slug"]).rglob("*.html")):
            s = f.read_text(errors="replace")
            m = re.search(r"<title>(.*?)</title>", s, re.S)
            if "generated using mdBook" in s[:400] and m and f.name not in ("404.html", "print.html", "toc.html"):
                page = html.unescape(m[1]).strip()
                put(f, g["title"] if f == out / g["slug"] / "index.html" else page, text)


def export(out, repo=None, log=print, site=None):
    """./fz export: the samples and community guides as a static site in `out` (to host anywhere, e.g. Cloudflare Pages):
    the same books, with Flag / Ask / Fix / Changes saying what they do in your own copy and progress kept in the
    reader's browser, and a footer linking the kit (repo). site: its address, for the picture a shared link shows.
    Your own guides (my-guides/) are never exported."""
    out = Path(out).resolve()
    if out.exists() and any(out.iterdir()) and not (out / EXPORT_MARK).is_file():
        log(f"{out} has files that aren't an earlier export: choose an empty or new folder")
        return False
    if not mdbook_bin():
        log("mdbook is not installed: run ./fz install-mdbook")
        return False
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    (out / EXPORT_MARK).write_text("made by ./fz export; the next export replaces this folder\n")
    guides = discover(KIT)                                 # the kit's own, even where my-guides/ has the same slug
    js = f"window.FZ_STATIC = {json.dumps({'repo': repo or ''})};\n" + (THEME / "reader.js").read_text()
    ok = True
    for g in guides:
        book = BOOKS / "_export" / g["slug"]
        shutil.rmtree(book, ignore_errors=True)
        try:
            good, msg = _build_one(g, book=book, out=out / g["slug"], js_text=js)
        finally:
            shutil.rmtree(book, ignore_errors=True)
        log(f"[{'ok' if good else 'FAILED'}] {g['slug']}: {msg}")
        ok = ok and good
    shutil.copytree(THEME / "fonts", out / "fonts", dirs_exist_ok=True)
    (out / "_headers").write_text(HEADERS)
    (out / "404.html").write_text(NOT_FOUND)            # without one, Cloudflare answers any wrong address with the start page
    landing(guides, out=out, repo=repo)
    if ok:
        add_link_previews(out, guides, site)
    return ok
