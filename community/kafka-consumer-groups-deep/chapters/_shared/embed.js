// embed.js — included by lesson pages: sizes animation iframes to their content.
window.addEventListener("message", function (e) {
  if (!e.data || !e.data.stageHeight) return;
  document.querySelectorAll("iframe.stage").forEach(function (f) {
    if (f.contentWindow === e.source) f.style.height = (e.data.stageHeight + 4) + "px";
  });
});
