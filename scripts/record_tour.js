// Record a scripted tour of a web application as lossless frames, using Chrome's
// screencast, for the product recordings on the homepage (see scripts/tours/README.md).
//
// Usage: node scripts/record_tour.js <tour.json> <out dir>
//   TOUR_PASSWORD_FILE  file holding the demo account's password (or TOUR_PASSWORD)
//   TOUR_BASE           overrides "base" in the tour, e.g. http://127.0.0.1:8000
//   CHROME_EXE          optional Chromium binary; Playwright's own is used otherwise
// Then: python3 scripts/encode_tour.py <out dir> static/videos/portfolio/<name>.mp4
// tour.json: { "base": "http://127.0.0.1:8020", "viewport": {"width":1440,"height":900},
//   "login": {"path":"/accounts/login/","user":"demo-owner","pwFile":"...","userSel":"input[name=username]","passSel":"input[name=password]"},
//   "start": "/", "steps": [ ... ] }
// step: {"goto":"/path"} | {"click":"css"} | {"clickText":"Board"} | {"hover":"css"} | {"scroll":600,"ms":900}
//     | {"pause":1200} | {"move":[x,y]} | {"dump":true} | {"type":"text","sel":"css"} | {"screenshot":"name"}
// Each step may add "wait": ms (after the action) and "name": a label printed with its start time.
"use strict";
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");

const CURSOR_SCRIPT = `
(() => {
  if (window.top !== window) return;
  const KEY = "__rec_cursor";
  let pos = { x: 720, y: 450 };
  try { const s = sessionStorage.getItem(KEY); if (s) pos = JSON.parse(s); } catch (e) {}
  function make() {
    if (document.getElementById("__rec_cur")) return;
    const el = document.createElement("div");
    el.id = "__rec_cur";
    const st = el.style;
    st.position = "fixed"; st.left = "0"; st.top = "0"; st.width = "22px"; st.height = "22px";
    st.marginLeft = "-11px"; st.marginTop = "-11px"; st.borderRadius = "50%";
    st.background = "rgba(11, 27, 64, 0.55)"; st.border = "2px solid #fff";
    st.boxShadow = "0 2px 10px rgba(0,0,0,0.35)"; st.pointerEvents = "none"; st.zIndex = "2147483647";
    st.transform = "translate(" + pos.x + "px," + pos.y + "px)";
    st.transition = "opacity 120ms";
    (document.body || document.documentElement).appendChild(el);
    return el;
  }
  function pulse() {
    const ring = document.createElement("div");
    const st = ring.style;
    st.position = "fixed"; st.left = "0"; st.top = "0"; st.width = "22px"; st.height = "22px";
    st.marginLeft = "-11px"; st.marginTop = "-11px"; st.borderRadius = "50%";
    st.border = "2px solid rgba(11, 27, 64, 0.9)"; st.pointerEvents = "none"; st.zIndex = "2147483646";
    st.transform = "translate(" + pos.x + "px," + pos.y + "px)";
    (document.body || document.documentElement).appendChild(ring);
    const anim = ring.animate(
      [{ transform: "translate(" + pos.x + "px," + pos.y + "px) scale(1)", opacity: 0.9 },
       { transform: "translate(" + pos.x + "px," + pos.y + "px) scale(2.6)", opacity: 0 }],
      { duration: 420, easing: "ease-out" });
    anim.onfinish = () => ring.remove();
  }
  window.addEventListener("mousemove", (e) => {
    pos = { x: e.clientX, y: e.clientY };
    try { sessionStorage.setItem(KEY, JSON.stringify(pos)); } catch (err) {}
    const el = document.getElementById("__rec_cur") || make();
    if (el) el.style.transform = "translate(" + pos.x + "px," + pos.y + "px)";
  }, true);
  window.addEventListener("mousedown", () => {
    const el = document.getElementById("__rec_cur") || make();
    if (el) el.style.transform = "translate(" + pos.x + "px," + pos.y + "px) scale(0.8)";
    pulse();
  }, true);
  window.addEventListener("mouseup", () => {
    const el = document.getElementById("__rec_cur") || make();
    if (el) el.style.transform = "translate(" + pos.x + "px," + pos.y + "px)";
  }, true);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", make); else make();
})();
`;

