/*
 * reader.js: flag, ask and fix, inside the book.
 *
 * Flag: select text on any guide page -> pick reasons (incorrect, too verbose, unclear...) and
 *   add a note. Animations post a message to flag their current step. Flags go to /api/feedback.
 *   Flagged passages are highlighted (CSS Custom Highlight API: no DOM changes).
 * Ask:  a side panel that answers questions about a highlight or the page (/api/ask runs
 *   Claude Code, read-only, in the guide's source directory). Threads are kept.
 * Fix:  "Fix now" on a flag asks the local fix worker for a proposal (summary + diff), shown here
 *   with Approve / Reject / Revise. Only an approved diff is applied to the guide and rebuilt.
 * Static (./fz export sets window.FZ_STATIC): a hosted copy with no server. Flag, Ask, Fix and Changes are all there
 *   and behave as in the book, but nothing runs: flags and questions are kept in this browser (localStorage), and
 *   where Claude would work, a note says what it does in your own copy. Progress is kept in this browser too, and a
 *   footer links the kit and a way to report a problem on GitHub.
 */
(function () {
  const TAGS = ["incorrect / recheck", "too verbose", "unclear", "outdated", "typo", "missing something", "didn't work for me"];
  const STATUS_LABEL = { open: "open", proposed: "fix proposed", fixed: "fixed", kept: "checked, kept" };

  const seg = location.pathname.split("/").filter(Boolean);
  const guide = seg.length && !seg[0].includes(".") && seg[0] !== "api" ? seg[0] : null;
  if (!guide) return;
  const STATIC = !!window.FZ_STATIC;
  const REPO = STATIC && /^https:\/\/github\.com\/[\w.-]+\/[\w.-]+$/.test(window.FZ_STATIC.repo || "") ? window.FZ_STATIC.repo : "";
  const page = ((rest) => {                 // hosts that drop .html (Cloudflare Pages: /x/concepts, /x/labs/lab-00/)
    if (!rest) return "index.html";
    if (location.pathname.endsWith("/")) return rest + "/index.html";
    return /\.[a-z0-9]+$/i.test(rest) ? rest : rest + ".html";
  })(seg.slice(1).join("/"));
  const root = () => document.querySelector("#content main") || document.querySelector("main") || document.body;

  let flags = [];
  let fixerSeen = null, serverNow = 0;   // when the fix worker was last seen alive (server clock)
  let upstream = null;                    // the kit's GitHub repository, for "Report upstream" on a sample
  let pending = null;        // {selected, before, after, heading, anim, step, thread_id}
  let btn, sheet, pill;

  const el = (tag, cls, text) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  };
  const get = (url) => (STATIC ? siteApi("GET", url) : fetch(url, { credentials: "include" }));
  const post = (url, body) => (STATIC ? siteApi("POST", url, body) :
    fetch(url, { method: "POST", credentials: "include", headers: { "Content-Type": "application/json" },
                 body: body === undefined ? undefined : JSON.stringify(body) }));

  // ---- static: the book's own controls, with this browser in place of the server ----
  // Flags and questions are kept here (this page, this browser); nothing is sent anywhere, and nothing runs.
  const SITE_FLAGS = "fz-site-flags", SITE_THREADS = "fz-site-threads";
  const siteLoad = (k) => { try { return JSON.parse(localStorage.getItem(k) || "{}") || {}; } catch { return {}; } };
  const siteSave = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private window: kept until reload */ } };
  const sitePage = (k) => { const all = siteLoad(k); return [all, (all[guide] = all[guide] || {}), ((all[guide][page] = all[guide][page] || []))]; };
  const siteId = () => Math.random().toString(16).slice(2, 14);
  function siteApi(method, url, body) {
    const ok = (d) => Promise.resolve(new Response(JSON.stringify(d), { status: 200, headers: { "Content-Type": "application/json" } }));
    const path = url.split("?")[0];
    if (path === "/api/feedback" && method === "GET") return ok({ items: sitePage(SITE_FLAGS)[2], fixer_seen: null, now: 0 });
    if (path === "/api/feedback" && method === "POST") {
      const [all, , list] = sitePage(SITE_FLAGS);
      const item = Object.assign({ id: siteId(), ts: Math.round(Date.now() / 1000), status: "open", resolution: "" }, body);
      item.fix = body.fix ? { state: "site" } : {};
      list.push(item); siteSave(SITE_FLAGS, all);
      return ok({ item });
    }
    let m = path.match(/^\/api\/feedback\/([\w-]+)$/);
    if (m && method === "POST") {
      const [all, g] = sitePage(SITE_FLAGS);
      g[page] = g[page].filter((f) => f.id !== m[1]); siteSave(SITE_FLAGS, all);
      return ok({});
    }
    if (path === "/api/threads") return ok({ threads: sitePage(SITE_THREADS)[2] });
    m = path.match(/^\/api\/threads\/([\w-]+)\/delete$/);
    if (m) {
      const [all, g] = sitePage(SITE_THREADS);
      g[page] = g[page].filter((t) => t.id !== m[1]); siteSave(SITE_THREADS, all);
      return ok({});
    }
    return Promise.resolve(new Response("not on the website", { status: 404 }));
  }
  function siteSaveThread(t) {
    const [all, g, list] = sitePage(SITE_THREADS);
    if (!t.id) t.id = siteId();
    g[page] = [t, ...list.filter((x) => x.id !== t.id)];
    siteSave(SITE_THREADS, all);
  }
  // what happens in your own copy, said plainly where Claude would work; and where to get it
  function siteNote(lines) {
    const box = el("div", "pf-site");
    box.appendChild(el("div", "pf-site-head", "In your own copy"));
    lines.forEach((t) => box.appendChild(el("p", "", t)));
    const end = el("p", "pf-site-end");
    end.append("On this website nothing runs: it's kept in this browser only. ");
    if (REPO) { const a = el("a", "", "Get the kit"); a.href = REPO; a.target = "_blank"; a.rel = "noopener"; end.append(a, " and run "); }
    else end.append("Get the kit and run ");
    end.appendChild(el("code", "", "./fz serve"));
    end.append(" to have Claude Code do it on your computer.");
    box.appendChild(end);
    return box;
  }
  const SITE_FIX = ["Fix now starts Claude Code on your computer, in a sandbox. It reads the passage and your note, checks " +
    "the claim against the course's saved real outputs, and reruns the commands it needs, then proposes a correction: " +
    "a short summary and the exact change, with a preview of the page.",
    "Nothing in the course changes until you decide: Approve & apply, Reject, or Revise with a note. An applied fix is " +
    "saved as a version, so you can see it or undo it later. Several flags on a page can be fixed together, as one change."];
  const toast = (msg) => {
    document.querySelectorAll(".fz-toast").forEach((t) => t.remove());
    const t = el("div", "fz-toast", msg);
    document.body.appendChild(t);
    setTimeout(() => t.remove(), 3000);
  };

  // ---- locating text: compare with all whitespace removed, map back to DOM positions ----
  function textIndex() {
    const walker = document.createTreeWalker(root(), NodeFilter.SHOW_TEXT, {
      acceptNode: (n) => (n.parentElement && n.parentElement.closest("script,style,.pf-ui") ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT),
    });
    let chars = "";
    const pos = [];
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      const t = n.nodeValue;
      for (let i = 0; i < t.length; i++) {
        if (!/\s/.test(t[i])) { chars += t[i]; pos.push([n, i]); }
      }
    }
    return { chars, pos };
  }
  const squash = (s) => (s || "").replace(/\s+/g, "");

  function findRange(idx, f) {
    const needle = squash(f.selected);
    if (!needle) return null;
    let at = -1;
    const ctx = squash(f.before);
    if (ctx) {
      const withCtx = idx.chars.indexOf(ctx.slice(-40) + needle);
      if (withCtx >= 0) at = withCtx + Math.min(40, ctx.length);
    }
    if (at < 0) at = idx.chars.indexOf(needle);
    if (at < 0) return null;
    const [sn, so] = idx.pos[at];
    const [en, eo] = idx.pos[at + needle.length - 1];
    const r = document.createRange();
    r.setStart(sn, so);
    r.setEnd(en, eo + 1);
    return r;
  }

  function paint() {
    if (!window.CSS || !CSS.highlights || typeof Highlight === "undefined") return;
    const idx = textIndex();
    const groups = { open: [], proposed: [], done: [] };
    flags.forEach((f) => {
      f._range = f.anim ? null : findRange(idx, f);
      if (f._range) groups[f.status === "open" ? "open" : f.status === "proposed" ? "proposed" : "done"].push(f._range);
    });
    Object.keys(groups).forEach((k) => {
      if (groups[k].length) CSS.highlights.set("pf-" + k, new Highlight(...groups[k]));
      else CSS.highlights.delete("pf-" + k);
    });
  }

  // ---- server ----
  // ---- progress: "Mark as done" on every lesson and practical, ticks in the sidebar ----
  let tracked = [], titles = {}, done = {};
  const LOCAL = "fz-progress";            // static: { guide: { page: when } } in this browser (the start page reads it too)
  const localAll = () => { try { return JSON.parse(localStorage.getItem(LOCAL) || "{}") || {}; } catch { return {}; } };
  const pageOf = (href) => {
    try {
      const u = new URL(href, location.href);
      if (u.origin !== location.origin) return null;
      const p = u.pathname.split("/").filter(Boolean);
      return p[0] === guide ? p.slice(1).join("/") : null;
    } catch { return null; }
  };
  function tickSidebar() {
    document.querySelectorAll(".sidebar a[href]").forEach((a) => {
      const href = a.getAttribute("href");
      const p = href.includes("#") ? null : pageOf(href);       // headings inside a page aren't pages
      a.classList.toggle("pf-done-link", !!(p && done[p]));
    });
  }
  function renderDone() {
    let bar = document.querySelector(".pf-progress");
    if (!tracked.includes(page)) { if (bar) bar.remove(); return; }
    if (!bar) {
      bar = el("div", "pf-ui pf-progress");
      const b = el("button", "pf-done-btn"); b.type = "button";
      b.addEventListener("click", () => setDone(!done[page]));
      bar.appendChild(b); bar.appendChild(el("span", "pf-progress-meta"));
      const foot = root().querySelector(".fz-made");      // the progress bar goes above an export's footer
      if (foot) foot.before(bar); else root().appendChild(bar);
    }
    const n = tracked.filter((p) => done[p]).length;
    const b = bar.querySelector(".pf-done-btn");
    b.textContent = done[page] ? "✓ Done" : "Mark as done";
    b.classList.toggle("is-done", !!done[page]);
    bar.querySelector(".pf-progress-meta").textContent = `${n} of ${tracked.length} lessons and practicals done in this guide`;
    tickSidebar();
  }
  // ---- the guide's front page: Start / Continue, from progress ----
  function renderStart() {
    if (page !== "index.html" || !tracked.length) return;
    const lessons = tracked.filter((p) => p.startsWith("chapters/")), labs = tracked.filter((p) => p.startsWith("labs/"));
    const n = tracked.filter((p) => done[p]).length, next = tracked.find((p) => !done[p]);
    const link = (p, label, cls) => { const a = el("a", "pf-start-btn " + cls, label); a.href = `/${guide}/${p}`; return a; };
    const box = el("div", "pf-ui pf-start");
    const row = el("div", "pf-start-row");
    if (!n) {
      row.appendChild(link(lessons[0] || tracked[0], "Start learning →", "is-primary"));
      if (labs[0]) row.appendChild(link(labs[0], "Start the first lab", ""));
    } else if (next) {
      row.appendChild(link(next, `Continue: ${titles[next] || next} →`, "is-primary"));
      row.appendChild(link(lessons[0] || tracked[0], "Start over", ""));
    } else {
      row.appendChild(el("span", "pf-start-done", "✓ You've finished every lesson and practical."));
    }
    box.appendChild(row);
    const meta = el("div", "pf-start-meta");
    meta.textContent = `${lessons.length} lessons · ${labs.length} practicals` + (n ? ` · ${n} of ${tracked.length} done` : "");
    const bar = el("div", "pf-start-bar"); const fill = el("i"); bar.appendChild(fill);
    box.appendChild(meta); box.appendChild(bar);
    const h2 = root().querySelector("h2"), h1 = root().querySelector("h1");   // after the introduction
    if (h2) h2.before(box); else if (h1) h1.after(box); else root().prepend(box);
    requestAnimationFrame(() => { fill.style.width = (100 * n / tracked.length) + "%"; });
  }

  // ---- practicals: at the end of each task, a button to the next section ----
  function renderTaskNav() {
    if (!page.startsWith("labs/")) return;
    const hs = [...root().querySelectorAll("h2")];
    hs.forEach((h, i) => {
      const next = hs[i + 1];
      if (!next || !/^(Task|Break it)\b/i.test(h.textContent.trim())) return;
      const a = el("a", "pf-ui pf-next-task", `Next: ${next.textContent.trim()} ↓`);
      a.href = "#" + next.id;
      a.addEventListener("click", (e) => { e.preventDefault(); next.scrollIntoView({ behavior: "smooth", block: "start" });
                                            history.replaceState(null, "", "#" + next.id); });
      next.before(a);
    });
  }

  // ---- enlarge: click an image or an animation (the animation tells us: an iframe swallows clicks) ----
  let zoomBox = null, zoomer = null;
  function closeZoom() {
    if (!zoomBox) return;
    const z = zoomBox; zoomBox = zoomer = null;
    z.classList.add("is-leaving");
    setTimeout(() => z.remove(), 180);
    document.documentElement.classList.remove("pf-zoom-open");
  }
  // a popup showing `node` (natural size w0 x h0) at a zoom you can change; scale(z) resizes the node itself
  function openZoom(node, w0, h0, scale) {
    closeZoom();
    zoomBox = el("div", "pf-ui pf-zoom");
    const pane = el("div", "pf-zoom-pane"), sizer = el("div", "pf-zoom-sizer");
    sizer.appendChild(node); pane.appendChild(sizer);
    const bar = el("div", "pf-zoom-bar");
    const btn = (label, title, fn) => { const b = el("button", "", label); b.type = "button"; b.title = title; b.addEventListener("click", fn); bar.appendChild(b); return b; };
    let z = 1, fitted = true;
    const fitZ = () => Math.min((window.innerWidth * 0.94) / w0, (window.innerHeight * 0.84) / h0, 3);
    const set = (nz, cx, cy) => {                          // keep the point under (cx, cy) where it is
      nz = Math.max(0.25, Math.min(8, nz));
      const r = pane.getBoundingClientRect();
      cx = cx == null ? pane.clientWidth / 2 : cx - r.left; cy = cy == null ? pane.clientHeight / 2 : cy - r.top;
      const px = (pane.scrollLeft + cx) / z, py = (pane.scrollTop + cy) / z;
      z = nz;
      sizer.style.width = w0 * z + "px"; sizer.style.height = h0 * z + "px";
      scale(z, w0, h0);
      pct.textContent = Math.round(z * 100) + "%";
      pane.scrollLeft = px * z - cx; pane.scrollTop = py * z - cy;
    };
    btn("−", "Zoom out (−)", () => { fitted = false; set(z / 1.25); });
    const pct = btn("100%", "Fit to the window (0)", () => { fitted = true; set(fitZ()); });
    btn("+", "Zoom in (+)", () => { fitted = false; set(z * 1.25); });
    const x = el("button", "pf-zoom-x", "×"); x.type = "button"; x.setAttribute("aria-label", "Close (Esc)");
    x.addEventListener("click", closeZoom);
    zoomBox.addEventListener("click", (e) => { if (e.target === zoomBox || e.target === pane) closeZoom(); });
    pane.addEventListener("wheel", (e) => {                // ctrl/⌘ + wheel or a trackpad pinch
      if (!e.ctrlKey && !e.metaKey) return;
      e.preventDefault(); fitted = false; set(z * Math.exp(-e.deltaY * 0.002), e.clientX, e.clientY);
    }, { passive: false });
    zoomBox.append(pane, bar, x);
    document.body.appendChild(zoomBox);
    document.documentElement.classList.add("pf-zoom-open");
    set(fitZ());
    zoomer = {
      key(k) { if (k === "+" || k === "=") { fitted = false; set(z * 1.25); } else if (k === "-") { fitted = false; set(z / 1.25); }
               else if (k === "0") { fitted = true; set(fitZ()); } else if (k === "Escape") closeZoom(); },
      resize(nh) { h0 = nh; set(fitted ? fitZ() : z); },
      toggle(cx, cy) { const f = fitZ(); fitted = z > f * 1.5; set(fitted ? f : f * 2.5, cx, cy); },
    };
  }
  function zoomImage(img) {
    const big = el("img"); big.src = img.currentSrc || img.src; big.alt = img.alt || "";
    const w0 = img.naturalWidth || img.offsetWidth, h0 = img.naturalHeight || img.offsetHeight;
    big.addEventListener("click", (e) => zoomer && zoomer.toggle(e.clientX, e.clientY));
    openZoom(big, w0, h0, () => {});
  }
  function zoomStage(frame) {
    const u = new URL(frame.src), spec = u.searchParams.get("frame");   // a frame opens as the full animation, at its step
    u.searchParams.delete("frame");
    try { u.hash = spec ? "step=" + spec.split("-").pop() : frame.contentWindow.location.hash; } catch {}   // else the step the reader is on
    const f = el("iframe", "pf-zoom-stage");
    f.src = u.href;
    f.addEventListener("load", () => f.focus());   // arrow keys step the animation straight away
    openZoom(f, frame.offsetWidth, frame.offsetHeight, (z, w0, h0) => {   // laid out at the page's size, scaled up: stays sharp
      f.style.width = w0 + "px"; f.style.height = h0 + "px"; f.style.transform = `scale(${z})`;
    });
  }
  function setupZoom() {
    root().querySelectorAll("img").forEach((img) => {
      if (img.closest("a, .pf-ui")) return;
      img.classList.add("pf-zoomable");
      img.addEventListener("click", () => zoomImage(img));
    });
    document.addEventListener("keydown", (e) => {
      if (zoomer && !e.ctrlKey && !e.metaKey && !e.altKey && ["Escape", "+", "=", "-", "0"].includes(e.key)) { e.preventDefault(); zoomer.key(e.key); }
    });
  }

  window.addEventListener("message", (e) => {               // animations report clicks, keys and their height
    if (!e.data || e.origin !== location.origin) return;
    const zf = zoomBox && zoomBox.querySelector("iframe");
    if (zf && e.source === zf.contentWindow) {              // the enlarged one
      if (e.data.stageHeight) zoomer.resize(e.data.stageHeight + 4);
      if (e.data.stageKey) zoomer.key(e.data.stageKey);
      return;
    }
    if (e.data.stageZoom) {
      const frame = [...root().querySelectorAll("iframe.stage")].find((f) => f.contentWindow === e.source);
      if (frame) zoomStage(frame);
    }
  });

  // ---- a tip, shown once per browser, the first time a lesson or practical is opened ----
  function showTip() {
    const KEY = "fz-tip-select";
    try { if (localStorage.getItem(KEY)) return; } catch { return; }
    if (!tracked.includes(page)) return;
    const tip = el("div", "pf-ui pf-tip");
    tip.innerHTML = `<div class="pf-tip-demo" aria-hidden="true"><span class="pf-tip-line">Binary search needs a <b>sorted</b> list.</span>
      <span class="pf-tip-btns"><i class="f">⚑ Flag</i><i class="a">? Ask</i></span></div>
      <div class="pf-tip-text"><b>Select any text</b> to ask a question about it, or flag it if it's wrong, unclear or too long.
      Your flags get fixed in the guide itself.</div>`;
    const ok = el("button", "pf-btn pf-primary pf-tip-ok", "Got it"); ok.type = "button";
    ok.addEventListener("click", () => { try { localStorage.setItem(KEY, "1"); } catch {} tip.classList.add("is-leaving"); setTimeout(() => tip.remove(), 250); });
    tip.appendChild(ok);
    setTimeout(() => document.body.appendChild(tip), 1200);
  }

  async function setDone(v) {
    if (STATIC) {
      const all = localAll(), g = all[guide] || {};
      if (v) g[page] = Math.floor(Date.now() / 1000); else delete g[page];
      all[guide] = g;
      try { localStorage.setItem(LOCAL, JSON.stringify(all)); } catch { toast("This browser won't keep your progress (private window?)"); }
      done = g; renderDone(); return;
    }
    try {
      const r = await post("/api/progress", { guide, page, done: v });
      if (!r.ok) throw new Error();
      done = await r.json();
      renderDone();
    } catch { toast("Couldn't save your progress: is ./fz serve still running?"); }
  }
  async function loadProgress() {
    try {
      const [t, d] = await Promise.all([
        fetch(`/${guide}/progress-pages.json`).then((r) => (r.ok ? r.json() : {})),
        STATIC ? Promise.resolve(localAll()[guide] || {}) : get(`/api/progress?guide=${encodeURIComponent(guide)}`).then((r) => (r.ok ? r.json() : {})),
      ]);
      tracked = t.pages || []; titles = t.titles || {}; done = d;
    } catch { return; }
    renderDone();
    renderStart();
    renderTaskNav();
    if (!STATIC) { showTip(); renderUpdated(); }
    const sb = document.querySelector(".sidebar");             // mdbook fills the sidebar from a script: tick it when it appears
    if (sb) new MutationObserver(() => { clearTimeout(loadProgress.t); loadProgress.t = setTimeout(tickSidebar, 50); }).observe(sb, { childList: true, subtree: true });
  }

  // ---- a way back to the list of all guides, in the top bar ----
  function renderHome() {
    const label = "All guides";
    const left = document.querySelector(".menu-bar .left-buttons");
    if (left && !left.querySelector(".pf-home")) {
      const a = el("a", "pf-ui pf-home", "");
      a.href = "/";
      a.title = STATIC ? "Back to all guides" : "Back to all your guides";
      a.setAttribute("aria-label", label);
      a.innerHTML = '<svg viewBox="0 0 24 24" width="17" height="17" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg><span>' + label + "</span>";
      left.appendChild(a);
    }
  }

  // ---- versions: every fix and checkpoint is saved; see what changed, and when a page changed since you read it ----
  const CLOCK = '<svg viewBox="0 0 24 24" width="17" height="17" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l3 2"/></svg>';
  const ago = (ts) => {
    const s = Date.now() / 1000 - ts;
    if (s < 3600) return Math.max(1, Math.round(s / 60)) + " min ago";
    if (s < 86400) return Math.round(s / 3600) + " h ago";
    if (s < 86400 * 14) return Math.round(s / 86400) + " days ago";
    return new Date(ts * 1000).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
  };

  function renderHistoryButton() {
    const left = document.querySelector(".menu-bar .left-buttons");
    if (!left || left.querySelector(".pf-hist")) return;
    const a = el("button", "pf-ui pf-home pf-hist", "");
    a.type = "button";
    a.title = "What changed in this guide: every fix and every new batch is saved as a version";
    a.setAttribute("aria-label", "Changes");
    a.innerHTML = CLOCK + "<span>Changes</span>";
    a.addEventListener("click", () => openHistory());
    left.appendChild(a);
  }

  // a page you marked done that changed afterwards gets a note under its title
  async function renderUpdated() {
    const since = done && done[page];
    if (!since) return;
    let d;
    try {
      const r = await get(`/api/history?guide=${encodeURIComponent(guide)}&page=${encodeURIComponent(page)}`);
      if (!r.ok) return;
      d = await r.json();
    } catch { return; }
    const newer = (d.versions || []).filter((v) => v.ts > since);
    const main = document.querySelector(".content main"), h1 = main && main.querySelector("h1");
    if (!newer.length || !h1 || main.querySelector(".pf-updated")) return;
    const n = el("div", "pf-ui pf-updated");
    n.appendChild(el("span", null, `Changed since you read it: ${newer.length === 1 ? newer[0].message.replace(/ \(flag [0-9a-f]+\)$/, "") : newer.length + " changes"} (${ago(newer[0].ts)}). `));
    const b = el("button", "pf-link", "See what changed");
    b.type = "button";
    b.addEventListener("click", () => openHistory(null, true, since));
    n.appendChild(b);
    (main.querySelector(".pf-readtime") || h1).insertAdjacentElement("afterend", n);
  }

  async function openHistory(openRev, onlyPage, since) {
    if (STATIC) {
      closeSheet();
      sheet = el("div", "pf-ui pf-sheet pf-list pf-history");
      const head = el("div", "pf-title", "Changes to this guide");
      const x = el("button", "pf-btn pf-close", "Close");
      x.type = "button";
      x.addEventListener("click", closeSheet);
      head.appendChild(x);
      sheet.appendChild(head);
      sheet.appendChild(siteNote([
        "Every fix and every new batch of lessons is saved as a version. This list shows them, newest first: open one " +
        "to see exactly what changed, preview the guide as it looked then, or go back to that state.",
        "A page you marked done that changes afterwards gets a note under its title, with a link to what changed."]));
      document.body.appendChild(sheet);
      return;
    }
    closeSheet();
    sheet = el("div", "pf-ui pf-sheet pf-list pf-history");
    const head = el("div", "pf-title", "Changes to this guide");
    const x = el("button", "pf-btn pf-close", "Close");
    x.type = "button";
    x.addEventListener("click", closeSheet);
    head.appendChild(x);
    sheet.appendChild(head);
    const row = el("label", "pf-only");
    const cb = el("input");
    cb.type = "checkbox";
    cb.checked = !!onlyPage;
    row.appendChild(cb);
    row.appendChild(el("span", null, "Only changes to this page"));
    sheet.appendChild(row);
    const list = el("div", "pf-vlist");
    sheet.appendChild(list);
    document.body.appendChild(sheet);

    const diffInto = async (box, rev) => {
      if (box.dataset.loaded) { box.hidden = !box.hidden; return; }
      box.hidden = false;
      box.textContent = "Loading…";
      try {
        const q = new URLSearchParams({ guide, rev: rev || "" });
        if (cb.checked) q.set("page", page);
        const r = await get("/api/history/diff?" + q);
        const d = await r.json();
        box.textContent = "";
        box.appendChild(d.diff && d.diff.trim() ? diffEl(d.diff) : el("div", "pf-empty", "No changes to show."));
        if (d.cut) box.appendChild(el("div", "pf-empty", "Cut: the rest is in ./fz diff " + guide + " " + (rev || "")));
        box.dataset.loaded = "1";
      } catch { box.textContent = "Couldn't load this change."; }
    };
    const item = (title, meta, rev, open, isNew, canGo) => {
      const it = el("div", "pf-item pf-version" + (isNew ? " pf-vnew" : ""));
      const top = el("button", "pf-vhead");
      top.type = "button";
      top.appendChild(el("span", "pf-vtitle", title));
      top.appendChild(el("span", "pf-vmeta", meta));
      const box = el("div", "pf-vdiff");
      box.hidden = true;
      let act = null;
      if (rev) {                                     // shown while the version is open
        act = el("div", "pf-row pf-fixrow pf-vact");
        const pv = el("button", "pf-btn pf-small", "Preview ↗");
        pv.type = "button";
        pv.title = "Open the guide as it looked right after this change, rendered";
        pv.addEventListener("click", () => { pv.disabled = true; previewVersion(pv, rev); });
        act.appendChild(pv);
        if (canGo) {
          const go = el("button", "pf-btn pf-small", "Go to this state");
          go.type = "button";
          go.addEventListener("click", () => { go.disabled = true; goToState(act, go, rev, "at this version"); });
          act.appendChild(go);
        }
        act.style.display = "none";
      }
      const toggle = async () => {
        await diffInto(box, rev);
        if (act) {
          const ask = act.nextElementSibling;
          if (ask && ask.classList.contains("pf-confirm")) { if (!box.hidden) return; ask.remove(); act.querySelectorAll("button").forEach((x) => { x.disabled = false; }); }
          act.style.display = box.hidden ? "none" : "";
        }
      };
      top.addEventListener("click", toggle);
      it.appendChild(top);
      if (act) it.appendChild(act);
      it.appendChild(box);
      list.appendChild(it);
      if (open) { toggle(); setTimeout(() => it.scrollIntoView({ block: "nearest" }), 50); }
    };
    const fill = async () => {
      list.textContent = "";
      let d;
      try {
        const r = await get(`/api/history?guide=${encodeURIComponent(guide)}` + (cb.checked ? `&page=${encodeURIComponent(page)}` : ""));
        d = await r.json();
      } catch { list.appendChild(el("div", "pf-empty", "Couldn't load the versions: is ./fz serve running?")); return; }
      if (!d.git) { list.appendChild(el("div", "pf-empty", "No versions: this guide isn't in a git repository (install git; my-guides/ gets one on first run).")); return; }
      if (d.pending && d.mine && !cb.checked)
        item("Not saved yet", `${d.pending} file${d.pending > 1 ? "s" : ""} changed since the last version`, "", false, true);
      (d.versions || []).forEach((v, i) => {
        const files = v.files.map((f) => f.path.replace(/\/(concepts|README)\.md$/, "")).slice(0, 3).join(", ") + (v.files.length > 3 ? ` +${v.files.length - 3} more` : "");
        item(v.message.replace(/ \(flag [0-9a-f]+\)$/, ""), `${ago(v.ts)} · ${v.rev}${files ? " · " + files : ""}`, v.rev, v.rev === openRev, since && v.ts > since,
             d.mine && (cb.checked || i > 0 || d.pending > 0));
      });
      if (!(d.versions || []).length && !d.pending) list.appendChild(el("div", "pf-empty", cb.checked ? "No saved changes to this page yet." : "No versions yet."));
      if (d.mine) list.appendChild(el("div", "pf-empty pf-vhelp", `To go back to a version, open it and press Go to this state (or ./fz restore ${guide} <version>).`));
    };
    cb.addEventListener("change", fill);
    fill();
  }

  // ---- guides write http://localhost:8800 in commands (curl of a file the book serves); show the address the
  //      reader has the book open at, so a guide works on any port. Copy buttons copy the code's text, so they follow ----
  const BOOK = "http://localhost:8800";
  function fixAddresses() {
    if (location.origin === BOOK || !/^https?:$/.test(location.protocol)) return;
    document.querySelectorAll(".content main code").forEach((c) => {
      if (!c.textContent.includes(BOOK)) return;
      const walk = document.createTreeWalker(c, NodeFilter.SHOW_TEXT);
      for (let n; (n = walk.nextNode());) if (n.nodeValue.includes(BOOK)) n.nodeValue = n.nodeValue.split(BOOK).join(location.origin);
      if (c.textContent.includes(BOOK)) c.textContent = c.textContent.split(BOOK).join(location.origin);   // split by highlighting
    });
    document.querySelectorAll(`.content main a[href^="${BOOK}"]`).forEach((a) => { a.href = location.origin + a.getAttribute("href").slice(BOOK.length); });
  }

  // ---- reading time under a lesson's title: prose at ~200 words a minute, plus code and animations ----
  function renderReadTime() {
    if (!/^chapters\/[^/]+\/concepts\.html$/.test(page)) return;
    const main = document.querySelector(".content main");
    const h1 = main && main.querySelector("h1");
    if (!h1 || main.querySelector(".pf-readtime")) return;
    const c = main.cloneNode(true);
    let deeper = 0;
    c.querySelectorAll("details").forEach((d) => { if (/go deeper/i.test(d.querySelector("summary")?.textContent || "")) deeper++; d.remove(); });
    const code = c.querySelectorAll("pre").length;
    const anims = c.querySelectorAll("iframe.stage").length;
    c.querySelectorAll("pre, iframe, script").forEach((e) => e.remove());
    const words = (c.textContent.match(/\S+/g) || []).length;
    const min = Math.max(2, Math.round(words / 200 + code * 0.3 + anims * 1.5));
    const d = el("div", "pf-ui pf-readtime", `About ${min} min read` + (deeper ? ` · ${deeper} optional Go deeper section${deeper > 1 ? "s" : ""}` : ""));
    h1.insertAdjacentElement("afterend", d);
  }

  // ---- static: a footer with the kit, and a GitHub issue about this page (with the selected text, if any) ----
  function renderFooter() {
    const main = root();
    if (main.querySelector(".fz-made")) return;
    const p = el("p", "pf-ui fz-made");
    p.append("Made with ");
    if (REPO) { const a = el("a", "", "fromzero"); a.href = REPO; p.append(a); } else p.append("fromzero");
    p.append(": Claude Code writes a hands-on course on any topic, on your own machine, and you correct it as you read.");
    if (REPO) {
      const r = el("a", "", "Report a problem with this page");
      const where = () => `${guide}: ${(document.querySelector(".content main h1") || {}).textContent || page} (${location.href})`;
      const fill = () => {
        const q = String(getSelection() || "").trim().slice(0, 1500);
        r.href = `${REPO}/issues/new?template=sample-content.yml&title=${encodeURIComponent(guide + ": ")}` +
                 `&where=${encodeURIComponent(where())}` + (q ? `&quote=${encodeURIComponent(q)}` : "");
      };
      fill();
      r.target = "_blank"; r.rel = "noopener";
      r.addEventListener("mousedown", fill);
      p.append(" · ", r);
    }
    main.appendChild(p);
  }

  async function load() {
    if (STATIC) renderFooter();
    renderHome();
    renderHistoryButton();
    renderReadTime();
    fixAddresses();
    setupZoom();
    loadProgress();
    try {
      const r = await get(`/api/feedback?guide=${encodeURIComponent(guide)}&page=${encodeURIComponent(page)}`);
      if (!r.ok) return;
      const d = await r.json();
      flags = d.items || [];
      fixerSeen = d.fixer_seen; serverNow = d.now || 0; upstream = d.upstream || null;
    } catch { loadThreads(); return; }
    paint();
    renderPill();
    loadThreads();
    watchFixes();
  }

  // ---- fix from the book: the worker proposes, the reader approves, the worker applies and rebuilds ----
  const FIX_LIVE = ["requested", "working", "approved", "applying", "undo", "undoing"];
  const fixState = (f) => (f.fix && f.fix.state) || "";
  let fixTimer = null;

  function watchFixes() {
    const live = flags.some((f) => FIX_LIVE.includes(fixState(f)));
    if (live && !fixTimer) fixTimer = setInterval(refreshFixes, 6000);
    if (!live && fixTimer) { clearInterval(fixTimer); fixTimer = null; }
  }

  async function refreshFixes() {
    let d;
    try {
      const r = await get(`/api/feedback?guide=${encodeURIComponent(guide)}&page=${encodeURIComponent(page)}`);
      if (!r.ok) return;
      d = await r.json();
    } catch { return; }
    const before = {};
    flags.forEach((f) => { before[f.id] = fixState(f) + "|" + ((f.fix || {}).progress || ""); });
    flags = d.items || [];
    fixerSeen = d.fixer_seen; serverNow = d.now || 0;
    let changed = false;
    flags.forEach((f) => {
      const was = (before[f.id] || "").split("|")[0], now = fixState(f);
      if (before[f.id] !== now + "|" + ((f.fix || {}).progress || "")) changed = true;
      if (was === now) return;
      if (now === "proposed") toast("Fix proposal ready: tap the flag pill to review it");
      else if (now === "done" && f.status === "fixed") toast("Fix applied. Reload the page to see it.");
      else if (now === "failed") toast("The fix failed: see the flag list");
    });
    paint(); renderPill(); watchFixes();
    // redraw the open list, unless the reader is in the middle of typing a comment
    const typing = sheet && sheet.querySelector("textarea") && sheet.querySelector("textarea").value;
    if (changed && sheet && sheet.classList.contains("pf-list") && !typing) { const y = sheet.scrollTop; openList(); sheet.scrollTop = y; }
  }

  // a confirmation in place of a row of buttons, in the book's own look (no browser dialog): what will happen, a
  // button that does it, and Cancel, which puts the row back. onOk may return a promise; if it throws, the row is back
  function askInline(row, clicked, text, okLabel, onOk) {
    const ask = el("div", "pf-confirm");
    ask.appendChild(el("div", "pf-confirm-text", text));
    const btns = el("div", "pf-row pf-fixrow");
    const ok = el("button", "pf-btn pf-small pf-primary", okLabel);
    const no = el("button", "pf-btn pf-small", "Cancel");
    ok.type = no.type = "button";
    const back = () => { ask.remove(); row.style.display = ""; if (clicked) clicked.disabled = false; };
    no.addEventListener("click", back);
    ok.addEventListener("click", async () => {
      ok.disabled = no.disabled = true;
      ok.textContent = "Working…";
      try { await onOk(); } catch (e) { toast("Could not do that: " + String(e.message || e).slice(0, 140)); back(); }
    });
    btns.appendChild(ok);
    btns.appendChild(no);
    ask.appendChild(btns);
    row.style.display = "none";
    row.insertAdjacentElement("afterend", ask);
    ok.focus();
  }

  // a server started before the book was rebuilt doesn't know the newer endpoints (the static files answer 405)
  const OLD_SERVER = "the server is older than this page: restart it (Ctrl-C, then ./fz serve)";

  // "Preview ↗" of a version: the guide as it was at rev, built as a separate book, opened on the page it changed
  async function previewVersion(b, rev) {
    const w = window.open("", "_blank");                 // opened now, while the click still counts
    const label = b.textContent;
    b.textContent = "Building preview…";
    try {
      const r = await post("/api/history/preview", { guide, rev, page });
      if (r.status === 405) throw new Error(OLD_SERVER);
      if (!r.ok) { let m = ""; try { m = (await r.json()).detail; } catch { /* not json */ } throw new Error(m || "HTTP " + r.status); }
      const url = (await r.json()).url;
      if (w) w.location = url; else location.href = url;
    } catch (e) {
      if (w) w.close();
      toast("No preview: " + String(e.message || e).slice(0, 200));
    }
    b.textContent = label;
    b.disabled = false;
  }

  // "Go to this state": the whole guide back as it was at version rev, saved as a new version
  async function goToState(row, clicked, rev, when) {
    let d;
    try {
      const r = await get(`/api/history?guide=${encodeURIComponent(guide)}`);
      d = await r.json();
    } catch { toast("Couldn't load the versions: is ./fz serve running?"); clicked.disabled = false; return; }
    const revs = (d.versions || []).map((v) => v.rev);
    const n = revs.findIndex((r) => r.startsWith(rev) || rev.startsWith(r));
    if (n < 0) { toast(`Version ${rev} isn't in this guide's history`); clicked.disabled = false; return; }
    if (n === 0 && !d.pending) { toast("The guide is already in this state"); clicked.disabled = false; return; }
    const gone = [n ? `the ${n} later version${n > 1 ? "s" : ""}` : "", d.pending ? "the changes not saved yet" : ""].filter(Boolean).join(" and ");
    askInline(row, clicked,
      `Put the whole guide back to how it was ${when} (version ${rev})? This takes out ${gone}; fixes among them ` +
      "open their flags again. It's saved as a new version, so you can come back.",
      "Go back", async () => {
        const r = await post("/api/history/restore", { guide, rev });
        if (r.status === 405) throw new Error(OLD_SERVER);
        if (!r.ok) { let m = ""; try { m = (await r.json()).detail; } catch { /* not json */ } throw new Error(m || "HTTP " + r.status); }
        const res = await r.json();
        if (!res.version) { toast("The guide is already in this state"); return; }
        toast(`Back to version ${rev}, saved as ${res.version}` + (res.built ? "" : ". The book didn't rebuild: " + res.error));
        if (res.built) setTimeout(() => location.reload(), 900);
      });
  }

  async function fixAction(f, action, extra) {
    try {
      const r = await post(`/api/feedback/${f.id}/fix`, Object.assign({ action }, extra || {}));
      if (!r.ok) { let m = ""; try { m = (await r.json()).detail; } catch { /* not json */ } throw new Error(m || "HTTP " + r.status); }
      const item = (await r.json()).item;
      flags = flags.map((x) => (x.id === f.id ? item : x));
      paint(); renderPill(); watchFixes(); openList();
    } catch (e) { toast("Could not do that: " + String(e.message || e).slice(0, 140)); }
  }

  // a unified diff as phone-readable before/after blocks, with the changed part of each line marked
  function diffEl(diff) {
    const box = el("div", "pf-diff");
    const lines = diff.split("\n");
    const clip = (t) => (t.length > 220 ? t.slice(0, 220) + " …" : t);
    const pair = (a, b) => {
      let p = 0;
      while (p < a.length && p < b.length && a[p] === b[p]) p++;
      let q = 0;
      while (q < a.length - p && q < b.length - p && a[a.length - 1 - q] === b[b.length - 1 - q]) q++;
      const mk = (t, cls) => {
        const row = el("div", "pf-dl " + cls);
        row.appendChild(document.createTextNode(t.slice(0, p)));
        row.appendChild(el("mark", null, t.slice(p, t.length - q)));
        row.appendChild(document.createTextNode(t.slice(t.length - q)));
        return row;
      };
      box.appendChild(mk(a, "pf-del"));
      box.appendChild(mk(b, "pf-add"));
    };
    for (let i = 0; i < lines.length;) {
      const l = lines[i];
      if (l.startsWith("diff ") || l.startsWith("--- ") || l.startsWith("\\ ") ||
          /^(index |new file mode|deleted file mode|old mode|new mode|similarity |rename |Binary files)/.test(l)) { i++; continue; }
      if (l.startsWith("+++ ")) {
        const name = l.slice(4).split("\t")[0];
        box.appendChild(el("div", "pf-dfile", name === "/dev/null" ? "(file deleted)" : name.replace(/^work\/[^/]+\//, "").replace(/^b\//, "")));
        i++;
      } else if (l.startsWith("@@")) {
        box.appendChild(el("div", "pf-dhunk", "line " + ((l.match(/\+(\d+)/) || [])[1] || "?")));
        i++;
      } else if (l.startsWith("-") || l.startsWith("+")) {
        const del = [], add = [];
        for (; i < lines.length && lines[i].startsWith("-") && !lines[i].startsWith("--- "); i++) del.push(lines[i].slice(1));
        for (; i < lines.length && lines[i].startsWith("+") && !lines[i].startsWith("+++ "); i++) add.push(lines[i].slice(1));
        if (del.length === add.length) del.forEach((a, k) => pair(a, add[k]));
        else {
          del.forEach((a) => box.appendChild(el("div", "pf-dl pf-del", a)));
          add.forEach((b) => box.appendChild(el("div", "pf-dl pf-add", b)));
        }
      } else {
        if (l.trim()) box.appendChild(el("div", "pf-dl pf-ctx", clip(l.slice(1))));
        i++;
      }
    }
    return box;
  }

  // a correction to a sample or a community guide helps everyone: a pre-filled issue on the kit's repository (or the text, to paste)
  function reportUpstream(f) {
    const p = (f.fix || {}).proposal || {};
    const kinds = ["incorrect", "unclear", "outdated", "didn't work for me", "too verbose", "missing something", "typo"];
    const kind = kinds.find((k) => (f.tags || []).some((t) => t.startsWith(k))) || "";
    const where = [f.guide, f.page || "index.html", f.heading].filter(Boolean).join(", ");
    let detail = [f.note && "Reader's note: " + f.note, p.summary && "Proposed fix: " + p.summary, p.checked && "Checked: " + p.checked]
                   .filter(Boolean).join("\n\n");
    const fields = (diff) => ({ template: "sample-content.yml", title: `${f.guide}: ${kind || "problem"} in ${f.heading || f.page || "the front page"}`,
                                where, quote: f.selected.slice(0, 1500), kind, detail: detail + (diff ? "\n\n```diff\n" + diff + "\n```" : "") });
    if (!upstream) {
      const t = fields(p.diff || "");
      navigator.clipboard.writeText(`**Where:** ${t.where}\n\n**The passage:**\n> ${t.quote}\n\n**What's wrong:** ${t.kind}\n\n${t.detail}`)
        .then(() => toast("Copied: paste it into a new issue on the fromzero repository"), () => toast("Couldn't copy to the clipboard"));
      return;
    }
    let diff = p.diff || "", url;
    for (;;) {                                                // keep the address under what browsers and GitHub accept
      url = upstream + "/issues/new?" + new URLSearchParams(fields(diff));
      if (url.length < 7500 || !diff) break;
      diff = diff.length > 400 ? diff.slice(0, Math.floor(diff.length * 0.7)) + "\n... (cut: the full diff is in the book)" : "";
    }
    window.open(url, "_blank", "noopener");
  }

  // the fix part of one flag in the list: state line, proposal, buttons
  function fixEl(f) {
    if (STATIC) {                       // the button is there; what it does is said, not faked
      const box = el("div", "pf-fix");
      const row = el("div", "pf-row pf-fixrow");
      const b = el("button", "pf-btn pf-small pf-primary", "Fix now");
      b.type = "button";
      const show = () => { if (!box.querySelector(".pf-site")) box.appendChild(siteNote(SITE_FIX)); b.remove(); };
      b.addEventListener("click", show);
      row.appendChild(b);
      box.appendChild(row);
      if ((f.fix || {}).state === "site") show();
      return box;
    }
    const fx = f.fix || {}, st = fx.state || "";
    const box = el("div", "pf-fix");
    const btnRow = el("div", "pf-row pf-fixrow");
    const mk = (label, cls, fn) => {
      const b = el("button", "pf-btn pf-small " + (cls || ""), label);
      b.type = "button";
      b.addEventListener("click", () => { b.disabled = true; fn(b); });
      btnRow.appendChild(b);
      return b;
    };
    const piAway = fixerSeen == null || serverNow - fixerSeen > 150;
    const lead = fx.lead && flags.find((g) => g.id === fx.lead);
    const leadQuote = lead ? ` ("${lead.selected.length > 60 ? lead.selected.slice(0, 60) + "…" : lead.selected}")` : "";
    if (st === "grouped") {
      box.appendChild(el("div", "pf-fixstate", "Part of a combined fix: its proposal is on the first of these flags" + leadQuote +
                                               ". Approve or reject it there; it settles this one too."));
      return box;
    }
    if (fx.group && fx.group.length && ["requested", "working", "proposed", "failed"].includes(st))
      box.appendChild(el("div", "pf-checked", `Combined fix for ${fx.group.length + 1} flags on this page: one proposal, one change, one version.`));
    if (st === "requested") {
      box.appendChild(el("div", "pf-fixstate", piAway ? "Fix requested. The fix worker is not running; it starts when the server is restarted." : "Fix requested: starting…"));
      mk("Cancel request", "", () => fixAction(f, "reject"));
    } else if (st === "working") {
      box.appendChild(el("div", "pf-fixstate pf-live", "Working on a proposal" + (fx.progress ? ": " + fx.progress : "…")));
    } else if (st === "approved" || st === "applying") {
      box.appendChild(el("div", "pf-fixstate pf-live", st === "approved" ? "Approved: applying…" : "Applying" + (fx.progress ? ": " + fx.progress : "…")));
    } else if (st === "undo" || st === "undoing") {
      box.appendChild(el("div", "pf-fixstate pf-live", "Undoing the fix" + (fx.progress ? ": " + fx.progress : "…")));
    } else if (st === "failed") {
      box.appendChild(el("div", "pf-fixstate pf-failed", "Fix failed: " + (fx.error || "unknown error")));
    } else if (st === "undone" && fx.undone) {
      box.appendChild(el("div", "pf-checked", `Fix undone: version ${fx.undone.version} was taken out (saved as ${fx.undone.by}). ` +
                                               "The flag is open again: leave it, or press Fix now with a different note."));
      if (fx.error) box.appendChild(el("div", "pf-fixstate pf-failed", fx.error));
    }
    const p = fx.proposal;
    if (p && (st === "proposed" || (st === "failed" && fx.stage === "apply"))) {
      const sum = el("div", "pf-msg pf-prop");
      sum.innerHTML = md((p.verdict === "keep" ? "**No change proposed.** " : "") + (p.summary || ""));
      box.appendChild(sum);
      if (p.checked) box.appendChild(el("div", "pf-checked", "Checked: " + p.checked));
      if (/^no\b/i.test(p.reproduced || "")) box.appendChild(el("div", "pf-checked pf-warn", "Not reproduced here: " + p.reproduced.replace(/^no\W*/i, "")));
      else if (/^yes\b/i.test(p.reproduced || "")) box.appendChild(el("div", "pf-checked", "Reproduced here before fixing it."));
      if (p.also) box.appendChild(el("div", "pf-checked", "Also: " + p.also));
      if (p.evidence && p.evidence.length) box.appendChild(el("div", "pf-checked", "Evidence added: " + p.evidence.join(", ")));
      if (p.checks === "pass" && p.verdict !== "keep") box.appendChild(el("div", "pf-checked", "The guide's checks pass with this change."));
      const cost = [p.took_s != null && "took " + (p.took_s < 90 ? p.took_s + " s" : Math.round(p.took_s / 60) + " min"),
                    p.turns && p.turns + " steps", p.cost_usd != null && `about $${p.cost_usd.toFixed(2)} at API prices (on a Pro or Max plan, it counts toward your usage instead)`]
                   .filter(Boolean).join(" · ");
      if (cost) box.appendChild(el("div", "pf-cost", cost));
      if (p.sample && p.verdict !== "keep" && st === "proposed")
        box.appendChild(el("div", "pf-checked pf-warn", "This guide comes with fromzero (a sample or a community guide). Approving copies it into my-guides/, " +
                                                         "and from then on git pull no longer updates your copy. Report upstream to fix it for everyone."));
      if (p.verdict !== "keep" && st === "proposed")
        mk("Preview ↗", "", async (b) => {
          const w = window.open("", "_blank");               // opened now, while the click still counts, then pointed at the preview
          b.textContent = "Building preview…";
          try {
            const r = await post(`/api/feedback/${f.id}/preview`, {});
            if (!r.ok) { let m = ""; try { m = (await r.json()).detail; } catch { /* not json */ } throw new Error(m || "HTTP " + r.status); }
            const id = (f.heading || "").toLowerCase().replace(/\s+/g, "-").replace(/[^a-z0-9_-]/g, "");   // mdbook's heading ids
            const url = (await r.json()).url + (id ? "#" + id : "");
            if (w) w.location = url; else location.href = url;
          } catch (e) {
            if (w) w.close();
            toast("No preview: " + String(e.message || e).slice(0, 200));
          }
          b.textContent = "Preview ↗";
          b.disabled = false;
        }).title = "Open the page as it will look with this change, animations included";
      if (p.diff && p.diff.trim()) box.appendChild(diffEl(p.diff));
      mk(st === "failed" ? "Retry" : p.verdict === "keep" ? "OK, keep as is" : "Approve & apply", "pf-primary", () => fixAction(f, "approve", { hash: p.hash }));
      mk("Reject", "", () => fixAction(f, "reject"));
      mk("Revise…", "", (b) => {
        b.remove();
        const ta = el("textarea", "pf-note");
        ta.rows = 2;
        ta.placeholder = "What should be different in the proposal?";
        const go = el("button", "pf-btn pf-small pf-primary", "Send back");
        go.type = "button";
        go.addEventListener("click", () => {
          if (!ta.value.trim()) { toast("Say what should change"); return; }
          go.disabled = true;
          fixAction(f, "revise", { note: ta.value.trim() });
        });
        box.appendChild(ta);
        box.appendChild(go);
        ta.focus();
      });
    } else if (f.status === "open" && !FIX_LIVE.includes(st)) {
      mk(st === "failed" ? "Try again" : "Fix now", "pf-primary", () => fixAction(f, "request"));
    }
    if (st === "done" && f.status === "fixed") {
      mk("Reload page", "", () => location.reload());
      if (fx.version) mk("See the change", "", (b) => { b.disabled = false; openHistory(fx.version); });
      if (fx.version) mk("Preview ↗", "", (b) => previewVersion(b, fx.version)).title = "Open the guide as it looked right after this fix, rendered";
      if (fx.version && !fx.lead) mk("Undo this fix", "", (b) => askInline(btnRow, b,
        `Take this fix out of the guide? Only what version ${fx.version} changed is undone; later changes stay. ` +
        "It's saved as a new version, so you can bring it back.", "Undo it", () => fixAction(f, "undo")));
      if (fx.version) mk("Go to this state", "", (b) => goToState(btnRow, b, fx.version, "right after this fix"));
      if (fx.undo_error) box.appendChild(el("div", "pf-fixstate pf-failed", "Couldn't undo: " + fx.undo_error));
    }
    if (p && p.sample && p.verdict !== "keep" && ["proposed", "done"].includes(st))
      mk(upstream ? "Report upstream ↗" : "Copy as an issue", "", (b) => { reportUpstream(f); b.disabled = false; });
    if (btnRow.childNodes.length) box.appendChild(btnRow);
    return box;
  }

  async function send(tags, note, fix) {
    const body = Object.assign({ guide, page, tags, note, fix: !!fix }, pending);
    try {
      const r = await post("/api/feedback", body);
      if (!r.ok) throw new Error(await r.text());
      flags.push((await r.json()).item);
      toast(STATIC ? "Flag saved in this browser" : fix ? "Fix requested: the proposal will show up in the flag list" : "Flag saved");
      closeSheet();
      window.getSelection().removeAllRanges();
      paint();
      renderPill();
      watchFixes();
      if (fix || STATIC) openList();
    } catch (e) {
      toast("Could not save the flag: " + String(e.message || e).slice(0, 120));
    }
  }

  async function withdraw(f) {
    try {
      const r = await post(`/api/feedback/${f.id}`, { status: "withdrawn" });
      if (!r.ok) throw new Error();
      flags = flags.filter((x) => x.id !== f.id);
      paint(); renderPill(); openList();
    } catch { toast("Could not withdraw the flag"); }
  }

  // ---- UI ----
  function closeSheet() { if (sheet) { sheet.remove(); sheet = null; } }

  function openSheet() {
    closeSheet();
    hideBtn();
    sheet = el("div", "pf-ui pf-sheet");
    sheet.appendChild(el("div", "pf-title", pending.anim ? `Flag animation step ${pending.step}` : "Flag this passage"));
    sheet.appendChild(el("blockquote", "pf-quote", pending.selected.length > 280 ? pending.selected.slice(0, 280) + "…" : pending.selected));
    const chips = el("div", "pf-chips");
    const chosen = new Set();
    TAGS.forEach((t) => {
      const c = el("button", "pf-chip", t);
      c.type = "button";
      c.addEventListener("click", () => { chosen.has(t) ? chosen.delete(t) : chosen.add(t); c.classList.toggle("on"); });
      chips.appendChild(c);
    });
    sheet.appendChild(chips);
    const ta = el("textarea", "pf-note");
    ta.placeholder = "What's wrong, or what would be better? (optional)";
    ta.rows = 3;
    sheet.appendChild(ta);
    const row = el("div", "pf-row");
    const cancel = el("button", "pf-btn", "Cancel");
    const ok = el("button", "pf-btn", "Save flag");
    const fixNow = el("button", "pf-btn pf-primary", "Save + fix now");
    cancel.type = ok.type = fixNow.type = "button";
    fixNow.title = "Save the flag and have a correction worked out now; you approve it before anything in the guide changes";
    cancel.addEventListener("click", closeSheet);
    const save = (fix) => () => {
      if (!chosen.size && !ta.value.trim()) { toast("Pick a reason or write a note"); return; }
      ok.disabled = fixNow.disabled = true;
      send([...chosen], ta.value.trim(), fix);
    };
    ok.addEventListener("click", save(false));
    fixNow.addEventListener("click", save(true));
    row.appendChild(cancel); row.appendChild(ok); row.appendChild(fixNow);
    sheet.appendChild(row);
    document.body.appendChild(sheet);
  }

  function openList() {
    closeSheet();
    sheet = el("div", "pf-ui pf-sheet pf-list");
    const head = el("div", "pf-title", `Flags on this page (${flags.length})`);
    const x = el("button", "pf-btn pf-close", "Close");
    x.type = "button";
    x.addEventListener("click", closeSheet);
    head.appendChild(x);
    sheet.appendChild(head);
    if (!flags.length) sheet.appendChild(el("div", "pf-empty", "None. Select some text to flag it."));
    if (STATIC && flags.length && !flags.some((f) => (f.fix || {}).state === "site")) sheet.appendChild(siteNote(["Flags are kept with the course. Run /fromzero-fix in " +
      "Claude Code, or press Fix now on one, and Claude rechecks each flagged passage and proposes a correction for you to approve."]));
    const fixable = flags.filter((f) => f.status === "open" && ["", "rejected", "undone"].concat(
      (f.fix && f.fix.stage === "apply") ? [] : ["failed"]).includes(fixState(f)));
    if (fixable.length >= 2) {
      const all = el("button", "pf-btn pf-small pf-primary pf-fixall", `Fix all ${fixable.length} open flags together`);
      all.type = "button";
      all.title = "One fix job for every open flag on this page: one proposal to review, one change, one version";
      all.addEventListener("click", async () => {
        if (STATIC) { all.replaceWith(siteNote(["One fix job for every open flag on this page: Claude works out one " +
          "proposal that covers them all, you review it once, and it's applied as one change and one version."])); return; }
        all.disabled = true;
        try {
          const r = await post("/api/feedback/fixall", { guide, page });
          if (!r.ok) { let m = ""; try { m = (await r.json()).detail; } catch { /* not json */ } throw new Error(m || "HTTP " + r.status); }
          toast(`Combined fix requested for ${(await r.json()).count} flags`);
          await refreshFixes();
          openList();
        } catch (e) {
          toast("No combined fix: " + String(e.message || e).slice(0, 200));
          all.disabled = false;
        }
      });
      sheet.appendChild(all);
    }
    flags.forEach((f) => {
      const item = el("div", "pf-item pf-s-" + f.status);
      const top = el("div", "pf-item-top");
      top.appendChild(el("span", "pf-status", STATUS_LABEL[f.status] || f.status));
      top.appendChild(el("span", "pf-tags", (f.tags || []).join(" · ")));
      item.appendChild(top);
      const q = el("blockquote", "pf-quote", (f.anim ? `[animation step ${f.step}] ` : "") + (f.selected.length > 200 ? f.selected.slice(0, 200) + "…" : f.selected));
      if (f._range) {
        q.classList.add("pf-jump");
        q.addEventListener("click", () => {
          closeSheet();
          const r = f._range.getBoundingClientRect();
          window.scrollTo({ top: window.scrollY + r.top - 120, behavior: "smooth" });
        });
      }
      item.appendChild(q);
      if (f.note) item.appendChild(el("div", "pf-mynote", "You: " + f.note));
      if (f.thread_id) item.appendChild(el("div", "pf-tags", "Ask discussion attached"));
      const showsProposal = f.fix && f.fix.proposal && ["proposed", "failed"].includes(f.fix.state);
      if (f.resolution && !showsProposal) item.appendChild(el("div", "pf-resolution", "Fix: " + f.resolution));
      item.appendChild(fixEl(f));
      if (f.status === "open" && !FIX_LIVE.includes(fixState(f)) && fixState(f) !== "grouped") {
        const w = el("button", "pf-btn pf-small", "Withdraw");
        w.type = "button";
        w.addEventListener("click", () => withdraw(f));
        item.appendChild(w);
      }
      sheet.appendChild(item);
    });
    document.body.appendChild(sheet);
  }

  function renderPill() {
    if (!pill) {
      pill = el("button", "pf-ui pf-pill");
      pill.type = "button";
      pill.addEventListener("click", openList);
      document.body.appendChild(pill);
    }
    const open = flags.filter((f) => f.status === "open" || f.status === "proposed").length;
    const FLAG = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 21V4"/><path d="M5 4h11l-2 4 2 4H5"/></svg>';
    pill.innerHTML = FLAG + "<span>Flags</span>" +
      (flags.length ? `<b class="pf-count">${open ? open : flags.length + " ✓"}</b>` : "");
    pill.title = flags.length ? `Flags on this page: ${open} open, ${flags.length - open} done` : "Flags on this page (select text to flag it)";
    pill.setAttribute("aria-label", pill.title);
    pill.classList.toggle("pf-has-open", open > 0);
  }


  // ---- Ask: live questions about a highlight or the page (answered by Claude Code on this machine) ----
  let askEl = null, askPill = null, askThreads = [], askCur = null, askBusy = false, askAbort = null;
  const askOpen = () => !!askEl;
  const BUBBLE = '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20.5l1.4-4.9A8 8 0 1 1 21 12z"/><path d="M9.6 9.6a2.4 2.4 0 1 1 3.3 2.2c-.6.3-.9.8-.9 1.4"/><path d="M12 16h.01"/></svg>';
  const esc = (t) => t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

  // small, safe markdown renderer: escapes everything first, then adds a few block and inline forms
  function md(src) {
    const inline = (t) => esc(t)
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>")
      .replace(/(^|[\s(])\*([^*\s][^*]*)\*/g, "$1<i>$2</i>")
      .replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
    const out = [];
    const lines = src.replace(/\r/g, "").split("\n");
    let i = 0;
    while (i < lines.length) {
      const l = lines[i];
      if (/^\s*```/.test(l)) {
        const buf = [];
        for (i++; i < lines.length && !/^\s*```/.test(lines[i]); i++) buf.push(lines[i]);
        i++;
        out.push("<pre><code>" + esc(buf.join("\n")) + "</code></pre>");
      } else if (/^\s*\|.*\|\s*$/.test(l) && i + 1 < lines.length && /^\s*\|[\s:|-]+\|\s*$/.test(lines[i + 1])) {
        const row = (r, tag) => "<tr>" + r.trim().replace(/^\||\|$/g, "").split("|").map((c) => `<${tag}>${inline(c.trim())}</${tag}>`).join("") + "</tr>";
        let h = "<table>" + row(l, "th");
        for (i += 2; i < lines.length && /^\s*\|.*\|\s*$/.test(lines[i]); i++) h += row(lines[i], "td");
        out.push(h + "</table>");
      } else if (/^\s*([-*]|\d+\.)\s+/.test(l)) {
        const ordered = /^\s*\d+\./.test(l);
        const items = [];
        for (; i < lines.length && (/^\s*([-*]|\d+\.)\s+/.test(lines[i]) || (/^\s{2,}\S/.test(lines[i]) && items.length)); i++) {
          if (/^\s*([-*]|\d+\.)\s+/.test(lines[i])) items.push(lines[i].replace(/^\s*([-*]|\d+\.)\s+/, ""));
          else items[items.length - 1] += " " + lines[i].trim();
        }
        out.push(`<${ordered ? "ol" : "ul"}>` + items.map((x) => "<li>" + inline(x) + "</li>").join("") + `</${ordered ? "ol" : "ul"}>`);
      } else if (/^#{1,4}\s+/.test(l)) {
        out.push("<h4>" + inline(l.replace(/^#{1,4}\s+/, "")) + "</h4>"); i++;
      } else if (/^\s*>\s?/.test(l)) {
        const buf = [];
        for (; i < lines.length && /^\s*>\s?/.test(lines[i]); i++) buf.push(lines[i].replace(/^\s*>\s?/, ""));
        out.push("<blockquote>" + inline(buf.join(" ")) + "</blockquote>");
      } else if (!l.trim()) {
        i++;
      } else {
        const buf = [];
        for (; i < lines.length && lines[i].trim() && !/^\s*(```|#{1,4}\s|>|\||([-*]|\d+\.)\s)/.test(lines[i]); i++) buf.push(lines[i]);
        if (!buf.length) { buf.push(lines[i]); i++; }
        out.push("<p>" + inline(buf.join(" ")) + "</p>");
      }
    }
    return out.join("");
  }

  async function loadThreads() {
    try {
      const r = await get(`/api/threads?guide=${encodeURIComponent(guide)}&page=${encodeURIComponent(page)}`);
      if (r.ok) askThreads = (await r.json()).threads || [];
    } catch { /* offline: the panel still works for new questions */ }
    renderAskPill();
  }

  function renderAskPill() {
    if (!askPill) {
      askPill = el("button", "pf-ui pf-pill pf-askpill");
      askPill.type = "button";
      askPill.title = "Ask a question about this page";
      askPill.setAttribute("aria-label", "Ask a question about this page");
      askPill.addEventListener("click", () => (askOpen() ? closeAsk() : openAsk(null)));
      document.body.appendChild(askPill);
    }
    askPill.innerHTML = BUBBLE + "<span>Ask</span>" + (askThreads.length ? `<b class="pf-count">${askThreads.length}</b>` : "");
  }

  function closeAsk() {
    if (askAbort) askAbort.abort();
    if (askEl) { askEl.remove(); askEl = null; }
    askCur = null;
  }

  // ctx: {selected, heading} for a new question about a highlight; null = page level (shows earlier threads)
  function openAsk(ctx, thread) {
    closeSheet();
    if (askEl) askEl.remove();
    askCur = thread || { id: null, selected: (ctx && ctx.selected) || "", heading: (ctx && ctx.heading) || "",
                         before: (ctx && ctx.before) || "", after: (ctx && ctx.after) || "", messages: [] };
    askEl = el("div", "pf-ui pf-ask");
    askEl.setAttribute("role", "dialog");
    askEl.setAttribute("aria-label", "Ask a question");
    const head = el("div", "pf-ask-head");
    const title = el("div", "pf-ask-title");
    title.innerHTML = `<span class="pf-ask-icon">${BUBBLE}</span><span>Ask a question</span>`;
    head.appendChild(title);
    const right = el("span", "pf-ask-actions");
    if (askThreads.length) {
      const all = el("button", "pf-hbtn", "");
      all.type = "button";
      all.innerHTML = `Earlier <b class="pf-count">${askThreads.length}</b>`;
      all.title = "Your earlier questions on this page";
      all.addEventListener("click", showThreads);
      right.appendChild(all);
    }
    const x = el("button", "pf-xbtn", "×");
    x.type = "button";
    x.title = "Close (Esc)";
    x.setAttribute("aria-label", "Close");
    x.addEventListener("click", closeAsk);
    right.appendChild(x);
    head.appendChild(right);
    askEl.appendChild(head);

    const body = el("div", "pf-ask-body");
    askEl.appendChild(body);
    let chips = null;
    if (askCur.selected) {
      body.appendChild(el("div", "pf-ask-label", "About this passage"));
      body.appendChild(el("blockquote", "pf-quote", askCur.selected.length > 400 ? askCur.selected.slice(0, 400) + "…" : askCur.selected));
    }
    if (!askCur.messages.length) {
      const empty = el("div", "pf-ask-empty");
      empty.appendChild(el("div", "pf-ask-lead", askCur.selected ? "What would you like to know about it?" : "What would you like to know?"));
      if (!askCur.selected) empty.appendChild(el("div", "pf-ask-sub", "Ask anything about this page. To ask about one passage, select it in the text and press Ask."));
      chips = el("div", "pf-suggest");
      (askCur.selected
        ? ["Explain this more simply", "Why does it work this way?", "Show me an example"]
        : ["Explain the main idea of this page simply", "What should I remember from this page?", "Give me an example I can try"]
      ).forEach((q) => {
        const c = el("button", "pf-sugg", q);
        c.type = "button";
        c.addEventListener("click", () => { ta.value = q; go(); });
        chips.appendChild(c);
      });
      empty.appendChild(chips);
      body.appendChild(empty);
    }
    askCur.messages.forEach((m) => addMsg(body, m.role, m.text, m.error));

    const form = el("div", "pf-ask-form");
    const box = el("div", "pf-ask-box");
    const ta = el("textarea", "pf-ask-input");
    ta.rows = 2;
    ta.placeholder = askCur.messages.length ? "Ask a follow-up…" : askCur.selected ? "Ask about this passage…" : "Ask about this page…";
    const send = el("button", "pf-send", "");
    send.type = "button";
    send.title = "Send (Enter)";
    send.setAttribute("aria-label", "Send");
    send.innerHTML = '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5M5 12l7-7 7 7"/></svg>';
    const grow = () => { ta.style.height = "auto"; ta.style.height = Math.min(ta.scrollHeight, 180) + "px"; send.classList.toggle("is-ready", !!ta.value.trim()); };
    ta.addEventListener("input", grow);
    box.appendChild(ta);
    box.appendChild(send);
    const deepLbl = el("label", "pf-deep");
    const deep = el("input");
    deep.type = "checkbox";
    deepLbl.appendChild(deep);
    deepLbl.appendChild(el("span", "pf-switch"));
    deepLbl.appendChild(document.createTextNode("Think harder (slower)"));
    const go = () => {
      const q = ta.value.trim();
      if (!q || askBusy) return;
      ta.value = "";
      grow();
      ta.placeholder = "Ask a follow-up…";
      const e = body.querySelector(".pf-ask-empty");
      if (e) e.remove();
      ask(body, q, deep.checked, send);
    };
    send.addEventListener("click", go);
    ta.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); go(); }
      if (e.key === "Escape") closeAsk();
    });
    const row = el("div", "pf-ask-row");
    row.appendChild(deepLbl);
    if (askCur.messages.length || askCur.selected) {
      const fl = el("button", "pf-hbtn", "⚑ Flag for a fix");
      fl.type = "button";
      fl.title = "The guide is wrong or unclear here: flag it with this discussion attached, and optionally have it fixed now";
      fl.addEventListener("click", () => flagFromThread());
      row.appendChild(fl);
    }
    form.appendChild(box);
    form.appendChild(row);
    askEl.appendChild(form);
    document.body.appendChild(askEl);
    body.scrollTop = body.scrollHeight;
    if (window.innerWidth > 700) ta.focus();
  }

  function addMsg(body, role, text, error) {
    const m = el("div", "pf-msg pf-" + role);
    if (role === "assistant") m.innerHTML = md(text || "");
    else m.textContent = text;
    body.appendChild(m);
    if (error) body.appendChild(el("div", "pf-msg pf-err", error));
    return m;
  }

  async function ask(body, question, deep, sendBtn) {
    if (STATIC) {
      askCur.messages.push({ role: "user", text: question });
      addMsg(body, "user", question);
      body.appendChild(siteNote([
        "Claude Code answers here, on your computer. It reads this page, the rest of the course, its saved real outputs " +
        "and the lab script (read-only), and replies as it writes; Think harder uses a stronger model and takes longer.",
        "Questions stay with their answers on this page, under Earlier, so you can go back to them. If an answer shows " +
        "the course is wrong or unclear, Flag for a fix turns the discussion into a flag, with all of it attached."]));
      body.scrollTop = body.scrollHeight;
      siteSaveThread(askCur);
      loadThreads();
      return;
    }
    askBusy = true;
    sendBtn.disabled = true;
    askCur.messages.push({ role: "user", text: question });
    addMsg(body, "user", question);
    const out = addMsg(body, "assistant", "");
    const status = el("div", "pf-ask-status", "Thinking");
    body.appendChild(status);
    body.scrollTop = body.scrollHeight;
    let text = "", failed = null;
    askAbort = new AbortController();
    try {
      const r = await fetch("/api/ask", {
        method: "POST", credentials: "include", signal: askAbort.signal,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ guide, page, heading: askCur.heading || "", selected: askCur.selected || "", before: askCur.before || "", after: askCur.after || "", question, thread_id: askCur.id, deep }),
      });
      if (!r.ok) throw new Error((await r.text()).slice(0, 200));
      const reader = r.body.getReader();
      const dec = new TextDecoder();
      let buf = "";
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        let k;
        while ((k = buf.indexOf("\n\n")) >= 0) {
          const chunk = buf.slice(0, k);
          buf = buf.slice(k + 2);
          if (!chunk.startsWith("data: ")) continue;
          const ev = JSON.parse(chunk.slice(6));
          if (ev.type === "start") askCur.id = ev.thread_id;
          else if (ev.type === "delta") {
            text += ev.text;
            const stick = body.scrollHeight - body.scrollTop - body.clientHeight < 80;
            out.innerHTML = md(text);
            status.textContent = "Writing";
            if (stick) body.scrollTop = body.scrollHeight;
          } else if (ev.type === "tool") status.textContent = ev.name === "Read" ? "Reading the guide" : "Searching the guide";
          else if (ev.type === "error") failed = ev.message;
        }
      }
    } catch (e) {
      if (e.name !== "AbortError") failed = String(e.message || e);
    }
    status.remove();
    if (text) askCur.messages.push({ role: "assistant", text });
    else out.remove();
    if (failed) body.appendChild(el("div", "pf-msg pf-err", failed));
    if (askEl) body.scrollTop = body.scrollHeight;
    askBusy = false;
    sendBtn.disabled = false;
    askAbort = null;
    loadThreads();
  }

  function showThreads() {
    if (!askEl) return;
    const body = askEl.querySelector(".pf-ask-body");
    body.textContent = "";
    askEl.querySelector(".pf-ask-form").style.display = "none";
    body.appendChild(el("div", "pf-ask-label", "Your earlier questions on this page"));
    askThreads.forEach((t) => {
      const item = el("div", "pf-thread pf-jump");
      const first = (t.messages.find((m) => m.role === "user") || {}).text || "";
      item.appendChild(el("div", "pf-mynote", first.length > 140 ? first.slice(0, 140) + "…" : first));
      if (t.selected) item.appendChild(el("div", "pf-tags", "on: " + (t.selected.length > 90 ? t.selected.slice(0, 90) + "…" : t.selected)));
      item.addEventListener("click", () => openAsk(null, t));
      const del = el("button", "pf-hbtn pf-del-btn", "Delete");
      del.type = "button";
      del.addEventListener("click", async (e) => {
        e.stopPropagation();
        await post(`/api/threads/${t.id}/delete`).catch(() => {});
        askThreads = askThreads.filter((x) => x.id !== t.id);
        renderAskPill();
        askThreads.length ? showThreads() : openAsk(null);
      });
      item.appendChild(del);
      body.appendChild(item);
    });
    const nw = el("button", "pf-btn pf-primary pf-new-q", "New question");
    nw.type = "button";
    nw.addEventListener("click", () => openAsk(null));
    body.appendChild(nw);
  }

  function flagFromThread() {
    const t = askCur;
    const lastQ = [...t.messages].reverse().find((m) => m.role === "user");
    const lastA = [...t.messages].reverse().find((m) => m.role === "assistant");
    pending = { selected: t.selected || (lastQ ? lastQ.text : "(page)"), before: t.before || "", after: t.after || "", heading: t.heading || "" };
    if (t.id) pending.thread_id = t.id;
    closeAsk();
    openSheet();
    // the whole discussion travels with the flag (thread_id); the note is only for the instruction
    const ta = sheet.querySelector(".pf-note");
    ta.placeholder = "What should change in the guide? (e.g. \"reword this as we agreed\", \"add a Go deeper on X here\")";
    if (t.id) sheet.insertBefore(el("div", "pf-attached", `Discussion attached in full (${t.messages.length} messages). It is read again each time a fix is requested or revised.`), ta);
  }

  function hideBtn() { if (btn) btn.style.display = "none"; }

  function nearestHeading(node) {
    let e = node.nodeType === 1 ? node : node.parentElement;
    while (e && e !== document.body) {
      for (let s = e; s; s = s.previousElementSibling) {
        if (/^H[1-4]$/.test(s.tagName)) return s.textContent.trim();
      }
      e = e.parentElement;
    }
    return "";
  }

  function onSelection() {
    if (sheet || askOpen()) return;
    const sel = window.getSelection();
    if (!sel || sel.isCollapsed || !sel.rangeCount) return hideBtn();
    const range = sel.getRangeAt(0);
    const text = sel.toString().trim();
    if (text.length < 2 || !root().contains(range.commonAncestorContainer)) return hideBtn();
    const anc = range.commonAncestorContainer;
    if ((anc.nodeType === 1 ? anc : anc.parentElement).closest(".pf-ui")) return hideBtn();

    // context: up to 120 characters before and after, within the page text
    const pre = document.createRange();
    pre.selectNodeContents(root());
    pre.setEnd(range.startContainer, range.startOffset);
    const post = document.createRange();
    post.selectNodeContents(root());
    post.setStart(range.endContainer, range.endOffset);
    pending = {
      selected: text.slice(0, 4000),
      before: pre.toString().slice(-120),
      after: post.toString().slice(0, 120),
      heading: nearestHeading(range.startContainer).slice(0, 300),
    };
    if (!btn) {
      btn = el("div", "pf-ui pf-float");
      const mk = (cls, label, fn) => {
        const x = el("button", cls, label);
        x.type = "button";
        // mousedown/touchstart would clear the selection before click: keep it
        x.addEventListener("mousedown", (e) => e.preventDefault());
        x.addEventListener("click", (e) => { e.preventDefault(); fn(); });
        btn.appendChild(x);
      };
      mk("pf-flag-btn", "⚑ Flag", openSheet);
      mk("pf-ask-btn", "Ask", () => { hideBtn(); openAsk({ selected: pending.selected, heading: pending.heading, before: pending.before, after: pending.after }); });
      document.body.appendChild(btn);
    }
    const rects = range.getClientRects();
    const last = rects[rects.length - 1] || range.getBoundingClientRect();
    btn.style.display = "flex";
    const top = Math.min(window.innerHeight - 48, last.bottom + 10);
    const left = Math.max(8, Math.min(window.innerWidth - 170, last.right - 80));
    btn.style.top = top + "px";
    btn.style.left = left + "px";
  }

  let timer = null;
  document.addEventListener("selectionchange", () => { clearTimeout(timer); timer = setTimeout(onSelection, 250); });
  window.addEventListener("scroll", () => { if (btn && btn.style.display === "flex") onSelection(); }, { passive: true });

  // animations (iframes on the same origin) ask to flag their current step
  window.addEventListener("message", (e) => {
    const m = e.data && (e.data.fzFlag || e.data.practicFlag);   // the second: courses written before 2026-11-27
    if (!m || e.origin !== location.origin) return;
    pending = { selected: String(m.caption || "").slice(0, 4000), before: "", after: "", heading: String(m.title || "").slice(0, 300),
                anim: String(m.anim || "").slice(0, 200), step: Number(m.step) || 1 };
    openSheet();
  });

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", load);
  else load();
})();
