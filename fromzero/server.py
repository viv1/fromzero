"""The local server: serves the built books and the API behind their Flag / Ask / Fix buttons.

  POST /api/feedback              flag a passage (optionally asking for a fix right away)
  GET  /api/feedback              flags (?guide=&page=&status=)
  POST /api/feedback/{id}         change a flag's status / resolution
  POST /api/feedback/{id}/fix     request a fix / approve / reject / revise a proposal / undo an applied fix
  POST /api/feedback/fixall       one combined fix for every open flag on a page (one proposal, one version)
  POST /api/feedback/{id}/preview build the guide with the proposal applied; returns the page's URL under /_preview/
  POST /api/ask                   ask about a highlight or a page (server-sent events)
  GET  /api/threads               saved Ask threads (?guide=&page=)
  GET  /api/progress              pages marked done ({guide: {page: time}}, ?guide= for one)
  POST /api/progress              mark a page done / not done
  POST /api/threads/{id}/delete

  GET  /api/history               a guide's versions (?guide=&page=)
  GET  /api/history/diff          what one version changed (?guide=&rev=&page=; no rev: changes not saved yet)
  POST /api/history/restore       put the whole guide back as it was at a version (saved as a new version)
  POST /api/history/preview       build the guide as it was at a version; returns the page's URL under /_preview/

There is no login: it listens on 127.0.0.1 unless told otherwise. Anyone who can reach it can make
Claude Code run on this machine with your account, so don't expose it without putting authentication in front.
Requests from other websites are refused (see same_site): a page you visit can't use Ask or Fix through your browser.
"""
import asyncio
import json
import os
import re
import shutil
import subprocess
import time
import uuid
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import fixer, store
from . import build
from .config import C
from .build import ROOTS, SITE, VALID_ID, VALID_SLUG, guide_dir, source_rel

app = FastAPI(title="fromzero", docs_url=None, redoc_url=None, openapi_url=None)

VALID_PAGE = re.compile(r"^[A-Za-z0-9_./-]*$")
VALID_UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


LISTEN = os.environ.get("FZ_HOST", "127.0.0.1")         # set by ./fz serve
LOCAL_NAMES = {"localhost", "127.0.0.1", "::1", "[::1]"}


def _hostname(netloc):
    netloc = netloc.strip().lower()
    if netloc.startswith("["):
        return netloc.split("]")[0] + "]"
    return netloc.rsplit(":", 1)[0] if netloc.count(":") == 1 else netloc


@app.middleware("http")
async def same_site(request: Request, call_next):
    """Refuse requests another website makes through your browser.
    - Host must be this machine's name when listening on 127.0.0.1: a page on evil.example that re-points its own
      name at 127.0.0.1 (DNS rebinding) sends Host: evil.example, and gets nothing.
    - Anything that changes or starts something (POST: Flag, Ask, Fix) must come from a page of this server:
      the browser's Origin (or Sec-Fetch-Site) says where the request came from."""
    from starlette.responses import PlainTextResponse
    host = request.headers.get("host", "")
    if LISTEN in LOCAL_NAMES and _hostname(host) not in LOCAL_NAMES:
        return PlainTextResponse("fromzero only answers to localhost / 127.0.0.1", status_code=403)
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin = request.headers.get("origin")
        site = request.headers.get("sec-fetch-site")
        if (origin is not None and origin.lower() not in (f"http://{host.lower()}", f"https://{host.lower()}")) \
                or (site is not None and site not in ("same-origin", "none")):
            return PlainTextResponse("refused: this request came from another website", status_code=403)
    return await call_next(request)


@app.middleware("http")
async def no_stale_pages(request: Request, call_next):
    """Books are rebuilt in place (a fix, a new lesson): make the browser revalidate instead of showing an old page."""
    response = await call_next(request)
    if not request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-cache"
    return response


# --- flags -------------------------------------------------------------------------

class FeedbackReq(BaseModel):
    guide: str = Field(..., min_length=1, max_length=64)
    page: str = Field("", max_length=300)                 # path inside the book, e.g. chapters/04-x/concepts.html
    heading: str = Field("", max_length=300)              # nearest heading above the selection
    selected: str = Field(..., min_length=1, max_length=4000)
    before: str = Field("", max_length=300)               # text just before / after, to locate it in the source
    after: str = Field("", max_length=300)
    tags: List[str] = Field(default_factory=list, max_length=8)
    note: str = Field("", max_length=4000)
    anim: Optional[str] = Field(None, max_length=200)     # animation file, when an animation step was flagged
    step: Optional[int] = None                            # 1-based step of that animation
    thread_id: Optional[str] = Field(None, max_length=36) # Ask thread this flag came out of
    fix: bool = False                                     # also ask the fix worker for a proposal right away


