// Takes one 4800x2760 still of a page of this website, for the "Business
// websites" tile cut by scripts/crop_tiles.py.
//
//   NODE_PATH=<folder with playwright> node scripts/shoot_site.js http://127.0.0.1:8010/ static/images/portfolio-src/site-home.png
//
//   CHROME_EXE   optional Chromium binary; Playwright's own is used otherwise
const { chromium } = require("playwright");

(async () => {
  const [url, out] = process.argv.slice(2);
  if (!url || !out) {
    console.error("usage: node scripts/shoot_site.js <url> <output.png>");
    process.exit(1);
  }
  const browser = await chromium.launch({ executablePath: process.env.CHROME_EXE || undefined, headless: true });
  const context = await browser.newContext({ viewport: { width: 1600, height: 920 }, deviceScaleFactor: 3 });
  const page = await context.newPage();
  // "load", not "networkidle": the hero recording streams for as long as it
  // plays, so the network never goes idle on a server without range support.
  await page.goto(url, { waitUntil: "load" });
  await page.evaluate(() => document.fonts.ready);
  // Hold every recording on its first frame so the still is the same each time.
  await page.evaluate(() => document.querySelectorAll("video").forEach((v) => { v.pause(); v.currentTime = 0; }));
  await page.waitForTimeout(3000); // let the headline finish arriving
  await page.screenshot({ path: out, type: "png" });
  await browser.close();
  console.log("saved", out);
})().catch((error) => {
  console.error(error.message);
  process.exit(1);
});
