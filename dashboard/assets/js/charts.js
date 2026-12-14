/* charts.js - small hand-written SVG chart library for the Olympic dashboard.
   No dependencies. Every chart draws from the numbers passed in, which come from
   data/dashboard_data.json (built from data/final/*.csv). */

const SVGNS = 'http://www.w3.org/2000/svg';
const SHOT = new URLSearchParams(location.search).has('shot');

const C = {
  gold: '#F6C445', silver: '#C6D2E4', bronze: '#CF8A57',
  teal: '#38D9BE', violet: '#8B7CF6', rose: '#F26B8A', blue: '#4A90E2',
  muted: '#7E8CA4', line: '#1B2537'
};

function svgEl(tag, attrs = {}) {
  const n = document.createElementNS(SVGNS, tag);
  for (const k in attrs) if (attrs[k] !== undefined && attrs[k] !== null) n.setAttribute(k, attrs[k]);
  return n;
}
function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
function makeSvg(host, w, h) {
  clear(host);
  const s = svgEl('svg', { class: 'chart', viewBox: `0 0 ${w} ${h}`, width: w, height: h, role: 'img' });
  host.appendChild(s);
  return s;
}
const nf = (v, d = 0) => (v === null || v === undefined || Number.isNaN(v)) ? '–'
  : Number(v).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const compact = v => {
  if (v === null || v === undefined) return '–';
  const a = Math.abs(v);
  if (a >= 1e12) return (v / 1e12).toFixed(1) + 'T';
  if (a >= 1e9) return (v / 1e9).toFixed(1) + 'B';
  if (a >= 1e6) return (v / 1e6).toFixed(1) + 'M';
  if (a >= 1e3) return (v / 1e3).toFixed(a >= 1e4 ? 0 : 1) + 'k';
  return String(v);
};
function niceTicks(maxV, count) {
  count = count || 4;
  const raw = maxV / count;
  const p = Math.pow(10, Math.floor(Math.log10(raw || 1)));
  const n = raw / p;
  const step = (n <= 1 ? 1 : n <= 1.5 ? 1.5 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 3 ? 3 : n <= 4 ? 4 : n <= 5 ? 5 : n <= 6 ? 6 : n <= 8 ? 8 : 10) * p;
  const ticks = Math.max(2, Math.ceil(maxV / step));
  return { step, max: step * ticks, ticks };
}
function niceMax(v) {
  if (v <= 0) return 1;
  const p = Math.pow(10, Math.floor(Math.log10(v)));
  const n = v / p;
  const step = n <= 1 ? 1 : n <= 1.2 ? 1.2 : n <= 1.5 ? 1.5 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 3 ? 3 : n <= 4 ? 4 : n <= 5 ? 5 : n <= 6 ? 6 : n <= 8 ? 8 : 10;
  return step * p;
}


/* charts are often built before they are attached to the page, so wait for a real width */
function whenSized(host, fn, tries) {
  tries = tries || 0;
  if (host.clientWidth > 0 || tries > 240) return fn();
  requestAnimationFrame(() => whenSized(host, fn, tries + 1));
}

/* ---------- tooltip ---------- */
let tipEl;
function tip() {
  if (!tipEl) { tipEl = document.createElement('div'); tipEl.className = 'tip'; document.body.appendChild(tipEl); }
  return tipEl;
}
function showTip(html, ev) {
  const t = tip(); t.innerHTML = html; t.classList.add('is-on');
  const pad = 14, r = t.getBoundingClientRect();
  let x = ev.clientX + pad, y = ev.clientY + pad;
  if (x + r.width > innerWidth - 8) x = ev.clientX - r.width - pad;
  if (y + r.height > innerHeight - 8) y = ev.clientY - r.height - pad;
  t.style.left = x + 'px'; t.style.top = y + 'px';
}
function hideTip() { if (tipEl) tipEl.classList.remove('is-on'); }

