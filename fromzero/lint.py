"""lint.py: catch the mistakes a first draft of a course makes, before anyone reads it.

  ./fz lint <slug>             every check (animations too, when Chrome/Chromium is installed)
  ./fz lint <slug> --file F    the quick checks for one file (what the after-edit hook runs)

Checks that need the approved plan (my-guides/<slug>/plan.md, written by /fromzero-guide when you press
"Create it") run only when it exists: shape and counts, lesson and practical mentions, output blocks against the
saved captures (captures/), tagged code blocks. A line containing `lint-ok` is skipped; `<!-- lint-ok -->` on the
line before a code block skips the block. Use it for the rare intended exception, and say why next to it.
"""
import ast
import difflib
import json
import os
import platform
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import build
from .config import ROOT

ENGINE = ROOT / ".claude" / "skills" / "fromzero-guide" / "assets" / "stage.js"
SHAPES = {"quick intro": 3, "deep dive": 4, "full course": 8}   # default lessons, ±1 when the topic needs it
BANNED = ["instead of from memory", "habits worth keeping", "that's how you really understand",
          "this course gets better when", "in this exciting", "let's dive in", "dive into"]
# how the course was written, not something the reader sees. Narrow on purpose: "every batch" or "batch 2 fails" is
# plain Kafka (or Spark, or ETL) talk, so only the writer's own phrasing counts.
PROCESS = re.compile(r"\b(?:(?:next|later|earlier|previous) batch|in (?:a|the) (?:later|next) batch|checkpoint \d)\b"
                     r"|\(batch(?:es)? \d[^)]*\)|\bbatch \d+ (?:adds|covers|writes|will)\b", re.I)
MACHINE = re.compile(r"\bRaspberry Pi (?:Zero(?: 2)?|\d+)|\b(?:Apple )?M[1-9](?: Pro| Max| Ultra)\b|\bApple M[1-9]\b")
XREF = re.compile(r"\b(lesson|practical)s? (\d+)(?: · ([^\])*\n]{3,60}))?", re.I)
LINK = re.compile(r"\]\(([^)\s]+)\)|\b(?:src|href)=\"([^\"]+)\"")
FENCE = re.compile(r"^\s*(```+|~~~+)\s*([\w+-]*)")
ELLIPSIS = re.compile(r"\s*(?:\.\.\.|…)\s*")


def norm(s):
    return " ".join(s.split())