class FeedbackUpdate(BaseModel):
    status: str
    resolution: str = Field("", max_length=4000)


class FixAllReq(BaseModel):
    guide: str
    page: str


GROUPABLE = ("", "rejected", "undone")                     # fix states a flag can join a combined fix from


class FixAction(BaseModel):
    action: str                                           # request | approve | reject | revise
    note: str = Field("", max_length=4000)                # revise: what the reader wants changed in the proposal
    hash: str = Field("", max_length=64)                  # approve: hash of the proposal the reader was shown


def _check_page(guide, page):
    if not VALID_SLUG.match(guide):
        raise HTTPException(400, f"invalid guide: {guide!r}")
    if not VALID_PAGE.match(page) or ".." in page:
        raise HTTPException(400, f"invalid page: {page!r}")


@app.post("/api/feedback")
def feedback_add(req: FeedbackReq):
    _check_page(req.guide, req.page)
    if req.thread_id and not VALID_UUID.match(req.thread_id):
        raise HTTPException(400, "invalid thread id")
    item = req.model_dump()
    item["tags"] = [t[:40] for t in req.tags]
    item.update(id=uuid.uuid4().hex[:12], ts=int(time.time()), status="open", resolution="", resolved_ts=None)
    item["fix"] = {"state": "requested", "ts": int(time.time())} if req.fix else {}
    store.add(item)
    return {"ok": True, "item": item}


def github_repo(url):
    """https://github.com/<owner>/<repo> for a GitHub remote (ssh or https form), else None."""
    m = re.match(r"^(?:git@github\.com:|ssh://git@github\.com/|https://github\.com/)([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", url.strip())
    return f"https://github.com/{m[1]}/{m[2]}" if m else None


def _upstream():
    try:
        r = subprocess.run(["git", "-C", str(build.ROOT), "remote", "get-url", "origin"], capture_output=True, text=True, timeout=5)
        return github_repo(r.stdout) if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


UPSTREAM = _upstream()                      # where "Report upstream" files an issue about a sample


@app.get("/api/feedback")
def feedback_list(guide: Optional[str] = None, page: Optional[str] = None, status: Optional[str] = None):
    items = store.flags()
    if guide is not None:
        items = [i for i in items if i.get("guide") == guide]
    if page is not None:
        items = [i for i in items if i.get("page") == page]
    if status is not None:
        wanted = set(status.split(","))
        items = [i for i in items if i.get("status") in wanted]
    else:
        items = [i for i in items if i.get("status") != "withdrawn"]
    now = int(time.time())
    return {"items": items, "fixer_seen": now if fixer.running() else None, "now": now, "upstream": UPSTREAM}


@app.post("/api/feedback/fixall")
def feedback_fixall(req: FixAllReq):
    """One fix job for every open flag on a page: the first flag leads it and carries the proposal; the others
    point to it. Approving the proposal applies one change and fixes them all."""
    _check_page(req.guide, req.page)
    now = int(time.time())

    def fn(items):
        mine = [i for i in items if i.get("guide") == req.guide and i.get("page") == req.page and i.get("status") == "open"
                and ((i.get("fix") or {}).get("state") or "") in GROUPABLE + ("failed",)
                and not ((i.get("fix") or {}).get("state") == "failed" and (i.get("fix") or {}).get("stage") == "apply")]
        if len(mine) < 2:
            raise HTTPException(409, "a combined fix needs at least two open flags on this page: use Fix now")
        mine.sort(key=lambda i: i.get("ts", 0))
        lead, rest = mine[0], mine[1:]
        lead["fix"] = {"state": "requested", "ts": now, "group": [i["id"] for i in rest]}
        for i in rest:
            i["fix"] = {"state": "grouped", "ts": now, "lead": lead["id"]}
        return lead

    lead = store.change_many(fn)
    return {"ok": True, "lead": lead["id"], "count": len(lead["fix"]["group"]) + 1}


