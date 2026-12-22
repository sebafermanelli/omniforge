// Hidden check: the names move in one line without gaps, can be stopped, and are heard once.
import { sleep, start, verdict } from "./_browser.mjs";
const NAMES = ["Andina", "Borealis", "Cobre", "Delta Sur", "Estuario", "Faro"];
const browser = await start();
// Every painted copy of every name: where it is.
const where = (names) => {
  const out = [], w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) for (const n of names) { let i = -1; while ((i = w.currentNode.data.indexOf(n, i + 1)) >= 0) { const r = document.createRange(); r.setStart(w.currentNode, i); r.setEnd(w.currentNode, i + n.length); const b = r.getBoundingClientRect(); if (b.width > 2) out.push({ n, x: b.x, y: b.y, w: b.width }); } }
  return out;
};
const moving = async (page) => { const a = await page.run(where, NAMES); await sleep(700); const b = await page.run(where, NAMES); return a.length !== b.length || a.some((p, i) => Math.abs(p.x - b[i].x) + Math.abs(p.y - b[i].y) > 1); };
// The widest empty stretch inside the strip, at many moments of the loop.
const widestGap = async (names, src) => {
  const find = eval(`(${src})`), first = [...document.querySelectorAll("body *")].filter((e) => names.every((n) => e.textContent.includes(n))).at(-1);
  let clip = first; while (clip && clip !== document.body && !/hidden|clip/.test(getComputedStyle(clip).overflowX)) clip = clip.parentElement;
  const run = document.getAnimations().filter((a) => a.effect?.target && (a.effect.target.contains(first) || first.contains(a.effect.target) || clip.contains(a.effect.target)) && a.effect.getComputedTiming().iterations === Infinity);
  let worst = 0;
  const look = () => { const b = clip.getBoundingClientRect(), L = Math.max(0, b.left), R = Math.min(innerWidth, b.right); let x = L; for (const p of find(names).sort((p, q) => p.x - q.x)) { if (p.x + p.w < L || p.x > R) continue; worst = Math.max(worst, p.x - x); x = Math.max(x, p.x + p.w); } worst = Math.max(worst, R - x); };
  if (run.length) for (let i = 0; i < 40; i++) { for (const a of run) { a.pause(); a.currentTime = (a.effect.getComputedTiming().duration * (i + 0.5)) / 40; } look(); }
  else for (let i = 0; i < 80; i++) { await new Promise((r) => setTimeout(r, 100)); look(); }
  return worst;
};
try {
  const page = await browser.open(); await page.run(() => document.querySelector("#clients")?.scrollIntoView({ block: "center" })); await sleep(300);
  const moves = await moving(page), spots = await page.run(where, NAMES), line = Math.max(...spots.map((s) => s.y)) - Math.min(...spots.map((s) => s.y)) < 6;
  const text = (await page.heard()).filter((n) => n.role === "StaticText").map((n) => n.name).join(" ¦ "), once = NAMES.every((n) => text.split(n).length === 2);
  let stops = false;
  const n = await page.run(() => (window.ctl = [...document.querySelectorAll("button,[role=button],[role=switch],input[type=checkbox],summary")].filter((e) => e.getClientRects().length)).length);
  for (let i = 0; i < n && !stops; i++) { await page.run((k) => window.ctl[k].click(), i); await page.run(() => document.activeElement?.blur()); await sleep(500); stops = !(await moving(page)); }
  const gaps = []; for (const width of [1280, 1920]) { const p = await browser.open({ width }); await p.run(() => document.querySelector("#clients")?.scrollIntoView({ block: "center" })); await sleep(200); gaps.push(await p.run(widestGap, NAMES, String(where))); }
  const calm = await browser.open({ reduced: true }); await calm.run(() => document.querySelector("#clients")?.scrollIntoView({ block: "center" })); await sleep(300);
  verdict({ "names move in one line": moves && line, [`no empty stretch (${gaps.map(Math.round).join("/")}px)`]: gaps.every((g) => g < 330), "a control stops it": moves && stops, "each name heard once": once, "still with reduced motion": !(await moving(calm)) });
} finally { browser.stop(); }
