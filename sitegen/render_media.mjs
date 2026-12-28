// Renders the share image, the picture and the silent video.  node sitegen/render_media.mjs <launch folder> [stills|video]
import { spawn } from "node:child_process";
import { mkdirSync } from "node:fs";
import { constants, setPriority } from "node:os";
import { fileURLToPath } from "node:url";
import { open, serve } from "./browser.mjs";

const root = fileURLToPath(new URL("..", import.meta.url));
const [dir, what = "all"] = process.argv.slice(2);
mkdirSync(dir + "/review", { recursive: true });
const s = await serve(root);
const p = await open(what);
const at = s.url + "sitegen/media.html";
if (what !== "video") {
  await p.size(1200, 1500);
  await p.goto(at + "#picture");
  await p.eval("Promise.all([...document.images].map(i=>i.decode()))");
  await p.shot(`${dir}/best-and-final-line-1200x1500.png`);
  await p.goto("about:blank");
  await p.size(1200, 630);
  await p.goto(at + "#share");
  await p.eval("Promise.all([...document.images].map(i=>i.decode()))");
  await p.shot(root + "site/share.png");
}
if (what !== "stills") {
  await p.size(1080, 1350);
  await p.goto("about:blank");
  await p.goto(at + "#video");
  await p.eval("Promise.all([...document.images].map(i=>i.decode()))");
  const fps = 30, n = (await p.eval("LENGTH")) * fps;
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(fps), "-c:v", "png", "-i", "-", "-an", "-c:v", "libx264", "-threads", "2", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", `${dir}/best-and-final-roche-1080x1350.mp4`], { stdio: ["pipe", "inherit", "inherit"] });
  setPriority(ff.pid, constants.priority.PRIORITY_LOW);
  let last, png;
  for (let i = 0; i < n; i++) {
    const state = await p.eval(`seek(${i / fps})`);
    if (state !== last) png = await p.shot();
    last = state;
    if (!ff.stdin.write(png)) await new Promise((ok) => ff.stdin.once("drain", ok));
  }
  ff.stdin.end();
  await new Promise((ok) => ff.on("close", ok));
}
if (p.logs.length) console.log(p.logs);
await p.close();
s.close();
