// Overlays drawn into the page while recording or taking screenshots, so they
// are part of every frame: a visible cursor and the demonstration-data badge.
// Used by scripts/record_tour.js and scripts/shoot_screens.js.
"use strict";

// A round cursor that follows the mouse and pulses on click. It is re-created
// after Turbo or full-page navigations replace the document body.
const CURSOR_SCRIPT = `
(() => {
  if (window.top !== window) return;
  const KEY = "__rec_cursor";
  let pos = { x: 720, y: 450 };
  try { const s = sessionStorage.getItem(KEY); if (s) pos = JSON.parse(s); } catch (e) {}
  function make() {
    if (document.getElementById("__rec_cur")) return document.getElementById("__rec_cur");
    if (!document.body) return null;
    const el = document.createElement("div");
    el.id = "__rec_cur";
    const st = el.style;
    st.position = "fixed"; st.left = "0"; st.top = "0"; st.width = "22px"; st.height = "22px";
    st.marginLeft = "-11px"; st.marginTop = "-11px"; st.borderRadius = "50%";
    st.background = "rgba(11, 27, 64, 0.55)"; st.border = "2px solid #fff";
    st.boxShadow = "0 2px 10px rgba(0,0,0,0.35)"; st.pointerEvents = "none"; st.zIndex = "2147483647";
    st.transform = "translate(" + pos.x + "px," + pos.y + "px)";
    st.transition = "opacity 120ms";
    document.body.appendChild(el);
    return el;
  }
  function pulse() {
    if (!document.body) return;
    const ring = document.createElement("div");
    const st = ring.style;
    st.position = "fixed"; st.left = "0"; st.top = "0"; st.width = "22px"; st.height = "22px";
    st.marginLeft = "-11px"; st.marginTop = "-11px"; st.borderRadius = "50%";
    st.border = "2px solid rgba(11, 27, 64, 0.9)"; st.pointerEvents = "none"; st.zIndex = "2147483646";
    st.transform = "translate(" + pos.x + "px," + pos.y + "px)";
    document.body.appendChild(ring);
    const anim = ring.animate(
      [{ transform: "translate(" + pos.x + "px," + pos.y + "px) scale(1)", opacity: 0.9 },
       { transform: "translate(" + pos.x + "px," + pos.y + "px) scale(2.6)", opacity: 0 }],
      { duration: 420, easing: "ease-out" });
    anim.onfinish = () => ring.remove();
  }
  window.addEventListener("mousemove", (e) => {
    pos = { x: e.clientX, y: e.clientY };
    try { sessionStorage.setItem(KEY, JSON.stringify(pos)); } catch (err) {}
    const el = make();
    if (el) el.style.transform = "translate(" + pos.x + "px," + pos.y + "px)";
  }, true);
  window.addEventListener("mousedown", () => {
    const el = make();
    if (el) el.style.transform = "translate(" + pos.x + "px," + pos.y + "px) scale(0.8)";
    pulse();
  }, true);
  window.addEventListener("mouseup", () => {
    const el = make();
    if (el) el.style.transform = "translate(" + pos.x + "px," + pos.y + "px)";
  }, true);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", make); else make();
  setInterval(make, 100);
})();
`;

// A small pill in the bottom-right corner saying the data is a demonstration.
function badgeScript(text) {
  return `
(() => {
  if (window.top !== window) return;
  const TEXT = ${JSON.stringify(String(text))};
  function make() {
    if (document.getElementById("__rec_badge") || !document.body) return;
    const el = document.createElement("div");
    el.id = "__rec_badge";
    el.setAttribute("aria-hidden", "true");
    const st = el.style;
    // Sized to stay readable when the recording is shown about 560 px wide.
    st.position = "fixed"; st.right = "18px"; st.bottom = "18px"; st.zIndex = "2147483645";
    st.display = "flex"; st.alignItems = "center"; st.gap = "10px";
    st.padding = "10px 18px 10px 14px"; st.borderRadius = "999px";
    st.background = "rgba(11, 27, 64, 0.88)"; st.color = "#fff";
    st.font = "600 18px/1 system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif";
    st.letterSpacing = "0.2px"; st.whiteSpace = "nowrap";
    st.boxShadow = "0 6px 20px rgba(0,0,0,0.3)"; st.pointerEvents = "none";
    const dot = document.createElement("span");
    dot.style.cssText = "width:11px;height:11px;border-radius:50%;background:#f6b73c;box-shadow:0 0 0 4px rgba(246,183,60,0.25)";
    el.appendChild(dot);
    el.appendChild(document.createTextNode(TEXT));
    document.body.appendChild(el);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", make); else make();
  setInterval(make, 200);
})();
`;
}

module.exports = { CURSOR_SCRIPT, badgeScript };