/* ---------- horizontal bars ---------- */
function hbar(host, o) {
  if (!host.clientWidth) { whenSized(host, () => hbar(host, o)); return; }
  const rows = o.rows || [];
  const w = host.clientWidth || o.width || 520;
  const rowH = o.rowH || 22, gap = o.gap || 9;
  const padL = o.padL || 118, padR = o.padR || 64, padT = o.padT || 4;
  const h = padT + rows.length * (rowH + gap) - gap + (o.padB || 6);
  const s = makeSvg(host, w, h);
  const max = o.max || niceMax(Math.max(...rows.map(r => r.value), 1));
  const trackW = w - padL - padR;
  rows.forEach((r, i) => {
    const y = padT + i * (rowH + gap);
    const bw = Math.max(2, (r.value / max) * trackW);
    const g = svgEl('g', {});
    // label
    const lab = svgEl('text', { x: padL - 10, y: y + rowH / 2 + 3.5, 'text-anchor': 'end', class: 'axis-label', fill: r.dim ? '#5C6880' : '#AEBACE' });
    lab.textContent = r.label.length > 20 ? r.label.slice(0, 19) + '…' : r.label;
    // track
    g.appendChild(svgEl('rect', { x: padL, y, width: trackW, height: rowH, rx: 4, fill: 'rgba(255,255,255,.028)' }));
    const bar = svgEl('rect', {
      x: padL, y, width: bw, height: rowH, rx: 4, class: 'bar',
      fill: r.color || o.color || C.gold, opacity: r.dim ? .45 : .92,
      style: SHOT ? '' : `transform:scaleX(0);transition-delay:${i * 45}ms`
    });
    // value label
    const v = svgEl('text', { x: padL + bw + 9, y: y + rowH / 2 + 3.5, class: 'val-label', fill: r.dim ? '#6C788E' : '#DCE4F2' });
    v.textContent = o.fmt ? o.fmt(r.value, r) : nf(r.value);
    const hit = svgEl('rect', { x: 0, y: y - gap / 2, width: w, height: rowH + gap, fill: 'transparent' });
    if (r.tip) {
      hit.addEventListener('mousemove', ev => showTip(r.tip, ev));
      hit.addEventListener('mouseleave', hideTip);
    }
    g.appendChild(lab); g.appendChild(bar); g.appendChild(v); g.appendChild(hit); s.appendChild(g);
    if (!SHOT) requestAnimationFrame(() => { bar.style.transform = 'none'; });
    else bar.style.transform = 'none';
  });
  return s;
}

/* ---------- vertical stacked columns ---------- */
function stackedCol(host, o) {
  if (!host.clientWidth) { whenSized(host, () => stackedCol(host, o)); return; }
  const rows = o.rows || [];
  const w = host.clientWidth || o.width || 600;
  const h = o.height || 240;
  const padL = o.padL || 34, padR = 8, padT = 10, padB = o.padB || 24;
  const s = makeSvg(host, w, h);
  const iw = w - padL - padR, ih = h - padT - padB;
  const keys = o.keys || [];
  const totals = rows.map(r => keys.reduce((a, k) => a + (r.parts[k] || 0), 0));
  const nt = niceTicks(o.max || Math.max(...totals, 1), 4);
  const max = o.max || nt.max;
  const ticks = o.max ? 4 : nt.ticks;
  for (let i = 0; i <= ticks; i++) {
    const v = o.max ? (max / ticks) * i : nt.step * i, y = padT + ih - (v / max) * ih;
    s.appendChild(svgEl('line', { x1: padL, x2: w - padR, y1: y, y2: y, class: 'grid-line' }));
    const t = svgEl('text', { x: padL - 7, y: y + 3.5, 'text-anchor': 'end', class: 'axis-label' });
    t.textContent = compact(Math.round(v)); s.appendChild(t);
  }
  const bw = Math.min(o.barW || 15, (iw / rows.length) * .74);
  const step = iw / rows.length;
  const every = o.tickEvery || Math.ceil(rows.length / 12);
  rows.forEach((r, i) => {
    const cx = padL + step * (i + .5);
    let y = padT + ih;
    const g = svgEl('g', {});
    keys.forEach((k, ki) => {
      const v = r.parts[k] || 0;
      if (!v) return;
      const bh = (v / max) * ih;
      y -= bh;
      const rect = svgEl('rect', {
        x: cx - bw / 2, y, width: bw, height: bh, rx: 1.5, fill: (o.colors || {})[k] || C.gold,
        class: 'bar bar--v', opacity: .92,
        style: SHOT ? '' : `transform:scaleY(0);transform-origin:center bottom;transition-delay:${i * 18 + ki * 30}ms`
      });
      g.appendChild(rect);
      if (!SHOT) requestAnimationFrame(() => { rect.style.transform = 'none'; });
      else rect.style.transform = 'none';
    });
    if (i % every === 0 || i === rows.length - 1) {
      const t = svgEl('text', { x: cx, y: h - 7, 'text-anchor': 'middle', class: 'axis-label' });
      t.textContent = r.label; g.appendChild(t);
    }
    const hit = svgEl('rect', { x: cx - step / 2, y: padT, width: step, height: ih, fill: 'transparent' });
    if (r.tip) { hit.addEventListener('mousemove', ev => showTip(r.tip, ev)); hit.addEventListener('mouseleave', hideTip); }
    g.appendChild(hit); s.appendChild(g);
  });
  s.appendChild(svgEl('line', { x1: padL, x2: w - padR, y1: padT + ih, y2: padT + ih, class: 'axis-line' }));
  return s;
}