def _release_group(lead_id):
    """The combined fix led by lead_id is over without a change: its other flags are open again, on their own."""
    def fn(items):
        for i in items:
            if (i.get("fix") or {}).get("lead") == lead_id and (i.get("fix") or {}).get("state") == "grouped":
                i["fix"] = {"state": "", "ts": int(time.time())}
                i["status"] = "open"
    store.change_many(fn)


@app.post("/api/feedback/{fid}")
def feedback_update(fid: str, req: FeedbackUpdate):
    if not VALID_ID.match(fid):
        raise HTTPException(400, "invalid id")
    if req.status not in store.STATUSES:
        raise HTTPException(400, f"status must be one of {sorted(store.STATUSES)}")
    item = store.set_status(fid, req.status, req.resolution)
    if item is None:
        raise HTTPException(404, "no such flag")
    return {"ok": True, "item": item}


@app.post("/api/feedback/{fid}/fix")
def feedback_fix(fid: str, req: FixAction):
    if not VALID_ID.match(fid):
        raise HTTPException(400, "invalid id")
    now = int(time.time())

    def fn(i):
        fix = i.get("fix") or {}
        state = fix.get("state")
        if state == "grouped":
            raise HTTPException(409, "this flag is part of a combined fix: its proposal is on the flag that leads it")
        if req.action in ("request", "revise"):
            if state in ("working", "approved", "applying"):
                raise HTTPException(409, f"a fix is already {state}")
            if i.get("status") in ("fixed", "kept", "withdrawn"):
                raise HTTPException(409, f"this flag is already {i.get('status')}")
            new = {"state": "requested", "ts": now}
            if req.action == "revise" and fix.get("proposal"):
                new["note"] = req.note.strip()
                new["previous"] = {k: fix["proposal"].get(k, "") for k in ("summary", "diff")}
            if fix.get("group") and (req.action == "revise" or state == "failed"):
                new["group"] = fix["group"]               # a combined fix stays combined when it's revised or retried
            i["fix"] = new
            i["status"] = "open"
        elif req.action == "approve":
            retry = state == "failed" and fix.get("stage") == "apply"
            if not (state == "proposed" or retry) or not fix.get("proposal"):
                raise HTTPException(409, "there is no proposal to approve")
            if req.hash != fix["proposal"].get("hash"):
                raise HTTPException(409, "the proposal changed: reload and look at it again")
            fix.update(state="approved", approved_hash=req.hash, ts=now, error="")
            i["fix"] = fix
        elif req.action == "reject":
            if state in ("working", "applying"):
                raise HTTPException(409, f"the fix is {state}: wait for it")
            i["fix"] = {"state": "rejected", "ts": now}
            fixer.drop_preview(fid)
            i["status"] = "open"
            i["resolution"] = ""
        elif req.action == "undo":
            if fix.get("lead"):
                raise HTTPException(409, "this flag was fixed as part of a combined fix: undo it on the flag that led it")
            if not (state == "done" and i.get("status") == "fixed" and fix.get("version")):
                raise HTTPException(409, "there is no applied fix with a version to undo")
            fix.update(state="undo", ts=now, undo_error="")
            i["fix"] = fix
        else:
            raise HTTPException(400, "action must be request, approve, reject, revise or undo")

    item = store.change(fid, fn)
    if item is None:
        raise HTTPException(404, "no such flag")
    if req.action == "reject":
        _release_group(fid)
    return {"ok": True, "item": item}


@app.post("/api/feedback/{fid}/preview")
def feedback_preview(fid: str):
    if not VALID_ID.match(fid):
        raise HTTPException(400, "invalid id")
    f = next((i for i in store.flags() if i.get("id") == fid), None)
    if f is None:
        raise HTTPException(404, "no such flag")
    url, err = fixer.preview(f)
    if err:
        raise HTTPException(409, err)
    return {"url": url}


# --- Ask ---------------------------------------------------------------------------
#
# The Ask panel posts a question (plus the highlighted text and the page). We run Claude Code
# headless (`claude -p`, your own login) in the guide's source directory with READ-ONLY tools,
# confined to my-guides/ and samples/, and stream the answer back as server-sent events. A thread is a
# Claude Code session: follow-ups use --resume, so the conversation has memory.

ASK_TOOLS = ["Read", "Grep", "Glob"]
ASK_PAGE_MAX = 60_000                                       # inline the whole page source up to this many characters
ASK_EXCERPT = 9_000                                         # ...otherwise this much on each side of the highlight
ASK_TIMEOUT_S = C["ask"]["timeout_s"]
ASK_SLOTS = asyncio.Semaphore(max(1, C["ask"]["parallel"]))

