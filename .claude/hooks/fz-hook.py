#!/usr/bin/env python3
"""fz-hook.py: the kit's Claude Code hooks (wired up in .claude/settings.json). They read your guides and write only
small notes in .fz/hooks/.

  session-start   say what's next for each course in progress (from its plan.md Progress), warn when a personal skill (~/.claude/skills/<name>) would run instead of the kit's, and say
                  when .fz/scratch/ holds leftovers from earlier sessions (which courses, how big, how to delete)
  post-edit       after Claude writes or edits a file of a guide: the quick lint for that file; problems go back to
                  Claude at once (exit 2)
                  and a warning when another session edited the same guide in the last few minutes
  session-end     when a session ends (/clear, exit): its courses are free, so the next session isn't warned about it
  stop            when Claude is about to finish its turn: the full ./fz lint for every guide this session changed
                  since the last clean check. Problems block the stop once, with the list; the second time it lets
                  Claude stop and tells you, so it can never loop.

Several sessions can run at once (one course each): each keeps its own files in .fz/hooks/ and checks only the
guides it changed, so one session is never stopped by another session's unfinished work.
"""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from fromzero import build, lint  # noqa: E402

STATE = build.STATE / "hooks"


BUSY = 15 * 60                         # another session's edit this recent means it's working on that guide


def sid(session):
    return "".join(c for c in session if c.isalnum() or c == "-") or "x"


def mark(session):
    return STATE / f"checked-{sid(session)}"


def touched_file(session):
    return STATE / f"touched-{sid(session)}"


def touched(session):
    try:
        return set(touched_file(session).read_text().split())
    except OSError:
        return set()


def editing_file(slug):
    return STATE / f"editing-{slug}.json"


def other_session(slug, session):
    """The id of another session that edited this guide in the last BUSY seconds, or None."""
    try:
        e = json.loads(editing_file(slug).read_text())
    except (OSError, ValueError):
        return None
    if e.get("session") != session and time.time() - e.get("ts", 0) < BUSY:
        return e.get("session")
    return None


def note_edit(slug, session):
    """Record that this session changed this guide; returns a warning the first time another session is on it."""
    other = other_session(slug, session)
    seen = touched(session)
    warn = None
    if other and f"warned:{slug}" not in seen:
        warn = (f"another Claude session edited {slug} in the last {BUSY // 60} minutes. Two sessions writing the "
                "same course overwrite each other's work: stop, and ask the user which session should continue it.")
        seen.add(f"warned:{slug}")
    seen.add(slug)
    build.write_atomic(touched_file(session), "\n".join(sorted(seen)) + "\n")
    build.write_atomic(editing_file(slug), json.dumps({"session": session, "ts": int(time.time())}))
    return warn


def changed_guides(since, session):
    """Guides this session edited, plus guides changed some other way (a shell command) that no other session is on."""
    mine = {s for s in touched(session) if not s.startswith("warned:")}
    out = []
    for r in build.ROOTS:
        if not r.is_dir():
            continue
        for g in r.iterdir():
            if not (g.is_dir() and (g / "README.md").is_file()):
                continue
            if g.name in mine or (not other_session(g.name, session) and any(
                    f.stat().st_mtime > since for f in g.rglob("*") if f.is_file() and "captures" not in f.parts)):
                out.append(g.name)
    return out


def checked(session):
    """Guides are checked: count changes from now on (keep which guides another session was warned about)."""
    mark(session).touch()
    keep = sorted(t for t in touched(session) if t.startswith("warned:"))
    build.write_atomic(touched_file(session), "\n".join(keep) + "\n")


def prune():
    for f in STATE.glob("*"):                              # old sessions' files
        try:
            if time.time() - f.stat().st_mtime > 7 * 86400:
                f.unlink()
        except OSError:
            pass


def main():
    if os.environ.get("FZ_NO_HOOKS"):                    # Ask and Fix from the book (see fixer.py)
        return 0
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        data = json.load(sys.stdin)
    except ValueError:
        data = {}
    STATE.mkdir(parents=True, exist_ok=True)
    session = data.get("session_id", "")
    tp = Path(data.get("transcript_path") or "")
    if tp.parent.name == "subagents":                    # an agent of a session (measurer, walker): that session's own
        session = tp.parent.parent.name or session
    m = mark(session)

    if mode == "session-end":                            # /clear or exit: release the courses this session was on
        for f in STATE.glob("editing-*.json"):
            try:
                if json.loads(f.read_text()).get("session") == session:
                    f.unlink()
            except (OSError, ValueError):
                pass
        return 0

    if mode == "session-start":
        m.touch()                                          # guides changed after this are the session's
        prune()
        personal = Path.home() / ".claude" / "skills"
        clash = [d.name for d in (ROOT / ".claude" / "skills").iterdir() if (personal / d.name).exists()]
        msgs = []
        if clash:
            msgs.append(f"Your personal skill{'s' * (len(clash) > 1)} {', '.join('/' + c for c in clash)} in "
                        f"{personal} will run instead of this kit's. Rename or remove "
                        f"{'them' if len(clash) > 1 else 'it'} (./fz doctor explains).")
        for slug, nxt in build.next_steps():
            msgs.append(f"Next for {slug}: {nxt}. Type /fromzero-guide to carry on.")
        scratch = build.scratch_dirs()
        if scratch:
            total = build.human(sum(n for _, n in scratch))
            msgs.append(f"Scratch left in .fz/scratch/ ({total}): {', '.join(s for s, _ in scratch)}. Safe to delete "
                        "once its course's Progress no longer lists it under left running: ./fz clean <slug> --yes")
        if msgs:
            msg = "\n".join(msgs)
            print(json.dumps({"systemMessage": msg, "hookSpecificOutput": {"hookEventName": "SessionStart",
                                                                          "additionalContext": msg}}))
        return 0

    if mode == "post-edit":
        path = (data.get("tool_input") or {}).get("file_path")
        if not path or build.STATE.resolve() in Path(path).resolve().parents:   # .fz/ (scratch, builds): never a guide
            return 0
        if not m.exists():                                 # resumed session: the stop check covers edits from now
            m.touch()
        slug, probs = lint.check_file(path)
        warn = note_edit(slug, session) if slug else None
        if warn:
            print(f"fromzero: {warn}", file=sys.stderr)
        if probs:
            print(f"fromzero lint, {slug}: fix these now (a line with lint-ok is skipped, for a real exception):\n"
                  f"{lint.fmt(probs)}", file=sys.stderr)
        return 2 if warn or probs else 0

    if mode == "stop":
        if not m.exists():                                 # resumed session or no session-start: start from now
            m.touch()
            return 0
        slugs = changed_guides(m.stat().st_mtime, session)
        if not slugs:
            return 0
        report = {s: lint.check_guide(s) for s in slugs}
        bad = {s: p for s, p in report.items() if p}
        if not bad:
            checked(session)
            return 0
        text = "\n".join(f"{s}: {len(p)} problem{'s' * (len(p) != 1)}\n{lint.fmt(p)}" for s, p in bad.items())
        if data.get("stop_hook_active"):                   # already sent back once: let it stop, tell the user
            checked(session)
            print(json.dumps({"systemMessage": f"./fz lint still reports problems:\n{text}"}))
            return 0
        print(f"Before you stop, ./fz lint found problems in what you changed. Fix them (or mark a real exception "
              f"with lint-ok and say why), then finish:\n{text}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