/* ---------- multi line ---------- */
function multiLine(host, o) {
  if (!host.clientWidth) { whenSized(host, () => multiLine(host, o)); return; }
  const x = o.x || [], series = o.series || [];
  const w = host.clientWidth || o.width || 600, h = o.height || 240;
  const padL = o.padL || 38, padR = o.padR || 10, padT = 12, padB = o.padB || 24;
  const s = makeSvg(host, w, h);
  const iw = w - padL - padR, ih = h - padT - padB;
  const allVals = series.flatMap(sr => sr.values);
  const nt = niceTicks(o.max || Math.max(...allVals, 1), 4);
  const max = o.max || nt.max;
  const ticks = o.max ? 4 : nt.ticks;
  for (let i = 0; i <= ticks; i++) {
    const v = o.max ? (max / ticks) * i : nt.step * i, y = padT + ih - (v / max) * ih;
    s.appendChild(svgEl('line', { x1: padL, x2: w - padR, y1: y, y2: y, class: 'grid-line' }));
    const t = svgEl('text', { x: padL - 7, y: y + 3.5, 'text-anchor': 'end', class: 'axis-label' });
    t.textContent = o.yFmt ? o.yFmt(v) : compact(Math.round(v)); s.appendChild(t);
  }
  const step = x.length > 1 ? iw / (x.length - 1) : iw;
  const px = i => padL + step * i;
  const py = v => padT + ih - (v / max) * ih;
  const every = o.tickEvery || Math.ceil(x.length / 10);
  x.forEach((lab, i) => {
    if (i % every === 0 || i === x.length - 1) {
      const t = svgEl('text', { x: px(i), y: h - 7, 'text-anchor': 'middle', class: 'axis-label' });
      t.textContent = lab; s.appendChild(t);
    }
  });
  series.forEach((sr, si) => {
    const d = sr.values.map((v, i) => `${i ? 'L' : 'M'}${px(i).toFixed(1)},${py(v).toFixed(1)}`).join(' ');
    s.appendChild(svgEl('path', { d, class: 'ln-glow', stroke: sr.color }));
    const p = svgEl('path', {
      d, class: 'ln', stroke: sr.color,
      style: SHOT ? '' : `stroke-dasharray:2000;stroke-dashoffset:2000;transition:stroke-dashoffset 1.1s cubic-bezier(.3,.8,.3,1) ${si * 120}ms`
    });
    s.appendChild(p);
    if (!SHOT) requestAnimationFrame(() => { p.style.strokeDashoffset = '0'; });
    else p.style.strokeDashoffset = '0';
    if (o.dots !== false) {
      sr.values.forEach((v, i) => {
        if (!v) return;
        const c = svgEl('circle', { cx: px(i), cy: py(v), r: 2.6, fill: '#0B111B', stroke: sr.color, 'stroke-width': 1.6, class: 'dot' });
        c.addEventListener('mousemove', ev => showTip(`<b>${sr.name}</b><i>${x[i]}</i><br>${nf(v)} ${o.unit || ''}`, ev));
        c.addEventListener('mouseleave', hideTip);
        s.appendChild(c);
      });
    }
  });
  s.appendChild(svgEl('line', { x1: padL, x2: w - padR, y1: padT + ih, y2: padT + ih, class: 'axis-line' }));
  return s;
}

