# fromzero-guide: writing a lesson

Part of the `fromzero-guide` skill (read before the batch's first lesson or the front page). The rest of the skill's rules still apply.
Paths such as `assets/` and `templates/` are in `.claude/skills/fromzero-guide/`.

## Writing animations (assets/stage.js)

Each `anim-<name>.html` follows `templates/example-anim.html` (it only renders once copied into
`chapters/NN-x/`, next to `../_shared/`): load `../_shared/stage.css`, `stage.js` (and `helpers.js` if useful), then
`Stage.run({title, w: 960, h: 500, steps: [...]})`.

- Step fields: `caption` (HTML, use `<b>`/`<code>`), `cmd` (shows a command after a `$`; set `prompt` on the
  scene or step to what the reader's prompt really is, e.g. `prompt: "shop=#"` for SQL typed in psql, `""` for none), `add` / `update` / `remove`
  (cumulative state, so Prev/Next are always consistent), `flows` (moving dots from→to, this step only),
  `pulse` (glow, this step only). Kinds: `zone node plane pod container svc obj disk actor text arrow bars line table`
  (the names come from the first course; use them as generic boxes, cards and actors for any topic).
  `tone` takes names (deploy, rs, svc, cm, secret, pvc, ing, ok, bad, warn…) or `#rrggbb`. `pod.state`: ok | pending |
  starting | crash | term. `obj.lines` = small mono lines on a card. `arrow` has `from`/`to`/`label`/`dashed`/`bend`.
- **Focus is automatic**: what a step adds or updates glows briefly and the rest dims a little (background `zone`s
  never dim). Keep each step's changes to the one idea it's about; use `step.focus: ["id", ...]` when the point of
  the step is something it didn't change, and `scene.focus: false` only for scenes where dimming confuses.
- **Charts** (pure SVG, values animate when a later step `update`s them): `bars` (`values`, `labels`, `max`, `unit`,
  per-bar `tones`), `line` (`values` or `series: [{values, tone, label}]`, `labels` with one entry per point, `max`,
  `min`, `unit`), `table` (`rows` with a header row first, `colW`, `rowH`; changed cells flash). Use them where a
  number is the lesson (lag growing, throughput dropping when a node dies, a leader changing), not as decoration.
- Arrows draw themselves in and their heads take the arrow's `tone`. `prefers-reduced-motion` turns motion off.
- **A picture of something real matches the real thing.** An animated plan, packet, file layout or command output
  has the same nodes, fields and order as the real output the lesson or practical shows; simplify by leaving out
  details within a node, never by dropping a node the text later relies on.
- 7–10 steps; each adds ONE idea; captions 1–3 sentences; last step summarises the mental model.
- Layout on a 960×500 grid; leave label room (cards ~200px wide fit ~22 chars; small labels ≤ ~12 chars).
  Prefer flows over many arrows; drop arrow labels when they collide: the caption carries the meaning.
- **Verify every animation visually**: `./fz shot <anim.html> <step> <out.png>` (headless Chrome/Chromium with
  `#step=N&static`), then Read the PNG. Check the busiest steps; fix overlaps and overflow. Work in rounds, not
  one change at a time: look at all the steps you'll check, make every fix they need in one edit, then shoot again
  once. Each screenshot you read and each small edit re-reads the whole session; two or three rounds are enough. If no browser is
  installed, say so to the user instead of skipping silently.
- Embed in the lesson: `<iframe class="stage" src="anim-x.html" style="width:100%;height:640px;border:0" loading="lazy"></iframe>`
  + `<script src="../_shared/embed.js"></script>` (auto-sizes the iframe).

## The front page and the reader's first minutes

- The front page sells the course in the first screen: **a real situation the reader recognises**, the pain in
  numbers, what changes, and **a short animation of that situation** right after the first paragraph
  (`chapters/_intro/anim-<name>.html`). Then outcomes as abilities. Keep reference material (folder trees, long tables) in
  collapsibles.
- **Interleave that opening with its animation, sentence by sentence**: a short sentence (or two), then a frame of
  the intro animation showing it, then the next sentence. Each frame is the same animation file with `?frame=N` (or
  `?frame=A-B` for a sentence covering several steps):
  `<iframe class="stage" src="chapters/_intro/anim-problem.html?frame=2" style="width:100%;height:180px;border:0" loading="lazy"></iframe>`.
  A frame shows only the picture (no buttons or caption), cropped to what it draws, and animates its steps once when
  scrolled into view; clicking it opens the full animation at that step. Cut the animation's steps to match the
  sentences, and keep the captions (they show in the full animation). The same works inside lessons.
- Don't write Start / Continue buttons or "select text to Flag" hints into pages: the reader adds them (buttons from
  progress before the first `##` of the front page; a once-only tip on the first lesson opened). Enlarging is automatic too:
  a click on any image or animation opens it in a zoomable popup.
