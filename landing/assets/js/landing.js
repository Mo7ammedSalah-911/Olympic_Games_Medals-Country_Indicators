/* landing.js - hero animation, dust canvas, counters and page cards. Data comes from
   ../dashboard/data/dashboard_data.js, the same file the dashboard reads. */

const LD = window.OLYMPIC_DATA;
const SHOT = new URLSearchParams(location.search).has('shot');
if (SHOT) document.body.classList.add('shot');
const nf = v => Number(v).toLocaleString('en-US');

/* ---------- drifting medal dust ---------- */
(function dust() {
  const cv = document.getElementById('dust');
  const ctx = cv.getContext('2d');
  let w, h, pts;
  const COLORS = ['246,196,69', '198,210,228', '207,138,87', '56,217,190'];
  function resize() {
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    w = cv.width = innerWidth * dpr; h = cv.height = innerHeight * dpr;
    cv.style.width = innerWidth + 'px'; cv.style.height = innerHeight + 'px';
    const n = Math.min(70, Math.round(innerWidth / 22));
    pts = Array.from({ length: n }, () => ({
      x: Math.random() * w, y: Math.random() * h,
      r: (Math.random() * 1.8 + .6) * dpr,
      vy: (Math.random() * .16 + .04) * dpr,
      vx: (Math.random() - .5) * .07 * dpr,
      a: Math.random() * .5 + .12,
      c: COLORS[Math.floor(Math.random() * COLORS.length)]
    }));
  }
  function frame() {
    ctx.clearRect(0, 0, w, h);
    for (const p of pts) {
      p.y -= p.vy; p.x += p.vx;
      if (p.y < -6) { p.y = h + 6; p.x = Math.random() * w; }
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(${p.c},${p.a})`;
      ctx.fill();
    }
    if (!SHOT) requestAnimationFrame(frame);
  }
  resize(); addEventListener('resize', resize);
  frame();
})();

/* ---------- hero stats ---------- */
(function hero() {
  const el = document.getElementById('heroStats');
  const items = [
    { v: LD.meta.games, l: 'Summer Games' },
    { v: LD.meta.medals, l: 'medals' },
    { v: LD.meta.teams, l: 'teams' },
    { v: LD.egypt.kpis.total, l: 'Egypt medals' }
  ];
  el.innerHTML = items.map(i => `<div class="hstat"><b data-count="${i.v}">0</b><span>${i.l}</span></div>`).join('');
})();

/* ---------- counters ---------- */
function countUp(node, target, dur) {
  dur = dur || 1400;
  if (SHOT) { node.textContent = nf(target); return; }
  const t0 = performance.now();
  const step = now => {
    const p = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - p, 3);
    node.textContent = nf(Math.round(target * e));
    if (p < 1) requestAnimationFrame(step); else node.textContent = nf(target);
  };
  requestAnimationFrame(step);
}

/* ---------- band ---------- */
(function band() {
  const el = document.getElementById('bandStats');
  const q = LD.quality;
  const items = [
    { v: LD.meta.rows, l: 'rows in the final table' },
    { v: LD.meta.countries, l: 'countries mapped' },
    { v: LD.meta.eff_years.length, l: 'Games with indicators' },
    { v: q.checks.filter(c => c.pass).length + '/' + q.checks.length, l: 'validation checks' },
    { v: LD.meta.unmapped_rows, l: 'rows with no current country' }
  ];
  el.innerHTML = items.map(i => `<div class="bstat"><b data-count="${i.v}">0</b><span>${i.l}</span></div>`).join('');
})();

/* ---------- page cards ---------- */
(function cards() {
  const host = document.getElementById('pageCards');
  const series = {
    overview: LD.overview.by_games.map(g => g.total),
    nations: LD.overview.nations.map(n => n.total),
    efficiency: (LD.efficiency.per_million['2024'] || []).map(r => r.value),
    egypt: LD.egypt.series.map(r => r.total),
    hosts: LD.hosts.games.map(g => g.host_medals),
    quality: LD.quality.coverage.map(c => c.pct)
  };
  const meta = [
    { id: 'overview', num: '01', name: 'Overview', title: 'Every medal, every Games', text: 'The whole record in one frame: 30 Games, the medal mix, the regional split and the last eight hosts.' },
    { id: 'nations', num: '02', name: 'Nations', title: 'Who wins, and for how long', text: 'All-time leaderboard, the runs of the top six, and what a team\'s gold share says about how it wins.' },
    { id: 'efficiency', num: '03', name: 'Efficiency', title: 'Medals per person, per dollar', text: 'The pack\'s log-scale medals-against-GDP chart, plus the two per-capita rankings and what they hide.' },
    { id: 'egypt', num: '04', name: 'Egypt', title: 'Egypt, Games by Games', text: 'A century of Egyptian medals, the population and GDP behind them, and Africa in Paris 2024.' },
    { id: 'hosts', num: '05', name: 'Hosts', title: 'The advantage of hosting', text: 'What hosts win, how far above their usual haul, and the Games where the host took over the table.' },
    { id: 'quality', num: '06', name: 'Data quality', title: 'What the data can and cannot say', text: 'Coverage by Games, missing values by column, the 21 historical teams, and ten checks re-run on the final data.' }
  ];
  host.innerHTML = meta.map((m, i) => {
    const vals = series[m.id] || [];
    const max = Math.max(...vals, 1);
    const bars = vals.slice(-18).map((v, k) => `<i style="height:${Math.max(6, (v / max) * 100)}%;animation-delay:${(i * 60) + k * 22}ms"></i>`).join('');
    return `<a class="pcard reveal" style="--d:${i * 70}ms" href="../dashboard/index.html#${m.id}">
      <span class="pcard__go">open →</span>
      <div class="pcard__top"><span class="pcard__num">${m.num}</span><span class="pcard__name">${m.name}</span></div>
      <h3>${m.title}</h3>
      <p>${m.text}</p>
      <div class="pcard__viz">${bars}</div>
    </a>`;
  }).join('');
})();

/* ---------- reveal, nav, counters on view ---------- */
(function motion() {
  const items = document.querySelectorAll('.reveal');
  if (SHOT || !('IntersectionObserver' in window)) { items.forEach(i => i.classList.add('is-in')); }
  else {
    const io = new IntersectionObserver(es => es.forEach(e => {
      if (e.isIntersecting) { e.target.classList.add('is-in'); io.unobserve(e.target); }
    }), { rootMargin: '0px 0px -6% 0px', threshold: .06 });
    items.forEach(i => io.observe(i));
    setTimeout(() => items.forEach(i => i.classList.add('is-in')), 1200);
  }
  const counters = document.querySelectorAll('[data-count]');
  const run = node => {
    const raw = node.dataset.count;
    if (raw.includes('/')) { node.textContent = raw; return; }
    countUp(node, Number(raw));
  };
  if (SHOT) counters.forEach(run);
  else {
    const cio = new IntersectionObserver(es => es.forEach(e => {
      if (e.isIntersecting) { run(e.target); cio.unobserve(e.target); }
    }), { threshold: .5 });
    counters.forEach(c => cio.observe(c));
    setTimeout(() => counters.forEach(c => { if (c.textContent === '0') run(c); }), 1600);
  }
  const nav = document.getElementById('nav');
  const onScroll = () => nav.classList.toggle('is-stuck', scrollY > 24);
  onScroll(); addEventListener('scroll', onScroll, { passive: true });
})();
