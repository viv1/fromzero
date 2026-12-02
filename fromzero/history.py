"""Versions of a guide: every change that matters is saved as a git commit in the repository the guide lives in.

my-guides/ is its own git repository. fromzero commits a guide's folder (only that folder) when
  - a fix approved in the book is applied            "fix: <summary>"
  - /fromzero-fix applies fixes                         ./fz save <slug> "fix: ..."
  - the writer reaches a checkpoint                  ./fz checkpoint <slug> "<label>"
  - you ask                                          ./fz save <slug> "<message>"
Edits made since the last version are saved first, on their own ("edits before ..."), so a fix's version holds
only the fix. A sample's history is the kit's own git history; fromzero never commits to the kit.

  ./fz history <slug> [page]       the versions, newest first, with what each changed
  ./fz diff <slug> [version]       what a version changed (default: what changed since the last version)
  ./fz restore <slug> <version>    put the guide back as it was at that version (saved as a new version)
  ./fz undo <slug> <version>       take out only what that version changed (saved as a new version); the book's
                                   "Undo this fix" does this for a fix
"""
import re
import subprocess
import time
from pathlib import Path

from . import build

AUTHOR = ["-c", "user.name=fromzero", "-c", "user.email=fromzero@localhost"]   # only when git has no identity yet


def _git(repo, *args, check=False):
    git = build.real_git()
    if not git:
        return 127, ""
    r = subprocess.run([git, "-C", str(repo), *args], capture_output=True, text=True, errors="replace",
                       stdin=subprocess.DEVNULL, timeout=60)
    if check and r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[-500:] or f"git {args[0]} failed")
    return r.returncode, r.stdout


def where(slug):
    """(repository root, the guide's path inside it, whether fromzero may commit there) or None."""
    g = build.guide_dir(slug)
    if not g.is_dir():
        return None
    rc, top = _git(g, "rev-parse", "--show-toplevel")
    if rc != 0:
        return None
    top = Path(top.strip()).resolve()
    mine = g.resolve().parent == build.MINE.resolve()
    # only the guides folder's own repository (my-guides/), or the kit's for a sample (read only). A guides folder
    # without a repository of its own would otherwise find an enclosing one (FZ_GUIDES inside a work project,
    # or the kit itself) and fromzero would commit there.
    if top != (build.MINE.resolve() if mine else build.ROOT.resolve()):
        return None
    try:
        rel = g.resolve().relative_to(top).as_posix()
    except ValueError:
        return None
    return top, rel, mine


def has_head(repo):
    return _git(repo, "rev-parse", "-q", "--verify", "HEAD")[0] == 0


def pending(slug):
    """Files of the guide changed since its last version: [(status, path inside the guide)]."""
    w = where(slug)
    if not w:
        return []
    top, rel, _ = w
    _, out = _git(top, "status", "--porcelain", "-uall", "--", rel)
    return [(l[:2].strip() or "?", l[3:].split(" -> ")[-1][len(rel) + 1:]) for l in out.splitlines() if l.strip()]


def save(slug, message):
    """Commit the guide's folder as a new version. Returns the short version id, or None when nothing changed."""
    w = where(slug)
    if not w:
        raise RuntimeError(f"{slug}: the guides folder has no git repository of its own, so no versions are saved "
                           f"(to start them: cd {build.MINE} && git init)")
    top, rel, mine = w
    if not mine:
        raise RuntimeError(f"{slug} is a sample (the kit's files): fromzero only saves versions of guides in my-guides/")
    _git(top, "add", "-A", "--", rel, check=True)
    if has_head(top) and _git(top, "diff", "--cached", "--quiet", "--", rel)[0] == 0:
        return None
    ident = [] if _git(top, "config", "user.email")[1].strip() else AUTHOR
    _git(top, *ident, "commit", "-q", "--no-verify", "-m", f"{slug}: {message.strip()[:300]}", "--only", "--", rel, check=True)
    return _git(top, "rev-parse", "--short", "HEAD")[1].strip()


def save_pending(slug, before):
    """Save edits made since the last version on their own, before a change that gets its own version."""
    try:
        return save(slug, f"edits before {before}") if pending(slug) else None
    except RuntimeError:
        return None


def versions(slug, page=None, limit=100):
    """[{rev, ts, message, files: [{path, added, removed}]}] newest first; page: only versions that changed it."""
    w = where(slug)
    if not w or not has_head(w[0]):
        return []
    top, rel, _ = w
    spec = f"{rel}/{page}" if page else rel
    _, out = _git(top, "log", f"-n{limit}", "--format=%x1e%h%x1f%ct%x1f%s", "--numstat", "--", spec)
    vs = []
    for rec in out.split("\x1e")[1:]:
        head, _, stat = rec.partition("\n")
        rev, ts, msg = head.split("\x1f", 2)
        prefix = f"{slug}: "
        files = []
        for l in stat.strip().splitlines():
            a, d, path = l.split("\t", 2)
            if path.startswith(rel + "/"):
                files.append({"path": path[len(rel) + 1:], "added": int(a) if a.isdigit() else 0,
                              "removed": int(d) if d.isdigit() else 0})
        vs.append({"rev": rev, "ts": int(ts), "message": msg[len(prefix):] if msg.startswith(prefix) else msg, "files": files})
    return vs


