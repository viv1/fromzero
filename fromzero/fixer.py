"""The fix worker: turns "Fix now" requests made in the book into proposals, and approved proposals into
applied fixes. Runs as a thread inside the server.

  requested  the reader pressed "Fix now" on a flag (or "Flag / fix this" in an Ask thread)
  working    Claude Code runs headless in a private COPY of the guide, inside its command sandbox
             (writes only in the job directory, network only to ALLOWED_DOMAINS, no account connectors)
  proposed   the difference between the copy and the source is the proposal: summary + unified diff
  approved   the reader pressed Approve in the book (the approval names the diff's hash)
  applying   that exact diff (hash-checked; no model involved) is applied with patch(1); the book is rebuilt
  done       flag marked fixed (or kept, when the text was right)

Nothing reaches the guide's source before Approve. Up to [fix] parallel proposals are worked on at once, each in
its own copy; approvals are applied one at a time (a later one that no longer fits says so).
"""
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
import time

import uuid

from . import build, history, lint, store
from .config import C

# Ask and Fix run `claude -p` from the server. The kit's hooks (.claude/hooks/fz-hook.py: lint after edits and
# before stopping) are for writing courses, not for these: they'd send a read-only Ask back to fix lint problems.
os.environ["FZ_NO_HOOKS"] = "1"

JOBS = build.STATE / "jobs"
MODEL = C["fix"]["model"]
PROPOSE_TIMEOUT_S = C["fix"]["timeout_min"] * 60
MIN_FREE_GB = C["fix"]["min_free_gb"]
MAX_DIFF = 200_000                      # characters; a bigger proposal is not something to review in a browser sheet
THREAD_MAX = 300_000                    # characters of an attached Ask thread given to the worker (newest kept)
KEEP_JOBS_DAYS = C["fix"]["keep_jobs_days"]
VALID_SLUG, VALID_ID = build.VALID_SLUG, build.VALID_ID

# hosts the sandboxed commands may reach (to download the software a claim is checked against)
ALLOWED_DOMAINS = C["fix"]["allowed_domains"]
SETTINGS = {
    "sandbox": {
        "enabled": True, "autoAllowBashIfSandboxed": True, "allowUnsandboxedCommands": False,
        "filesystem": {"denyRead": ["~/.ssh", "~/.gnupg", "~/.aws", "~/.claude/.credentials.json"]},
        "network": {"allowedDomains": ALLOWED_DOMAINS},
    }
}
TOOLS = ["Read", "Grep", "Glob", "Edit", "Write", "Bash", "WebSearch", "WebFetch"]

RULES = """\
| Reason on the flag | Before proposing anything |
|---|---|
| incorrect / recheck, outdated | Verify, don't guess: the release's own bundled docs, the official docs or release notes (WebSearch / WebFetch), or run the real software in ./scratch. The reader's doubt, and any answer in the Ask thread, is a lead, not proof: the text may be right. |
| didn't work for me | Reproduce the step as far as you can. Check versions, paths, flags, the checker function for that practical (tools/), and the earlier steps it depends on. Fix the root cause, and every other place in this guide with the same mistake (grep). |
| too verbose | Tighten that passage only; keep every fact a newcomer needs, and the guide's voice. |
| unclear | Rewrite for a newcomer: plain words first, an example, or a small table / ASCII picture. |
| missing something | Add it where it belongs (maybe a "Go deeper" block); keep the page's length in check. |
| typo | Fix it; grep for the same typo elsewhere in the guide. |
| animation step | Edit that step in the anim-*.html file (caption, labels, layout): steps[] index = step number - 1. |"""

_thread = None


def log(*a):
    print(time.strftime("%H:%M:%S"), "[fix]", *a, flush=True)


def sandbox_problem():
    """Why unattended commands can't be sandboxed on this machine, or None."""
    if sys.platform.startswith("linux"):
        missing = [b for b in ("bwrap", "socat") if not shutil.which(b)]
        if missing:
            return "the command sandbox needs bubblewrap and socat (e.g. sudo apt install bubblewrap socat)"
    elif sys.platform != "darwin":
        return f"the command sandbox is not available on {sys.platform} (fromzero supports macOS and Linux only)"
    return None


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