/* ---------- area line (single or dual axis) ---------- */
function areaLine(host, o) {
  if (!host.clientWidth) { whenSized(host, () => areaLine(host, o)); return; }
  const x = o.x || [], series = o.series || [];
  const w = host.clientWidth || o.width || 600, h = o.height || 200;
  const padL = o.padL || 44, padR = o.padR || 44, padT = 12, padB = o.padB || 24;
  const s = makeSvg(host, w, h);
  const iw = w - padL - padR, ih = h - padT - padB;
  const axes = { left: [], right: [] };
  series.forEach(sr => axes[sr.axis || 'left'].push(...sr.values));
  const nl = niceTicks(Math.max(...(axes.left.length ? axes.left : [1]), 1), 4);
  const nr = niceTicks(Math.max(...(axes.right.length ? axes.right : [1]), 1), 4);
  const maxes = { left: nl.max, right: nr.max };
  const ticks = Math.max(nl.ticks, nr.ticks);
  for (let i = 0; i <= ticks; i++) {
    const y = padT + ih - (ih / ticks) * i;
    s.appendChild(svgEl('line', { x1: padL, x2: w - padR, y1: y, y2: y, class: 'grid-line' }));
    const tl = svgEl('text', { x: padL - 7, y: y + 3.5, 'text-anchor': 'end', class: 'axis-label' });
    tl.textContent = compact((maxes.left / ticks) * i); s.appendChild(tl);
    if (axes.right.length) {
      const tr = svgEl('text', { x: w - padR + 7, y: y + 3.5, class: 'axis-label' });
      tr.textContent = compact((maxes.right / ticks) * i); s.appendChild(tr);
    }
  }
  const step = x.length > 1 ? iw / (x.length - 1) : iw;
  const px = i => padL + step * i;
  const py = (v, axis) => padT + ih - (v / maxes[axis || 'left']) * ih;
  const every = o.tickEvery || Math.ceil(x.length / 10);
  x.forEach((lab, i) => {
    if (i % every === 0 || i === x.length - 1) {
      const t = svgEl('text', { x: px(i), y: h - 7, 'text-anchor': 'middle', class: 'axis-label' });
      t.textContent = lab; s.appendChild(t);
    }
  });
  const defs = svgEl('defs', {});
  series.forEach((sr, si) => {
    const gid = 'grad' + si + Math.random().toString(36).slice(2, 6);
    const lg = svgEl('linearGradient', { id: gid, x1: 0, y1: 0, x2: 0, y2: 1 });
    lg.appendChild(svgEl('stop', { offset: '0%', 'stop-color': sr.color, 'stop-opacity': .30 }));
    lg.appendChild(svgEl('stop', { offset: '100%', 'stop-color': sr.color, 'stop-opacity': 0 }));
    defs.appendChild(lg);
    const pts = sr.values.map((v, i) => ({ i, v })).filter(p => p.v !== null && p.v !== undefined);
    if (!pts.length) return;
    const d = pts.map((p, k) => `${k ? 'L' : 'M'}${px(p.i).toFixed(1)},${py(p.v, sr.axis).toFixed(1)}`).join(' ');
    if (sr.fill) {
      const dArea = d + ` L${px(pts[pts.length - 1].i).toFixed(1)},${padT + ih} L${px(pts[0].i).toFixed(1)},${padT + ih} Z`;
      s.appendChild(svgEl('path', { d: dArea, fill: `url(#${gid})`, stroke: 'none' }));
    }
    const p = svgEl('path', {
      d, class: 'ln', stroke: sr.color, 'stroke-dasharray': sr.dash ? '5 4' : null,
      style: SHOT || sr.dash ? '' : `stroke-dasharray:2000;stroke-dashoffset:2000;transition:stroke-dashoffset 1.2s cubic-bezier(.3,.8,.3,1) ${si * 140}ms`
    });
    s.appendChild(p);
    if (!SHOT && !sr.dash) requestAnimationFrame(() => { p.style.strokeDashoffset = '0'; });
    sr.values.forEach((v, i) => {
      if (v === null || v === undefined || !v) return;
      const c = svgEl('circle', { cx: px(i), cy: py(v, sr.axis), r: 2.4, fill: '#0B111B', stroke: sr.color, 'stroke-width': 1.5, class: 'dot' });
      c.addEventListener('mousemove', ev => showTip(`<b>${sr.name}</b><i>${x[i]}</i><br>${o.fmt ? o.fmt(v) : nf(v)}`, ev));
      c.addEventListener('mouseleave', hideTip);
      s.appendChild(c);
    });
  });
  s.appendChild(defs);
  s.appendChild(svgEl('line', { x1: padL, x2: w - padR, y1: padT + ih, y2: padT + ih, class: 'axis-line' }));
  return s;
}

