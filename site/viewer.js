// Dot motion viewer: one player per animation (loop + frame stepping) and every frame shown on its own.
// Pixels are only ever scaled by whole numbers with smoothing off, so each dot stays a crisp square.
(() => {
  'use strict';
  const D = window.DOT_DATA;
  const [W, H] = D.canvas;
  const GROUND = D.groundY;
  const STAGE_RUN_DOTS = 110;          // stage width when the walk travels across it
  const MAX_SCALE = 10;
  const THUMB_SCALE = 3;
  const BACKGROUNDS = { dark: ['#202020', '#353535'], checker: null, light: ['#e9edf3', '#c9d0db'] };

  const $ = (sel, root = document) => root.querySelector(sel);
  const el = (tag, attrs = {}, ...kids) => {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (k === 'class') node.className = v; else if (k === 'text') node.textContent = v; else node.setAttribute(k, v);
    }
    kids.forEach(kid => node.append(kid));
    return node;
  };
  const loadImage = src => new Promise((resolve, reject) => {
    const im = new Image();
    im.onload = () => resolve(im);
    im.onerror = () => reject(new Error('image failed: ' + src));
    im.src = src;
  });

  function paintBackground(ctx, wDots, hDots, s, kind, groundRow) {
    ctx.imageSmoothingEnabled = false;
    if (kind === 'checker') {
      for (let y = 0; y < hDots; y += 4) {
        for (let x = 0; x < wDots; x += 4) {
          ctx.fillStyle = ((x + y) / 4) % 2 ? '#2a2a2e' : '#36363b';
          ctx.fillRect(x * s, y * s, 4 * s, 4 * s);
        }
      }
    } else {
      ctx.fillStyle = BACKGROUNDS[kind][0];
      ctx.fillRect(0, 0, wDots * s, hDots * s);
    }
    ctx.fillStyle = kind === 'light' ? BACKGROUNDS.light[1] : '#3d3d3d';
    ctx.fillRect(0, groundRow * s, wDots * s, s);              // ground line, one dot under the soles
  }

  // crop = [x, y, w, h] in frame dots; left = canvas dot column where the crop's left edge lands
  function drawFrame(ctx, sheet, k, crop, left, s, alpha = 1) {
    const [cx, cy, cw, ch] = crop;
    ctx.imageSmoothingEnabled = false;
    ctx.globalAlpha = alpha;
    ctx.drawImage(sheet, k * W + cx, cy, cw, ch, left * s, 0, cw * s, ch * s);
    ctx.globalAlpha = 1;
  }

  class Player {
    constructor(anim, sheet, host) {
      this.anim = anim;
      this.sheet = sheet;
      this.crop = anim.crop;
      this.groundRow = GROUND + 1 - anim.crop[1];
      this.k = 0;
      this.playing = true;
      this.speed = 1;
      this.bg = 'dark';
      this.onion = false;
      this.travel = false;                // walking across the stage is opt-in: in place shows the dots biggest
      this.x = 0;
      this.acc = 0;
      this.last = 0;
      this.build(host);
      this.fit();
      this.render();
    }

    build(host) {
      const a = this.anim;
      const total = a.frames.reduce((t, f) => t + f.ms, 0);
      this.stage = el('canvas', { class: 'px', 'aria-label': `${a.title} 재생 화면` });
      this.counter = el('span', { class: 'counter' });
      this.playBtn = el('button', { class: 'primary', type: 'button' });
      const prev = el('button', { type: 'button', text: '◀ 이전' });
      const next = el('button', { type: 'button', text: '다음 ▶' });
      const speed = el('select', { 'aria-label': '속도' });
      [[0.25, '속도 0.25배'], [0.5, '속도 0.5배'], [1, '속도 1배'], [2, '속도 2배']].forEach(([v, t]) => {
        const o = el('option', { value: String(v), text: t });
        if (v === 1) o.selected = true;
        speed.append(o);
      });
      this.zoom = el('select', { 'aria-label': '확대' });
      const bg = el('select', { 'aria-label': '배경' });
      [['dark', '어두운 배경'], ['checker', '체크 배경'], ['light', '밝은 배경']].forEach(([v, t]) =>
        bg.append(el('option', { value: v, text: t })));
      const onion = el('input', { type: 'checkbox' });
      const travel = el('input', { type: 'checkbox' });
      travel.checked = this.travel;

      this.playBtn.addEventListener('click', () => { this.playing = !this.playing; this.render(); });
      prev.addEventListener('click', () => this.step(-1));
      next.addEventListener('click', () => this.step(1));
      speed.addEventListener('change', () => { this.speed = Number(speed.value); });
      this.zoom.addEventListener('change', () => { this.scale = Number(this.zoom.value); this.render(); });
      bg.addEventListener('change', () => { this.bg = bg.value; this.render(); this.renderStrip(); });
      onion.addEventListener('change', () => { this.onion = onion.checked; this.render(); });
      travel.addEventListener('change', () => { this.travel = travel.checked; this.x = this.crop[2]; this.fit(); this.render(); });

      const toggles = el('div', { class: 'row' }, el('label', {}, onion, '앞 프레임 겹쳐 보기'));
      if (a.stageSpeed > 0) toggles.append(el('label', {}, travel, '앞으로 걸어가기'));
      const dl = el('div', { class: 'row dl' },
        el('a', { href: a.gif, download: '', text: 'GIF 받기' }),
        el('a', { href: a.sheetBig, download: '', text: '시트 PNG (6배)' }),
        el('a', { href: a.sheet, download: '', text: '시트 PNG (원본 점 크기)' }));

      this.strip = el('div', { class: 'strip' });
      this.thumbs = a.frames.map((f, k) => {
        const c = el('canvas', { class: 'px', width: String(this.crop[2] * THUMB_SCALE), height: String(this.crop[3] * THUMB_SCALE) });
        const meta = el('div', { class: 'meta' });
        meta.append(el('b', { text: `${k + 1}. ${f.name}` }), el('br'), document.createTextNode(`${f.ms}ms`));
        const cell = el('div', { class: 'frame', role: 'button', tabindex: '0', title: `${k + 1}번 프레임 보기` }, c, meta);
        const pick = () => { this.playing = false; this.k = k; this.render(); };
        cell.addEventListener('click', pick);
        cell.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(); } });
        this.strip.append(cell);
        return { c, cell };
      });

      host.append(el('section', { class: 'card', id: `anim-${a.id}` },
        el('h2', {}, document.createTextNode(a.title), el('small', { text: `${a.frames.length}프레임 · 한 바퀴 ${(total / 1000).toFixed(2)}초` })),
        el('p', { class: 'note', text: a.note }),
        el('div', { class: 'player' },
          el('div', { class: 'stage-wrap' }, this.stage),
          el('div', { class: 'controls' },
            el('div', { class: 'row' }, this.playBtn, prev, next, this.counter),
            el('div', { class: 'row' }, speed, this.zoom, bg),
            toggles, dl)),
        el('div', { class: 'strip-title', text: '프레임 한 장씩 (누르면 그 프레임에서 멈춰요)' }),
        this.strip));
      this.renderStrip();
    }

    stageDots() { return this.travel ? STAGE_RUN_DOTS : this.crop[2]; }

    fit() {
      const avail = Math.max(240, Math.min(window.innerWidth - 60, 1060) - (window.innerWidth > 760 ? 340 : 0));
      const best = Math.max(2, Math.min(MAX_SCALE, Math.floor(avail / this.stageDots())));
      const keep = this.scale && this.scale <= best ? this.scale : best;
      this.zoom.textContent = '';
      for (let s = 2; s <= best; s++) {
        const o = el('option', { value: String(s), text: `${s}배 확대` });
        if (s === keep) o.selected = true;
        this.zoom.append(o);
      }
      this.scale = keep;
    }

    step(dir) {
      this.playing = false;
      this.k = (this.k + dir + this.anim.frames.length) % this.anim.frames.length;
      this.render();
    }

    tick(now) {
      if (!this.last) this.last = now;
      const dt = now - this.last;
      this.last = now;
      if (!this.playing) return;
      this.acc += dt * this.speed;
      let changed = false;
      while (this.acc >= this.anim.frames[this.k].ms) {
        this.acc -= this.anim.frames[this.k].ms;
        this.k = (this.k + 1) % this.anim.frames.length;
        if (this.travel) this.x += this.anim.stageSpeed;
        changed = true;
      }
      if (changed) this.render();
    }

    render() {
      const s = this.scale;
      const wDots = this.stageDots();
      const hDots = this.crop[3];
      if (this.stage.width !== wDots * s || this.stage.height !== hDots * s) {
        this.stage.width = wDots * s;
        this.stage.height = hDots * s;
      }
      const ctx = this.stage.getContext('2d');
      paintBackground(ctx, wDots, hDots, s, this.bg, this.groundRow);
      const n = this.anim.frames.length;
      const span = STAGE_RUN_DOTS + this.crop[2];
      // travelling: the figure walks left to right and wraps; paused (or stepping frames): it stands mid-stage, uncut
      const left = !this.travel ? 0
        : this.playing ? Math.round(this.x) % span - this.crop[2]
        : Math.floor((STAGE_RUN_DOTS - this.crop[2]) / 2);
      if (this.onion) drawFrame(ctx, this.sheet, (this.k - 1 + n) % n, this.crop, left, s, 0.3);
      drawFrame(ctx, this.sheet, this.k, this.crop, left, s);
      const f = this.anim.frames[this.k];
      this.counter.textContent = `${this.k + 1} / ${n} · ${f.name}`;
      this.playBtn.textContent = this.playing ? '⏸ 멈춤' : '▶ 재생';
      this.thumbs.forEach(({ cell }, i) => cell.classList.toggle('on', i === this.k));
    }

    renderStrip() {
      this.thumbs.forEach(({ c }, k) => {
        const ctx = c.getContext('2d');
        paintBackground(ctx, this.crop[2], this.crop[3], THUMB_SCALE, this.bg, this.groundRow);
        drawFrame(ctx, this.sheet, k, this.crop, 0, THUMB_SCALE);
      });
    }
  }

  async function main() {
    $('#version').textContent = `버전 ${D.version}`;
    $('#next-up').textContent = D.nextUp.join(' · ') + ' — 이번 세 동작이 마음에 들면 같은 방식으로 이어서 찍을게요.';
    $('#post-img').src = D.base.post;
    $('#base-size').textContent = `${D.base.w}×${D.base.h} 점`;
    const base = await loadImage(D.base.src);
    const bc = $('#base-canvas');
    const bs = 6;
    bc.width = D.base.w * bs;
    bc.height = D.base.h * bs;
    const bctx = bc.getContext('2d');
    bctx.imageSmoothingEnabled = false;
    bctx.fillStyle = '#202020';
    bctx.fillRect(0, 0, bc.width, bc.height);
    bctx.drawImage(base, 0, 0, bc.width, bc.height);

    const host = $('#anims');
    const players = [];
    for (const anim of D.anims) {
      players.push(new Player(anim, await loadImage(anim.sheet), host));
    }
    const loop = now => { players.forEach(p => p.tick(now)); requestAnimationFrame(loop); };
    requestAnimationFrame(loop);
    let resizeTimer = 0;
    window.addEventListener('resize', () => {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(() => players.forEach(p => { p.fit(); p.render(); }), 150);
    });
  }

  main().catch(err => {
    document.body.append(el('p', { class: 'note', text: '불러오기 실패: ' + err.message }));
  });
})();