def squash(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


# --- the plan ----------------------------------------------------------------------

def read_plan(g):
    """plan.md -> {"shape", "lessons": {n: title}, "practicals": {n: title}}, or None when there's no plan."""
    p = g / "plan.md"
    if not p.is_file():
        return None
    plan, section = {"shape": None, "lessons": {}, "practicals": {}, "own": 0, "size": False}, None
    for line in p.read_text(errors="replace").splitlines():
        if re.match(r"\s*[-*]?\s*size:\s*\d+", line, re.I):          # "- Size: 12 lessons, because the user asked"
            plan["size"] = True
            continue
        if re.match(r"\s*[-*]?\s*own practical:\s*\S", line, re.I):   # "- Own practical: lesson 3, because ..."
            plan["own"] += 1
            continue
        m = re.match(r"\s*shape:\s*(.+)", line, re.I)
        if m:
            s = m.group(1).lower()
            plan["shape"] = "quick intro" if "intro" in s else "deep dive" if "deep" in s else "full course" if "full" in s else s
        elif re.match(r"#+\s*lessons", line, re.I):
            section = "lessons"
        elif re.match(r"#+\s*practicals", line, re.I):
            section = "practicals"
        elif line.startswith("#"):
            section = None
        elif section:
            m = re.match(r"\s*(?:[-*]\s*)?(?:P)?(\d+)[.)·:]?\s+(.+)", line)
            if m:
                plan[section][int(m.group(1))] = m.group(2).strip()
    return plan


# --- one machine -------------------------------------------------------------------

def guide_machine(g):
    """The machine a guide's runs came from: guide.toml's `machine` when it says (so a guide written elsewhere
    still lints on this computer), else this computer."""
    from .build import read_meta
    m = str(read_meta(g).get("machine") or "").strip()
    return m or this_machine()


def this_machine():
    """What this computer is, as the system reports it (for "measured on a <machine>" claims)."""
    out = []
    for f in ("/proc/device-tree/model", "/sys/firmware/devicetree/base/model"):
        try:
            out.append(Path(f).read_text(errors="replace").strip("\x00\n "))
        except OSError:
            pass
    if sys.platform == "darwin":
        for key in ("machdep.cpu.brand_string", "hw.model"):
            r = subprocess.run(["sysctl", "-n", key], capture_output=True, text=True)
            out.append(r.stdout.strip())
    out.append(platform.processor())
    return " ".join(dict.fromkeys(o for o in out if o))


# --- markdown pages ----------------------------------------------------------------

def blocks(lines):
    """Code blocks: (start line, lang, body lines, skipped), plus problems with the fences themselves."""
    found, probs, i = [], [], 0
    while i < len(lines):
        m = FENCE.match(lines[i])
        if not m:
            i += 1
            continue
        mark, lang, start = m.group(1), m.group(2), i
        skipped = start > 0 and "lint-ok" in lines[start - 1]
        i += 1
        while i < len(lines) and not lines[i].strip().startswith(mark[:3]):
            i += 1
        if i >= len(lines):
            probs.append((start + 1, "this code block is never closed"))
            break
        found.append((start + 1, lang, lines[start + 1:i], skipped))
        i += 1
    return found, probs


def check_page(g, path, plan, full, captures, machine):
    rel, text = path.relative_to(g), path.read_text(errors="replace")
    lines, probs = text.splitlines(), []
    code, fence_probs = blocks(lines)
    probs += fence_probs
    in_code = set()
    for start, lang, body, skipped in code:
        in_code.update(range(start, start + len(body) + 2))
        if plan and not lang and not skipped:
            probs.append((start, "tag this code block: ```bash or ```sql (what the reader types), ```text (real output: checked against captures/), ```diagram (a drawing)"))
        if plan and full and lang in ("text", "console", "output") and not skipped:
            probs += uncaptured(start, body, captures, g)
            heads = capture_heads(g)
            for k, l in enumerate(body):
                if norm(l) in heads:
                    probs.append((start + 1 + k, "this is a capture's first line (the command it ran), not output: "
                                                 "show the command in a ```bash or ```sql block above the output"))
    span_open = False                                  # a `code span` still open from an earlier line
    for n, line in enumerate(lines, 1):
        if n in in_code:
            continue
        ticks = len(re.findall(r"(?<!`)`(?!`)", line))
        if ticks % 2:
            span_open = not span_open
            if span_open and "lint-ok" not in line:
                probs.append((n, "a `code span` that goes on to the next line: the reader copies a space where the "
                                 "line breaks, so a command no longer works. Keep it on one line, or put a command "
                                 "in a ```bash block"))
        if "lint-ok" in line:
            continue
        low = line.lower()
        probs += [(n, f'"{b}": say what the reader does and what happens instead') for b in BANNED if b in low]
        probs += [(n, f'"{m.group(0)}": batches and checkpoints are how the course was written, not something the reader '
                      'sees: name the lesson or practical ("lesson 7 covers this"), or leave it out') for m in PROCESS.finditer(line)]
        for m in MACHINE.finditer(line):
            if squash(m.group(0)) not in squash(machine):
                probs.append((n, f'"{m.group(0)}": this machine is "{machine or "unknown"}". Name the machine the '
                                 "system reports, or say \"on the machine this course was written on\""))
        if plan:
            for m in XREF.finditer(line):
                kind, num, title = m.group(1).lower(), int(m.group(2)), m.group(3)
                table = plan["lessons" if kind == "lesson" else "practicals"]
                if num not in table:
                    probs.append((n, f"{kind} {num} isn't in plan.md (it has {kind}s {sorted(table) or 'none'})"))
                elif title and not similar(title, table[num]):
                    probs.append((n, f'{kind} {num} is "{table[num]}" in plan.md, not "{title.strip()}"'))
        if full:
            for m in LINK.finditer(line):
                t = m.group(1) or m.group(2)
                why = bad_link(path, t)
                if why:
                    probs.append((n, f"{t}: {why}"))
    return [(rel, n, msg) for n, msg in probs]


def similar(a, b):
    a, b = squash(a), squash(b)
    return a.startswith(b[:12]) or b.startswith(a[:12])


def bad_link(page, target):
    if re.match(r"^(?:[a-z]+:|#|/|mailto:)", target) or "{" in target:
        return None
    t = target.split("#")[0].split("?")[0]
    if not t:
        return None
    p = (page.parent / t)
    if t.endswith("README.md"):
        return "the book renders README.md as index.html: link to .../index.html"
    if p.exists():
        return None
    if t.endswith("index.html") and (p.parent / "README.md").is_file():
        return None
    if t.endswith(".html") and p.with_suffix(".md").is_file():
        return None
    return "no such page or file (a lesson that isn't written yet is named in plain text, not linked)"


_CAPS = {}


def closest(g, line, prefer=None):
    """The saved capture line most like `line` (file, line number, text), so a mismatch can be fixed without opening
    captures/: usually one number or word differs. prefer: the capture the rest of the block came from wins a tie."""
    if g not in _CAPS:
        _CAPS[g] = [(f.relative_to(g), n, l) for f, ls in _caps(g).items() for n, l in enumerate(ls, 1) if l]
    best, score = None, 0.6                                # below this it's no near miss: nothing like it was saved
    sm = difflib.SequenceMatcher(autojunk=False)
    sm.set_seq2(line)
    for c in _CAPS[g]:
        sm.set_seq1(c[2])
        if sm.real_quick_ratio() > score and sm.quick_ratio() > score:
            r = sm.ratio() + (0.001 if c[0] == prefer else 0)
            if r > score:
                best, score = c, r
    return best


def uncaptured(start, body, captures, g=None):
    """Output lines in a ```text block that appear in no saved capture: invented, or changed by hand. Each of the
    first few is shown with the closest saved line, when there is one."""
    if captures is None:
        return [(start, "an output block, but this course has no captures/ folder: save each real run there "
                        "and copy output from it")]
    missing = []
    for k, line in enumerate(body):
        parts = [norm(p) for p in ELLIPSIS.split(line) if norm(p)]
        if parts and not all(p in captures for p in parts):
            missing.append(start + 1 + k)
    if not missing:
        return []
    shown = ", ".join(map(str, missing[:4])) + (f" and {len(missing) - 4} more" if len(missing) > 4 else "")
    near, prefer = [], None
    if g is not None:
        found = [norm(l) for k, l in enumerate(body) if start + 1 + k not in missing and norm(l)]
        counts = {f.relative_to(g): sum(1 for l in found if l in set(ls)) for f, ls in _caps(g).items()}
        prefer = max(counts, key=counts.get, default=None) if any(counts.values()) else None
    for n in missing[:4] if g is not None else []:
        line = norm(body[n - start - 1])
        c = closest(g, line, prefer)
        near.append(f"\n      line {n}: {line[:150]}" + (f"\n      {c[0]}:{c[1]}: {c[2][:150]}" if c else
                                                           "\n      (nothing like it in captures/)"))
    return [(start, f"output not found in captures/ (line {shown}): copy it from a real run, or save that run "
                    "in captures/ (shorten with a line of ..., never edit numbers)" + "".join(near))]


# --- animations, checkers, shape ---------------------------------------------------

def check_anim_source(g, path):
    probs = []
    for n, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
        if "lint-ok" in line:
            continue
        for m in re.finditer(r"(?:label|lines)\s*:\s*(\[[^\]]*\]|\"[^\"]*\")", line):
            if re.search(r"\w…\"", m.group(1)):
                probs.append((path.relative_to(g), n, "a label cut short with …: widen the box or use a shorter "
                                                       "real name, so the picture matches the real output"))
    return probs


def check_anims_rendered(g, chrome):
    """Load every animation in headless Chrome with the engine's #lint mode: text spilling out of its box."""
    shared = g / "chapters" / "_shared" / "stage.js"
    same = lambda b: b.replace(b"practicFlag", b"fzFlag")   # a copy from before that rename is still current
    if shared.is_file() and ENGINE.is_file() and same(shared.read_bytes()) != same(ENGINE.read_bytes()):
        return [(shared.relative_to(g), 0, f"older than the kit's animation engine: cp {ENGINE.relative_to(ROOT)} {shared}")]
    anims = sorted(g.glob("chapters/*/anim-*.html"))

    def one(a):
        r = subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--virtual-time-budget=3000",
                            "--dump-dom", a.resolve().as_uri() + "#lint"], capture_output=True, text=True, timeout=60)
        m = re.search(r'<pre id="stage-lint">(.*?)</pre>', r.stdout, re.S)
        if not m:
            return [(a.relative_to(g), 0, "didn't render (open it in the browser and look at the console)")]
        found = json.loads(m.group(1).replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"))
        return [(a.relative_to(g), 0, f) for f in found]

    with ThreadPoolExecutor(3) as ex:
        probs = [p for ps in ex.map(one, anims) for p in ps]
    if anims and len(probs) >= len(anims) and all(p[2].startswith("didn't render") for p in probs):
        from .cli import chrome_starts                     # none rendered: is it the browser rather than the animations?
        why = chrome_starts(chrome)
        if why:
            return [(Path("chapters"), 0, f"no animation rendered: {chrome} doesn't start ({why}). Run ./fz doctor")]
    return probs


def check_tools(g):
    probs = []
    for t in sorted((g / "tools").glob("*")) if (g / "tools").is_dir() else []:
        if t.is_file() and t.read_text(errors="replace").startswith("#!/usr/bin/env python"):
            try:
                ast.parse(t.read_text())
            except SyntaxError as e:
                probs.append((t.relative_to(g), e.lineno or 0, f"the checker doesn't parse: {e.msg}"))
    return probs


def check_shape(g, plan, warns=None):
    """Titles against the plan (problems); lesson and practical counts against the shape (warnings: a course may
    have a reason to be a little longer or shorter, and the user approved its plan)."""
    probs, size = [], SHAPES.get(plan["shape"])
    warns = [] if warns is None else warns
    if not size:
        return [(Path("plan.md"), 0, f'shape "{plan["shape"]}": use quick intro, deep dive or full course')]
    lessons = len(plan["lessons"])
    half = (lessons + 1) // 2                             # a practical per two lessons, P0 and the capstone included
    lo = {"lessons": (lessons, lessons) if plan.get("size") else (size - 1, size + 1),   # "- Size: N lessons, because ..."
          "practicals": (half, half + (plan["shape"] == "full course"))}
    for kind, (a, b) in lo.items():
        n = len(plan[kind])
        if kind == "practicals":
            b += plan.get("own", 0)                       # a lesson the plan gives its own practical, with a reason
        if not a <= n <= b:
            warns.append((Path("plan.md"), 0, f"a {plan['shape']}{f' of {lessons} lessons' if kind == 'practicals' else ''} usually has "
                                               f"{a if a == b else f'{a}–{b}'} {kind}"
                                               f"{' (counting P0 and the capstone)' if kind == 'practicals' else ''}; "
                                               f"the plan has {n}"
                                               + ("; for a lesson that needs its own practical, add a line to plan.md: "
                                                  "'- Own practical: lesson N, because <why>'" if kind == "practicals" and n > b else "")
                                               + ("; for a size the topic or the user needs, add a line to plan.md: "
                                                  "'- Size: N lessons, because <why>'" if kind == "lessons" else "")))
    for d in sorted(g.glob("chapters/[0-9]*/concepts.md")):
        m = re.match(r"#\s*(\d+)\s*·\s*(.+)", d.read_text(errors="replace").split("\n", 1)[0])
        if m and int(m.group(1)) in plan["lessons"] and not similar(m.group(2), plan["lessons"][int(m.group(1))]):
            probs.append((d.relative_to(g), 1, f'plan.md calls lesson {m.group(1)} "{plan["lessons"][int(m.group(1))]}"'))
        elif m and int(m.group(1)) not in plan["lessons"]:
            probs.append((d.relative_to(g), 1, f"lesson {m.group(1)} isn't in plan.md"))
    return probs


# --- running it --------------------------------------------------------------------

def main_words(path):
    """(words of the main text, number of Go deeper sections): code blocks and Go deeper don't count."""
    lines = path.read_text(errors="replace").splitlines()
    code, _ = blocks(lines)
    in_code = set()
    for start, lang, body, skipped in code:
        in_code.update(range(start, start + len(body) + 2))
    words, deeper, depth, inside = 0, 0, 0, False
    for n, line in enumerate(lines, 1):
        if "<details" in line:
            depth += 1
        if depth and "<summary" in line and "go deeper" in line.lower():
            inside, deeper = True, deeper + 1
        if n not in in_code and not inside and not line.lstrip().startswith(("<iframe", "<script")):
            words += len(re.sub(r"<[^>]+>|\]\([^)]*\)", " ", line).split())
        if "</details>" in line and depth:
            depth -= 1
            if depth == 0:
                inside = False
    return words, deeper


def long_paragraphs(path, most):
    """(line, words) for each prose paragraph or list item longer than `most` words (code blocks and tables skipped)."""
    lines = path.read_text(errors="replace").splitlines()
    code, _ = blocks(lines)
    in_code = set()
    for start, lang, body, skipped in code:
        in_code.update(range(start, start + len(body) + 2))
    out, cur, first = [], [], 0

    def flush():
        nonlocal cur
        words = len(re.sub(r"<[^>]+>|\]\([^)]*\)", " ", " ".join(cur)).split())
        if words > most and not any("lint-ok" in c for c in cur):
            out.append((first, words))
        cur = []

    for n, line in enumerate(lines, 1):
        t = line.strip()
        new_item = re.match(r"^([-*]|\d+\.)\s", t) or t.startswith(">")
        if n in in_code or not t or t.startswith(("#", "|", "<iframe", "<script", "<details", "</details", "<summary")):
            if cur:
                flush()
            continue
        if new_item and cur:
            flush()
        if not cur:
            first = n
        cur.append(t)
    if cur:
        flush()
    return out


def check_length(g):
    from .config import C
    w = C.get("write", {})
    probs = []
    pmax = w.get("paragraph_words", 80)
    for kind, glob, most in (("lesson", "chapters/*/concepts.md", w.get("lesson_words", 1200)),
                             ("practical", "labs/*/README.md", w.get("practical_words", 1300))):
        for i, p in enumerate(sorted(g.glob(glob))):
            words, deeper = main_words(p)
            limit, kind_txt = most, kind                   # per page: lesson 1's lower limit isn't carried to the next
            if kind == "lesson" and i == 0 and w.get("first_lesson_words", 1000):
                limit, kind_txt = min(most or 10**9, w.get("first_lesson_words", 1000)), "first lesson (the problem and the idea, not the mechanisms)"
            if pmax:
                for n, pw in long_paragraphs(p, pmax):
                    probs.append((p.relative_to(g), n, f"a paragraph of {pw} words: split it (at most {pmax}), or cut "
                                  "what it repeats"))
            if limit and words > limit:
                probs.append((p.relative_to(g), 0, f"{words} words of main text, over the {limit} for a {kind_txt} "
                              "([write] in config.toml): cut what's said twice, move detail into a Go deeper or a "
                              "subject to the lesson the plan gives it"))
            if kind == "lesson" and deeper > 2:
                probs.append((p.relative_to(g), 0, f"{deeper} Go deeper sections: at most 2, each about this "
                              "lesson's question (another subject goes to its own lesson)"))
    return probs


def pages(g):
    return [p for p in [g / "README.md", *sorted(g.glob("chapters/*/*.md")), *sorted(g.glob("labs/*/*.md"))] if p.is_file()]


def capture_heads(g):
    d = g / "captures"
    out = set()
    for f in sorted(d.rglob("*")) if d.is_dir() else []:
        if f.is_file():
            first = f.read_text(errors="replace").split("\n", 1)[0]
            if first.startswith("$ "):
                out.add(norm(first))
    return out


def load_captures(g):
    d = g / "captures"
    if not d.is_dir():
        return None
    return "\n".join(norm(l) for f in sorted(d.rglob("*")) if f.is_file() for l in f.read_text(errors="replace").splitlines())


STRAY_DIRS = {"__pycache__", ".pytest_cache", ".mypy_cache", "node_modules", "target", ".gradle", ".claude"}
STRAY_FILES = (".pyc", ".pyo", ".class", ".o", ".DS_Store")


def check_stray(g, copy=False):
    """Build output and caches don't belong in a course: they'd be shared and published with it. Programs stay as source.
    copy: a fix's copy of the guide, where Claude Code keeps its own .claude folder (never part of the fix's diff).
    A .claude folder holding only empty folders is skipped anywhere: Claude Code's sandbox leaves those behind."""
    probs = []
    for p in sorted(g.rglob("*")):
        rel = p.relative_to(g)
        if copy and rel.parts[0] == ".claude":
            continue
        if any(part in STRAY_DIRS for part in rel.parts[:-1]):
            continue                                       # reported once, at its folder
        if p.is_dir() and p.name == ".claude" and not any(x.is_file() for x in p.rglob("*")):
            continue
        if (p.is_dir() and p.name in STRAY_DIRS) or (p.is_file() and p.name.endswith(STRAY_FILES)):
            probs.append((rel, 0, "build output or a cache, not part of the course: remove it (keep programs as "
                                  "source; build them in scratch)"))
    return probs


def check_guide(slug, anims=True, g=None, warns=None):
    """Every check for a guide: the problems (lint fails on them). g: check this folder instead of the guide's own (a
    fix's copy of it). warns: a list to collect warnings in (they don't fail lint; dropped when not given)."""
    copy = g is not None
    g = Path(g) if g else build.guide_dir(slug)
    if not g.is_dir():
        return [(Path(slug), 0, "no such guide")]
    plan, machine = read_plan(g), guide_machine(g)
    caps = load_captures(g) if plan else None
    probs = []
    for p in pages(g):
        probs += check_page(g, p, plan, True, caps, machine)
    for a in sorted(g.glob("chapters/*/anim-*.html")):
        probs += check_anim_source(g, a)
    probs += check_tools(g)
    probs += check_stray(g, copy)
    if plan:
        probs += check_shape(g, plan, warns)
        probs += check_numbers(g)
        probs += check_length(g)
    if anims:
        from .cli import chrome_bin, is_snap
        chrome = chrome_bin()
        if chrome and is_snap(chrome) and os.environ.get("SANDBOX_RUNTIME"):
            if warns is not None:                          # not the animations' fault: say so once, and why
                warns.append((Path("chapters"), 0, f"animations not rendered: {chrome} is a snap, which can't start inside "
                              "Claude Code's sandbox. Run ./fz lint in your own terminal to check them (./fz doctor "
                              "can install a standalone Chromium)"))
        elif chrome:
            probs += check_anims_rendered(g, chrome)
    return probs


# --- evidence: every number in the prose is accounted for ---------------------------

NUMBER = re.compile(r"(?<![\w.])\d{1,3}(?:,\d{3})+(?:\.\d+)?(?!\d|\.\d)|(?<![\w.,])\d+(?:\.\d+)?(?![\d,]|\.\d)")
# 7,420 · 0.42 · 128MB · 12.5s · a number ending a sentence; not x86_64, PG19, v1.2.3 or (288,34)
EXPR = re.compile(r"^\s*[-*]\s*(\d[\d,]*(?:\.\d+)?)\s*(=|≈)\s*([\d.,\s×x*/÷+()−-]+?)\s*(?=$|[^\d.,\s×x*/÷+()−-])")
CAPREF = re.compile(r"\b[\w.-]+\.txt\b")


def _num(tok):
    return tok.replace(",", "")


def _caps(g):
    d = g / "captures"
    return {f: [norm(l) for l in f.read_text(errors="replace").splitlines()]
            for f in sorted(d.rglob("*")) if f.is_file()} if d.is_dir() else {}


def _captured_numbers(caps):
    out = set()                                            # every captured number, also rounded (78.652 -> 78.7, 79;
                                                           # 0.029833334 -> 0.0298)
    for ls in caps.values():
        for l in ls:
            for t in re.findall(r"\d+(?:\.\d+)?", re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", l)):   # 2,000,000 but not {0.05,0.02}
                out.add(t)
                out.update(f"{float(t):.{d}f}" for d in range(5))
                if "." in t and float(t) < 1:                  # a fraction shown as a percentage: 0.231 -> 23.1
                    out.update(f"{float(t) * 100:.{d}f}" for d in range(3))
    return out


def _calc(expr):
    """Evaluate the arithmetic of an evidence.md line: numbers, + - × / ( ). None when it isn't arithmetic."""
    import ast
    e = expr.replace(",", "").replace("×", "*").replace("x", "*").replace("÷", "/").replace("−", "-").strip()
    if not re.search(r"[*/+-]", e):
        return None
    try:
        tree = ast.parse(e, mode="eval")
    except SyntaxError:
        return None
    ok = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.USub)
    if not all(isinstance(n, ok) for n in ast.walk(tree)):
        return None
    try:
        return eval(compile(tree, "<evidence>", "eval"), {"__builtins__": {}})
    except ZeroDivisionError:
        return None


def read_evidence(g, caps):
    """evidence.md: one line per number or claim the pages make that no capture shows as it stands:
         - 12,500 = 1,000,000 × 0.0125            arithmetic (checked: the result must round to the number)
         - 2.4 ≈ 2 + (1 - 0.3 × 2): costsize.c get_parallel_divisor, https://...      a source
         - 62.8 s to load: 00-load-time.txt       a capture that holds it in another form
         - 400 ms: example: a made-up query in Check yourself
       Returns (numbers accounted for, problems)."""
    f = g / "evidence.md"
    if not f.is_file():
        return set(), []
    known, probs = set(), []
    for n, line in enumerate(f.read_text(errors="replace").splitlines(), 1):
        if not line.lstrip().startswith(("-", "*")):
            continue
        toks = NUMBER.findall(line)
        m = EXPR.match(line)
        has_src = bool(re.search(r"https?://", line)) or re.search(r"\b(source|example):", line.lower()) is not None
        refs = CAPREF.findall(line)
        for r in refs:
            if not (g / "captures" / r).is_file():
                probs.append((Path("evidence.md"), n, f"{r}: no such file in captures/"))
        if m:
            claim, approx, value = float(_num(m.group(1))), m.group(2) == "≈", _calc(m.group(3))
            if value is not None:
                dec = len(_num(m.group(1)).partition(".")[2])
                good = abs(value - claim) <= claim * 0.02 + 10 ** -dec if approx else round(value, dec) == claim
                if not good:
                    probs.append((Path("evidence.md"), n, f"{m.group(1)} {m.group(2)} {m.group(3).strip()} is "
                                                         f"{value:.6g}: fix the number on the page (or the arithmetic)"))
                    continue
        if not (m and _calc(m.group(3)) is not None) and not has_src and not refs:
            probs.append((Path("evidence.md"), n, "say where this comes from: = arithmetic, a captures/ file, a link "
                                                 "or source:, or example: for a made-up number"))
            continue
        known.update(_num(t) for t in toks)
    return known, probs


def prose_numbers(g, path):
    """(line, number) for each number in a page's prose: not in code blocks, code spans, links, headings or embeds."""
    lines = path.read_text(errors="replace").splitlines()
    code, _ = blocks(lines)
    in_code = set()
    for start, lang, body, skipped in code:
        in_code.update(range(start, start + len(body) + 2))
    out = []
    for n, line in enumerate(lines, 1):
        if n in in_code or "lint-ok" in line or line.lstrip().startswith(("<iframe", "<script", "#")):
            continue
        prose = re.sub(r"`[^`]*`|\]\([^)]*\)|https?://\S+|<[^>]+>", " ", line)
        out += [(n, t) for t in dict.fromkeys(NUMBER.findall(prose)) if len(_num(t)) >= 3 or "." in t]
    return out


ANIM_TEXT = re.compile(r"\b(?:label|caption|sub|lines|title|labels|cmd|rows|text|values)\s*:\s*"
                       r"(\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'|`(?:[^`\\]|\\.)*`|\[[^\]]*\])")
ANIM_STR = re.compile(r"\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'|`(?:[^`\\]|\\.)*`")


def anim_numbers(path):
    """(line, number) for each number an animation shows: in its labels, captions, table rows and chart values (the
    same rule as prose: 3+ digits or a decimal point; not inside <code>, a colour or a ${...} expression)."""
    out = []
    for n, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
        if "lint-ok" in line:
            continue
        for m in ANIM_TEXT.finditer(line):
            v = m.group(1)
            if v.startswith("["):                              # a list: its strings, or its numbers one by one
                parts = ANIM_STR.findall(v) or [v.replace(",", " ")]
            else:
                parts = [v]
            for part in parts:
                part = re.sub(r"<code>.*?</code>|<[^>]+>|&[a-z]+;|#[0-9a-fA-F]{3,6}\b|\$\{[^}]*\}", " ", part)
                out += [(n, t) for t in dict.fromkeys(NUMBER.findall(part)) if len(_num(t)) >= 3 or "." in t]
    return out


def check_numbers(g, caps_text=None):
    """Lint: every number in the prose, and every number an animation shows, is in a capture or in evidence.md (for
    a course with plan.md)."""
    caps = _caps(g)
    captured = _captured_numbers(caps)
    known, probs = read_evidence(g, caps)
    found = [(page.relative_to(g), n, t) for page in pages(g) for n, t in prose_numbers(g, page)]
    found += [(a.relative_to(g), n, t) for a in sorted(g.glob("chapters/*/anim-*.html")) for n, t in anim_numbers(a)]
    for rel, n, t in found:
        if _num(t) not in captured and _num(t) not in known:
            probs.append((rel, n, f"{t}: in no capture; account for it in evidence.md ('- {t} = <arithmetic>', "
                                  f"'- {t}: <capture>.txt', a link, or 'example:')"))
    return probs


def evidence(slug):
    """A worklist for the writer and the reviewer, beyond what lint fails on: the capture lines each cut output
    block left out (one may contradict what the text says), and the numbers lint would flag."""
    g = build.guide_dir(slug)
    caps = _caps(g)
    cut = []
    for page in pages(g):
        rel, lines = page.relative_to(g), page.read_text(errors="replace").splitlines()
        code, _ = blocks(lines)
        for start, lang, body, skipped in code:
            if lang not in ("text", "console", "output") or skipped:
                continue
            if not any(ELLIPSIS.search(l.strip()) for l in body):
                continue                                   # not shortened
            shown = [[norm(x) for x in ELLIPSIS.split(l) if norm(x)] for l in body]
            best, span = None, None
            for f, ls in caps.items():                     # the capture with the most lines of this block, in order
                hits, k = [], 0
                for parts in shown:
                    if not parts:
                        continue
                    j = next((j for j in range(k, len(ls)) if all(p in ls[j] for p in parts)), None)
                    if j is not None:
                        hits.append(j)
                        k = j + 1
                if hits and (best is None or len(hits) > len(span)):
                    best, span = f, hits
            if not best:
                continue
            left = [caps[best][j] for j in range(span[0], span[-1] + 1)
                    if j not in span and re.search(r"\d", caps[best][j])]
            if left:
                cut.append(f"  {rel}:{start}: from {best.relative_to(g)}, leaves out:\n" +
                           "\n".join(f"      {l}" for l in left[:12]) + (f"\n      ... {len(left) - 12} more" if len(left) > 12 else ""))
    loose = check_numbers(g)
    out = [f"{slug}: evidence to account for"]
    out.append("\nOutput blocks that were cut: does any line left out contradict what the page says?" if cut
               else "\nNo output block was cut.")
    out += cut
    out.append("\nNumbers and evidence.md lines lint fails on:" if loose else "\nEvery number is accounted for.")
    out += [f"  {rel}{':' + str(n) if n else ''}: {msg}" for rel, n, msg in loose]
    return "\n".join(out)


def check_file(path):
    """The quick checks for one file of a guide (after each edit): no links, captures or rendering."""
    path = Path(path).resolve()
    for r in build.ROOTS:
        try:
            slug = path.relative_to(r).parts[0]
        except (ValueError, IndexError):
            continue
        g = r / slug
        if path.suffix == ".md" and path.is_file():
            return slug, check_page(g, path, read_plan(g), False, None, guide_machine(g))
        if path.name.startswith("anim-") and path.suffix == ".html" and path.is_file():
            return slug, check_anim_source(g, path)
        if path.parent.name == "tools" and path.is_file():
            return slug, [p for p in check_tools(g) if p[0] == path.relative_to(g)]
        return slug, []
    return None, []


def fmt(probs):
    return "\n".join(f"  {rel}{':' + str(n) if n else ''}: {msg}" for rel, n, msg in probs)


def main(args):
    warns = []
    if "--evidence" in args:
        slugs = [a for a in args if not a.startswith("--")]
        if len(slugs) != 1:
            sys.exit("usage: ./fz lint <slug> --evidence")
        print(evidence(slugs[0]))
        return
    if "--file" in args:
        slug, probs = check_file(args[args.index("--file") + 1])
    elif "--dir" in args:                                  # a copy of a guide (the fix worker's): its own folder name is the slug
        g = Path(args[args.index("--dir") + 1]).resolve()
        slug, probs = g.name, check_guide(g.name, anims=False, g=g)
    else:
        slugs = [a for a in args if not a.startswith("--")]
        if len(slugs) != 1:
            sys.exit("usage: ./fz lint <slug> [--no-anims] | <slug> --evidence | --file <path> | --dir <folder>")
        slug, probs = slugs[0], check_guide(slugs[0], anims="--no-anims" not in args, warns=warns)
        if not build.guide_dir(slug).joinpath("plan.md").is_file():
            print(f"{slug}: no plan.md, so shape, mentions and captures weren't checked")
        from .cli import chrome_bin
        if "--no-anims" not in args and not chrome_bin():
            print("no Chrome/Chromium: animations weren't rendered (set tools.chrome in my-guides/config.toml)")
    if warns:
        print(f"{slug}: {len(warns)} warning{'s' * (len(warns) != 1)} (lint still passes)\n{fmt(warns)}")
    if probs:
        print(f"{slug}: {len(probs)} problem{'s' * (len(probs) != 1)}\n{fmt(probs)}")
        sys.exit(1)
    print(f"{slug or 'file'}: ok")
