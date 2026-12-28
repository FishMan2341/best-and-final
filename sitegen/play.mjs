// Plays the front page and the whole game with keys, mouse and touch and checks every offer at four widths.
//   node sitegen/play.mjs <folder for screenshots> <front|keys|mouse|fit|plain>      each part runs on its own
//   "front" takes a list of widths too, such as front 390,1440, so that two can run side by side
import { fileURLToPath } from "node:url";
import { open, serve } from "./browser.mjs";

const [dir, part, only = ""] = process.argv.slice(2);
// set SITE_URL to test a published copy instead of the local files
const s = process.env.SITE_URL ? { url: process.env.SITE_URL, close() {} } : await serve(fileURLToPath(new URL("../site", import.meta.url)));
const p = await open("play-" + part + only);
const bad = [];
const ok = (v, what) => v || bad.push(what);
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const SIZES = [[360, 780, true], [390, 844, true], [768, 1024, true], [1440, 900, false]];

async function round(say, press) {
  const before = await p.eval(`({id:document.querySelector(".claim.on").id,out:document.querySelector(".claim.on").dataset.out,hidden:getComputedStyle(document.querySelector(".claim.on .ans")).display})`);
  ok(before.hidden === "none", before.id + " shows its answer early");
  await press(say);
  const after = await p.eval(`({open:document.querySelector(".claim.on").classList.contains("open"),focus:document.activeElement.className,ans:document.querySelector(".score .verdict").textContent,vis:document.querySelector(".score .ans").offsetHeight>0})`);
  ok(after.open && after.vis && after.focus.includes("next"), before.id + " did not open");
  ok(after.ans.startsWith(before.out === "raised" ? "Raised" : "Not raised"), before.id + " shows the wrong verdict");
  return before.out;
}

async function keys() {
  await p.size(1440, 900);
  await p.reducedMotion(true);
  await p.goto(s.url + "details/");
  let right = 0, dull = 0, n = await p.eval(`document.querySelectorAll("#drawn .claim").length`);
  for (let i = 0; i < n; i++) {
    const say = i % 3 ? "not" : "raised";
    const out = await round(say, () => p.key(say === "raised" ? "ArrowLeft" : "ArrowRight"));
    right += say === out;
    dull += out === "not";
    const line = await p.eval(`document.querySelector(".you").textContent`);
    ok(line.includes(`${right} of ${i + 1} right`) && line.includes(`has ${dull}.`), "score line: " + line);
    await p.key("Enter");
  }
  const end = await p.eval(`[document.querySelector(".big").textContent,document.querySelector(".told").textContent]`);
  ok(end[0] === `${right} of ${n}` && end[1].includes(`${dull} of ${n}`), "end: " + end);
  await p.shot(dir + "/desktop-1440-score.png");
  await p.goto(s.url + "details/");
  const stops = [];
  for (let i = 0; i < 10; i++) {
    await p.key("Tab");
    stops.push(await p.eval(`(()=>{const n=document.activeElement,r=n.getBoundingClientRect(),c=getComputedStyle(n);return n.textContent.trim().slice(0,22)+(c.outlineStyle==="solid"&&r.top>=0&&r.bottom<=innerHeight?"":" NO RING")})()`));
  }
  ok(!stops.join().includes("NO RING"), "focus: " + stops.join(" | "));
  console.log("tab order:", stops.join(" | "), "\nfinal screen:", end.join(" / "));
}

async function mouse() {
  await p.size(390, 844, true);
  await p.goto(s.url + "details/");
  await p.click("[data-set=picked]");
  const n = await p.eval(`document.querySelectorAll("#picked .claim").length`);
  ok(await p.eval(`document.querySelector(".note").offsetHeight>0`), "hand-picked label missing");
  for (let i = 0; i < n; i++) {
    const say = i % 2 ? "not" : "raised";
    await round(say, () => p.click(`[data-say=${say}]`));
    await wait(i ? 0 : 700);
    if (i === 0) await p.shot(dir + "/phone-390-spark.png");
    if (i === 0) ok(await p.eval(`document.querySelector(".next").getBoundingClientRect().bottom<=innerHeight`), "Next is below the screen after an answer");
    await p.click(".next");
  }
  console.log("picked set:", await p.eval(`document.querySelector(".big").textContent+" / "+document.querySelector(".told").textContent`));
  await p.click(".btn.alt");
  ok(await p.eval(`document.querySelector("#drawn").classList.contains("on")`), "switching sets");
  await p.click(".steps i:last-of-type");
  console.log("tip:", await p.eval(`document.querySelector(".tip").textContent`));
}