ASK_SYSTEM = """You are answering inside the "Ask" side panel of a book of technical learning guides (mdbook) that \
the reader keeps on their own machine. They highlighted a passage (or are asking about the whole page) and want a \
direct, correct answer.

- The first message contains the page's source (or the part around the highlight), the highlighted passage and \
the text just before and after it: answer from that, do not re-read the page. Use Read/Grep/Glob only when the \
answer needs another lesson, a practical, or another guide (every guide is a directory under {roots}). You can only read files: you cannot run commands, so never claim to have executed or measured anything.
- Lead with the answer. Be concise (the panel is narrow): short paragraphs, small tables or code blocks when \
they help. Markdown is rendered. Go deeper only where the question needs it.
- Be precise about versions and defaults; if you are not sure, say so and say how to check.
- If the guide's text looks wrong, outdated or misleading, say so plainly and suggest the reader press \
"Flag / fix this" so it gets corrected."""


class AskReq(BaseModel):
    guide: str = Field(..., min_length=1, max_length=64)
    page: str = Field("", max_length=300)
    heading: str = Field("", max_length=300)
    selected: str = Field("", max_length=6000)
    before: str = Field("", max_length=400)              # page text just before / after the highlight
    after: str = Field("", max_length=400)
    question: str = Field(..., min_length=1, max_length=6000)
    thread_id: Optional[str] = None
    deep: bool = False                                   # use the most capable model instead of the fast one


def _page_source(guide, page):
    """Book page -> source file inside the guide directory (relative path), or None."""
    rel = source_rel(page)
    return rel if (guide_dir(guide) / rel).is_file() else None


_SQUASH = re.compile(r"[\s*_`>#|\\-]")


def _page_context(guide, src, selected):
    """The page's markdown for the prompt: all of it when small, else the part around the highlight."""
    try:
        text = (guide_dir(guide) / src).read_text(errors="replace")
    except OSError:
        return None, ""
    if len(text) <= ASK_PAGE_MAX:
        return text, "complete"
    centre = 0
    needle = _SQUASH.sub("", selected)[:80]
    if needle:
        idx, squashed = [], []
        for i, ch in enumerate(text):
            if not _SQUASH.match(ch):
                squashed.append(ch)
                idx.append(i)
        at = "".join(squashed).find(needle)
        if at >= 0:
            centre = idx[at]
    lo, hi = max(0, centre - ASK_EXCERPT), min(len(text), centre + ASK_EXCERPT)
    h = text.rfind("\n#", 0, lo)
    lo = h + 1 if h >= 0 else lo                              # start at a heading when possible
    return text[lo:hi], f"excerpt (characters {lo}-{hi} of {len(text)}; Read the file for the rest)"


def _sse(obj):
    return f"data: {json.dumps(obj, ensure_ascii=False)}\n\n"


class ProgressReq(BaseModel):
    guide: str = Field(..., min_length=1, max_length=64)
    page: str = Field(..., min_length=1, max_length=300)
    done: bool = True


@app.get("/api/progress")
def get_progress(guide: str = ""):
    p = store.progress()
    return p.get(guide, {}) if guide else p


@app.post("/api/progress")
def post_progress(req: ProgressReq):
    _check_page(req.guide, req.page)
    return store.set_done(req.guide, req.page, req.done)