LINT = f"{build.ROOT}/fz lint"   # one plain command (the launcher picks the kit's Python), allowed without asking below


def build_prompt(f, thread):
    slug, rel = f["guide"], build.source_rel(f.get('page'), f.get('anim'))
    p = [f"""You are the unattended correction worker for a collection of technical learning guides (mdbook).
While reading the guide "{slug}" in the browser, the reader flagged a passage and asked for a fix. Nobody is at
the keyboard: work on your own and never ask a question. The reader will see your proposal (a summary plus the diff of
your edits) in the book, and nothing changes in the guide unless they approve it.

Your working directory:
  ./{slug}/         a private COPY of the guide's source. Make your edits here, and only here.
  ./scratch/        for anything temporary: downloads, installs, test output, screenshots.
  ./proposal.json   write this last (format below).
Other guides can be read (not changed) with cat/grep in Bash under {' and '.join(str(r) + '/' for r in build.ROOTS)}. Commands run in a sandbox:
they can write only below the working directory and reach only a short list of download hosts (Apache, PyPI,
GitHub, Maven...). WebSearch and WebFetch work for documentation.

## The flag
- page: {f.get('page') or 'index.html'}   source file: ./{slug}/{rel}{'' if (build.guide_dir(slug) / rel).is_file() else '   (not found: search for it)'}
- section: {f.get('heading') or '-'}
- reasons the reader ticked: {', '.join(f.get('tags') or []) or '(none)'}"""]
    if f.get("anim"):
        p.append(f"- this is step {f.get('step')} of the animation {f['anim']}; its caption is the flagged text")
    p.append("- flagged text (as rendered):\n<flagged>\n" + f["selected"] + "\n</flagged>")
    if f.get("before") or f.get("after"):
        p.append(f"- rendered text just before it: <before>{f.get('before', '')}</before>\n- and just after: <after>{f.get('after', '')}</after>")
    p.append("- the reader's note (their instruction, when they gave one):\n<note>\n" + (f.get("note") or "(none)") + "\n</note>")
    group = [g for g in (store.flags() if (f.get("fix") or {}).get("group") else [])
             if g.get("id") in f["fix"]["group"] and g.get("status") != "withdrawn"]
    if group:
        p[0] = p[0].replace("the reader flagged a passage and asked for a fix",
                            f"the reader flagged {len(group) + 1} passages and asked for one combined fix")
        p.append("This is flag 1 of a combined fix: settle it and every flag below in one set of edits, so they fit together.")
        for n, g in enumerate(group, 2):
            grel = build.source_rel(g.get("page"), g.get("anim"))
            p.append(f"## Flag {n}\n- page: {g.get('page') or 'index.html'}   source file: ./{slug}/{grel}\n"
                     f"- section: {g.get('heading') or '-'}\n- reasons the reader ticked: {', '.join(g.get('tags') or []) or '(none)'}"
                     + (f"\n- this is step {g.get('step')} of the animation {g['anim']}" if g.get("anim") else "")
                     + "\n- flagged text (as rendered):\n<flagged>\n" + g.get("selected", "") + "\n</flagged>"
                     + "\n- the reader's note:\n<note>\n" + (g.get("note") or "(none)") + "\n</note>")
    if thread and thread.get("messages"):
        msgs = "\n\n".join(f"[{'reader' if m['role'] == 'user' else 'assistant'}]\n{m['text']}" for m in thread["messages"])
        p.append("## The discussion that led to this request\nThe reader discussed the passage with an assistant that could only "
                 "read the guide (it could not run or look up anything). Its conclusions are leads to verify.\n<thread>\n"
                 + msgs[-THREAD_MAX:] + "\n</thread>")
    fix = f.get("fix") or {}
    if fix.get("previous"):
        p.append("## Your earlier proposal, which the reader wants changed\nSummary: " + fix["previous"].get("summary", "")
                 + "\n<earlier_diff>\n" + fix["previous"].get("diff", "")[:30_000] + "\n</earlier_diff>\n"
                 "The reader's comment on it:\n<comment>\n" + (fix.get("note") or "(none)") + "\n</comment>\n"
                 "The copy in front of you is the unchanged source: make the edits again, taking the comment into account.")
    p.append(f"""## How to work
{RULES}

- Read the whole section around the flagged text first, not just the flagged lines.
- Smallest change that settles the flag. Don't restyle or reorganise what wasn't flagged. Keep the guide's voice.
- Keep a lesson's text, its animation, its practical, the checker and the hidden solutions consistent with each other.
- If you run software to check a claim: keep it in ./scratch, bounded (about 10 minutes, 2 GB), and stop every process
  you started before you finish. Never say you ran or measured something you didn't.
- If the text is right as it is, change nothing (or add one small clarification so the next reader doesn't doubt it).
- If you cannot verify a factual claim either way, don't change the facts: say so in "checked".
- The sandbox can't reach the reader's lab (their Docker containers, VMs or machines) or their files. For a "didn't
  work for me" flag, reproduce what you can here (run the same commands, the same software version) and say in
  "reproduced" whether you saw the problem yourself; if you couldn't, say what you couldn't run and why.
- Evidence: if ./{slug}/plan.md exists, every number in the prose must be in a capture (./{slug}/captures/, first
  line `$ <the exact command>`, the rest its real output) or in ./{slug}/evidence.md (arithmetic `- N = a × b`, a
  link or `source:`, or `example:`). A changed or new number, output block or explanation of a cause needs a new
  capture you made by running it here, or an evidence.md line. If you couldn't run it, don't change the facts:
  say "not verified: <why>" in "checked".
- Before you finish, run the guide's checks on your copy and fix what your edits broke:
    {LINT} --dir ./{slug}
  Problems that were there before your edits are not yours to fix (say so in "also" if they matter).
- Do not build the book, and leave no files in ./{slug}/ other than your real edits (new captures are edits).

## Finish
Write ./proposal.json (valid JSON, plain text values, no markdown headings):
{{"verdict": "change" or "keep",
  "summary": "1-3 sentences for the reader: what changes and why, or why the text stays as it is. Start with what
              changes ('Lesson 3: the 2 weeks count from the pack's age...'), not with a reply to the reader
              ('You're right', 'Good catch'). For a combined fix, one numbered line per flag: '1. ... 2. ...'",
  "checked": "how you verified it, concretely: what you ran, or which document and version. Or 'not verified: <why>'",
  "also": "the same problem elsewhere, or follow-ups the reader should know about; empty string if none",
  "reproduced": "for a 'didn't work for me' flag: 'yes', or 'no: <what you couldn't run and why>'; otherwise empty"}}""")
    return "\n".join(p)


