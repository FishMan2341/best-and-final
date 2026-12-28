// A small headless Chrome driver over the DevTools protocol, with a static server. No packages needed.
// It starts its own Chrome at idle priority on its own profile folder and closes only that one.
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { readFile, writeFile } from "node:fs/promises";
import { constants, setPriority, tmpdir } from "node:os";
import { extname, join, normalize } from "node:path";

const TYPES = { ".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".woff2": "font/woff2" };
const CHROME = process.env.CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";

export async function serve(root) {
  const s = createServer(async (q, r) => {
    let p = decodeURIComponent(new URL(q.url, "http://x").pathname);
    if (p.endsWith("/")) p += "index.html";
    try {
      const b = await readFile(join(root, normalize(p)));
      r.writeHead(200, { "content-type": TYPES[extname(p)] || "application/octet-stream", "cache-control": "no-store" }).end(b);
    } catch {
      r.writeHead(404).end();
    }
  });
  await new Promise((ok) => s.listen(0, "127.0.0.1", ok));
  return { url: `http://127.0.0.1:${s.address().port}/`, close: () => (s.closeAllConnections(), s.close()) };
}

export async function open(profile = "a") {
  const dir = join(process.env.BF_PROFILE || tmpdir(), `best-and-final-chrome-${profile}`);
  const args = ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${dir}`, "--no-first-run", "--hide-scrollbars", "--force-color-profile=srgb", "--renderer-process-limit=2", "about:blank"];
  const proc = spawn(CHROME, args, { stdio: ["ignore", "ignore", "pipe"] });
  setPriority(proc.pid, constants.priority.PRIORITY_LOW);
  const ws = await new Promise((ok, no) => {
    let t = "";
    proc.stderr.on("data", (d) => {
      t += d;
      const u = t.match(/ws:\/\/\S+/);
      if (u) ok(u[0]);
    });
    setTimeout(() => no(new Error("Chrome did not start: " + t)), 60000).unref();
  });
  const sock = new WebSocket(ws);
  await new Promise((ok) => (sock.onopen = ok));
  let id = 0;
  const wait = new Map();
  const logs = [];
  let onLoad = null;
  sock.onmessage = (m) => {
    const d = JSON.parse(m.data);
    if (d.id) {
      const [ok, no] = wait.get(d.id);
      wait.delete(d.id);
      return d.error ? no(new Error(d.error.message)) : ok(d.result);
    }
    const p = d.params;
    if (d.method === "Runtime.exceptionThrown") logs.push("exception: " + (p.exceptionDetails.exception?.description || p.exceptionDetails.text));
    if (d.method === "Runtime.consoleAPICalled" && ["error", "warning"].includes(p.type)) logs.push("console: " + p.args.map((a) => a.value).join(" "));
    if (d.method === "Log.entryAdded" && p.entry.level === "error") logs.push(`log: ${p.entry.text} ${p.entry.url || ""}`);
    if (d.method === "Page.loadEventFired") onLoad?.();
  };
  const raw = (method, params = {}, sessionId) =>
    new Promise((ok, no) => {
      wait.set(++id, [ok, no]);
      sock.send(JSON.stringify({ id, method, params, sessionId }));
    });
  const { targetId } = await raw("Target.createTarget", { url: "about:blank" });
  const { sessionId } = await raw("Target.attachToTarget", { targetId, flatten: true });
  const send = (m, p) => raw(m, p, sessionId);
  for (const d of ["Page", "Runtime", "Log"]) await send(d + ".enable");

  const page = {
    logs,
    send,
    size: (width, height, phone = false, scale = 1) => send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: scale, mobile: phone }),
    reducedMotion: (on) => send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: on ? "reduce" : "" }] }),
    scripts: (on) => send("Emulation.setScriptExecutionDisabled", { value: !on }),
    async goto(url) {
      const loaded = new Promise((ok) => (onLoad = ok));
      await send("Page.navigate", { url });
      await loaded;
      await page.eval("document.fonts.ready.then(()=>1)");
    },
    async eval(expression) {
      const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
      if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
      return r.result.value;
    },
    async shot(file, full = false) {
      const p = { format: "png" };
      if (full) {
        const { cssContentSize: c } = await send("Page.getLayoutMetrics");
        Object.assign(p, { captureBeyondViewport: true, clip: { x: 0, y: 0, width: c.width, height: c.height, scale: 1 } });
      }
      const { data } = await send("Page.captureScreenshot", p);
      const png = Buffer.from(data, "base64");
      if (file) await writeFile(file, png);
      return png;
    },
    async key(key, modifiers = 0) {
      const vk = { ArrowLeft: 37, ArrowRight: 39, Enter: 13, Tab: 9 }[key];
      const base = { key, code: key, windowsVirtualKeyCode: vk, modifiers };
      await send("Input.dispatchKeyEvent", { type: "keyDown", ...base, ...(key === "Enter" ? { text: "\r" } : {}) });
      await send("Input.dispatchKeyEvent", { type: "keyUp", ...base });
    },
    async click(sel) {
      const [x, y] = await page.eval(
        `(async()=>{const n=[...document.querySelectorAll(${JSON.stringify(sel)})].find(n=>n.offsetParent);
          // wait until any smooth scroll has stopped, as a person would, so the click lands on the control
          let y,still=0;while(still<4){await new Promise(requestAnimationFrame);still=scrollY===y?still+1:0;y=scrollY}
          n.scrollIntoView({block:"nearest",behavior:"instant"});const r=n.getBoundingClientRect();
          const x=r.x+r.width/2,t=r.y+r.height/2,hit=document.elementFromPoint(x,t);
          if(!n.contains(hit))throw new Error("covered: "+n.textContent+" by "+(hit&&hit.className));return[x,t]})()`,
      );
      for (const type of ["mousePressed", "mouseReleased"]) await send("Input.dispatchMouseEvent", { type, x, y, button: "left", clickCount: 1 });
    },
    async close() {
      const gone = new Promise((ok) => proc.once("exit", ok));
      await raw("Browser.close").catch(() => {});
      await Promise.race([gone, new Promise((ok) => setTimeout(ok, 4000))]);
      if (proc.exitCode === null) proc.kill();
    },
  };
  return page;
}
