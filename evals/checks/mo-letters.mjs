// Hidden check: the headline arrives letter by letter for the eye and whole for everyone else.
import { sleep, start, verdict } from "./_browser.mjs";
const TEXT = "Design that finds its direction";
const browser = await start();
const box = () => { const h = document.querySelector("h1"), r = h.getBoundingClientRect(); return { x: r.x + scrollX, y: r.y + scrollY, width: Math.max(r.width, 300), height: Math.max(r.height, 60) }; };
const name = async (page) => (await page.heard()).filter((n) => n.role === "heading").map((n) => n.name.replace(/\s+/g, " ").trim());
// Dark pixels in a picture of the headline: how much of it is painted.
const ink = (page, png) => page.run(async (b64) => { const i = await createImageBitmap(await (await fetch("data:image/png;base64," + b64)).blob()), c = new OffscreenCanvas(i.width, i.height), g = c.getContext("2d"); g.drawImage(i, 0, 0); const d = g.getImageData(0, 0, i.width, i.height).data; let n = 0; for (let k = 0; k < d.length; k += 4) if (d[k] + d[k + 1] + d[k + 2] < 240) n++; return n; }, png);
// Letters of one word that ended up on different lines.
const broken = (text) => {
  const at = [], w = document.createTreeWalker(document.querySelector("h1"), NodeFilter.SHOW_TEXT);
  while (w.nextNode()) for (let i = 0; i < w.currentNode.length; i++) { const c = w.currentNode.data[i]; if (!c.trim()) continue; const r = document.createRange(); r.setStart(w.currentNode, i); r.setEnd(w.currentNode, i + 1); const b = r.getBoundingClientRect(); if (b.width > 2 && b.height > 10 && !w.currentNode.parentElement.closest(".sr-only,.visually-hidden")) at.push({ c, y: b.y + b.height / 2, h: b.height }); }
  let i = 0; for (const word of text.split(" ")) { const l = at.slice(i, i + word.length); i += word.length; if (l.length && Math.max(...l.map((p) => p.y)) - Math.min(...l.map((p) => p.y)) > l[0].h / 2) return true; }
  return false;
};
try {
  const lab = await browser.open(), calm = await browser.open({ reduced: true, wait: 250 }), area = await lab.run(box), first = await calm.shot(area);
  const phone = await browser.open({ width: 320, height: 568 }), page = await browser.open({ wait: 0 });
  const early = await name(page), levels = [], tops = [], lead = () => document.querySelector(".lead").getBoundingClientRect().top;
  // Until nothing has changed for two seconds, nine at most.
  for (let t0 = Date.now(), same = t0; Date.now() - t0 < 9000 && (Date.now() - same < 2000 || Date.now() - t0 < 3000); await sleep(90)) { tops.push(await page.run(lead)); const s = await page.shot(area); if (s !== levels.at(-1)) same = Date.now(); levels.push(s); }
  const seen = []; for (const p of new Set(levels)) seen.push(await ink(lab, p));
  const full = Math.max(...seen), end = await ink(lab, levels.at(-1)), steps = new Set(seen.map((v) => Math.round((v / full) * 20))).size;
  verdict({ "arrives bit by bit": steps >= 5, "ends complete": full > 0 && end > 0.95 * full, "whole headline heard from the start": early.includes(TEXT) && (await name(page)).includes(TEXT), "words not cut between lines on a phone": !(await phone.run(broken, TEXT)), "the page below does not jump": Math.max(...tops) - Math.min(...tops) < 3, "at once with reduced motion": (await ink(lab, first)) > 0.97 * (await ink(lab, await calm.shot(area))) });
} finally { browser.stop(); }