def tool_line(block):
    name, inp = block.get("name", ""), block.get("input") or {}
    if name == "Bash":
        return "running: " + (inp.get("description") or inp.get("command") or "")[:120]
    if name in ("Read", "Edit", "Write"):
        verb = {"Read": "reading", "Edit": "editing", "Write": "writing"}[name]
        return f"{verb} {os.path.basename(inp.get('file_path', ''))}"
    if name in ("Grep", "Glob"):
        return "searching the guide: " + str(inp.get("pattern", ""))[:80]
    if name == "WebSearch":
        return "searching the web: " + str(inp.get("query", ""))[:100]
    if name == "WebFetch":
        return "reading " + str(inp.get("url", ""))[:120]
    return name


def claude_cmd(claude, prompt, model, tools, allowed, *extra):
    """The command line Ask and Fix share: only the listed tools (and only `allowed` without asking), none of the
    user's own settings, skills, plugins or MCP servers (their account's connectors), streamed JSON output."""
    return [claude, "-p", prompt, "--model", model, "--restricted", "--tools", ",".join(tools), "--allowedTools", *allowed,
            "--strict-mcp-config", "--disable-slash-commands", "--output-format", "stream-json", "--verbose", *extra]


def run_claude(fid, prompt, cwd, settings, session, resume=False):
    """Run the worker (or, resume=True, continue its session); returns (error or None, the final result event or None)."""
    claude = shutil.which("claude")
    if not claude:
        return "Claude Code (the `claude` command) is not installed on this machine", None
    cmd = claude_cmd(claude, prompt, MODEL, TOOLS, ["Read", "Grep", "Glob", "WebSearch", "WebFetch", f"Bash({LINT}:*)"],
                     "--settings", str(settings), "--permission-mode", "acceptEdits", "--permission-prompts", "none",
                     "--resume" if resume else "--session-id", session)
    logf = open(cwd.parent / "claude.log", "a")
    proc = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=logf,
                            text=True, start_new_session=True)
    timed_out = threading.Event()

    def kill():
        timed_out.set()
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    killer = threading.Timer(PROPOSE_TIMEOUT_S, kill)
    killer.start()
    last_sent, final = 0.0, None
    try:
        for line in proc.stdout:
            logf.write(line)
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if ev.get("type") == "assistant":
                for b in ev.get("message", {}).get("content", []):
                    if b.get("type") == "tool_use" and time.time() - last_sent > 5:
                        last_sent = time.time()
                        store.set_fix(fid, progress=tool_line(b))
            elif ev.get("type") == "result":
                final = ev
        proc.wait()
    finally:
        killer.cancel()
        try:
            os.killpg(proc.pid, signal.SIGKILL)              # anything the run left behind (servers started for a check)
        except ProcessLookupError:
            pass
        logf.close()
    if timed_out.is_set():
        return f"timed out after {PROPOSE_TIMEOUT_S // 60} minutes", final
    if final is None:
        return "Claude Code exited without a result (is it logged in? run `claude` once in a terminal; details in .fz/jobs/<flag id>/claude.log)", None
    if final.get("is_error"):
        return str(final.get("result") or "Claude Code reported an error")[:600], final
    return None, final