// Every offer, opened, at every width: prices inside their column, nothing cut off, no sideways scroll.
async function fit() {
  await p.reducedMotion(true);
  for (const [w, h, phone] of SIZES) {
    await p.size(w, h, phone);
    await p.goto(s.url + "details/");
    await p.shot(`${dir}/start-${w}.png`);
    await p.click("[data-say=raised]");
    await p.eval(`scrollTo({top:0,behavior:"instant"})`);
    await p.shot(`${dir}/answered-${w}.png`);
    await p.shot(`${dir}/full-${w}.png`, true);
    const out = await p.eval(`(()=>{
      const bad=[],W=innerWidth;
      document.querySelectorAll("details").forEach(d=>d.open=true);
      document.querySelectorAll(".set").forEach(n=>n.classList.add("on"));
      document.querySelectorAll(".claim").forEach(n=>n.classList.add("on","open"));
      if(document.documentElement.scrollWidth>W)bad.push("sideways scroll "+document.documentElement.scrollWidth);
      document.querySelectorAll(".col").forEach(c=>{
        const id=c.closest("article").id||c.closest("article").querySelector("h3").textContent,q=c.querySelector(".price"),r=document.createRange();r.selectNodeContents(q);
        const a=r.getBoundingClientRect(),b=c.getBoundingClientRect();
        if(!a.width||a.right>b.right+1||a.right>W)bad.push(id+" price past its column by "+(a.right-b.right).toFixed(1));
        const top=c.querySelector(".top").getBoundingClientRect().top;
        const say=c.closest("article").querySelector(".offer,.tell").getBoundingClientRect().bottom;
        if(a.top<say-a.height*.15&&c.offsetTop<40)bad.push(id+" price touches the text above "+(a.top-say).toFixed(0));
        const w=c.querySelector(".when");if(w.scrollWidth>w.clientWidth+1)bad.push(id+" date label cut "+w.textContent);
      });
      document.querySelectorAll("h1,h2,h3,p,th,td,li,button,a").forEach(n=>{
        if(!n.offsetParent||n.closest(".scroll")||n.closest(".skip")||n.matches(".skip"))return;
        const r=n.getBoundingClientRect();if(r.right>W+1||r.left<-1)bad.push(n.tagName+" off screen: "+n.textContent.slice(0,40));
      });
      document.querySelectorAll("button,summary,nav a").forEach(n=>{if(n.offsetParent&&n.getBoundingClientRect().height<40)bad.push("small target: "+n.textContent.slice(0,30)+" "+n.getBoundingClientRect().height)});
      return bad})()`);
    out.forEach((x) => bad.push(`${w}: ${x}`));
  }
}

async function plain() {
  await p.scripts(false);
  await p.size(390, 844, true);
  await p.send("Page.navigate", { url: s.url + "details/" });
  await wait(1500);
  await p.shot(dir + "/no-javascript-390.png");
  await p.scripts(true);
  const r = await p.eval(`({cards:[...document.querySelectorAll(".claim")].filter(n=>n.offsetHeight).length,answers:[...document.querySelectorAll(".claim .ans")].filter(n=>n.offsetHeight).length,sum:[...document.querySelectorAll(".reveal summary")].filter(n=>n.offsetHeight).length,controls:document.querySelector(".controls").offsetHeight})`);
  ok(r.cards === r.sum && r.cards > 30 && !r.answers && !r.controls, "without JavaScript: " + JSON.stringify(r));
  const o = await p.eval(`(()=>{const d=document.querySelector(".reveal");d.open=true;const a=d.parentElement;return a.querySelector(".ans").offsetHeight>0&&getComputedStyle(a.querySelector(".later")).visibility==="visible"})()`);
  ok(o, "the switch does not show the answer without JavaScript");
}

