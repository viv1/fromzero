"""Reader state, as plain files: flags (.fz/feedback.jsonl), Ask threads (.fz/threads/<id>.json) and progress
(my-guides/progress.json, so it can be committed with your guides and follow you to another machine)."""
import json
import threading
import time

from . import build
from .build import STATE

FEEDBACK = STATE / "feedback.jsonl"
THREADS = STATE / "threads"
_THREAD_LOCK = threading.RLock()


class _Lock:
    """Threads of the server and other processes (./fz flags in a Claude session) take turns; re-entrant."""
    depth = 0

    def __enter__(self):
        _THREAD_LOCK.acquire()
        if self.depth == 0:
            self._cm = build.locked("store")
            self._cm.__enter__()
        self.depth += 1

    def __exit__(self, *exc):
        self.depth -= 1
        try:
            if self.depth == 0:
                self._cm.__exit__(*exc)
        finally:
            _THREAD_LOCK.release()


LOCK = _Lock()
STATUSES = {"open", "proposed", "fixed", "kept", "withdrawn"}


def flags():
    if not FEEDBACK.exists():
        return []
    out = []
    for line in FEEDBACK.read_text().splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def write(items):
    FEEDBACK.parent.mkdir(parents=True, exist_ok=True)
    build.write_atomic(FEEDBACK, "".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items))


def add(item):
    with LOCK:
        write(flags() + [item])


def change(fid, fn):
    """Apply fn(item) to one flag and save. Returns the item, or None when there is no such flag."""
    with LOCK:
        items = flags()
        for i in items:
            if i.get("id") == fid:
                fn(i)
                write(items)
                return i
    return None


def change_many(fn):
    """Apply fn(items) to the whole list of flags and save it, under the lock (for a combined fix)."""
    with LOCK:
        items = flags()
        out = fn(items)
        write(items)
        return out


def set_status(fid, status, resolution=None):
    def fn(i):
        i["status"] = status
        if resolution:
            i["resolution"] = resolution
        i["resolved_ts"] = int(time.time()) if status != "open" else None
    return change(fid, fn)


def set_fix(fid, status=None, resolution=None, **fields):
    """Update the fix part of a flag (state, stage, progress, error, proposal) and optionally its status."""
    def fn(i):
        fix = i.get("fix") or {}
        fix.update(fields)
        fix["ts"] = int(time.time())
        i["fix"] = fix
        if status is not None:
            i["status"] = status
            i["resolved_ts"] = int(time.time()) if status != "open" else None
        if resolution is not None:
            i["resolution"] = resolution
    return change(fid, fn)


def thread_path(tid):
    return THREADS / f"{tid}.json"


def thread_load(tid):
    try:
        return json.loads(thread_path(tid).read_text())
    except (OSError, json.JSONDecodeError):
        return None


def thread_save(t):
    THREADS.mkdir(parents=True, exist_ok=True)
    build.write_atomic(thread_path(t["id"]), json.dumps(t, ensure_ascii=False))


def threads(guide, page=None):
    out = []
    for f in THREADS.glob("*.json") if THREADS.is_dir() else []:
        try:
            t = json.loads(f.read_text())
        except (OSError, json.JSONDecodeError):
            continue
        if t.get("guide") == guide and (page is None or t.get("page") == page) and t.get("messages"):
            out.append(t)
    return sorted(out, key=lambda t: t.get("ts", 0), reverse=True)


# --- progress: {guide: {page: unix time it was marked done}} ---------------------------------------

def progress_path():
    return build.MINE / "progress.json"


def progress():
    try:
        return json.loads(progress_path().read_text())
    except (OSError, json.JSONDecodeError):
        return {}


def set_done(guide, page, done):
    with LOCK:
        p = progress()
        pages = p.setdefault(guide, {})
        if done:
            pages[page] = int(time.time())
        else:
            pages.pop(page, None)
            if not pages:
                p.pop(guide, None)
        build.ensure_mine()
        build.write_atomic(progress_path(), json.dumps(p, indent=1, sort_keys=True) + "\n")
        return p.get(guide, {})