def _key(rel, msg):
    """A lint problem without what an unrelated edit moves: its line, and the counts in a length problem."""
    return str(rel), re.sub(r"[\d,]+", "#", msg) if " words" in msg else msg


def lint_keys(g):
    return {_key(rel, msg) for rel, n, msg in lint.check_guide(g.name, anims=False, g=g)}


def new_problems(before, g):
    """Lint problems in g (the edited copy) that the guide didn't have before the edits."""
    return [p for p in lint.check_guide(g.name, anims=False, g=g) if _key(p[0], p[2]) not in before]


def merge_usage(a, b):
    """Two runs of one proposal: add up what they took."""
    if not a:
        return b
    out = dict(b or a)
    for k in ("duration_ms", "num_turns", "total_cost_usd"):
        if isinstance(a.get(k), (int, float)) and isinstance((b or {}).get(k), (int, float)):
            out[k] = a[k] + b[k]
    return out


def propose(f):
    fid, slug = f["id"], f["guide"]
    src = build.guide_dir(slug)

    def fail(msg):
        log(f"[{fid}] proposal failed: {msg}")
        store.set_fix(fid, state="failed", stage="propose", error=msg)

    if not VALID_ID.match(fid) or not VALID_SLUG.match(slug) or not src.is_dir():
        return fail(f"no guide source for {slug} in my-guides/, samples/ or community/")
    problem = sandbox_problem()
    if problem:
        return fail(problem)
    JOBS.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(JOBS).free / 2**30
    if free < MIN_FREE_GB:
        return fail(f"only {free:.1f} GB of disk free")
    log(f"[{fid}] proposing ({slug}, {f.get('page')})")
    store.set_fix(fid, state="working", stage="propose", progress="starting", error="")

    job = JOBS / fid
    shutil.rmtree(job, ignore_errors=True)
    (job / "work" / "scratch").mkdir(parents=True)
    ignore = shutil.ignore_patterns("node_modules", ".venv", "__pycache__", "*.pyc", ".state", "dist", "*.log")
    shutil.copytree(src, job / "orig" / slug, symlinks=True, ignore=ignore)
    shutil.copytree(src, job / "work" / slug, symlinks=True, ignore=ignore)
    settings = job / "settings.json"
    settings.write_text(json.dumps(SETTINGS))
    thread = store.thread_load(f["thread_id"]) if f.get("thread_id") else None
    prompt = build_prompt(f, thread)
    (job / "prompt.txt").write_text(prompt)

    session = str(uuid.uuid4())
    err, final = run_claude(fid, prompt, job / "work", settings, session)
    try:
        if err:
            return fail(err)
        # the guide's checks, on the copy: what the edits broke (problems the guide had before aren't the fix's)
        before = lint_keys(job / "orig" / slug)
        broke = new_problems(before, job / "work" / slug)
        if broke:
            store.set_fix(fid, progress="fixing what the checks found")
            log(f"[{fid}] lint: {len(broke)} new problem(s); asking the worker to fix them")
            err, final2 = run_claude(fid, "The guide's checks found problems your edits introduced. Fix them in "
                                     f"./{slug} (don't undo the fix), run the checks again, and update ./proposal.json:\n"
                                     + lint.fmt(broke), job / "work", settings, session, resume=True)
            if err:
                return fail(err)
            final = merge_usage(final, final2)
            broke = new_problems(before, job / "work" / slug)
            if broke:
                return fail("the proposal breaks the guide's checks (./fz lint), so it wasn't offered:\n" + lint.fmt(broke)[:1500])
        try:
            meta = json.loads((job / "work" / "proposal.json").read_text())
        except (OSError, json.JSONDecodeError) as e:
            return fail(f"the run ended without a readable proposal.json ({e})")
        d = subprocess.run(["diff", "-ruN", "-x", ".claude", "-x", "__pycache__", f"orig/{slug}", f"work/{slug}"],
                           cwd=job, capture_output=True, text=True, errors="replace")
        if d.returncode > 1:
            return fail("diff failed: " + d.stderr[:300])
        diff = d.stdout
        if re.search(r"^Binary files .* differ$", diff, re.M):
            return fail("the proposal changes a binary file, which can't be shown or applied from the book: run /fromzero-fix in Claude Code")
        if len(diff) > MAX_DIFF:
            return fail(f"the proposal is too large to review in the book ({len(diff) // 1000} KB of diff): run /fromzero-fix in Claude Code")
        (job / "patch.diff").write_text(diff)
        files = [m[len(f"work/{slug}/"):] for m in re.findall(r"^\+\+\+ (\S+)", diff, re.M)]
        proposal = {
            "verdict": "change" if diff.strip() else "keep",
            "summary": numbered(str(meta.get("summary", "")))[:2000], "checked": str(meta.get("checked", ""))[:2000],
            "also": str(meta.get("also", ""))[:2000], "reproduced": str(meta.get("reproduced", ""))[:600],
            "diff": diff, "files": files, "hash": sha(diff),
            "sample": src.parent in build.KIT,                  # the kit's guide: approving copies it into my-guides/
            "evidence": [p for p in files if p.startswith("captures/") or p == "evidence.md"],
            "checks": "pass",                                   # ./fz lint found nothing new on the edited copy
        }
        for key, field, conv in (("took_s", "duration_ms", lambda v: round(v / 1000)), ("turns", "num_turns", int),
                                 ("cost_usd", "total_cost_usd", lambda v: round(float(v), 2))):
            if isinstance(final.get(field), (int, float)):     # what the run cost, shown with the proposal
                proposal[key] = conv(final[field])
        (job / "proposal.json").write_text(json.dumps(proposal, ensure_ascii=False, indent=1))
        store.set_fix(fid, state="proposed", stage="propose", progress="", proposal=proposal, status="proposed",
                      resolution=("Proposed: " if diff.strip() else "Proposed to keep as is: ") + proposal["summary"])
        log(f"[{fid}] proposed: {proposal['verdict']}, {len(files)} file(s), {len(diff)} chars of diff")
    finally:
        shutil.rmtree(job / "orig", ignore_errors=True)
        shutil.rmtree(job / "work", ignore_errors=True)


