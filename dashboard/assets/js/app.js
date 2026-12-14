/* app.js - shell, routing and animation for the Olympic dashboard. */

const RAIL_ICONS = {
  overview: '<path d="M3 17.5V9.2l7-4.2 7 4.2v8.3" /><path d="M3 17.5h14" /><path d="M7.5 17.5v-5h5v5" />',
  nations: '<circle cx="10" cy="10" r="6.4" /><path d="M3.6 10h12.8M10 3.6c1.9 1.8 2.9 4 2.9 6.4s-1 4.6-2.9 6.4c-1.9-1.8-2.9-4-2.9-6.4S8.1 5.4 10 3.6z" />',
  efficiency: '<path d="M3.5 16.5h13" /><path d="M3.5 16.5V4.5" /><path d="M6 13l3-4 2.6 2.2L16 5.5" /><circle cx="6" cy="13" r="1.1" /><circle cx="16" cy="5.5" r="1.1" />',
  egypt: '<path d="M4 16.5V8l6-3.5L16 8v8.5" /><path d="M4 16.5h12" /><path d="M10 4.5V16" /><path d="M7 10.5h6" />',
  hosts: '<path d="M10 3.5l1.9 4 4.4.6-3.2 3.1.8 4.4L10 13.6 6.1 15.6l.8-4.4L3.7 8.1l4.4-.6z" />',
  quality: '<path d="M10 3.2l6 2.3v5c0 3.4-2.4 5.7-6 6.6-3.6-.9-6-3.2-6-6.6v-5z" /><path d="M7.4 10.1l1.9 1.9 3.4-3.6" />'
};

const state = { page: 'overview' };

function railSvg(id) {
  return `<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">${RAIL_ICONS[id]}</svg>`;
}

function buildShell() {
  document.getElementById('railNav').innerHTML = PAGES.map(p => `
    <button class="rail__btn" data-page="${p.id}" aria-label="${p.name}">
      <span style="display:grid;place-items:center;width:20px;height:20px">${railSvg(p.id)}</span>
      <span class="rail__label">${p.num} · ${p.name}</span>
    </button>`).join('');
  document.querySelectorAll('[data-page]').forEach(b => b.addEventListener('click', () => go(b.dataset.page)));
  document.getElementById('railMark').innerHTML = `<svg viewBox="0 0 40 40" fill="none">
    <circle cx="13" cy="15" r="7.4" stroke="#F6C445" stroke-width="2"/>
    <circle cx="25" cy="15" r="7.4" stroke="#38D9BE" stroke-width="2"/>
    <circle cx="19" cy="24" r="7.4" stroke="#8B7CF6" stroke-width="2"/>
    <circle cx="7.4" cy="24" r="7.4" stroke="#CF8A57" stroke-width="1.4" opacity=".7"/>
    <circle cx="30.6" cy="24" r="7.4" stroke="#C6D2E4" stroke-width="1.4" opacity=".7"/>
  </svg>`;
}

function go(id, push = true) {
  if (!PAGES.find(p => p.id === id)) id = 'overview';
  state.page = id;
  if (push && location.hash !== '#' + id) history.replaceState(null, '', '#' + id);
  document.querySelectorAll('.rail__btn').forEach(b => b.classList.toggle('is-active', b.dataset.page === id));
  const p = PAGES.find(x => x.id === id);
  const head = document.getElementById('pageHead');
  head.innerHTML = `
    <div>
      <div class="eyebrow"><s></s>Page ${p.num} of 06 · ${p.name}</div>
      <h1>${p.title.replace(/([^,]+)$/, '<em>$1</em>')}</h1>
      <p class="sub">${p.question}</p>
    </div>
    <div class="head__aside" id="pageAside"></div>`;
  const body = document.getElementById('pageBody');
  body.innerHTML = '';
  body.className = 'page';
  body.appendChild(p.render());
  observeReveals();
  document.getElementById('footLeft').innerHTML =
    `<code>data/final/medals_by_games_team.csv</code> · ${nf(M.rows)} rows · ${M.games} Games · 1896–2024`;
  const i = PAGES.findIndex(x => x.id === id);
  document.getElementById('pager').innerHTML =
    `<button data-go="${PAGES[(i + 5) % 6].id}">← ${PAGES[(i + 5) % 6].name}</button>
     <button data-go="${PAGES[(i + 1) % 6].id}">${PAGES[(i + 1) % 6].name} →</button>`;
  document.querySelectorAll('[data-go]').forEach(b => b.addEventListener('click', () => go(b.dataset.go)));
  window.scrollTo({ top: 0, behavior: SHOT ? 'auto' : 'smooth' });
}

function observeReveals() {
  const items = document.querySelectorAll('.reveal');
  if (SHOT || !('IntersectionObserver' in window)) { items.forEach(i => i.classList.add('is-in')); return; }
  const io = new IntersectionObserver((entries) => {
    entries.forEach(e => { if (e.isIntersecting) { e.target.classList.add('is-in'); io.unobserve(e.target); } });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.05 });
  items.forEach(i => io.observe(i));
  /* safety net: nothing may stay invisible if the observer never fires */
  setTimeout(() => items.forEach(i => i.classList.add('is-in')), 900);
}

function init() {
  if (SHOT) document.body.classList.add('shot');
  buildShell();
  const params = new URLSearchParams(location.search);
  const wanted = params.get('page') || location.hash.replace('#', '') || 'overview';
  go(wanted, false);
  document.addEventListener('keydown', e => {
    const i = PAGES.findIndex(p => p.id === state.page);
    if (e.key === 'ArrowRight') go(PAGES[(i + 1) % 6].id);
    if (e.key === 'ArrowLeft') go(PAGES[(i + 5) % 6].id);
  });
  let t;
  addEventListener('resize', () => { clearTimeout(t); t = setTimeout(() => go(state.page, false), 180); });
  addEventListener('hashchange', () => go(location.hash.replace('#', ''), false));
}

document.addEventListener('DOMContentLoaded', init);