@app.post("/api/ask")
async def ask(req: AskReq, request: Request):
    _check_page(req.guide, req.page)
    claude = shutil.which("claude")
    if not claude:
        raise HTTPException(503, "Claude Code (the `claude` command) is not installed on this machine")

    thread = None
    if req.thread_id:
        if not VALID_UUID.match(req.thread_id):
            raise HTTPException(400, "invalid thread id")
        thread = store.thread_load(req.thread_id)
        if thread is None:
            raise HTTPException(404, "no such thread")
    gdir = guide_dir(thread["guide"] if thread else req.guide)
    cwd = gdir if gdir.is_dir() else build.MINE

    if thread is None:
        tid = str(uuid.uuid4())
        src = _page_source(req.guide, req.page)
        parts = [f"Guide: {req.guide}   (working directory: this guide's source)",
                 f"Page: {req.page or 'index.html'}" + (f"   source file: {src}" if src else "   (source file not found; search for it)")]
        if req.heading:
            parts.append(f"Section the reader is in: {req.heading}")
        if req.selected.strip():
            parts.append("The reader highlighted this passage:\n<highlight>\n" + req.selected.strip() + "\n</highlight>")
            if req.before.strip() or req.after.strip():
                parts.append("Rendered text just before it:\n<before>\n" + req.before.strip() + "\n</before>\n"
                             "and just after it:\n<after>\n" + req.after.strip() + "\n</after>")
        else:
            parts.append("The reader is asking about this page as a whole (nothing highlighted).")
        if src:
            page_text, how = _page_context(req.guide, src, req.selected)
            if page_text:
                parts.append(f"Page source ({how}):\n<page>\n{page_text}\n</page>")
        parts.append("Their question:\n" + req.question.strip())
        prompt = "\n\n".join(parts)
        thread = {"id": tid, "guide": req.guide, "page": req.page, "heading": req.heading, "selected": req.selected.strip(),
                  "before": req.before, "after": req.after, "ts": int(time.time()), "messages": []}
        session_args = ["--session-id", tid]
    else:
        tid = thread["id"]
        prompt = req.question.strip()
        session_args = ["--resume", tid]

    thread["messages"].append({"role": "user", "text": req.question.strip(), "ts": int(time.time())})
    store.thread_save(thread)

    # a reading tutor: read-only tools, file access confined to the guide folders, our own system prompt
    cmd = fixer.claude_cmd(claude, prompt, C["ask"]["deep_model"] if req.deep else C["ask"]["model"], ASK_TOOLS, ASK_TOOLS,
                           *session_args, "--include-partial-messages",
                           *[a for r in ROOTS if r.is_dir() for a in ("--add-dir", str(r))],
                           "--system-prompt", ASK_SYSTEM.replace("{roots}", " and ".join(str(r) for r in ROOTS)))

    async def stream():
        yield _sse({"type": "start", "thread_id": tid})
        answer, final, err = [], None, None
        async with ASK_SLOTS:
            proc = await asyncio.create_subprocess_exec(
                *cmd, cwd=str(cwd), stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, limit=8 * 1024 * 1024)
            deadline = time.time() + ASK_TIMEOUT_S
            try:
                while True:
                    if await request.is_disconnected():
                        err = "cancelled"
                        break
                    try:
                        line = await asyncio.wait_for(proc.stdout.readline(), timeout=2.0)
                    except asyncio.TimeoutError:
                        if time.time() > deadline:
                            err = "timed out"
                            break
                        yield ": keep-alive\n\n"
                        continue
                    if not line:
                        break
                    try:
                        ev = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    kind = ev.get("type")
                    if kind == "stream_event":
                        e = ev.get("event", {})
                        if e.get("type") == "content_block_delta" and e.get("delta", {}).get("type") == "text_delta":
                            text = e["delta"].get("text", "")
                            answer.append(text)
                            yield _sse({"type": "delta", "text": text})
                        elif e.get("type") == "content_block_start" and e.get("content_block", {}).get("type") == "tool_use":
                            yield _sse({"type": "tool", "name": e["content_block"].get("name", "")})
                        elif e.get("type") == "message_start" and answer and not answer[-1].endswith("\n"):
                            answer.append("\n\n")                 # text after a tool call starts a new paragraph
                            yield _sse({"type": "delta", "text": "\n\n"})
                    elif kind == "result":
                        final = ev
            finally:
                if proc.returncode is None:
                    proc.kill()
                stderr = (await proc.stderr.read()).decode(errors="replace")[-600:]
                await proc.wait()
        text = "".join(answer).strip()
        if final is not None and final.get("is_error"):
            err = str(final.get("result") or "Claude Code reported an error")
        elif final is not None and not text:
            text = str(final.get("result") or "").strip()
            if text:
                yield _sse({"type": "delta", "text": text})
        elif final is None and err is None:
            err = (stderr.strip() or "Claude Code exited without an answer")
        if err and ("login" in err.lower() or "api key" in err.lower() or "authenticat" in err.lower()):
            err = "Claude Code is not logged in on this machine. Run `claude` in a terminal and log in, then ask again."
        if text:
            thread["messages"].append({"role": "assistant", "text": text, "ts": int(time.time())})
        elif thread["messages"] and thread["messages"][-1]["role"] == "user" and err:
            thread["messages"][-1]["error"] = err
        store.thread_save(thread)
        yield _sse({"type": "error", "message": err} if err else {"type": "done", "thread_id": tid})

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/threads")
def threads_list(guide: str, page: Optional[str] = None):
    if not VALID_SLUG.match(guide):
        raise HTTPException(400, "invalid guide")
    return {"threads": store.threads(guide, page)}


