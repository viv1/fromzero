// A preview (/_preview/<key>/...): of a proposed fix (key: the flag id), the guide with the change applied, not yet
// approved; or of a version (key: v-<slug>-<version>), the guide as it was then.
// Loaded instead of reader.js, so there is no Flag / Ask here; a banner says what this is and leads back.
(function () {
  "use strict";
  const seg = location.pathname.split("/").filter(Boolean);       // ["_preview", "<flag id>", ...page]
  const page = seg.slice(2).join("/");
  const bar = document.createElement("div");
  bar.setAttribute("role", "status");
  bar.style.cssText = "position:sticky;top:0;z-index:1000;display:flex;gap:12px;align-items:center;flex-wrap:wrap;" +
    "padding:8px 16px;background:#fff4d6;color:#4a3800;border-bottom:1px solid #e8cf87;font:14px/1.4 system-ui,sans-serif";
  const text = document.createElement("span");
  const v = /^v-.+-([0-9a-f]{4,40})$/.exec(seg[1] || "");
  text.innerHTML = v
    ? `<b>Version ${v[1]} of this guide</b>, as it looked right after that change. Looking changes nothing: ` +
      "to make your guide this again, use Go to this state in Changes."
    : "<b>Preview of a proposed fix.</b> Nothing has changed in your guide yet: approve it in the flag list to apply it.";
  bar.appendChild(text);
  const back = document.createElement("a");
  back.textContent = "Close preview";
  back.href = "#";
  back.style.cssText = "margin-left:auto;color:#4a3800;font-weight:600";
  back.addEventListener("click", (e) => { e.preventDefault(); if (window.opener) window.close(); else history.back(); });
  bar.appendChild(back);
  const put = () => document.body.insertBefore(bar, document.body.firstChild);
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", put) : put();
  document.title = "Preview · " + document.title;
  void page;
})();
