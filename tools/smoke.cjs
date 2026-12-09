#!/usr/bin/env node
// Browser smoke for the viewer (local or live), desktop + 390 px: no console/CSP/request errors; for EVERY character
// in data.js (reached through its tab hash) every animation card exists with one thumbnail per frame, every thumbnail
// and stage is drawn with crisp (unsmoothed) dots; the player animates; a thumbnail click stops on that frame.
// Which characters/animations SHOULD exist is pinned by pytest against the registry (tests/), not here.
// Usage: node tools/smoke.cjs <url> <out-dir>
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const MAX_COLOURS = 24;     // palette (≤ 16) + background + ground + checker: smoothing would add dozens
const BLANK_COLOURS = 2;    // background + ground line only = nothing drawn (a sprite adds at least one colour)

async function inspectCharacter(page, char) {
  return page.evaluate(({ char, maxColours, blank }) => {
    const colours = c => {
      const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
      const seen = new Set();
      for (let i = 0; i < d.length; i += 4) seen.add((d[i] << 16) | (d[i + 1] << 8) | d[i + 2]);
      return seen.size;
    };
    const problems = [];
    for (const a of char.anims) {
      const card = document.querySelector('#anim-' + a.id);
      if (!card) { problems.push(`${char.id}/${a.id}: card missing`); continue; }
      const thumbs = [...card.querySelectorAll('.strip canvas')];
      if (thumbs.length !== a.frames.length) problems.push(`${char.id}/${a.id}: ${thumbs.length} thumbnails, data has ${a.frames.length}`);
      const tc = thumbs.map(colours);
      if (tc.some(n => n <= blank)) problems.push(`${char.id}/${a.id}: an empty thumbnail`);
      if (tc.some(n => n > maxColours)) problems.push(`${char.id}/${a.id}: thumbnail looks smoothed (${Math.max(...tc)} colours)`);
      const sc = colours(card.querySelector('.stage-wrap canvas'));
      if (sc <= blank) problems.push(`${char.id}/${a.id}: empty stage`);
      if (sc > maxColours) problems.push(`${char.id}/${a.id}: stage looks smoothed (${sc} colours)`);
    }
    const extra = [...document.querySelectorAll('#anims > .card')].length - char.anims.length;
    if (extra) problems.push(`${char.id}: ${extra} cards beyond data.js`);
    if (colours(document.querySelector('#base-canvas')) <= 1) problems.push(`${char.id}: empty base grid`);
    return problems;
  }, { char, maxColours: MAX_COLOURS, blank: BLANK_COLOURS });
}

async function run(url, outDir, viewport, label) {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport });
  const problems = [];
  page.on('console', m => { if (m.type() === 'error') problems.push('console: ' + m.text()); });
  page.on('pageerror', e => problems.push('pageerror: ' + e.message));
  page.on('requestfailed', r => problems.push('requestfailed: ' + r.url()));
  const resp = await page.goto(url, { waitUntil: 'load', timeout: 30000 });
  if (!resp || resp.status() !== 200) problems.push('status ' + (resp && resp.status()));
  const data = await page.evaluate(() => window.DOT_DATA);
  if (!data || !Array.isArray(data.characters) || !data.characters.length) {
    problems.push('data.js has no characters');
    await browser.close();
    return { label, problems };
  }
  const seen = [];
  for (const char of data.characters) {
    await page.evaluate(id => { location.hash = id; }, char.id);
    await page.waitForFunction(c => document.querySelectorAll('#anims > .card').length === c.anims.length &&
      document.querySelector('#char-title').textContent === c.title, char, { timeout: 15000 });
    await page.waitForTimeout(500);
    problems.push(...await inspectCharacter(page, char));
    seen.push(`${char.id}: ${char.anims.map(a => `${a.id}×${a.frames.length}`).join(', ')}`);
    await page.screenshot({ path: path.join(outDir, `smoke-${label}-${char.id}.png`), fullPage: true });
  }
  // behaviour on the first character: playback advances, a thumbnail click stops on that frame
  const first = data.characters[0];
  await page.evaluate(id => { location.hash = id; }, first.id);
  await page.waitForFunction(c => document.querySelector('#char-title').textContent === c.title &&
    document.querySelectorAll('#anims > .card').length === c.anims.length, first, { timeout: 15000 });
  const multi = first.anims.find(a => a.frames.length > 1);
  if (multi) {
    const sel = `#anim-${multi.id} .counter`;
    const c1 = await page.textContent(sel);
    await page.waitForTimeout(Math.max(700, ...multi.frames.map(f => f.ms)) + 200);
    if (c1 === await page.textContent(sel)) problems.push(`${first.id}/${multi.id}: player did not advance`);
    const k = Math.min(4, multi.frames.length);
    await page.click(`#anim-${multi.id} .strip .frame:nth-child(${k})`);
    await page.waitForTimeout(300);
    const c3 = await page.textContent(sel);
    if (!c3.startsWith(`${k} / ${multi.frames.length}`)) problems.push(`${first.id}/${multi.id}: click did not stop on frame ${k}: ${c3}`);
    await page.locator(`#anim-${multi.id}`).screenshot({ path: path.join(outDir, `card-${label}-${first.id}-${multi.id}.png`) });
  }
  await browser.close();
  return { label, problems, seen };
}

(async () => {
  const [url, outDir] = process.argv.slice(2);
  fs.mkdirSync(outDir, { recursive: true });
  const results = [await run(url, outDir, { width: 1280, height: 900 }, 'desktop'),
                   await run(url, outDir, { width: 390, height: 844 }, 'mobile')];
  console.log(JSON.stringify(results, null, 1));
  process.exit(results.some(r => r.problems.length) ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
