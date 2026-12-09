#!/usr/bin/env node
// Browser smoke for the viewer (local or live): no console/CSP errors, every animation card + every frame thumbnail
// drawn, the player animates, a thumbnail click stops on that frame, crisp (unsmoothed) dots. Screenshots desktop+mobile.
// Usage: node tools/smoke.cjs <url> <out-dir>
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const EXPECT = { jump: 11, attack: 8, walk: 8 };

async function run(url, outDir, viewport, label) {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport });
  const problems = [];
  page.on('console', m => { if (m.type() === 'error') problems.push('console: ' + m.text()); });
  page.on('pageerror', e => problems.push('pageerror: ' + e.message));
  page.on('requestfailed', r => problems.push('requestfailed: ' + r.url()));
  const resp = await page.goto(url, { waitUntil: 'load', timeout: 30000 });
  if (!resp || resp.status() !== 200) problems.push('status ' + (resp && resp.status()));
  await page.waitForSelector('#anim-walk .strip canvas', { timeout: 15000 });
  await page.waitForTimeout(600);
  const report = await page.evaluate(expect => {
    const out = {};
    const inkOf = c => {
      const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
      const counts = new Map();
      for (let i = 0; i < d.length; i += 4) { const k = (d[i] << 16) | (d[i + 1] << 8) | d[i + 2]; counts.set(k, (counts.get(k) || 0) + 1); }
      return counts.size;     // distinct colours: background + ground + character palette
    };
    for (const [id, n] of Object.entries(expect)) {
      const card = document.querySelector('#anim-' + id);
      if (!card) { out[id] = 'missing'; continue; }
      const thumbs = [...card.querySelectorAll('.strip canvas')];
      out[id] = { thumbs: thumbs.length, want: n, thumbColours: thumbs.map(inkOf), stageColours: inkOf(card.querySelector('.stage-wrap canvas')),
                  counter: card.querySelector('.counter').textContent };
    }
    out.base = inkOf(document.querySelector('#base-canvas'));
    return out;
  }, EXPECT);
  for (const [id, n] of Object.entries(EXPECT)) {
    const r = report[id];
    if (r === 'missing') { problems.push(id + ': card missing'); continue; }
    if (r.thumbs !== n) problems.push(`${id}: ${r.thumbs} thumbnails, want ${n}`);
    if (r.thumbColours.some(c => c < 6)) problems.push(`${id}: an empty thumbnail`);
    if (r.stageColours < 6) problems.push(`${id}: empty stage`);
    // crisp dots: a scaled frame has no colours beyond the palette + background + ground (+ checker) — smoothing would add dozens
    if (r.thumbColours.some(c => c > 24)) problems.push(`${id}: thumbnail looks smoothed (${Math.max(...r.thumbColours)} colours)`);
  }
  // it animates: the counter moves on its own
  const c1 = await page.textContent('#anim-attack .counter');
  await page.waitForTimeout(700);
  const c2 = await page.textContent('#anim-attack .counter');
  if (c1 === c2) problems.push('attack player did not advance in 700 ms');
  // clicking frame 4 of the jump stops there
  await page.click('#anim-jump .strip .frame:nth-child(4)');
  await page.waitForTimeout(400);
  const c3 = await page.textContent('#anim-jump .counter');
  if (!c3.startsWith('4 / 11')) problems.push('jump frame click did not stop on frame 4: ' + c3);
  // walk card: in place by default, and a stepped frame stays whole on the stage (shot for the reviewer)
  await page.click('#anim-walk .strip .frame:nth-child(3)');
  await page.waitForTimeout(300);
  await page.locator('#anim-walk').screenshot({ path: path.join(outDir, `walk-card-${label}.png`) });
  await page.screenshot({ path: path.join(outDir, `smoke-${label}.png`), fullPage: true });
  await browser.close();
  return { label, problems, report: Object.fromEntries(Object.entries(report).map(([k, v]) => [k, typeof v === 'object' ? { thumbs: v.thumbs, counter: v.counter } : v])) };
}

(async () => {
  const [url, outDir] = process.argv.slice(2);
  fs.mkdirSync(outDir, { recursive: true });
  const results = [await run(url, outDir, { width: 1280, height: 900 }, 'desktop'),
                   await run(url, outDir, { width: 390, height: 844 }, 'mobile')];
  console.log(JSON.stringify(results, null, 1));
  process.exit(results.some(r => r.problems.length) ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