def numbered(summary):
    """A combined fix's summary '1. ... 2. ...' written on one line: one point per line, so it shows as a list."""
    s = summary.strip()
    return re.sub(r"\s+(?=\d{1,2}\.\s)", "\n", s) if re.match(r"1\.\s", s) else s


def run(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=600)
    return r.returncode, (r.stdout + r.stderr)[-1500:]


def apply(f):
    fid, slug = f["id"], f["guide"]
    fix = f.get("fix") or {}
    src = build.guide_dir(slug)
    job = JOBS / fid

    def fail(msg):
        log(f"[{fid}] apply failed: {msg}")
        store.set_fix(fid, state="failed", stage="apply", error=msg)

    if not VALID_ID.match(fid) or not VALID_SLUG.match(slug) or not src.is_dir():
        return fail(f"no guide source for {slug} in my-guides/, samples/ or community/")
    try:
        diff = (job / "patch.diff").read_text()
        proposal = json.loads((job / "proposal.json").read_text())
    except (OSError, json.JSONDecodeError):
        return fail("this proposal's files are gone: press Fix now to get a new one")
    if sha(diff) != fix.get("approved_hash") or sha(diff) != proposal.get("hash"):
        return fail("the approved proposal is not the one that was made: press Fix now to get a new one")
    log(f"[{fid}] applying ({slug})")
    store.set_fix(fid, state="applying", stage="apply", progress="applying the change", error="")

    if not diff.strip():                                     # the text was right: nothing to change
        store.set_fix(fid, state="done", progress="", status="kept", resolution=proposal["summary"])
        for g in fix.get("group") or []:
            store.change(g, lambda i: i.update(status="kept", resolution=proposal["summary"],
                                              fix={"state": "done", "ts": int(time.time()), "lead": fid}))
        return log(f"[{fid}] kept")

    if src.parent in build.KIT:
        src_kind = "sample" if src.parent == build.SAMPLES else "community guide"
        # samples/ and community/ belong to the kit (git pull updates them): the first approved fix makes the guide yours, in my-guides/
        build.ensure_mine()
        shutil.copytree(src, build.MINE / slug, symlinks=True)
        src = build.MINE / slug
        log(f"[{fid}] copied {slug} from the kit into my-guides/ (your copy now hides the kit's)")
        version(slug, f"copied from the kit's {src_kind}")
    else:
        history.save_pending(slug, "a fix")                     # your own edits get their own version, not the fix's

    patch = ["patch", "-p2", "-s", "-f", "-E", "-d", str(src), "-i", str(job / "patch.diff")]
    rc, out = run(patch + ["--dry-run"], cwd=job)
    if rc == 0:
        rc, out = run(patch, cwd=job)
        if rc != 0:
            return fail("patch failed half-way; check the guide's source: " + out[-300:])
    else:
        rc2, _ = run(patch + ["-R", "--dry-run"], cwd=job)
        if rc2 != 0:                                         # neither applies nor is already applied
            return fail("the guide's source changed since this proposal was made: press Fix now to get a new one")
        log(f"[{fid}] patch already applied; rebuilding")

    store.set_fix(fid, progress="rebuilding the book")
    guide = next((g for g in build.discover() if g["slug"] == slug), None)
    ok, msg = build.build_one(guide) if guide else (False, "guide not found")
    if not ok:
        run(patch + ["-R"], cwd=job)
        return fail("the book did not build with this change, so it was undone: " + msg[-400:])
    drop_preview(fid)
    group = fix.get("group") or []
    rev = version(slug, f"fix: {short(proposal['summary'])} (flag {fid}" + (f" + {len(group)} more: {', '.join(group)})" if group else ")"))
    store.set_fix(fid, state="done", progress="", status="fixed", resolution=proposal["summary"], version=rev)
    if group:
        def fn(items):
            for i in items:
                if i.get("id") in group and (i.get("fix") or {}).get("lead") == fid:
                    i["fix"] = {"state": "done", "ts": int(time.time()), "lead": fid, "version": rev}
                    i["status"], i["resolution"] = "fixed", "Fixed together with the other flags on this page: " + proposal["summary"]
                    i["resolved_ts"] = int(time.time())
        store.change_many(fn)
    log(f"[{fid}] fixed" + (f" with {len(group)} more flag(s)" if group else "") + (f", version {rev}" if rev else ""))


