// Record a scripted tour of a web application as frames, using Chrome's
// screencast, for the product recordings on the homepage (see scripts/tours/README.md).
//
// Usage: node scripts/record_tour.js <tour.json> <out dir>
//   TOUR_PASSWORD_FILE  file holding the demo account's password (or TOUR_PASSWORD)
//   TOUR_BASE           overrides "base" in the tour, e.g. http://127.0.0.1:8000
//   CHROME_EXE          optional Chromium binary; Playwright's own is used otherwise
// Then: python3 scripts/encode_tour.py <out dir> static/videos/portfolio/<name>.mp4
// tour.json: { "base": "http://127.0.0.1:8020", "viewport": {"width":1440,"height":900},
//   "scale": 3,     device pixels per CSS pixel: 3 gives 4320x2700 frames from 1440x900. Chrome's screencast
//                   cannot exceed the CSS size, so a scale above 1 takes full screenshots instead, several
//                   at a time ("lanes", 4 by default, about 16 a second together); "slow" makes up the rest:
//   "slow": 2,      run the tour in slow motion (all pauses, cursor moves and CSS animations twice as slow)
//                   so the frames play back at 30 frames a second; encode_tour.py speeds them up again
//   "format": "jpeg", "quality": 92,   frame format; "png" is lossless but slow at high scales
//   "badge": "Demo data · fictional company",   a pill drawn in the bottom-right corner of every frame
//   "login": {"path":"/accounts/login/","user":"demo-owner","pwFile":"...","userSel":"input[name=username]","passSel":"input[name=password]"},
//   "start": "/", "steps": [ ... ] }
// step: {"goto":"/path"} | {"click":"css"} | {"clickText":"Board"} | {"hover":"css"} | {"scroll":600,"ms":900}
//     | {"pause":1200} | {"move":[x,y]} | {"dump":true} | {"type":"text","sel":"css"} | {"screenshot":"name"}
// "click" and "hover" also take {"role":"link","name":"Projects"} (an accessible role and name).
// Each step may add "wait": ms (after the action) and "name": a label printed with its start time.
"use strict";
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");
const { CURSOR_SCRIPT, badgeScript } = require("./tour_overlays");

const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
let SLOW = 1; // set from the tour once recording starts; every pause is multiplied by it
const sleep = (ms) => new Promise((r) => setTimeout(r, ms * SLOW));