/* ---------- log-log scatter ---------- */
function scatterLog(host, o) {
  if (!host.clientWidth) { whenSized(host, () => scatterLog(host, o)); return; }
  const pts = o.points || [];
  const w = host.clientWidth || o.width || 600, h = o.height || 300;
  const padL = 46, padR = 16, padT = 14, padB = 46;
  const s = makeSvg(host, w, h);
  const iw = w - padL - padR, ih = h - padT - padB;
  const xs = pts.map(p => p.x).filter(v => v > 0), ys = pts.map(p => p.y).filter(v => v > 0);
  const x0 = Math.floor(Math.log10(Math.min(...xs))), x1 = Math.ceil(Math.log10(Math.max(...xs)));
  const y0 = 0, y1 = Math.ceil(Math.log10(Math.max(...ys)));
  const lx = v => padL + ((Math.log10(v) - x0) / (x1 - x0)) * iw;
  const ly = v => padT + ih - ((Math.log10(v) - y0) / (y1 - y0)) * ih;
  for (let e = x0; e <= x1; e++) {
    const gx = lx(Math.pow(10, e));
    s.appendChild(svgEl('line', { x1: gx, x2: gx, y1: padT, y2: padT + ih, class: 'grid-line' }));
    const t = svgEl('text', { x: gx, y: h - 16, 'text-anchor': 'middle', class: 'axis-label' });
    t.textContent = e >= 12 ? '10^' + e : compact(Math.pow(10, e)); s.appendChild(t);
  }
  for (let e = y0; e <= y1; e++) {
    const gy = ly(Math.pow(10, e));
    s.appendChild(svgEl('line', { x1: padL, x2: w - padR, y1: gy, y2: gy, class: 'grid-line' }));
    const t = svgEl('text', { x: padL - 8, y: gy + 3.5, 'text-anchor': 'end', class: 'axis-label' });
    t.textContent = Math.pow(10, e).toLocaleString('en-US'); s.appendChild(t);
  }
  const rFor = p => 3 + Math.min(9, Math.sqrt(p.pop || p.y) / 9);
  pts.forEach((p, i) => {
    if (!(p.x > 0) || !(p.y > 0)) return;
    const c = svgEl('circle', {
      cx: lx(p.x), cy: ly(p.y), r: rFor(p), fill: o.color || C.teal, 'fill-opacity': .55,
      stroke: o.stroke || 'rgba(56,217,190,.9)', 'stroke-width': 1, class: 'dot',
      style: SHOT ? '' : `opacity:0;transition:opacity .4s ${i * 8}ms`
    });
    c.addEventListener('mousemove', ev => showTip(`<b>${p.label}</b><i>${o.year || ''}</i><br>GDP ${compact(p.x)} USD<br>${nf(p.y)} medals`, ev));
    c.addEventListener('mouseleave', hideTip);
    s.appendChild(c);
    if (!SHOT) requestAnimationFrame(() => { c.style.opacity = '1'; });
    else c.style.opacity = '1';
  });
  const xl = svgEl('text', { x: padL + iw / 2, y: h - 2, 'text-anchor': 'middle', class: 'axis-label' });
  xl.textContent = o.xLabel || ''; s.appendChild(xl);
  s.appendChild(svgEl('line', { x1: padL, x2: w - padR, y1: padT + ih, y2: padT + ih, class: 'axis-line' }));
  return s;
}

/* ---------- sparkline ---------- */
function spark(host, values, color = C.gold, w = 74, h = 22) {
  const s = makeSvg(host, w, h);
  const max = Math.max(...values, 1), min = Math.min(...values, 0);
  const step = values.length > 1 ? w / (values.length - 1) : w;
  const y = v => h - 2 - ((v - min) / (max - min || 1)) * (h - 4);
  const d = values.map((v, i) => `${i ? 'L' : 'M'}${(i * step).toFixed(1)},${y(v).toFixed(1)}`).join(' ');
  s.appendChild(svgEl('path', { d, fill: 'none', stroke: color, 'stroke-width': 1.6, 'stroke-linecap': 'round', opacity: .85 }));
  const last = values[values.length - 1];
  s.appendChild(svgEl('circle', { cx: (values.length - 1) * step, cy: y(last), r: 2.2, fill: color }));
  return s;
}

/* ---------- donut-free share bar (stacked 100%) ---------- */
function shareBar(host, o) {
  if (!host.clientWidth) { whenSized(host, () => shareBar(host, o)); return; }
  const w = host.clientWidth || o.width || 400, h = o.height || 14;
  const s = makeSvg(host, w, h);
  const total = o.parts.reduce((a, p) => a + p.value, 0) || 1;
  let x = 0;
  o.parts.forEach((p, i) => {
    const bw = (p.value / total) * w;
    s.appendChild(svgEl('rect', { x, y: 0, width: Math.max(0, bw - 2), height: h, rx: 3, fill: p.color, opacity: .9 }));
    x += bw;
  });
  return s;
}

/* ---------- animated counter ---------- */
function countUp(node, target, opts = {}) {
  const dur = opts.dur || 1100, dec = opts.dec || 0;
  if (SHOT) { node.textContent = nf(target, dec); return; }
  const t0 = performance.now();
  const step = now => {
    const p = Math.min(1, (now - t0) / dur);
    const e = 1 - Math.pow(1 - p, 3);
    node.textContent = nf(target * e, dec);
    if (p < 1) requestAnimationFrame(step);
    else node.textContent = nf(target, dec);
  };
  requestAnimationFrame(step);
}
