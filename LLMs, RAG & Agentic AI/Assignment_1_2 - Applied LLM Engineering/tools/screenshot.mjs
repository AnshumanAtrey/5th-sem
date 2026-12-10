// Full-page PNG screenshot of a local HTML file with headless Microsoft Edge: node screenshot.mjs in.html out.png [width]
import { createRequire } from "module";
import { mkdtempSync, rmSync } from "fs";
import { tmpdir } from "os";
import { join, resolve } from "path";
const require = createRequire(process.env.PUPPETEER_FROM || "/Users/atrey/Desktop/code/resume/package.json");
const puppeteer = require("puppeteer-core");
const [, , inp, out, width] = process.argv;
const profile = mkdtempSync(join(tmpdir(), "shot-"));
const browser = await puppeteer.launch({
  executablePath: process.env.EDGE_PATH || "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
  userDataDir: profile, headless: true, args: ["--no-first-run", "--disable-extensions"],
});
try {
  const page = await browser.newPage();
  await page.setViewport({ width: Number(width || 1280), height: 900, deviceScaleFactor: 2 });
  await page.goto(inp.startsWith("http") ? inp : "file://" + resolve(inp), { waitUntil: "networkidle0" });
  await page.screenshot({ path: out, fullPage: true });
} finally {
  await browser.close();
  rmSync(profile, { recursive: true, force: true });
}