async function main() {
  const [tourFile, outDir] = process.argv.slice(2);
  if (!tourFile || !outDir) throw new Error("usage: node scripts/record_tour.js <tour.json> <out dir>");
  const tour = JSON.parse(fs.readFileSync(tourFile, "utf8"));
  const framesDir = path.join(outDir, "frames");
  fs.mkdirSync(framesDir, { recursive: true });
  for (const f of fs.readdirSync(framesDir)) fs.unlinkSync(path.join(framesDir, f));

  const viewport = tour.viewport || { width: 1440, height: 900 };
  const scale = tour.scale || 1;
  const browser = await chromium.launch({ executablePath: process.env.CHROME_EXE || undefined, headless: true });
  const context = await browser.newContext({
    viewport,
    deviceScaleFactor: scale,
    locale: tour.locale || "en-GB",
    timezoneId: tour.timezone || "Africa/Addis_Ababa",
  });
  await context.addInitScript(CURSOR_SCRIPT);
  if (tour.badge) await context.addInitScript(badgeScript(tour.badge));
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

  // Frames. At scale 1 Chrome's screencast delivers a frame whenever the page
  // changes. Above 1 the screencast is capped at the CSS size, so full
  // screenshots are taken in a loop instead, with the tour slowed down.
  const frames = [];
  let tooSlow = 0;
  const cdp = await context.newCDPSession(page);
  const t0 = Date.now() / 1000;
  const format = tour.format || (scale > 1 ? "jpeg" : "png");
  const quality = tour.quality || 92;
  const ext = format === "jpeg" ? "jpg" : "png";
  const slow = scale > 1 ? (tour.slow || 2) : (tour.slow || 1);
  const lanes = scale > 1 ? (tour.lanes || 4) : 1;
  if (slow !== 1) {
    await cdp.send("Animation.enable");
    const slowAnimations = () => cdp.send("Animation.setPlaybackRate", { playbackRate: 1 / slow }).catch(() => {});
    await slowAnimations();
    page.on("framenavigated", (frame) => { if (frame === page.mainFrame()) slowAnimations(); });
  }
  SLOW = slow;
  let capturing = true;
  let captureLoop = Promise.resolve();
  if (scale > 1) {
    // Only a clip with "scale" returns the frame at device resolution.
    const clip = { x: 0, y: 0, width: viewport.width, height: viewport.height, scale };
    let count = 0;
    let stalled = 0;
    const CAPTURE_TIMEOUT = 10000;
    const lane = async () => {
      while (capturing) {
        const ts = Date.now() / 1000;
        try {
          // The clip is in document coordinates, so it must follow the page's scroll
          // position; a fixed clip comes back shifted once the page has scrolled.
          const metrics = await cdp.send("Page.getLayoutMetrics");
          const view = metrics.cssVisualViewport || metrics.visualViewport;
          const where = { ...clip, x: view.pageX, y: view.pageY };
          const shot = await Promise.race([
            cdp.send("Page.captureScreenshot", { format, quality: format === "jpeg" ? quality : undefined, clip: where }),
            new Promise((_, reject) => setTimeout(() => reject(new Error("capture stalled for " + CAPTURE_TIMEOUT / 1000 + "s")), CAPTURE_TIMEOUT)),
          ]);
          stalled = 0;
          const file = path.join(framesDir, "f" + String(count++).padStart(6, "0") + "." + ext);
          frames.push({ file, t: ts });
          fs.writeFile(file, Buffer.from(shot.data, "base64"), () => {});
        } catch (e) {
          tooSlow++;
          if (tooSlow < 3) console.log("capture failed:", String(e.message).split("\n")[0]);
          if (/stalled/.test(String(e.message)) && ++stalled >= 3) {
            console.error("The page stopped rendering; giving up on this recording.");
            process.exit(2);
          }
          await new Promise((r) => setTimeout(r, 20));
        }
      }
    };
    captureLoop = Promise.all(Array.from({ length: lanes }, lane));
  } else {
    cdp.on("Page.screencastFrame", async (ev) => {
      const ts = (ev.metadata && ev.metadata.timestamp) ? ev.metadata.timestamp : Date.now() / 1000;
      const idx = frames.length;
      const file = path.join(framesDir, "f" + String(idx).padStart(6, "0") + "." + ext);
      frames.push({ file, t: ts });
      fs.writeFile(file, Buffer.from(ev.data, "base64"), () => {});
      try { await cdp.send("Page.screencastFrameAck", { sessionId: ev.sessionId }); } catch (e) { tooSlow++; }
    });
    await cdp.send("Page.startScreencast", {
      format, quality, everyNthFrame: 1, maxWidth: viewport.width, maxHeight: viewport.height,
    });
  }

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
  let failed = 0;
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
      failed++;
      console.log("step failed:", JSON.stringify(step), "-", String(error.message).split("\n")[0]);
    }
    if (step.pause) await sleep(step.pause);
    if (step.wait) await sleep(step.wait);
    console.log(((Date.now() - started) / 1000 / slow).toFixed(1).padStart(6) + "s  " + (step.name || "") + "  " + JSON.stringify(step).slice(0, 90));
  }
  await sleep(300);
  capturing = false;
  await captureLoop;
  if (scale === 1) await cdp.send("Page.stopScreencast").catch(() => {});
  await new Promise((r) => setTimeout(r, 400));
  frames.sort((a, b) => a.t - b.t);
  const first = frames.length ? frames[0].t : t0;
  const list = frames.map((f) => ({ file: path.basename(f.file), t: +(f.t - first).toFixed(4) }));
  const marksOut = marks.map((m) => ({ name: m.name, t: +(m.t / slow).toFixed(2) }));
  fs.writeFileSync(path.join(outDir, "frames.json"), JSON.stringify({ frames: list, marks: marksOut, tooSlow, viewport, scale, speed: slow, failed }, null, 1));
  const dur = list.length ? list[list.length - 1].t : 0;
  console.log("frames:", frames.length, "clip:", (dur / slow).toFixed(1) + "s", "rate:", dur ? (frames.length / dur * slow).toFixed(1) + " fps in the clip" : "-",
    "capture errors:", tooSlow, "failed steps:", failed);
  await browser.close();
}
main().catch((e) => { console.error(e); process.exit(1); });
