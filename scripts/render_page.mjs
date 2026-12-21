import { createRequire } from "module";
const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

const url = process.argv[2];
const timeoutMs = Math.max(1000, parseInt(process.argv[3] || "30000", 10));
const userDataDir = process.env.VERIFIED_RESEARCH_RENDER_PROFILE;
const proxyServer = process.env.HTTPS_PROXY || process.env.https_proxy || process.env.HTTP_PROXY || process.env.http_proxy;
const insecure = process.env.VERIFIED_RESEARCH_RENDER_INSECURE === "1";

let context;
const finish = async (obj) => {
  process.stdout.write(JSON.stringify(obj));
  try { if (context) await context.close(); } catch (_) {}
  process.exit(0);
};

try {
  const opts = { headless: true, acceptDownloads: false, ignoreHTTPSErrors: insecure };
  if (proxyServer) {
    opts.proxy = { server: proxyServer, bypass: "localhost,127.0.0.1,::1" };
  }
  let page;
  if (userDataDir) {
    context = await chromium.launchPersistentContext(userDataDir, opts);
    page = context.pages()[0] || await context.newPage();
  } else {
    const browser = await chromium.launch(opts);
    context = await browser.newContext();
    page = await context.newPage();
  }
  page.setDefaultTimeout(timeoutMs);
  let resp = null;
  let note = "";
  try {
    resp = await page.goto(url, { waitUntil: "load", timeout: Math.max(1000, timeoutMs - 1000) });
  } catch (e) {
    note = String((e && e.message) || e);
  }
  try {
    await page.waitForLoadState("networkidle", { timeout: Math.min(5000, Math.max(500, timeoutMs - 2000)) });
  } catch (_) {}
  const status = resp ? resp.status() : 0;
  let html = "";
  try { html = await page.content(); } catch (e) { if (!note) note = String((e && e.message) || e); }
  await finish({ status, html, finalUrl: page.url() || url, note });
} catch (e) {
  await finish({ status: 0, html: "", finalUrl: url, note: String((e && e.message) || e) });
}
