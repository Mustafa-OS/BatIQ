// Capture the "Inside BatIQ" tour screens on the home page from the running app.
//
//   node scripts/capture_tour.mjs --session <id> [--clip apps/web/public/showcase/<id>.mp4] [--base http://localhost:3100] [--only film,trim]
//
// Needs the API and web dev servers running (make dev) and a completed session to
// show. Uses the local Google Chrome through playwright-core (a root devDependency).
//
// Everything is captured as a phone sees it (390 CSS px wide, 2x), in both themes, and
// split so the tour can scroll the page inside a phone frame between fixed app chrome:
//   tour/<step>-<scheme>.jpg       the page content below the header, `h` CSS px tall
//   tour/<step>-bar-<scheme>.png   the bottom tab bar (transparent above it), for that page
//   tour/top-<scheme>.png          the app header
// Heights are printed; they must match TOUR in apps/web/src/components/home/AppTour.tsx.

import { existsSync, mkdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";

const REPO = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const OUT = join(REPO, "apps/web/public/tour");
const args = Object.fromEntries(
  process.argv
    .slice(2)
    .join(" ")
    .split("--")
    .filter(Boolean)
    .map((a) => a.trim().split(/\s+/)),
);
const BASE = args.base ?? "http://localhost:3100";
const SESSION = args.session;
const CLIP = resolve(REPO, args.clip ?? "apps/web/public/showcase/o-northmiddx-12-src.mp4");
if (!SESSION) {
  console.error("usage: node scripts/capture_tour.mjs --session <id> [--clip path.mp4]");
  process.exit(2);
}
const CHROME = process.env.CHROME_PATH ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
if (!existsSync(CHROME)) {
  console.error(`Chrome not found at ${CHROME}; set CHROME_PATH.`);
  process.exit(2);
}

const W = 390;
const H = 844;
const BAR_ROOM = 96; // tab bar plus the raised Analyse button above it
const MIN_H = 760; // taller than the phone's content window in AppTour
const QUIET = "nextjs-portal{display:none!important} *{caret-color:transparent!important}";
// content only: the chrome is drawn separately so it can stay put while the page scrolls
const CONTENT = QUIET + " body>header,nav.fixed{display:none!important} main{padding-bottom:24px!important}";
const CHROME_ONLY = QUIET + " main,.skip{visibility:hidden!important} html,body{background:transparent!important} body>header,nav.fixed{background:var(--bg)!important;backdrop-filter:none!important}";

/** A fresh load: a hash-only goto keeps the old document, and with it the styles injected for the last shot. */
async function load(page, url) {
  await page.goto("about:blank");
  await page.goto(url, { waitUntil: "networkidle" });
}

/** y offset of the first element matching `sel` (with text), minus a little headroom. */
async function topOf(page, sel, text) {
  const loc = text ? page.locator(sel, { hasText: text }).first() : page.locator(sel).first();
  await loc.waitFor({ timeout: 15000 });
  return Math.max(0, Math.round((await loc.evaluate((n) => n.getBoundingClientRect().top + window.scrollY)) - 16));
}

const STEPS = [
  {
    id: "clips",
    h: 1500,
    async go(page) {
      await load(page, `${BASE}/clips`);
      await page.locator('ul[aria-label="Clips"]').waitFor();
      await page.waitForTimeout(2500);
    },
    at: async () => 0,
  },
  {
    id: "film",
    h: 1500,
    async go(page) {
      await load(page, `${BASE}/analyze`);
      await page.locator("#samples-h").waitFor();
      await page.waitForTimeout(900);
    },
    at: async () => 0,
  },
  {
    id: "trim",
    h: 1300,
    async go(page) {
      await load(page, `${BASE}/analyze`);
      await page.setInputFiles('input[type="file"]', CLIP);
      await page.getByRole("heading", { name: "Trim to one shot" }).waitFor();
      await page.waitForTimeout(2500);
    },
    at: async () => 0,
  },
  {
    id: "moments",
    h: 1400,
    async go(page) {
      await load(page, `${BASE}/sessions/${SESSION}#advanced`);
      await page.locator("video").first().waitFor();
      await page.waitForTimeout(1200);
      const jump = page.locator('button[title*="mpact"]').first();
      if (await jump.count()) await jump.click();
      await page.waitForTimeout(1200);
      // the jump scrolls the stage into view; a full-page capture from there catches the sticky
      // stage twice, so go back to the top (the video stays on the impact frame)
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.waitForTimeout(600);
    },
    at: async () => 0,
  },
  {
    id: "measure",
    h: 1900,
    async go(page) {
      // the Summary tab: the X-factor first
      await load(page, `${BASE}/sessions/${SESSION}`);
      await page.waitForTimeout(1500);
    },
    at: (page) => topOf(page, "[role=tablist]"),
  },
  {
    id: "coach",
    h: 1600,
    async go(page) {
      await load(page, `${BASE}/sessions/${SESSION}#advanced`);
      await page.waitForTimeout(1500);
    },
    at: (page) => topOf(page, "h2", "Coaching details"),
  },
  {
    id: "progress",
    h: 1500,
    async go(page) {
      await load(page, `${BASE}/history`);
      await page.waitForTimeout(1800);
    },
    at: async () => 0,
  },
];

mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch({ executablePath: CHROME, headless: true });
const only = args.only ? new Set(args.only.split(",")) : null;
const sizes = {};
for (const scheme of ["light", "dark"]) {
  const ctx = await browser.newContext({
    viewport: { width: W, height: H },
    deviceScaleFactor: 2,
    colorScheme: scheme,
    reducedMotion: "reduce",
    isMobile: true,
    hasTouch: true,
  });
  const page = await ctx.newPage();
  let topDone = false;
  for (const s of STEPS) {
    if (only && !only.has(s.id)) continue;
    // 1. the page content, without the chrome
    await s.go(page);
    await page.addStyleTag({ content: CONTENT });
    await page.waitForTimeout(300);
    const full = await page.evaluate(() => document.documentElement.scrollHeight);
    // never shorter than the phone's screen: a section near the page end starts earlier instead
    const y = Math.min(await s.at(page), Math.max(0, full - MIN_H));
    const h = Math.min(s.h, full - y);
    await page.screenshot({ path: join(OUT, `${s.id}-${scheme}.jpg`), type: "jpeg", quality: 72, fullPage: true, clip: { x: 0, y, width: W, height: h } });
    // 2. the chrome on this page: header and tab bar (its active tab differs per page)
    await s.go(page);
    await page.addStyleTag({ content: CHROME_ONLY });
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(400);
    const headerH = await page.evaluate(() => Math.round(document.querySelector("body>header").getBoundingClientRect().height));
    const barH = await page.evaluate(() => Math.round(document.querySelector("nav.fixed").getBoundingClientRect().height));
    if (!topDone) {
      await page.screenshot({ path: join(OUT, `top-${scheme}.png`), clip: { x: 0, y: 0, width: W, height: headerH } });
      topDone = true;
    }
    await page.screenshot({ path: join(OUT, `${s.id}-bar-${scheme}.png`), omitBackground: true, clip: { x: 0, y: H - BAR_ROOM, width: W, height: BAR_ROOM } });
    sizes[s.id] = h;
    console.log(`${s.id}-${scheme}: y=${y} h=${h}${h !== s.h ? ` (short of ${s.h})` : ""} header=${headerH} bar=${barH}`);
  }
  await ctx.close();
}
await browser.close();
console.log("\nTOUR heights for AppTour.tsx:", JSON.stringify(sizes));