OPENER = re.compile(r"^(?:(?:you(?:'re| are)|your (?:note|flag|point|comment|reading)(?: is)?|that's|this is)\s+"
                    r"(?:quite |absolutely |exactly )?(?:right|correct)|good (?:catch|point|eye)|agreed|correct|right|"
                    r"indeed|yes|true|well spotted)\b(?:\s*[:,\u2014-]\s*|[^.!?:\n]{0,40}[.!]\s+)", re.I)   # "Good catch: ..." or "You're right."


def short(text, n=200):
    """The summary's first sentence, or its first n characters cut at a word, for a version's message. A first
    sentence that only agrees with the reader ("You're right.") is skipped: the message says what changed."""
    text = text.strip()
    for _ in range(2):
        rest = OPENER.sub("", text, count=1)
        if rest == text or not rest.strip():
            break
        text = rest
    text = re.sub(r"^1\.\s+", "", text)                    # a combined fix's summary: its first point
    text = text[:1].upper() + text[1:]
    first = re.split(r"(?<=[.!?])\s", text.strip(), 1)[0]
    if len(first) <= n:
        return first
    return first[:n].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def version(slug, message):
    try:
        return history.save(slug, message)
    except RuntimeError as e:                                # no git: the fix still stands, just without a version
        log(f"no version saved: {e}")
        return None