const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  const [tourFile, outDir] = process.argv.slice(2);
  if (!tourFile || !outDir) throw new Error("usage: node scripts/record_tour.js <tour.json> <out dir>");
  const tour = JSON.parse(fs.readFileSync(tourFile, "utf8"));
  const framesDir = path.join(outDir, "frames");
  fs.mkdirSync(framesDir, { recursive: true });
  for (const f of fs.readdirSync(framesDir)) fs.unlinkSync(path.join(framesDir, f));

  const browser = await chromium.launch({ executablePath: process.env.CHROME_EXE || undefined, headless: true });
  const context = await browser.newContext({
    viewport: tour.viewport || { width: 1440, height: 900 },
    deviceScaleFactor: 1,
    locale: tour.locale || "en-GB",
    timezoneId: tour.timezone || "Africa/Addis_Ababa",
  });
  await context.addInitScript(CURSOR_SCRIPT);
  const page = await context.newPage();
  page.setDefaultTimeout(15000);
  const base = (process.env.TOUR_BASE || tour.base).replace(/\/$/, "");
  let cur = { x: 720, y: 450 };

  // Sign in.
  if (tour.login) {
    const L = tour.login;
    await page.goto(base + L.path, { waitUntil: "load" });
    await page.fill(L.userSel || "input[name=username]", L.user);
    const pwFile = L.pwFile || process.env.TOUR_PASSWORD_FILE;
    const password = pwFile ? fs.readFileSync(pwFile, "utf8").trim() : process.env.TOUR_PASSWORD;
    if (!password) throw new Error("set TOUR_PASSWORD_FILE (or TOUR_PASSWORD) for the demo account");
    await page.fill(L.passSel || "input[name=password]", password);
    await Promise.all([page.waitForLoadState("load"), page.press(L.passSel || "input[name=password]", "Enter")]);
    await sleep(500);
    if (page.url().includes("login")) throw new Error("login failed: " + page.url());
    console.log("signed in ->", page.url());
  }

  // Go to the first page before recording so frame 0 is the first screen.
  await page.goto(base + (tour.start || "/"), { waitUntil: "load" });
  await page.mouse.move(cur.x, cur.y);
  await sleep(tour.settle || 1200);

  // Frames.
  const frames = [];
  let tooSlow = 0;
  const cdp = await context.newCDPSession(page);
  const t0 = Date.now() / 1000;
  cdp.on("Page.screencastFrame", async (ev) => {
    const ts = (ev.metadata && ev.metadata.timestamp) ? ev.metadata.timestamp : Date.now() / 1000;
    const idx = frames.length;
    const file = path.join(framesDir, "f" + String(idx).padStart(6, "0") + "." + (tour.format === "jpeg" ? "jpg" : "png"));
    frames.push({ file, t: ts });
    fs.writeFile(file, Buffer.from(ev.data, "base64"), () => {});
    try { await cdp.send("Page.screencastFrameAck", { sessionId: ev.sessionId }); } catch (e) { tooSlow++; }
  });
  await cdp.send("Page.startScreencast", {
    format: tour.format || "png", quality: 92, everyNthFrame: 1,
    maxWidth: (tour.viewport || {}).width || 1440, maxHeight: (tour.viewport || {}).height || 900,
  });

  async function moveTo(x, y, ms) {
    const steps = Math.max(8, Math.round((ms || 450) / 16));
    const from = { ...cur };
    for (let i = 1; i <= steps; i++) {
      const k = ease(i / steps);
      await page.mouse.move(from.x + (x - from.x) * k, from.y + (y - from.y) * k);
      await sleep(16);
    }
    cur = { x, y };
  }
  async function target(step) {
    const spec = step.click || step.hover;
    let loc;
    if (step.clickText !== undefined) loc = page.getByText(step.clickText, { exact: step.exact === true }).first();
    else if (spec && typeof spec === "object") loc = page.getByRole(spec.role, { name: spec.name, exact: spec.exact === true }).nth(spec.nth || 0);
    else loc = page.locator(spec).first();
    await loc.waitFor({ state: "visible", timeout: 8000 });
    await loc.scrollIntoViewIfNeeded();
    await sleep(120);
    const box = await loc.boundingBox();
    if (!box) throw new Error("no box for " + JSON.stringify(step));
    return { x: box.x + Math.min(box.width / 2, 140), y: box.y + box.height / 2 };
  }
  const marks = [];
  const started = Date.now();
  for (const step of tour.steps) {
    const at = (Date.now() - started) / 1000;
    if (step.name) marks.push({ name: step.name, t: at });
    try {
      if (step.goto) {
        await page.goto(base + step.goto, { waitUntil: "load" });
      } else if (step.click !== undefined || step.clickText !== undefined) {
        const p = await target(step);
        await moveTo(p.x, p.y, step.ms);
        await sleep(step.hoverMs || 260);
        await page.mouse.down(); await sleep(90); await page.mouse.up();
        await page.waitForLoadState("load").catch(() => {});
      } else if (step.hover !== undefined) {
        const p = await target(step);
        await moveTo(p.x, p.y, step.ms);
      } else if (step.move) {
        await moveTo(step.move[0], step.move[1], step.ms);
      } else if (step.scroll !== undefined) {
        const total = step.scroll, ms = step.ms || 900, n = Math.max(6, Math.round(ms / 16));
        let done = 0;
        for (let i = 1; i <= n; i++) {
          const want = Math.round(total * ease(i / n));
          const delta = want - done; done = want;
          if (delta) await page.mouse.wheel(0, delta);
          await sleep(16);
        }
      } else if (step.type !== undefined) {
        const loc = page.locator(step.sel).first();
        await loc.click();
        await page.keyboard.type(step.type, { delay: step.delay || 70 });
      } else if (step.press) {
        await page.keyboard.press(step.press);
        await page.waitForLoadState("load").catch(() => {});
      } else if (step.dump) {
        const links = await page.$$eval("a[href], button", (els) => els.map((e) => ({
          text: (e.innerText || "").trim().replace(/\s+/g, " ").slice(0, 60), href: e.getAttribute("href") || "", tag: e.tagName.toLowerCase(),
        })).filter((l) => l.text));
        console.log("DUMP", page.url()); for (const l of links) console.log("  " + l.tag + " | " + l.text + " | " + l.href);
      } else if (step.aria) {
        console.log("ARIA", page.url()); console.log(await page.locator(step.aria).first().ariaSnapshot());
      } else if (step.screenshot) {
        await page.screenshot({ path: path.join(outDir, step.screenshot + ".png") });
      }
    } catch (error) {
      console.log("step failed:", JSON.stringify(step), "-", String(error.message).split("\n")[0]);
    }
    if (step.pause) await sleep(step.pause);
    if (step.wait) await sleep(step.wait);
    console.log(((Date.now() - started) / 1000).toFixed(1).padStart(6) + "s  " + (step.name || "") + "  " + JSON.stringify(step).slice(0, 90));
  }
  await sleep(300);
  await cdp.send("Page.stopScreencast").catch(() => {});
  await sleep(400);
  const first = frames.length ? frames[0].t : t0;
  const list = frames.map((f) => ({ file: path.basename(f.file), t: +(f.t - first).toFixed(4) }));
  fs.writeFileSync(path.join(outDir, "frames.json"), JSON.stringify({ frames: list, marks, tooSlow, viewport: tour.viewport }, null, 1));
  console.log("frames:", frames.length, "duration:", list.length ? list[list.length - 1].t.toFixed(1) + "s" : "0", "ack-misses:", tooSlow);
  await browser.close();
}
main().catch((e) => { console.error(e); process.exit(1); });
