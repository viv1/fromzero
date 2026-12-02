/* helpers.js — shared building blocks for lesson animations (loaded after stage.js). */
window.K = {
  // three worker nodes along the bottom
  nodes(y = 300, h = 185, names = ["worker-1", "worker-2", "worker-3"]) {
    return names.map((n, i) => ({ id: "n" + (i + 1), kind: "node", x: 40 + i * 305, y, w: 270, h, label: n }));
  },
  // pod slot k (0..3) inside node i (1..3)
  slot(i, k, y = 300) {
    const nx = 40 + (i - 1) * 305;
    return { x: nx + 16 + (k % 2) * 124, y: y + 38 + Math.floor(k / 2) * 70, w: 112, h: 60 };
  },
  pod(id, i, k, label, color, extra) {
    return Object.assign({ id, kind: "pod", label, containers: 1, ctrColors: [color || "#1f6feb"] }, K.slot(i, k), extra || {});
  },
  V1: "#1f6feb", V2: "#a371f7",
};
