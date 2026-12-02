/* stage.js — step-through animated diagrams for from-zero guides.
 *
 * A scene is a list of steps. Each step changes the picture a little (adds, moves, updates or
 * removes elements) and explains what happened. The picture is the cumulative result of all steps
 * so far, so going back and forth always shows a consistent state. No dependencies.
 *
 *   Stage.run({ title, w: 960, h: 520, steps: [
 *     { caption: "html", cmd: "kubectl ...",      // shown as "$ kubectl ..."; prompt: "shop=#" (step or scene) or "" changes the "$"
 *       add:    [ {id, kind, x, y, w, h, label, ...} ],
 *       update: [ {id, ...changedProps} ],
 *       remove: [ "id", ... ],
 *       flows:  [ {from, to, n, color} ],      // moving dots, this step only
 *       pulse:  [ "id", ... ] }                // glow, this step only
 *   ]})
 *
 * Kinds: zone, node, pod, container, svc, obj, disk, actor, text, arrow, plane,
 *        bars, line, table (charts: change their values in later steps with `update` and they animate)
 * Look: light or dark, following the book page; author colours become tinted fills with a deeper outline on both.
 * Focus: what a step adds or updates glows briefly and the rest dims (shapes only: text stays readable).
 *        scene.focus = false turns it off; step.focus = ["id", ...] chooses the ids yourself.
 * URL: #step=N opens on step N (used for screenshots and deep links).
 */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const TONES = {
    pod: "#3fb950", node: "#7d8fb3", plane: "#d2a8ff", svc: "#bc8cff", deploy: "#58a6ff",
    rs: "#79c0ff", cm: "#e3b341", secret: "#f0883e", pvc: "#56d4dd", ns: "#8b949e",
    ok: "#3fb950", bad: "#f85149", warn: "#d29922", user: "#e6edf3", ing: "#ff7b72", job: "#a5d6ff",
  };
  const POD_STATE = { ok: "#3fb950", pending: "#8b949e", crash: "#f85149", term: "#f85149", starting: "#d29922" };

  // ---- look: light or dark, following the book page (or ?theme=light|dark, for screenshots) ----
  const Q = new URLSearchParams(location.search);
  function pickTheme() {
    if (Q.get("theme")) return Q.get("theme");
    try {                                             // the book page this animation sits in (same origin)
      const c = parent !== window && parent.document.documentElement.className;
      if (c && /\b(navy|coal|ayu)\b/.test(c)) return "dark";
      if (c && /\b(light|rust)\b/.test(c)) return "light";
    } catch (e) {}
    return matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  const THEME = pickTheme();
  const PAL = THEME === "dark"
    ? { page: "#15171b", panel: "#1a1d22", line: "#2c3038", fg: "#e6e8ec", dim: "#a2a8b1" }
    : { page: "#fbfaf7", panel: "#ffffff", line: "#e6e2da", fg: "#1f2226", dim: "#5c6169" };

  function rgb(c) {
    c = TONES[c] || c;
    if (typeof c !== "string" || !/^#[0-9a-f]{6}$/i.test(c)) return null;
    return [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
  }
  function mix(c, d, t) {                             // c blended towards d by t (0..1)
    const a = rgb(c), b = rgb(d);
    if (!a || !b) return TONES[c] || c;
    return "#" + a.map((v, i) => Math.round(v + (b[i] - v) * t).toString(16).padStart(2, "0")).join("");
  }
  // the same author colours work on both themes: lines a touch deeper on light, fills as tints of the panel
  const ink = (c) => (THEME === "dark" ? mix(c, "#ffffff", 0.08) : mix(c, "#000000", 0.22));
  const tint = (c, strong) => mix(c, PAL.panel, THEME === "dark" ? (strong ? 0.6 : 0.8) : (strong ? 0.62 : 0.88));
  const textInk = (c) => (c ? (THEME === "dark" ? mix(c, "#ffffff", 0.15) : mix(c, "#000000", 0.5)) : null);

  const rrect = (x, y, w, h, r) => {
    r = Math.max(0, Math.min(r, w / 2, h / 2));
    return `M${x + r} ${y} H${x + w - r} Q${x + w} ${y} ${x + w} ${y + r} V${y + h - r} Q${x + w} ${y + h} ${x + w - r} ${y + h} ` +
           `H${x + r} Q${x} ${y + h} ${x} ${y + h - r} V${y + r} Q${x} ${y} ${x + r} ${y} Z`;
  };
  // shapes for one element, drawn as SVG paths (one place to change how every shape looks)
  function shapes(g) {
    function put(d, o) {
      return el("path", { d, fill: o.fill || "none", stroke: o.stroke || "none", "stroke-width": o.sw || 1.5,
                          "stroke-dasharray": o.dash ? "6 5" : "none", class: o.cls || "" }, g);
    }
    return {
      rect: (x, y, w, h, r, o) => put(rrect(x, y, w, h, r), o),
      path: (d, o) => put(d, o),
      ellipse: (cx, cy, rx, ry, o) => put(`M${cx - rx} ${cy} A${rx} ${ry} 0 1 0 ${cx + rx} ${cy} A${rx} ${ry} 0 1 0 ${cx - rx} ${cy} Z`, o),
    };
  }

  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  const clone = (o) => JSON.parse(JSON.stringify(o));
  const BAD_COLOURS = new Set();                     // neither a tone name nor #rrggbb: drawn in the default, #lint reports them
  const tone = (t, fallback) => {
    if (!t) return fallback;
    if (TONES[t]) return TONES[t];
    if (/^#[0-9a-f]{6}$/i.test(t)) return t;
    BAD_COLOURS.add(t);
    return fallback;
  };

  function stateAt(steps, i) {
    const s = { items: {}, order: [] };
    for (let k = 0; k <= i; k++) {
      const st = steps[k];
      (st.add || []).forEach((a) => { if (!s.items[a.id]) s.order.push(a.id); s.items[a.id] = clone(a); });
      (st.update || []).forEach((u) => { if (s.items[u.id]) Object.assign(s.items[u.id], clone(u)); });
      (st.remove || []).forEach((id) => { delete s.items[id]; s.order = s.order.filter((x) => x !== id); });
    }
    return s;
  }

  // ---------- drawing of one element (inside a <g> positioned at x,y) -------------------
  function draw(g, it) {
    if (it.kind === "bars" || it.kind === "line" || it.kind === "table") return drawChart(g, it);
    while (g.firstChild) g.removeChild(g.firstChild);
    const w = it.w || 0, h = it.h || 0, c = tone(it.tone, "#7d8fb3"), S = shapes(g);
    const label = (txt, x, y, cls, anchor) => {
      const t = el("text", { x, y, class: cls || "lbl", "text-anchor": anchor || "start" }, g);
      t.textContent = txt;
      return t;
    };
    switch (it.kind) {
      case "zone": case "node": case "plane": {
        S.rect(0, 0, w, h, it.kind === "zone" ? 14 : 10,
               { stroke: ink(c), fill: it.fill || mix(c, PAL.panel, THEME === "dark" ? 0.9 : 0.95), dash: it.dashed });
        label(it.label || "", 12, 22, "lbl head");
        if (it.sub) label(it.sub, 12, 40, "lbl sub");
        break;
      }
      case "pod": {
        const st = POD_STATE[it.state || "ok"];
        S.rect(0, 0, w, h, 12, { stroke: ink(st), fill: tint(st), sw: 2, dash: it.state === "term" });
        label(it.label || "pod", w / 2, 18, "lbl pod-l", "middle");
        if (it.ip) label(it.ip, w / 2, h - 8, "lbl ip", "middle");
        const n = it.containers || 0;
        for (let i = 0; i < n; i++) {
          const cw = Math.min(30, (w - 16 - (n - 1) * 6) / n), x0 = (w - (n * cw + (n - 1) * 6)) / 2 + i * (cw + 6);
          const cc = (it.ctrColors && it.ctrColors[i]) || "#1f6feb";
          S.rect(x0, 26, cw, Math.max(14, h - 50), 4, { fill: tint(cc, true), stroke: ink(cc) });
        }
        if (it.state === "crash") label("✕", w - 12, 16, "lbl bad", "middle");
        break;
      }
      case "container": {
        const cc = tone(it.tone, "#1f6feb");
        S.rect(0, 0, w, h, 6, { fill: tint(cc, true), stroke: ink(cc), sw: 1.3 });
        label(it.label || "", w / 2, h / 2 + 4, "lbl small", "middle");
        break;
      }
      case "svc": {
        S.rect(0, 0, w, h, h / 2, { stroke: ink(c), fill: tint(c), sw: 1.8 });
        label(it.label || "Service", w / 2, h / 2 - (it.sub ? 2 : -5), "lbl", "middle");
        if (it.sub) label(it.sub, w / 2, h / 2 + 13, "lbl sub", "middle");
        break;
      }
      case "obj": {               // a document card: Deployment, ConfigMap, Secret, PVC...
        S.path(`M0 0 H${w - 14} L${w} 14 V${h} H0 Z`, { stroke: ink(c), fill: tint(c), sw: 1.6 });
        S.path(`M${w - 14} 0 V14 H${w}`, { stroke: ink(c), sw: 1.3 });
        label(it.label || "", 10, 20, "lbl head");
        (it.lines || []).forEach((ln, i) => label(ln, 10, 38 + i * 15, "lbl mono"));
        break;
      }
      case "disk": {
        const ry = 9;
        S.path(`M0 ${ry} V${h - ry} A${w / 2} ${ry} 0 0 0 ${w} ${h - ry} V${ry}`, { stroke: ink(c), fill: tint(c) });
        S.ellipse(w / 2, ry, w / 2, ry, { stroke: ink(c), fill: tint(c, true) });
        label(it.label || "", w / 2, h / 2 + 8, "lbl small", "middle");
        break;
      }
      case "actor": {              // a person / client / the internet
        S.ellipse(w / 2, 14, 12, 12, { stroke: ink(c), sw: 2 });
        S.path(`M${w / 2 - 20} 52 Q${w / 2} 18 ${w / 2 + 20} 52`, { stroke: ink(c), sw: 2 });
        label(it.label || "", w / 2, 70, "lbl", "middle");
        break;
      }
      case "text": {
        const t = label(it.label || "", 0, 0, "lbl " + (it.cls || ""), it.anchor);
        if (it.color) t.style.fill = textInk(tone(it.color));   // style, not the attribute: the .lbl class would win
        break;
      }
    }
  }

  // ---------- charts: built once, then updated in place so values glide between steps --------
  const fmt = (v) => (typeof v === "number" && !Number.isInteger(v) ? v.toFixed(1) : String(v));
  function chartFrame(g, it, key) {
    if (g.dataset.chart !== key) {                        // first time, or the shape changed: rebuild
      while (g.firstChild) g.removeChild(g.firstChild);
      g.dataset.chart = key;
      return true;
    }
    return false;
  }
  function drawChart(g, it) {
    const w = it.w || 300, h = it.h || 160, c = tone(it.tone, "#58a6ff");
    if (it.kind === "bars") {
      const vals = it.values || [], n = vals.length, max = it.max || Math.max(1, ...vals);
      const top = (it.label ? 24 : 6) + 16, bottom = it.labels ? 20 : 4, ph = h - top - bottom, gap = 8;   // 16: room for the value above a full bar
      const bw = Math.max(4, (w - gap * (n + 1)) / Math.max(1, n));
      if (chartFrame(g, it, `bars:${n}:${!!it.label}:${!!it.labels}`)) {
        shapes(g).rect(0, 0, w, h, 10, { fill: PAL.panel, stroke: PAL.line, sw: 1.2 });
        if (it.label) el("text", { x: 10, y: 17, class: "lbl head" }, g).textContent = it.label;
        el("line", { x1: gap / 2, x2: w - gap / 2, y1: top + ph, y2: top + ph, class: "chart-axis" }, g);
        vals.forEach((_, i) => {
          const x = gap + i * (bw + gap);
          el("g", { class: "bar", "data-i": i, "data-x": x }, g);
          el("text", { x: x + bw / 2, class: "lbl small bar-v", "text-anchor": "middle", "data-i": i }, g);
          if (it.labels) el("text", { x: x + bw / 2, y: h - 5, class: "lbl sub", "text-anchor": "middle" }, g).textContent = it.labels[i] ?? "";
        });
      }
      g.querySelectorAll("g.bar").forEach((b) => {
        const i = +b.dataset.i, v = Math.max(0, vals[i] || 0), f = Math.min(1, v / max), col = tone((it.tones || [])[i], c);
        if (b.dataset.col !== col) {                      // (re)draw the bar at full height; scaleY sets the value
          while (b.firstChild) b.removeChild(b.firstChild);
          shapes(b).rect(+b.dataset.x, top, bw, ph, 3, { fill: tint(col, true), stroke: ink(col), sw: 1.3 });
          b.dataset.col = col;
        }
        b.style.transform = `scaleY(${Math.max(0.001, f)})`;
      });
      g.querySelectorAll("text.bar-v").forEach((t) => {
        const i = +t.dataset.i, f = Math.min(1, Math.max(0, vals[i] || 0) / max);
        t.style.transform = `translateY(${top + ph * (1 - f) - 5}px)`;
        t.textContent = fmt(vals[i] ?? "") + (it.unit || "");
      });
    } else if (it.kind === "line") {
      const series = it.series || [{ values: it.values || [], tone: it.tone }];
      const n = Math.max(2, ...series.map((sr) => sr.values.length));
      const max = it.max || Math.max(1, ...series.flatMap((sr) => sr.values)), min = it.min || 0;
      const top = it.label ? 26 : 8, left = 10, ph = h - top - (it.labels ? 22 : 8), pw = w - left * 2;
      if (chartFrame(g, it, `line:${series.length}:${!!it.label}`)) {
        shapes(g).rect(0, 0, w, h, 10, { fill: PAL.panel, stroke: PAL.line, sw: 1.2 });
        if (it.label) el("text", { x: 10, y: 18, class: "lbl head" }, g).textContent = it.label;
        for (let k = 0; k <= 2; k++) el("line", { x1: left, x2: left + pw, y1: top + (ph * k) / 2, y2: top + (ph * k) / 2, class: "chart-grid" }, g);
        series.forEach((_, k) => {
          el("path", { class: "line-area", "data-k": k }, g);
          el("path", { class: "line", "data-k": k, fill: "none" }, g);
          el("text", { class: "lbl small line-v", "text-anchor": "end", "data-k": k }, g);
        });
      }
      const pt = (v, i) => [left + (pw * i) / (n - 1), top + ph * (1 - (Math.min(max, v) - min) / (max - min || 1))];
      series.forEach((sr, k) => {
        const vs = sr.values.length ? sr.values : [0];
        const pts = Array.from({ length: n }, (_, i) => pt(vs[Math.min(i, vs.length - 1)], i));   // pad so the path shape stays comparable
        const d = "M" + pts.map((p) => p[0].toFixed(1) + " " + p[1].toFixed(1)).join(" L");
        const col = ink(tone(sr.tone, c));
        const line = g.querySelector(`path.line[data-k="${k}"]`), area = g.querySelector(`path.line-area[data-k="${k}"]`);
        line.style.d = `path("${d}")`; line.setAttribute("d", d); line.setAttribute("stroke", col);
        const a = `${d} L${(left + pw).toFixed(1)} ${top + ph} L${left} ${top + ph} Z`;
        area.style.d = `path("${a}")`; area.setAttribute("d", a); area.setAttribute("fill", col);
        const last = pts[Math.min(vs.length, n) - 1], t = g.querySelector(`text.line-v[data-k="${k}"]`);
        t.setAttribute("x", Math.min(left + pw, last[0] + 0)); t.setAttribute("y", last[1] - 8); t.setAttribute("fill", col);
        t.textContent = (sr.label ? sr.label + " " : "") + fmt(vs[vs.length - 1]) + (it.unit || "");
      });
      if (it.labels && !g.querySelector(".line-x")) it.labels.forEach((lb, i) => {
        el("text", { x: pt(0, i)[0], y: h - 6, class: "lbl sub line-x", "text-anchor": i === 0 ? "start" : i === it.labels.length - 1 ? "end" : "middle" }, g).textContent = lb;
      });
    } else {                                               // table: rows of cells; changed cells flash
      const rows = it.rows || [], cols = Math.max(1, ...rows.map((r) => r.length));
      const rh = it.rowH || 26, cw = it.colW || Array(cols).fill(w / cols);
      const fresh = chartFrame(g, it, `table:${rows.length}x${cols}`);
      if (fresh) shapes(g).rect(0, 0, w, rows.length * rh + 8, 8, { fill: PAL.panel, stroke: PAL.line, sw: 1.2 });
      rows.forEach((r, ri) => {
        let x = 10;
        for (let ci = 0; ci < cols; ci++) {
          let t = g.querySelector(`text[data-c="${ri}:${ci}"]`);
          if (!t) t = el("text", { "data-c": `${ri}:${ci}`, x, y: 4 + ri * rh + rh * 0.68, class: "lbl " + (ri === 0 && it.header !== false ? "head" : "mono") }, g);
          const v = r[ci] == null ? "" : String(r[ci]);
          if (!fresh && t.textContent !== v) { t.classList.remove("cell-new"); void t.getBBox(); t.classList.add("cell-new"); }
          t.textContent = v;
          x += cw[ci] || w / cols;
        }
      });
    }
  }

  // ---------- arrows ----------------------------------------------------------------------
  function edgePoint(b, tx, ty) {          // point on box b's border toward (tx,ty)
    const cx = b.x + b.w / 2, cy = b.y + b.h / 2, dx = tx - cx, dy = ty - cy;
    if (!dx && !dy) return [cx, cy];
    const sx = dx ? (b.w / 2) / Math.abs(dx) : Infinity, sy = dy ? (b.h / 2) / Math.abs(dy) : Infinity;
    const s = Math.min(sx, sy);
    return [cx + dx * s, cy + dy * s];
  }
  function arrowPath(state, a) {
    const A = state.items[a.from], B = state.items[a.to];
    if (!A || !B) return null;
    const box = (o) => ({ x: o.x, y: o.y, w: o.w || 1, h: o.h || 1 });
    const bA = box(A), bB = box(B);
    const [x1, y1] = edgePoint(bA, bB.x + bB.w / 2, bB.y + bB.h / 2);
    const [x2, y2] = edgePoint(bB, bA.x + bA.w / 2, bA.y + bA.h / 2);
    const bend = a.bend || 0, mx = (x1 + x2) / 2 - (y2 - y1) * bend, my = (y1 + y2) / 2 + (x2 - x1) * bend;
    return { d: `M${x1.toFixed(1)} ${y1.toFixed(1)} Q${mx.toFixed(1)} ${my.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`,
             mx: (x1 + 2 * mx + x2) / 4, my: (y1 + 2 * my + y2) / 4 };
  }

  // ---------- the player --------------------------------------------------------------------
  function run(scene) {
    const css = document.documentElement.style;
    for (const k in PAL) css.setProperty("--st-" + k, PAL[k]);
    try { if (parent !== window && !Q.get("theme")) css.setProperty("--st-page", getComputedStyle(parent.document.body).backgroundColor); } catch (e) {}
    document.documentElement.dataset.theme = THEME;
    const W = scene.w || 960, H = scene.h || 520, steps = scene.steps;
    const STATIC = /static/.test(location.hash);   // #step=N&static: no transitions (screenshots, print)
    if (STATIC) document.body.classList.add("static");
    const root = document.getElementById("stage");
    root.innerHTML = `
      <div class="st-title">${scene.title || ""}</div>
      <svg class="st-svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid meet">
        <defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M0 0 L10 5 L0 10 z" fill="#8b949e"/></marker></defs>
        <g class="layer-zones"></g><g class="layer-arrows"></g><g class="layer-items"></g><g class="layer-fx"></g>
      </svg>
      <div class="st-caption"></div>
      <div class="st-cmd" hidden></div>
      <div class="st-ctrl">
        <button class="b-prev" title="Previous (←)">◀</button>
        <button class="b-play" title="Play / pause (space)">▶ Play</button>
        <button class="b-next" title="Next (→)">▶</button>
        <span class="st-dots"></span>
        <span class="st-count"></span>
        <button class="b-flag" title="Flag this step (wrong, unclear, too wordy...)">⚑</button>
      </div>`;
    const svg = root.querySelector("svg");
    const L = { zones: svg.querySelector(".layer-zones"), arrows: svg.querySelector(".layer-arrows"),
                items: svg.querySelector(".layer-items"), fx: svg.querySelector(".layer-fx") };
    const cap = root.querySelector(".st-caption"), cmd = root.querySelector(".st-cmd");
    const dots = root.querySelector(".st-dots"), count = root.querySelector(".st-count");
    const live = {};                       // id -> <g>
    const defs = svg.querySelector("defs"), markers = {};
    function marker(col) {                 // one arrowhead per colour, so heads match their arrows
      const id = "ah-" + col.replace(/[^a-z0-9]/gi, "");
      if (!markers[id]) {
        const m = el("marker", { id, viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse" }, defs);
        el("path", { d: "M0 0 L10 5 L0 10 z", fill: col }, m);
        markers[id] = true;
      }
      return id;
    }
    const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
    let cur = -1, timer = null;

    steps.forEach((_, i) => {
      const d = document.createElement("span");
      d.className = "dot"; d.onclick = () => go(i); dots.appendChild(d);
    });

    function layerFor(it) {
      if (it.kind === "arrow") return L.arrows;
      if (it.kind === "zone" || it.kind === "node" || it.kind === "plane") return L.zones;
      return L.items;
    }

    function changedIn(i) {
      const st = steps[i];
      if (st.focus) return new Set(st.focus);
      return new Set([...(st.add || []).map((a) => a.id), ...(st.update || []).map((u) => u.id)]);
    }

    function render(i) {
      const s = stateAt(steps, i);
      const seen = new Set();
      const changed = scene.focus === false || i === 0 ? new Set() : changedIn(i);
      const focusOn = changed.size > 0 && changed.size < s.order.length;
      s.order.forEach((id) => {
        const it = s.items[id];
        seen.add(id);
        let g = live[id];
        const fresh = !g;
        if (fresh) {
          g = el("g", { "data-id": id, class: "it", "data-kind": it.kind || "" }, layerFor(it));
          if (it.kind === "zone") {          // a zone is a background area: behind every node and plane, whenever it was added
            const first = [...L.zones.children].find((c) => c.dataset.kind !== "zone");
            if (first) L.zones.insertBefore(g, first);
          }
          live[id] = g;
          g.style.opacity = 0;
        }
        if (it.kind === "arrow") {
          const p = arrowPath(s, it);
          if (!p) { g.style.opacity = 0; return; }
          let path = g.querySelector("path"), t = g.querySelector("text");
          const col = ink(tone(it.tone, "#8b949e"));
          if (!path) {
            path = el("path", { class: "arrow", fill: "none" }, g);
            t = el("text", { class: "lbl small arrow-l", "text-anchor": "middle" }, g);
            if (!it.dashed && !STATIC) {                    // draw itself in from its start
              path.setAttribute("pathLength", "1");
              path.style.strokeDasharray = "1"; path.style.strokeDashoffset = "1";
              requestAnimationFrame(() => requestAnimationFrame(() => { path.style.strokeDashoffset = "0"; }));
              setTimeout(() => { path.removeAttribute("pathLength"); path.style.strokeDasharray = ""; path.style.strokeDashoffset = ""; }, 1100);
            }
          }
          path.setAttribute("marker-end", `url(#${marker(col)})`);
          path.style.d = `path("${p.d}")`;
          path.setAttribute("d", p.d);
          path.setAttribute("stroke-dasharray", it.dashed ? "5 5" : "none");
          path.setAttribute("stroke", col);
          t.textContent = it.label || "";
          t.setAttribute("x", p.mx); t.setAttribute("y", p.my - 6);
        } else {
          draw(g, it);
          g.style.transform = `translate(${it.x}px, ${it.y}px)`;
        }
        // fading (an author's `opacity`, or focus dimming) applies to shapes; text keeps enough contrast to read
        const base = it.opacity ?? 1;
        const dim = focusOn && !changed.has(id) && it.kind !== "zone" && !(it.kind === "arrow" && (changed.has(it.from) || changed.has(it.to)));
        g.style.setProperty("--so", base * (dim ? 0.45 : 1));
        g.style.setProperty("--to", Math.max(0.72, base) * (dim ? 0.9 : 1));
        if (fresh && !STATIC) requestAnimationFrame(() => requestAnimationFrame(() => { g.style.opacity = 1; }));
        else g.style.opacity = 1;
      });
      Object.keys(live).forEach((id) => {
        if (!seen.has(id)) {
          const g = live[id]; delete live[id];
          g.style.opacity = 0;
          setTimeout(() => g.remove(), 700);
        }
      });
      // transient effects
      while (L.fx.firstChild) L.fx.removeChild(L.fx.firstChild);
      const st = steps[i];
      (st.pulse || []).forEach((id) => {
        const it = s.items[id], g = live[id]; if (!it) return;
        let b = { x: 0, y: 0, width: it.w || 0, height: it.h || 0 };
        try { if (g) { const d = g.getBBox(); if (d.width && d.height) b = d; } } catch (e) {}   // drawn size: tables have no h
        el("rect", { x: it.x + b.x - 6, y: it.y + b.y - 6, width: b.width + 12, height: b.height + 12, rx: 14,
                     class: "pulse" }, L.fx);
      });
      if (focusOn && !STATIC && !REDUCED) changed.forEach((id) => {   // a short glow around what this step changed
        const it = s.items[id], g = live[id];
        if (!it || !g || it.kind === "arrow" || it.kind === "text") return;
        let b; try { b = g.getBBox(); } catch (e) { return; }           // the drawn size, so tables and charts fit too
        if (!b.width || !b.height) return;
        el("rect", { x: it.x + b.x - 5, y: it.y + b.y - 5, width: b.width + 10, height: b.height + 10, rx: 12, class: "halo" }, L.fx);
      });
      (st.flows || []).forEach((f, k) => {
        const p = arrowPath(s, f); if (!p) return;
        const n = f.n || 3, dur = f.dur || 1.6;
        for (let j = 0; j < (REDUCED ? 0 : n); j++) {
          const c = el("circle", { r: f.r || 5, fill: f.color ? ink(tone(f.color)) : PAL.fg, class: "flow" }, L.fx);
          const am = el("animateMotion", { dur: dur + "s", repeatCount: "indefinite", begin: (j * dur / n) + "s",
                                           path: p.d }, c);
        }
      });
      cap.innerHTML = st.caption || "";
      cmd.hidden = !st.cmd;
      const pr = st.prompt ?? scene.prompt ?? "$";            // "shop=#" for SQL, "" for none
      cmd.textContent = st.cmd ? (pr ? pr + " " : "") + st.cmd : "";
      [...dots.children].forEach((d, k) => d.classList.toggle("on", k === i));
      count.textContent = `${i + 1} / ${steps.length}`;
      root.querySelector(".b-prev").disabled = i === 0;
      root.querySelector(".b-next").disabled = i === steps.length - 1;
      postHeight();
    }

    function go(i) {
      i = Math.max(0, Math.min(steps.length - 1, i));
      cur = i;
      render(i);
      if (!timer) history.replaceState(null, "", "#step=" + (i + 1));
    }
    function play() {
      const b = root.querySelector(".b-play");
      if (timer) { clearInterval(timer); timer = null; b.textContent = "▶ Play"; return; }
      if (cur >= steps.length - 1) go(0);
      b.textContent = "❚❚ Pause";
      timer = setInterval(() => {
        if (cur >= steps.length - 1) { play(); return; }
        go(cur + 1);
      }, scene.interval || 4200);
    }
    root.querySelector(".b-prev").onclick = () => go(cur - 1);
    root.querySelector(".b-next").onclick = () => go(cur + 1);
    root.querySelector(".b-play").onclick = play;
    const flagBtn = root.querySelector(".b-flag");
    if (parent === window || STATIC) flagBtn.hidden = true;
    flagBtn.onclick = () => {             // the book page (theme/reader.js) opens its flag form
      if (timer) play();
      try {
        parent.postMessage({ fzFlag: { anim: location.pathname.split("/").pop(), step: cur + 1,
                                             title: scene.title || "", caption: cap.textContent } }, location.origin);
      } catch (e) {}
    };
    let host = null;                                   // the book's iframe around us: inline, or the enlarged popup
    try { host = window.frameElement; } catch (e) {}
    if (host && host.classList.contains("stage") && !STATIC) {   // inline: a click on the picture enlarges it
      const svg = root.querySelector(".st-svg");
      svg.style.cursor = "zoom-in";
      svg.addEventListener("click", () => parent.postMessage({ stageZoom: true }, location.origin));
    }
    document.addEventListener("keydown", (e) => {
      if (host && host.classList.contains("pf-zoom-stage") && ["Escape", "+", "=", "-", "0"].includes(e.key))
        parent.postMessage({ stageKey: e.key }, location.origin);
      if (e.key === "ArrowRight") go(cur + 1);
      else if (e.key === "ArrowLeft") go(cur - 1);
      else if (e.key === " ") { e.preventDefault(); play(); }
    });

    function postHeight() {                // let the parent page size the iframe to fit
      try { parent.postMessage({ stageHeight: Math.ceil(root.getBoundingClientRect().height) + 8, src: location.pathname }, "*"); } catch (e) {}
    }
    window.addEventListener("resize", postHeight);
    const FRAME = Q.get("frame");                      // ?frame=N or ?frame=A-B: one picture between sentences
    if (/lint/.test(location.hash)) return lint();
    if (FRAME) showFrame(FRAME);
    else { const m = location.hash.match(/step=(\d+)/); go(m ? parseInt(m[1], 10) - 1 : 0); }

    // #lint (./fz lint): draw every step and report text that spills out of its box or off the picture, and colours it doesn't know,
    // as JSON in <pre id="stage-lint">
    function lint() {
      document.body.classList.add("static");
      const found = new Map();
      steps.forEach((_, i) => {
        go(i);
        const items = stateAt(steps, i).items;
        for (const id in live) {
          const it = items[id], g = live[id];
          if (!it || !g || it.kind === "arrow") continue;
          g.querySelectorAll("text").forEach((t) => {
            let b; try { b = t.getBBox(); } catch (e) { return; }
            const txt = t.textContent.trim();
            if (!txt || !b.width) return;
            const over = it.w && it.kind !== "text" ? Math.max(b.x + b.width - it.w, -b.x) : 0;
            const ax = (it.x || 0) + b.x, off = Math.max(ax + b.width - W, -ax);
            if (over > 3) found.set(id + txt, `step ${i + 1}: "${txt}" spills out of its box (${id}) by ${Math.round(over)}px`);
            else if (off > 3) found.set(id + txt, `step ${i + 1}: "${txt}" runs off the picture by ${Math.round(off)}px`);
          });
        }
      });
      BAD_COLOURS.forEach((c) => found.set("colour " + c, `unknown colour "${c}": use a tone name (${Object.keys(TONES).join(", ")}) or #rrggbb`));
      const pre = document.createElement("pre");
      pre.id = "stage-lint";
      pre.textContent = JSON.stringify([...found.values()]);
      document.body.appendChild(pre);
    }
    setTimeout(postHeight, 50);

    // frame mode: just the picture, cropped (top and bottom) to what step B draws; when scrolled into view it animates
    // from the step before A up to B, once. No buttons or caption: the page's sentence is the caption.
    function showFrame(spec) {
      root.classList.add("st-frame");
      const [a, b] = spec.split("-").map((n) => Math.max(1, Math.min(steps.length, parseInt(n, 10) || 1)));
      const to = (b || a) - 1, start = Math.max(0, a - 2);
      document.body.classList.add("static");           // draw the last step without transitions, to measure it
      go(to);
      let box = null;
      [L.zones, L.arrows, L.items].forEach((g) => {
        const r = g.getBBox();
        if (!r.width && !r.height) return;
        box = box ? { x1: Math.min(box.x1, r.x), y1: Math.min(box.y1, r.y), x2: Math.max(box.x2, r.x + r.width), y2: Math.max(box.y2, r.y + r.height) }
                  : { x1: r.x, y1: r.y, x2: r.x + r.width, y2: r.y + r.height };
      });
      if (box) svg.setAttribute("viewBox", `0 ${box.y1 - 16} ${W} ${box.y2 - box.y1 + 32}`);   // full width: frames share one scale
      if (STATIC || REDUCED || start === to) { postHeight(); if (!STATIC) document.body.classList.remove("static"); return; }
      go(start);
      requestAnimationFrame(() => requestAnimationFrame(() => document.body.classList.remove("static")));
      postHeight();
      const io = new IntersectionObserver((es) => {
        if (!es.some((e) => e.isIntersecting)) return;
        io.disconnect();
        let i = start;
        const t = setInterval(() => { go(++i); if (i >= to) clearInterval(t); }, 1100);
      }, { threshold: 0.6 });
      io.observe(svg);
    }
  }

  try {                                                 // the book switched light/dark: redraw in the new theme
    if (parent !== window && !Q.get("theme"))
      new MutationObserver(() => { if (pickTheme() !== THEME) location.reload(); })
        .observe(parent.document.documentElement, { attributes: true, attributeFilter: ["class"] });
  } catch (e) {}

  window.Stage = { run, TONES };
})();