@app.post("/api/threads/{tid}/delete")
def thread_delete(tid: str):
    if not VALID_UUID.match(tid):
        raise HTTPException(400, "invalid thread id")
    try:
        store.thread_path(tid).unlink()
    except FileNotFoundError:
        raise HTTPException(404, "no such thread")
    return {"ok": True}


# --- versions ------------------------------------------------------------------------

@app.get("/api/history")
def history_list(guide: str, page: str = ""):
    """The guide's versions (newest first); page (a book page): only the versions that changed its source."""
    from . import history
    _check_page(guide, page)
    w = history.where(guide)
    src = source_rel(page) if page else None
    return {"versions": history.versions(guide, src) if w else [], "pending": len(history.pending(guide)) if w else 0,
            "source": src, "git": bool(w), "mine": bool(w and w[2])}


@app.get("/api/history/diff")
def history_diff(guide: str, rev: str = "", page: str = ""):
    from . import history
    _check_page(guide, page)
    try:
        d = history.diff(guide, rev or None, source_rel(page) if page else None)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"diff": d[:400_000], "cut": len(d) > 400_000}


class VersionPreviewReq(BaseModel):
    guide: str
    rev: str = Field(..., max_length=40)
    page: str = ""


@app.post("/api/history/preview")
def history_preview(req: VersionPreviewReq):
    """Build the guide as it was at a version (a separate book with a banner); returns the URL of the page to open."""
    _check_page(req.guide, req.page)
    url, err = fixer.version_preview(req.guide, req.rev, req.page)
    if err:
        raise HTTPException(409, err)
    return {"url": url}


class RestoreReq(BaseModel):
    guide: str
    rev: str = Field(..., max_length=40)


@app.post("/api/history/restore")
def history_restore(req: RestoreReq):
    """Put the whole guide back as it was at a version ("Go to this state"), saved as a new version, and rebuild it.
    A fix whose change that takes out (made after it, or taken out by an earlier restore) opens its flag again."""
    from . import history
    _check_page(req.guide, "")
    try:
        history.check_rev(req.rev)
    except ValueError as e:
        raise HTTPException(400, str(e))
    w = history.where(req.guide)
    if not (w and w[2]):
        raise HTTPException(400, "only guides in my-guides/ have versions to go back to")
    mine = [i for i in store.flags() if i.get("guide") == req.guide]
    busy = [i for i in mine if (i.get("fix") or {}).get("state") in ("approved", "applying", "undo", "undoing")]
    if busy:
        raise HTTPException(409, "a fix to this guide is being applied or undone: wait for it to finish")
    revs = [v["rev"] for v in history.versions(req.guide)]
    full = next((r for r in revs if r.startswith(req.rev) or req.rev.startswith(r)), None)
    if not full:
        raise HTTPException(404, f"no version {req.rev} of this guide")
    later = revs[:revs.index(full)]                        # newest first: the versions this takes out
    try:
        new = history.restore(req.guide, full)
    except (RuntimeError, ValueError) as e:
        raise HTTPException(400, str(e))
    now = int(time.time())
    for i in mine:
        fx = i.get("fix") or {}
        if (i.get("status") == "fixed" and fx.get("state") == "done" and fx.get("version")
                and history.taken_out(req.guide, fx["version"])):          # its change isn't in the guide now
            summary = (fx.get("proposal") or {}).get("summary", "")

            def fn(it, rev=fx["version"], summary=summary):
                it["fix"] = {"state": "undone", "ts": now, "undone": {"version": rev, "by": new, "summary": summary}}
                it["status"] = "open"
                it["resolution"] = ""
            store.change(i["id"], fn)
    guide = next((g for g in build.discover() if g["slug"] == req.guide), None)
    ok, msg = build.build_one(guide) if guide else (False, "guide not found")
    return {"ok": True, "version": new, "taken_out": len(later), "built": ok, "error": "" if ok else msg[-300:]}


@app.on_event("startup")
def _start_worker():
    fixer.start()


SITE.mkdir(parents=True, exist_ok=True)
app.mount("/", StaticFiles(directory=str(SITE), html=True), name="site")
