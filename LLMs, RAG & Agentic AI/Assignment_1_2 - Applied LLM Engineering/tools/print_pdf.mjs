// Print an HTML file to PDF with headless Microsoft Edge (puppeteer-core): node print_pdf.mjs in.html out.pdf [landscape]
import { createRequire } from "module";
import { mkdtempSync, rmSync } from "fs";
import { tmpdir } from "os";
import { join, resolve } from "path";
const require = createRequire(process.env.PUPPETEER_FROM || "/Users/atrey/Desktop/code/resume/package.json");
const puppeteer = require("puppeteer-core");
const [, , inp, out, orient] = process.argv;
const profile = mkdtempSync(join(tmpdir(), "pdfprint-"));
const browser = await puppeteer.launch({
  executablePath: process.env.EDGE_PATH || "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
  userDataDir: profile, headless: true, args: ["--no-first-run", "--disable-extensions"],
});
try {
  const page = await browser.newPage();
  await page.goto("file://" + resolve(inp), { waitUntil: "networkidle0" });
  await page.pdf({ path: out, format: "A4", landscape: orient === "landscape", printBackground: true,
                   preferCSSPageSize: true });
} finally {
  await browser.close();
  rmSync(profile, { recursive: true, force: true });
}