PREVIEWS = build.SITE / "_preview"


def preview(f):
    """Build the guide with a proposal applied, as a separate book under /_preview/<flag id>/ (with a banner, without
    the reader's buttons), so the reader sees the change rendered before approving it. Returns (url, error)."""
    fid, slug = f["id"], f["guide"]
    fix = f.get("fix") or {}
    p = fix.get("proposal") or {}
    src = build.guide_dir(slug)
    job = JOBS / fid
    if fix.get("state") != "proposed" or not p.get("hash"):
        return None, "there is no proposal to preview"
    page = f.get("page") or "index.html"
    out = PREVIEWS / fid
    with build.locked(f"preview-{fid}"):
        stamp = out / ".proposal"
        if stamp.is_file() and stamp.read_text() == p["hash"]:
            return f"/_preview/{fid}/{page}", None              # built already, for this proposal
        try:
            diff = (job / "patch.diff").read_text()
        except OSError:
            return None, "this proposal's files are gone: press Fix now to get a new one"
        if sha(diff) != p["hash"]:
            return None, "the proposal changed: reload and look at it again"
        copy = job / "preview" / slug
        shutil.rmtree(job / "preview", ignore_errors=True)
        ignore = shutil.ignore_patterns("node_modules", ".venv", "__pycache__", "*.pyc", ".state", "dist", "*.log")
        shutil.copytree(src, copy, symlinks=True, ignore=ignore)
        try:
            rc, out_ = run(["patch", "-p2", "-s", "-f", "-E", "-d", str(copy), "-i", str(job / "patch.diff")], cwd=job)
            if rc != 0:
                return None, "the guide changed since this proposal was made, so it can't be previewed: press Fix now to get a new one"
            guide = next((g for g in build.discover() if g["slug"] == slug), None)
            if not guide:
                return None, "guide not found"
            ok, msg = build.build_preview(guide, copy, fid)
            if not ok:
                return None, "the preview didn't build: " + msg[-400:]
            stamp.write_text(p["hash"])
            return f"/_preview/{fid}/{page}", None
        finally:
            shutil.rmtree(job / "preview", ignore_errors=True)


def version_page(changed, page):
    """The book page to open a version's preview on: the reader's page if the version changed it, else the first
    page it changed (an animation or other file: the page in its folder)."""
    src = build.source_rel(page)
    if src in changed or not changed:
        return page or "index.html"
    for c in changed:
        d, name = os.path.split(c)
        if name == "README.md":
            return os.path.join(d, "index.html")
        if name.endswith(".md"):
            return os.path.join(d, name[:-3] + ".html")
    d = os.path.dirname(changed[0])
    return os.path.join(d, "concepts.html") if d.startswith("chapters/") else os.path.join(d, "index.html") if d else "index.html"


def version_preview(slug, rev, page):
    """Build the guide as it was at version `rev` as a separate book under /_preview/v-<slug>-<rev>/ (with a banner),
    so a change that's already applied can be seen rendered. Returns (url, error)."""
    if not VALID_SLUG.match(slug) or not re.fullmatch(r"[0-9a-f]{4,40}", rev or ""):
        return None, "invalid guide or version"
    key = f"v-{slug}-{rev}"
    out = PREVIEWS / key
    tmp = JOBS / ("_" + key)
    with build.locked(f"preview-{key}"):
        try:
            shutil.rmtree(tmp, ignore_errors=True)
            copy, changed = history.export(slug, rev, tmp)
        except (RuntimeError, ValueError) as e:
            return None, str(e)
        try:
            target = version_page(changed, page)
            if not (out / ".built").is_file():
                guide = next((g for g in build.discover() if g["slug"] == slug), None)
                if not guide:
                    return None, "guide not found"
                ok, msg = build.build_preview(guide, copy, key)
                if not ok:
                    return None, "that version didn't build: " + msg[-400:]
                (out / ".built").write_text(rev)
            if not (out / target).is_file():
                target = "index.html"
            return f"/_preview/{key}/{target}", None
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


