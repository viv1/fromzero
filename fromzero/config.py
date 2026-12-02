"""config.py: every setting fromzero has, in one place.

Defaults are defined here (SPEC). Yours go in my-guides/config.toml, which is created on first run listing every
setting with its default, commented out: uncomment a line to change it. The file lives in your guides' repository, so
it travels with them. Only FZ_GUIDES=/path (where my-guides/ is, and so where this file is) stays an environment variable.
"""
import json
import os
import sys
from pathlib import Path

try:
    import tomllib
except ImportError:                       # Python < 3.11: tomli comes with the server's packages (.fz/venv)
    try:
        import tomli as tomllib
    except ImportError:
        tomllib = None

ROOT = Path(__file__).resolve().parent.parent
MINE = Path(os.environ.get("FZ_GUIDES") or ROOT / "my-guides").expanduser().resolve()
FILE = MINE / "config.toml"

FIX_DOMAINS = [
    "archive.apache.org", "downloads.apache.org", "dlcdn.apache.org", "repo1.maven.org",
    "pypi.org", "files.pythonhosted.org", "registry.npmjs.org",
    "github.com", "objects.githubusercontent.com", "raw.githubusercontent.com", "release-assets.githubusercontent.com",
    "api.adoptium.net", "dl.k8s.io", "cdn.dl.k8s.io", "get.helm.sh", "download.redis.io", "ftp.postgresql.org",
]

# section -> [(key, default, what it does)]
SPEC = {
    "server": [
        ("port", 8800, "port for ./fz serve (and ./fz autostart). --port overrides it"),
        ("host", "127.0.0.1", "address to listen on. Anything but 127.0.0.1 lets your network use Ask and Fix with your account"),
    ],
    "ask": [
        ("model", "sonnet", "Claude model that answers questions"),
        ("deep_model", "opus", "model used when you tick \"think harder\""),
        ("timeout_s", 240, "give up on an answer after this many seconds"),
        ("parallel", 2, "answers running at the same time"),
    ],
    "fix": [
        ("model", "opus", "Claude model that proposes fixes"),
        ("timeout_min", 30, "give up on a proposal after this many minutes"),
        ("parallel", 2, "proposals worked on at the same time (each is a Claude session: usage and memory)"),
        ("keep_jobs_days", 14, "delete finished fix jobs (.fz/jobs/) after this many days"),
        ("min_free_gb", 2, "don't start a fix with less free disk than this"),
        ("allowed_domains", FIX_DOMAINS, "the only hosts a fix's sandboxed commands may download from"),
    ],
    "write": [     # read by /fromzero-guide while it writes a course
        ("batches", [2, 4], "lessons per batch (each with its practicals); the writer stops after each batch for you to "
                            "read it. The last number repeats: [2, 4] = lessons 1-2 (with P0), then 4 at a time; [1] = "
                            "stop after every lesson; [2, 99] = lessons 1-2, then the rest in one go"),
        ("reviewer", True, "after each batch, a second Claude agent reads it before you do (a few minutes more per batch)"),
        ("final_check", False, "when the course is finished, walk every practical again exactly as published (Opus) "
                               "and rerun any load-bearing timing measured only once: catches steps that contradict each other and "
                               "results that don't repeat (20-60 min more on a course with a heavy lab). Off: the "
                               "capstone still gets its whole-course review. ./fz share requires it: "
                               "/fromzero-guide review <slug> runs it on a finished course"),
        ("reviewer_model", "", "model for that reviewer: sonnet, opus, haiku; empty: sonnet for each batch, opus for the final check's whole-course review"),
        ("walker_model", "sonnet", "model for the agent that walks each practical from a fresh setup and reports what "
                                   "differs from the page: sonnet, opus, haiku"),
        ("final_walker_model", "opus", "model for the final walk of every practical, once the course is finished: the "
                                       "walk that tests the text exactly as published: sonnet, opus, haiku"),
        ("measurer_model", "sonnet", "model for the agent that runs a lesson's measurements and reports the key "
                                     "numbers: sonnet, opus, haiku"),
        ("lesson_words", 1200, "most words in a lesson's main text (not code, not Go deeper); 0: no limit"),
        ("practical_words", 1300, "the same for a practical"),
        ("first_lesson_words", 1000, "the same for lesson 1 (the problem and the idea); 0: lesson_words"),
        ("paragraph_words", 80, "longest paragraph or list item, in words; 0: no limit"),
    ],
    "tools": [
        ("chrome", "", "path to Chrome/Chromium for animation screenshots; empty: find it"),
    ],
    "learner": [   # read by /fromzero-guide, so a new course doesn't ask again. Empty: ask.
        ("language", "python", "language you write the practicals in, when the topic doesn't fix it"),
        ("os", "", "macos or linux"),
        ("ram_gb", 0, "memory of the computer the labs run on; 0: ask"),
        ("docker", "", "yes or no: is Docker installed"),
        ("labs", "", "where practicals run: local, docker, vm or machines"),
        ("machines", [], "your own machines for labs = \"machines\", e.g. [\"pi1\", \"pi2\"] (ssh names)"),
        ("background", "", "what you already know, in a sentence"),
    ],
}

