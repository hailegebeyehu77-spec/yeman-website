// Take the gallery screenshots of a web application for the case studies
// (see scripts/tours/README.md), signed in as the demo owner.
//
// Usage: node scripts/shoot_screens.js <screens.json> <out dir>
//   TOUR_PASSWORD_FILE  file holding the demo account's password (or TOUR_PASSWORD)
//   TOUR_BASE           overrides "base" in the file
//   CHROME_EXE          optional Chromium binary; Playwright's own is used otherwise
// Then: .venv/bin/python scripts/optimize_images.py   (after copying the PNGs to static/images/portfolio-src/)
// screens.json: { "base": "http://127.0.0.1:8020", "viewport": {"width":1600,"height":920}, "scale": 3,
//   "badge": "Demo data · fictional company", "login": {...as in a tour...},
//   "language_url": "/i18n/setlang/",   the view that switches the language (POST language + next)
//   "pages": [{"name": "erp-dashboard", "path": "/", "click": "css or {role,name} or {text}", "wait": 900,
//              "setlang": "am", "resetlang": "en", "viewport": {...}, "fullPage": false}] }
// "setlang" switches the interface language before the page is opened; "resetlang" switches it back afterwards.
"use strict";
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");
const { CURSOR_SCRIPT, badgeScript } = require("./tour_overlays");

(async () => {
  const [file, outDir] = process.argv.slice(2);
  if (!file || !outDir) throw new Error("usage: node scripts/shoot_screens.js <screens.json> <out dir>");
  const spec = JSON.parse(fs.readFileSync(file, "utf8"));
  fs.mkdirSync(outDir, { recursive: true });
  const viewport = spec.viewport || { width: 1600, height: 920 };
  const base = (process.env.TOUR_BASE || spec.base).replace(/\/$/, "");
  const browser = await chromium.launch({ executablePath: process.env.CHROME_EXE || undefined, headless: true });
  const context = await browser.newContext({
    viewport,
    deviceScaleFactor: spec.scale || 1,
    locale: spec.locale || "en-GB",
    timezoneId: spec.timezone || "Africa/Addis_Ababa",
    reducedMotion: "reduce",
  });
  if (spec.cursor) await context.addInitScript(CURSOR_SCRIPT);
  if (spec.badge) await context.addInitScript(badgeScript(spec.badge));
  const page = await context.newPage();
  page.setDefaultTimeout(15000);

  if (spec.login) {
    const L = spec.login;
    await page.goto(base + L.path, { waitUntil: "load" });
    await page.fill(L.userSel || "input[name=username]", L.user);
    const pwFile = L.pwFile || process.env.TOUR_PASSWORD_FILE;
    const password = pwFile ? fs.readFileSync(pwFile, "utf8").trim() : process.env.TOUR_PASSWORD;
    if (!password) throw new Error("set TOUR_PASSWORD_FILE (or TOUR_PASSWORD) for the demo account");
    await page.fill(L.passSel || "input[name=password]", password);
    await Promise.all([page.waitForLoadState("load"), page.press(L.passSel || "input[name=password]", "Enter")]);
    await page.waitForTimeout(400);
    if (page.url().includes("login")) throw new Error("login failed: " + page.url());
    console.log("signed in ->", page.url());
  }

  async function setLanguage(code) {
    const token = await page.evaluate(() => {
      const m = document.cookie.match(/csrftoken=([^;]+)/);
      return m ? m[1] : "";
    });
    const form = `<form id="__lang" method="post" action="${base}${spec.language_url || "/i18n/setlang/"}">
      <input name="csrfmiddlewaretoken" value="${token}"><input name="language" value="${code}"><input name="next" value="/"></form>`;
    await Promise.all([
      page.waitForResponse((r) => r.url().includes(spec.language_url || "/i18n/setlang/")),
      page.evaluate((html) => { document.body.insertAdjacentHTML("beforeend", html); document.getElementById("__lang").submit(); }, form),
    ]);
    await page.waitForLoadState("load");
  }

  for (const shot of spec.pages) {
    if (shot.viewport) await page.setViewportSize(shot.viewport);
    if (shot.setlang) await setLanguage(shot.setlang);
    await page.goto(base + shot.path, { waitUntil: "load", timeout: 30000 });
    if (shot.click) {
      try {
        const c = shot.click;
        const loc = typeof c !== "object" ? page.locator(c).first()
          : c.text !== undefined ? page.getByText(c.text, { exact: c.exact !== false }).first()
          : page.getByRole(c.role, { name: c.name, exact: c.exact === true }).first();
        await loc.click({ timeout: 4000 });
        await page.waitForLoadState("load");
      } catch (error) {
        console.log("click skipped on", shot.name, "-", String(error.message).split("\n")[0]);
      }
    }
    if (shot.scroll) await page.mouse.wheel(0, shot.scroll);
    await page.addStyleTag({ content: "* { caret-color: transparent !important; }" });
    await page.waitForTimeout(shot.wait || 900);
    await page.screenshot({ path: path.join(outDir, `${shot.name}.png`), fullPage: Boolean(shot.fullPage) });
    console.log("saved", shot.name, "<-", page.url(), "|", await page.title());
    if (shot.setlang && shot.resetlang) await setLanguage(shot.resetlang);
    if (shot.viewport) await page.setViewportSize(viewport);
  }
  await browser.close();
})().catch((error) => { console.error(error); process.exit(1); });