def diff(slug, rev=None, page=None):
    """Unified diff (paths relative to the guide): what version `rev` changed, or with no rev, what changed since
    the last version (new files included)."""
    w = where(slug)
    if not w:
        return ""
    top, rel, _ = w
    spec = f"{rel}/{page}" if page else rel
    rel_args = [f"--relative={rel}"]
    if rev:
        check_rev(rev)
        return _git(top, "show", "--format=", "--no-color", *rel_args, rev, "--", spec)[1]
    out = _git(top, "diff", "--no-color", *rel_args, "HEAD", "--", spec)[1] if has_head(top) else ""
    _, new = _git(top, "ls-files", "--others", "--exclude-standard", "--", spec)
    for f in new.splitlines():
        rc, d = _git(top, "diff", "--no-color", "--no-index", "--", "/dev/null", f)
        out += d.replace(f"/{f}", f"/{f[len(rel) + 1:]}")
    return out


def restore(slug, rev):
    """Put the guide's folder back as it was at `rev`; the result is saved as a new version (nothing is lost)."""
    w = where(slug)
    if not w or not w[2]:
        raise RuntimeError(f"{slug}: only guides in my-guides/ can be restored")
    top, rel, _ = w
    check_rev(rev)
    if _git(top, "cat-file", "-e", f"{rev}^{{commit}}")[0] != 0:
        raise RuntimeError(f"no version {rev} (./fz history {slug} lists them)")
    save_pending(slug, f"restoring {rev}")
    _git(top, "rm", "-r", "-q", "--ignore-unmatch", "--", rel, check=True)       # files added after rev go too
    _git(top, "checkout", rev, "--", rel, check=True)
    return save(slug, f"restored to version {rev}")


def check_rev(rev):
    if not re.fullmatch(r"[0-9a-f]{4,40}", rev or ""):
        raise ValueError(f"not a version id: {rev!r}")


def when(ts):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(ts))


def export(slug, rev, dest):
    """Write the guide's folder as it was at version `rev` to dest/<slug> (for a preview). Returns that path and the
    files the version changed (relative to the guide)."""
    import io
    import tarfile
    w = where(slug)
    if not w:
        raise RuntimeError(f"{slug}: not in a git repository")
    top, rel, _ = w
    check_rev(rev)
    git = build.real_git()
    r = subprocess.run([git, "-C", str(top), "archive", "--format=tar", rev, "--", rel], capture_output=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError(f"no version {rev} of {slug}")
    out = Path(dest) / slug
    with tarfile.open(fileobj=io.BytesIO(r.stdout)) as t:
        for m in t.getmembers():
            if not (m.isfile() or m.isdir()) or not m.name.startswith(rel + "/") or ".." in m.name.split("/"):
                continue                               # only plain files of this guide
            m.name = m.name[len(rel) + 1:]
            t.extract(m, out, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
    _, names = _git(top, "show", "--format=", "--name-only", rev, "--", rel)
    changed = [n[len(rel) + 1:] for n in names.splitlines() if n.startswith(rel + "/")]
    return out, changed


def taken_out(slug, rev):
    """True when what version `rev` changed is clearly not in the guide now: its patch would apply again on top of
    the files as they are. (After a restore, a fix from before the restored version can still be gone.)"""
    w = where(slug)
    if not w:
        return False
    top, rel, _ = w
    _, patch = _git(top, "show", "--format=", "--binary", "--no-color", rev, "--", rel)
    if not patch.strip():
        return False
    r = subprocess.run([build.real_git(), "-C", str(top), "apply", "--check", "--whitespace=nowarn", "-"], input=patch,
                       text=True, capture_output=True, timeout=60)
    return r.returncode == 0


def undo(slug, rev, message):
    """Take out only what version `rev` changed, keeping everything after it, and save that as a new version.
    Refuses, changing nothing, when a later change edited the same lines."""
    w = where(slug)
    if not w or not w[2]:
        raise RuntimeError(f"{slug}: only guides in my-guides/ have versions to undo")
    top, rel, _ = w
    check_rev(rev)
    if _git(top, "cat-file", "-e", f"{rev}^{{commit}}")[0] != 0:
        raise RuntimeError(f"no version {rev} (./fz history {slug} lists them)")
    if _git(top, "rev-parse", "-q", "--verify", f"{rev}^")[0] != 0:
        raise RuntimeError(f"{rev} is the guide's first version: there's nothing before it to go back to")
    _, names = _git(top, "show", "--format=", "--name-only", rev)
    if any(n and not n.startswith(rel + "/") for n in names.splitlines()):
        raise RuntimeError(f"version {rev} changed files outside {slug}/, so it can't be undone from here")
    _, patch = _git(top, "show", "--format=", "--binary", "--no-color", rev, "--", rel)
    if not patch.strip():
        raise RuntimeError(f"version {rev} changed nothing in {slug}")
    save_pending(slug, f"undoing {rev}")
    git = build.real_git()
    r = subprocess.run([git, "-C", str(top), "apply", "-R", "--whitespace=nowarn", "-"], input=patch, text=True,
                       capture_output=True, stdin=None, timeout=60)
    if r.returncode != 0:                              # git apply is all or nothing: the guide is as it was
        raise RuntimeError(f"a later change edited the same lines as version {rev}, so it can't be taken out on its "
                           f"own (nothing was changed). ./fz restore {slug} <version> puts the whole guide back to a "
                           "point in time instead")
    return save(slug, message)