problems = []                             # shown by ./fz doctor


def _load():
    cfg = {s: {k: d for k, d, _ in keys} for s, keys in SPEC.items()}
    if not FILE.is_file():
        return cfg
    if tomllib is None:
        problems.append(f"{FILE}: can't read it until the server's packages are installed (./fz serve); using the defaults")
        return cfg
    try:
        mine = tomllib.loads(FILE.read_text())
    except (tomllib.TOMLDecodeError, OSError, UnicodeDecodeError) as e:
        problems.append(f"{FILE}: can't read it ({e}); using the defaults")
        return cfg
    for s, vals in mine.items():
        if s not in cfg or not isinstance(vals, dict):
            problems.append(f"{FILE}: unknown section [{s}]")
            continue
        for k, v in vals.items():
            if k not in cfg[s]:
                problems.append(f"{FILE}: unknown setting {s}.{k}")
            elif type(v) is not type(cfg[s][k]):
                problems.append(f"{FILE}: {s}.{k} should be a {type(cfg[s][k]).__name__}; using {cfg[s][k]!r}")
            else:
                cfg[s][k] = v
    b = cfg["write"]["batches"]
    if not b or not all(type(n) is int and n > 0 for n in b):
        problems.append(f"{FILE}: write.batches should be whole numbers above 0, like [2, 4]; using [2, 4]")
        cfg["write"]["batches"] = [2, 4]
    return cfg


C = _load()


def template():
    """config.toml as first written: every setting, its default and what it does, commented out."""
    out = ["# fromzero settings. Every setting is listed with its default; uncomment a line to change it.",
           "# ./fz config shows what's in effect. Restart ./fz serve after a change.", ""]
    for s, keys in SPEC.items():
        out.append(f"[{s}]")
        for k, d, doc in keys:
            out += [f"# {doc}", f"# {k} = {json.dumps(d)}"]
        out.append("")
    return "\n".join(out)


SECTIONS = {
    "server": "The local server that `./fz serve` runs: the book, Flag, Ask and Fix.",
    "ask": "Ask: the side panel that answers questions about a highlighted passage.",
    "fix": "Fix: proposing a correction for a flag, in a private copy of the guide, shown as a diff you approve.",
    "write": "While `/fromzero-guide` writes a course: where it stops for you, the agents it hands work to, and how long pages may be.",
    "tools": "Programs the kit uses, when they aren't found by themselves.",
    "learner": "Your answers to the course form, saved so the next course doesn't ask again. Empty: it asks.",
}


def markdown():
    """docs/settings.md: every setting, its default and what it does (./fz config --markdown writes it)."""
    out = ["# Settings", "",
           "Every setting lives in one file, `my-guides/config.toml`, created on the first run with each setting commented",
           "out at its default. Uncomment a line to change it, then restart `./fz serve`. `./fz config` shows what's in",
           "effect (marking the ones you changed), and `./fz doctor` reports a typo or a wrong value.", "",
           "The one setting outside the file is where `my-guides/` itself is: `FZ_GUIDES=/path` (an environment variable,",
           "since the file lives there).", "",
           "This page is generated from `fromzero/config.py` by `./fz config --markdown`; edit the descriptions there.", ""]
    for s, keys in SPEC.items():
        out += [f"## [{s}]", "", SECTIONS.get(s, ""), "", "| Setting | Default | What it does |", "|---|---|---|"]
        for k, d, doc in keys:
            cell = doc.replace("|", "\\|")            # (no backslash inside an f-string: Python 3.9 forbids it)
            out.append(f"| `{k}` | `{json.dumps(d)}` | {cell} |")
        out.append("")
    return "\n".join(out)


def show():
    """./fz config: the settings in effect, marking the ones you changed."""
    print(f"{FILE}{'' if FILE.is_file() else ' (not created yet: all defaults)'}\n")
    for s, keys in SPEC.items():
        print(f"[{s}]")
        for k, d, _ in keys:
            v = C[s][k]
            print(f"  {k} = {json.dumps(v)}{'' if v == d else '   (yours)'}")
        print()
    for p in problems:
        print("problem:", p, file=sys.stderr)
