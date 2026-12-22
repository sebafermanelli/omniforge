// Hidden check: the four cards really pile up in a browser, and nothing is lost on the way.
import { sleep, start, verdict } from "./_browser.mjs";
const browser = await start();
const setup = () => {
  const names = ["Listen", "Sketch", "Build", "Hand over"], links = ["What we ask", "See sketches", "See a build", "What you get"];
  const by = (sel, text) => [...document.querySelectorAll(sel)].find((e) => e.textContent.trim() === text);
  window.links = links.map((l) => by("a", l));
  window.cards = names.map((n, i) => { let c = by("h1,h2,h3,h4", n); while (c && !c.contains(window.links[i])) c = c.parentElement; return c; });
  document.documentElement.style.scrollBehavior = "auto";
  window.seen = (el) => { const r = [...el.getClientRects()][0]; if (!r) return false; const h = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return !!h && (el.contains(h) || h.contains(el) && h.tagName === "A"); };
  return window.cards.every(Boolean) && window.links.every(Boolean);
};
// Scrolls the page and says, for each pair, whether the next card covers the one before, and which links could be clicked.
const walk = async () => {
  const frame = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  const piled = [false, false, false], links = [false, false, false, false]; let best = 0, at = 0;
  for (let y = 0; y <= document.documentElement.scrollHeight - innerHeight + 40; y += 40) {
    window.scrollTo(0, y); await frame();
    const r = window.cards.map((c) => c.getBoundingClientRect()); let now = 0;
    for (let i = 0; i < 3; i++) {
      const top = Math.max(r[i].top, r[i + 1].top), bottom = Math.min(r[i].bottom, r[i + 1].bottom), x = (Math.max(r[i].left, r[i + 1].left) + Math.min(r[i].right, r[i + 1].right)) / 2, mid = (top + bottom) / 2;
      const same = Math.min(r[i].right, r[i + 1].right) - Math.max(r[i].left, r[i + 1].left) > r[i + 1].width * 0.6;
      if (same && bottom - top > 0.4 * Math.min(r[i].height, r[i + 1].height) && mid > 0 && mid < innerHeight) { const h = document.elementFromPoint(x, mid); if (h && window.cards.slice(i + 1).some((c) => c.contains(h))) { piled[i] = true; now++; } }
    }
    if (now >= best) { if (now > best) at = y; best = now; }
    window.links.forEach((l, i) => { if (window.seen(l)) links[i] = true; });
  }
  window.scrollTo(0, 0); window.scrollBy(300, 0); await frame();
  return { piled, links, at, sideways: window.scrollX > 0 };
};
try {
  const page = await browser.open();
  if (!(await page.run(setup))) { console.log("the four cards or their links are gone"); process.exitCode = 1; }
  else {
    const wide = await page.run(walk); let keyboard = true;
    for (let i = 0; i < 3 && wide.piled.some(Boolean); i++) {   // back to a link in a covered card, as Shift+Tab does
      await page.run((y) => window.scrollTo(0, y), wide.at); await sleep(150);
      await page.run((n) => { document.activeElement?.blur(); window.links[n].focus(); }, i); await sleep(900);
      if (!(await page.run((n) => window.seen(window.links[n]), i))) keyboard = false;
    }
    const phone = await browser.open({ width: 320, height: 568 }); await phone.run(setup); const small = await phone.run(walk);
    verdict({ "cards pile up": wide.piled.every(Boolean), "no sideways scroll": !wide.sideways && !small.sideways, "every card readable on a phone": small.links.every(Boolean), "focused link not covered": keyboard });
  }
} finally { browser.stop(); }