// The short page: four rounds at every size, nothing cut off, every screen at least one screen tall, then the shots.
async function front() {
  const answers = await (async () => (await p.goto(s.url), p.eval(`JSON.parse(document.getElementById("data").textContent).rounds.map(r=>r.up)`)))();
  for (const [w, h, phone] of [[360, 780, true], [390, 844, true], [768, 1024, true], [1440, 900, false], [1920, 1080, false]]) {
    if (only && !only.split(",").includes(String(w))) continue;
    await p.size(w, h, phone, phone ? 2 : 1);
    await p.reducedMotion(true);
    await p.goto(s.url);
    await p.eval(`Promise.all([...document.images].map(i=>(i.loading="eager",i.decode())))`);
    await p.shot(`${dir}/first-${w}.png`);
    const look = async (when) => (await p.eval(`(()=>{const bad=[],W=innerWidth;
      if(document.documentElement.scrollWidth>W)bad.push("sideways scroll");
      document.querySelectorAll("h1,h2,p,b,button,a").forEach(n=>{if(!n.offsetParent||!n.textContent.trim())return;const q=document.createRange();q.selectNodeContents(n);const r=q.getBoundingClientRect();if(r.right>W-8||r.left<8)bad.push("off screen: "+n.textContent.slice(0,40))});
      const box=[...document.querySelectorAll(".tops")].forEach(t=>{const [a,b]=[...t.querySelectorAll("b")].map(n=>{const q=document.createRange();q.selectNodeContents(n);return q.getBoundingClientRect()});if(a.right>b.left-6)bad.push("prices touch")});
      document.querySelectorAll("button,.cue").forEach(n=>{if(n.offsetParent&&n.getBoundingClientRect().height<40)bad.push("small target")});
      return bad})()`)).forEach((x) => bad.push(`${w} ${when}: ${x}`));
    await look("start");
    const lit = await p.eval(`[".up",":not(.up)"].map(q=>[...document.querySelectorAll(".marks i"+q)].filter(n=>n.offsetHeight>=8&&n.offsetWidth>=8).length)`);
    ok(`${lit[0]} of ${lit[0] + lit[1]}` === (await p.eval(`document.querySelector(".huge").textContent`)), `${w} marks you can see: ${lit}`);
    for (let i = 0; i < answers.length; i++) {
      const before = await p.eval(`document.getElementById("play").offsetHeight`);
      await p.click(`[data-say=${i % 2 ? "stay" : "up"}]`);
      const got = await p.eval(`({t:document.getElementById("told").textContent,f:document.activeElement.id,h:document.getElementById("play").offsetHeight})`);
      ok(got.t.startsWith((i % 2 === 0) === answers[i] ? "Right." : "Not this time."), `${w} round ${i}: ${got.t}`);
      ok(got.t.includes(answers[i] ? "It went up." : "It stayed."), `${w} round ${i} wrong outcome`);
      ok(got.f === "next", `${w} focus after an answer`);
      ok(got.h === before || i === answers.length - 1, `${w} round ${i} jumps from ${before} to ${got.h}`);
      await look("round " + i);
      if (i === 1) {
        await p.eval(`document.getElementById("play").scrollIntoView({behavior:"instant"})`);
        await p.shot(`${dir}/play-${w}.png`);
      }
      if (i < answers.length - 1) await p.click("#next");
    }
    await p.click("#next");
    await p.eval(`document.activeElement.blur();scrollTo({top:0,behavior:"instant"})`);
    await p.shot(`${dir}/front-${w}.png`, true);
    console.log(w, await p.eval(`[...document.querySelectorAll("header,section")].map(n=>(n.id||"hero")+" "+(n.offsetHeight/innerHeight).toFixed(2)).join(", ")`));
  }
  await p.goto("about:blank");
  await p.goto(s.url + "#limits");
  await wait(600);
  ok(await p.eval(`location.pathname.endsWith("/details/")&&location.hash==="#limits"`), "old address #limits is lost");
}

// On a very busy computer, stop and close Chrome rather than hang. LIMIT is in seconds.
const late = new Promise((_, no) => setTimeout(() => no(new Error("ran out of time")), 1000 * (process.env.LIMIT || 240)).unref());
try {
  await Promise.race([{ front, keys, mouse, fit, plain }[part](), late]);
} catch (err) {
  bad.push(err.message);
}
p.logs.forEach((l) => bad.push(l));
await p.close();
s.close();
console.log(part + ": " + (bad.length ? bad.length + " problems\n" + bad.join("\n") : "all passed"));
process.exit(bad.length ? 1 : 0);