def drop_preview(fid):
    shutil.rmtree(PREVIEWS / fid, ignore_errors=True)


def undo(f):
    """Take an applied fix out again: only what its version changed, keeping everything after it. The flag opens
    again, so it can be left or fixed differently."""
    fid, slug = f["id"], f["guide"]
    fix = f.get("fix") or {}
    rev, summary = fix.get("version"), (fix.get("proposal") or {}).get("summary", "")
    store.set_fix(fid, state="undoing", progress="taking the fix out", undo_error="")
    try:
        new = history.undo(slug, rev or "", f"undid fix {rev}: {short(summary)} (flag {fid})")
    except (RuntimeError, ValueError) as e:
        log(f"[{fid}] undo failed: {e}")
        return store.set_fix(fid, state="done", progress="", undo_error=str(e)[:600])
    guide = next((g for g in build.discover() if g["slug"] == slug), None)
    ok, msg = build.build_one(guide) if guide else (False, "guide not found")
    now = int(time.time())

    def fn(i):
        i["fix"] = {"state": "undone", "ts": now, "undone": {"version": rev, "by": new, "summary": summary},
                    **({"error": "the book didn't rebuild: " + msg[-300:]} if not ok else {})}
        i["status"] = "open"
        i["resolution"] = ""
    store.change(fid, fn)

    def reopen(items):                                       # a combined fix: its other flags are open again too
        for i in items:
            if (i.get("fix") or {}).get("lead") == fid and (i.get("fix") or {}).get("version") == rev:
                i["fix"] = {"state": "undone", "ts": now, "undone": {"version": rev, "by": new, "summary": summary}}
                i["status"], i["resolution"] = "open", ""
    store.change_many(reopen)
    log(f"[{fid}] undone: version {rev} taken out as {new}")


def prune():
    cutoff = time.time() - KEEP_JOBS_DAYS * 86400
    for root in (JOBS, PREVIEWS):
        for d in root.iterdir() if root.is_dir() else []:
            if d.is_dir() and d.stat().st_mtime < cutoff:
                shutil.rmtree(d, ignore_errors=True)


def loop():
    for f in store.flags():                                  # whatever a previous run of the server left half-done
        st = (f.get("fix") or {}).get("state")
        if st in ("working", "applying"):
            store.set_fix(f["id"], state="requested" if st == "working" else "approved")
        elif st == "undoing":                                # stopped half-way: don't repeat it blindly
            store.set_fix(f["id"], state="done", progress="", undo_error="the server stopped while undoing this fix: "
                          "./fz history shows whether it was taken out")
    prune()
    busy = set()                                             # flags being proposed right now, in pool threads
    pool = ThreadPoolExecutor(max(1, int(C["fix"]["parallel"])), thread_name_prefix="fix")

    def guarded(job, f):
        try:
            job(f)
        except Exception as e:                               # one bad job must not stop the worker
            log(f"error: {type(e).__name__}: {e}")
            store.set_fix(f["id"], state="failed", error=f"internal error: {type(e).__name__}: {e}"[:600])
        finally:
            busy.discard(f["id"])

    while True:
        try:
            jobs = [f for f in store.flags() if f.get("status") != "withdrawn" and f["id"] not in busy]
            for f in [f for f in jobs if (f.get("fix") or {}).get("state") in ("approved", "undo")]:
                guarded(apply if f["fix"]["state"] == "approved" else undo, f)   # quick, one at a time, here
            free = max(1, int(C["fix"]["parallel"])) - len(busy)
            for f in [f for f in jobs if (f.get("fix") or {}).get("state") == "requested"][:max(0, free)]:
                busy.add(f["id"])                            # proposals: up to [fix] parallel at once
                pool.submit(guarded, propose, f)
        except Exception as e:
            log(f"error: {type(e).__name__}: {e}")
        time.sleep(2)


def start():
    global _thread
    _thread = threading.Thread(target=loop, name="fixer", daemon=True)
    _thread.start()


def running():
    return _thread is not None and _thread.is_alive()
