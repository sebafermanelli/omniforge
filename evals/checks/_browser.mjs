// Drives a headless Chromium over its debugging protocol. Node.js 22+ only, nothing to install.
// CHROME_BIN points to the browser; otherwise the one Playwright keeps in its cache is used.
import { spawn } from "node:child_process";
import fs, { globSync } from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";

export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const TYPES = { ".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".mjs": "text/javascript", ".svg": "image/svg+xml" };

export async function start(root = process.cwd()) {
  const bin = process.env.CHROME_BIN ?? ["Library/Caches", ".cache"].flatMap((c) => globSync(path.join(os.homedir(), c, "ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell"))).at(-1);
  if (!bin) { console.log("no browser to test with: set CHROME_BIN"); process.exit(2); }
  const server = http.createServer((q, s) => {
    const f = path.join(root, path.normalize(decodeURIComponent(new URL(q.url, "http://x").pathname)).replace(/\/$/, "/index.html"));
    fs.readFile(f, (e, d) => { s.writeHead(e ? 404 : 200, { "content-type": TYPES[path.extname(f)] ?? "application/octet-stream" }); s.end(e ? "" : d); });
  }).listen(0, "127.0.0.1");
  await new Promise((r) => server.once("listening", r));
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), "chk-"));
  const proc = spawn(bin, ["--remote-debugging-port=0", `--user-data-dir=${profile}`, "--hide-scrollbars", "--no-sandbox", "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
  const ws = await new Promise((ok, no) => { let b = ""; proc.stderr.on("data", (d) => { b += d; const m = b.match(/ws:\/\/\S+/); if (m) ok(m[0]); }); proc.once("exit", () => no(new Error("the browser did not start: " + b.slice(-200)))); });
  const origin = "http://" + new URL(ws).host;

  async function open({ width = 1280, height = 800, reduced = false, script = true, wait = 400 } = {}) {
    const t = await (await fetch(`${origin}/json/new?about:blank`, { method: "PUT" })).json();
    const sock = new WebSocket(t.webSocketDebuggerUrl); await new Promise((r) => (sock.onopen = r));
    let id = 0; const pend = new Map(); let loaded; const load = new Promise((r) => (loaded = r));
    sock.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id) { pend.get(m.id)(m); pend.delete(m.id); } else if (m.method === "Page.loadEventFired") loaded(); };
    const send = (method, params = {}) => new Promise((ok, no) => { pend.set(++id, (m) => (m.error ? no(new Error(method + ": " + m.error.message)) : ok(m.result))); sock.send(JSON.stringify({ id, method, params })); });
    await send("Page.enable"); await send("Accessibility.enable");
    await send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false });
    await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: reduced ? "reduce" : "no-preference" }] });
    if (!script) await send("Emulation.setScriptExecutionDisabled", { value: true });
    await send("Page.navigate", { url: `http://127.0.0.1:${server.address().port}/` }); await Promise.race([load, sleep(5000)]); await sleep(wait);
    return {
      send,
      async run(fn, ...args) {
        const r = await send("Runtime.evaluate", { expression: `(${fn})(...${JSON.stringify(args)})`, awaitPromise: true, returnByValue: true });
        if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? "script error");
        return r.result.value;
      },
      // What a screen reader is given: [{ role, name }], without what is hidden from it.
      async heard() { return (await send("Accessibility.getFullAXTree")).nodes.filter((n) => !n.ignored).map((n) => ({ role: n.role?.value, name: n.name?.value ?? "" })); },
      async shot(clip) { return (await send("Page.captureScreenshot", { format: "png", clip: { ...clip, scale: 1 } })).data; },
      close: () => sock.close(),
    };
  }
  const stop = () => { proc.kill(); server.close(); server.closeAllConnections(); try { fs.rmSync(profile, { recursive: true, force: true, maxRetries: 5 }); } catch {} };
  return { open, stop };
}

/** Prints what was found and exits 0 only when every requirement holds. */
export function verdict(found) {
  const bad = Object.entries(found).filter(([, v]) => !v).map(([k]) => k);
  console.log(bad.length ? `missing: ${bad.join("; ")}` : `all ${Object.keys(found).length} hold`);
  process.exitCode = bad.length ? 1 : 0;
}
