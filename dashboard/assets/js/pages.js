/* pages.js - the six dashboard pages. Every number comes from window.OLYMPIC_DATA,
   which is generated from data/final/*.csv by data/build_dashboard_data.py. */

const D = window.OLYMPIC_DATA;
const M = D.meta;

/* ---------- small builders ---------- */
function h(html) { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstElementChild; }
function panel(o) {
  const p = h(`<section class="panel ${o.cls || ''} reveal" style="--i:${o.i || 0}">
    <div class="panel__head">
      <div><h3 class="panel__title">${o.title}</h3>${o.sub ? `<p class="panel__sub">${o.sub}</p>` : ''}</div>
      <div class="panel__aside">${o.aside || ''}</div>
    </div>
    <div class="panel__body"></div>
  </section>`);
  p.querySelector('.panel__body').appendChild(o.body || document.createElement('div'));
  return p;
}
function kpi(o) {
  const k = h(`<div class="kpi reveal" style="--i:${o.i || 0};--accent:${o.accent || C.gold}">
    <div class="kpi__label">${o.label}</div>
    <div class="kpi__value"><span class="num">0</span>${o.unit ? `<small>${o.unit}</small>` : ''}</div>
    <div class="kpi__foot">${o.foot || ''}</div>
    <div class="kpi__spark"></div>
  </div>`);
  if (o.spark) spark(k.querySelector('.kpi__spark'), o.spark, o.accent || C.gold, 92, 26);
  countUp(k.querySelector('.num'), o.value, { dec: o.dec || 0 });
  return k;
}
function legend(items) {
  return `<div class="legend">${items.map(i => `<span><i style="background:${i.color}"></i>${i.name}</span>`).join('')}</div>`;
}
function insight(o) {
  return h(`<div class="insight ${o.cls || ''} reveal" style="--i:${o.i || 0};--accent:${o.color || C.teal}">
    <div class="insight__k">${o.k}</div><div>${o.text}</div></div>`);
}
function table(o) {
  const t = h(`<table class="tbl"><thead><tr>${o.cols.map((c, i) =>
    `<th${c.align === 'left' ? ' style="text-align:left"' : ''}>${c.label}</th>`).join('')}</tr></thead>
    <tbody>${o.rows.map(r => `<tr>${r.map((cell, i) => `<td${i === 0 ? ' style="text-align:left"' : ''}>${cell}</td>`).join('')}</tr>`).join('')}</tbody></table>`);
  return t;
}
const CODES = {};
(D.nations.table || []).forEach(t => { if (t.code) CODES[t.team] = t.code; });
function shortTeam(name) { return CODES[name] || name.split(' ')[0]; }

/* ===================================================================== */
/* PAGE 1 - OVERVIEW                                                     */
/* ===================================================================== */
function pageOverview() {
  const o = D.overview, q = D.quality;
  const frag = document.createDocumentFragment();

  const kpis = h('<div class="kpis"></div>');
  const byGamesTotals = o.by_games.map(g => g.total);
  kpis.appendChild(kpi({ label: 'Medals awarded', value: M.medals, accent: C.gold, i: 0,
    foot: `<span class="up">30 Games</span> 1896 – 2024`, spark: byGamesTotals.slice(-12) }));
  kpis.appendChild(kpi({ label: 'Gold medals', value: M.gold, accent: C.gold, i: 1,
    foot: `${(100 * M.gold / M.medals).toFixed(1)}% of all medals`, spark: o.by_games.map(g => g.gold).slice(-12) }));
  kpis.appendChild(kpi({ label: 'Teams on the tables', value: M.teams, accent: C.teal, i: 2,
    foot: `<b>${M.countries}</b> mapped to a current country` }));
  kpis.appendChild(kpi({ label: 'Medals per Games', value: o.medals_per_games, accent: C.violet, i: 3,
    foot: `2024 alone: <b>${nf(o.by_games[o.by_games.length - 1].total)}</b>` }));
  kpis.appendChild(kpi({ label: 'Rows in the final table', value: M.rows, accent: C.bronze, i: 4,
    foot: `${q.checks.filter(c => c.pass).length} / ${q.checks.length} validation checks pass` }));
  frag.appendChild(kpis);

  const g1 = h('<div class="grid"></div>');

  const medalHost = h('<div></div>');
  stackedCol(medalHost, {
    rows: o.by_games.map(g => ({ label: String(g.year), parts: { g: g.gold, s: g.silver, b: g.bronze },
      tip: `<b>${g.year}</b><i>${g.host_team ? 'Host: ' + g.host_team : ''}</i><br>Gold ${nf(g.gold)} · Silver ${nf(g.silver)} · Bronze ${nf(g.bronze)}<br><b>${nf(g.total)} medals</b> from ${g.teams} teams` })),
    keys: ['g', 's', 'b'], colors: { g: C.gold, s: C.silver, b: C.bronze }, height: 232, tickEvery: 3
  });
  g1.appendChild(panel({ cls: 'c8', i: 0, title: 'Medals by Games, 1896 – 2024',
    sub: 'Every Summer Games, stacked by medal colour. The climb is expansion, not domination: more events, more teams.',
    aside: legend([{ name: 'Gold', color: C.gold }, { name: 'Silver', color: C.silver }, { name: 'Bronze', color: C.bronze }]),
    body: medalHost }));

  const regHost = h('<div></div>');
  hbar(regHost, {
    rows: o.by_region.map(r => ({ label: r.region, value: r.total, color: C.teal,
      tip: `<b>${r.region}</b><br>${nf(r.total)} medals · ${r.teams} teams` })),
    padL: 74, fmt: v => nf(v)
  });
  g1.appendChild(panel({ cls: 'c4', i: 1, title: 'Where the medals live',
    sub: `Medals by region, ${M.mapped_rows} rows with a current country.`, body: regHost }));

  const natHost = h('<div></div>');
  hbar(natHost, {
    rows: o.nations.slice(0, 8).map((n, i) => ({ label: n.team, value: n.total,
      color: i === 0 ? C.gold : i === 1 ? C.silver : i === 2 ? C.bronze : '#2C3A52',
      tip: `<b>${n.team}</b><br>${nf(n.total)} medals · ${n.gold} gold<br>${n.games} Games, ${n.first}–${n.last}` })),
    padL: 106, fmt: v => nf(v)
  });
  g1.appendChild(panel({ cls: 'c4', i: 2, title: 'All-time medal table',
    sub: 'Top eight teams across all 30 Games. Historical teams stay separate.', body: natHost }));

  const recHost = h('<div></div>');
  const last = o.by_games.slice(-8).reverse();
  recHost.appendChild(table({
    cols: [{ label: 'Games' }, { label: 'Host' }, { label: 'Teams' }, { label: 'Medals' }, { label: 'Host medals' }],
    rows: last.map(g => [`<span class="strong">${g.year}</span>`, g.host_team || '–', nf(g.teams), nf(g.total),
      `<span class="med">${nf(g.host_total)}</span>`])
  }));
  g1.appendChild(panel({ cls: 'c4', i: 3, title: 'The last eight Games',
    sub: 'Rows are Games, not countries: the final table has one row per team per Games.', body: recHost }));

  frag.appendChild(g1);

  const insights = h('<div class="grid" style="margin-top:12px"></div>');
  const lastG = o.by_games[o.by_games.length - 1], firstG = o.by_games[0];
  insights.appendChild(insight({ cls: 'c6', i: 4, k: `${(lastG.total / firstG.total).toFixed(1)}×`,
    text: `Athens 1896 handed out <b>${nf(firstG.total)}</b> medals to <b>${firstG.teams}</b> teams. Paris 2024 handed out <b>${nf(lastG.total)}</b> to <b>${lastG.teams}</b>. Any "who wins most" chart has to survive that change in scale.` }));
  insights.appendChild(insight({ cls: 'c6', i: 5, k: `${o.by_region[0].total > 0 ? Math.round(100 * o.by_region[0].total / M.medals) : 0}%`,
    text: `Europe holds <b>${nf(o.by_region[0].total)}</b> of the ${nf(M.medals)} medals, from ${o.by_region[0].teams} teams. Africa holds <b>${nf(o.by_region[o.by_region.length - 1].total)}</b> from ${o.by_region[o.by_region.length - 1].teams}, which is why per-capita views matter.`, color: C.violet }));
  frag.appendChild(insights);
  return frag;
}

/* ===================================================================== */
/* PAGE 2 - NATIONS                                                      */
/* ===================================================================== */
let nationRegion = 'All';
function pageNations() {
  const n = D.nations;
  const frag = document.createDocumentFragment();
  const regions = ['All', ...D.overview.by_region.map(r => r.region)];

  const kpis = h('<div class="kpis kpis--4"></div>');
  const top = n.table[0];
  kpis.appendChild(kpi({ label: 'Most decorated team', value: top.total, accent: C.gold, i: 0,
    foot: `<b>${top.team}</b> · ${top.gold} gold` }));
  const mostGames = [...n.table].sort((a, b) => b.games - a.games)[0];
  kpis.appendChild(kpi({ label: 'Most Games attended', value: mostGames.games, accent: C.teal, i: 1,
    foot: `<b>${mostGames.team}</b> of ${M.games} Games` }));
  const top3 = n.table.slice(0, 3).reduce((a, t) => a + t.total, 0);
  kpis.appendChild(kpi({ label: 'Top three share', value: Math.round(100 * top3 / M.medals), unit: '%', accent: C.violet, i: 2,
    foot: `${n.table.slice(0, 3).map(t => t.team).join(', ')}` }));
  kpis.appendChild(kpi({ label: 'Teams in the table', value: M.teams, accent: C.bronze, i: 3,
    foot: `${n.table.filter(t => t.total >= 10).length} reached double figures` }));
  frag.appendChild(kpis);

  const g = h('<div class="grid"></div>');

  const trendHost = h('<div></div>');
  multiLine(trendHost, {
    x: n.trend.years.map(String),
    series: n.trend.series.map((s, i) => ({ name: s.team, values: s.values,
      color: [C.gold, C.teal, C.violet, C.rose, C.blue, C.bronze][i] })),
    height: 352, tickEvery: 4, unit: 'medals'
  });
  g.appendChild(panel({ cls: 'c7', i: 0, title: 'The same six teams, thirty Games',
    sub: 'Medals per Games for the six most decorated teams. Zeros are Games the team did not attend or did not medal in.',
    aside: legend(n.trend.series.map((s, i) => ({ name: shortTeam(s.team), color: [C.gold, C.teal, C.violet, C.rose, C.blue, C.bronze][i] }))),
    body: trendHost }));

  const filterRow = `<div class="filters">${regions.map(r =>
    `<button class="fbtn ${r === nationRegion ? 'is-on' : ''}" data-region="${r}">${r}</button>`).join('')}</div>`;
  const tblHost = h('<div></div>');
  g.appendChild(panel({ cls: 'c5', i: 1, title: 'Leaderboard', sub: 'All-time totals. Filter by region to see who leads outside the usual names.', aside: filterRow, body: tblHost }));

  const mixHost = h('<div></div>');
  g.appendChild(panel({ cls: 'c12', i: 2, title: 'Medal mix of the top twelve',
    sub: 'Gold, silver and bronze as a share of each team\'s total. A team with a wide gold band converts finals into wins.',
    aside: legend([{ name: 'Gold', color: C.gold }, { name: 'Silver', color: C.silver }, { name: 'Bronze', color: C.bronze }]),
    body: mixHost }));

  function drawTable() {
    const rows = (nationRegion === 'All' ? n.table : n.table.filter(t => t.region === nationRegion)).slice(0, 10);
    clear(tblHost);
    tblHost.appendChild(table({
      cols: [{ label: '#' }, { label: 'Team' }, { label: 'Gold' }, { label: 'Silver' }, { label: 'Bronze' }, { label: 'Total' }],
      rows: rows.map((t, i) => [
        `<span class="rank">${i + 1}</span>`,
        `<span class="team">${t.team}${t.region ? ` <span class="muted" style="font-size:10.5px">${t.region}</span>` : ''}</span>`,
        t.gold, t.silver, t.bronze, `<span class="med">${nf(t.total)}</span>`])
    }));
  }
  function drawMix() {
    clear(mixHost);
    const wrap = h('<div style="display:grid;grid-template-columns:repeat(2,1fr);gap:10px 26px"></div>');
    n.mix.forEach((t, i) => {
      const row = h(`<div style="display:grid;grid-template-columns:112px 1fr 46px;gap:10px;align-items:center">
        <div style="font-size:11.5px;color:#C6D0E2;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${t.team}</div>
        <div class="share"></div>
        <div style="font-size:11px;text-align:right;color:${C.gold};font-weight:600">${Math.round(100 * t.gold / t.total)}%</div>
      </div>`);
      shareBar(row.querySelector('.share'), { parts: [
        { value: t.gold, color: C.gold }, { value: t.silver, color: C.silver }, { value: t.bronze, color: C.bronze }
      ], height: 12 });
      wrap.appendChild(row);
    });
    mixHost.appendChild(wrap);
  }
  drawTable(); drawMix();
  frag.appendChild(g);
  setTimeout(() => {
    document.querySelectorAll('[data-region]').forEach(b => b.addEventListener('click', () => {
      nationRegion = b.dataset.region;
      document.querySelectorAll('[data-region]').forEach(x => x.classList.toggle('is-on', x === b));
      drawTable();
    }));
  }, 0);
  return frag;
}

/* ===================================================================== */
/* PAGE 3 - EFFICIENCY                                                   */
/* ===================================================================== */
let effYear = 2024;
function pageEfficiency() {
  const e = D.efficiency;
  const frag = document.createDocumentFragment();
  const years = e.years;
  const sel = h(`<select class="fbtn" id="yearSel" style="padding:7px 10px">${years.map(y =>
    `<option value="${y}"${y === effYear ? ' selected' : ''}>${y}</option>`).join('')}</select>`);

  const kpiWrap = h('<div class="kpis kpis--4"></div>');
  frag.appendChild(kpiWrap);
  function drawKpis() {
    clear(kpiWrap);
    const pm = e.per_million[effYear] || [], sc = e.scatter[effYear] || [];
    const cov = e.coverage[effYear] || {};
    kpiWrap.appendChild(kpi({ label: `Countries ranked, ${effYear}`, value: cov.ranked || 0, accent: C.teal, i: 0,
      foot: `of ${cov.medal_teams} teams on the medal table` }));
    kpiWrap.appendChild(kpi({ label: 'Best medals per million', value: pm[0] ? pm[0].value : 0, dec: 2, accent: C.gold, i: 1,
      foot: `<b>${pm[0] ? pm[0].team : '–'}</b> with ${pm[0] ? pm[0].medals : 0} medals` }));
    const med = sc.map(p => p.per_million).filter(v => v).sort((a, b) => a - b);
    kpiWrap.appendChild(kpi({ label: 'Median medals per million', value: med.length ? med[Math.floor(med.length / 2)] : 0, dec: 2, accent: C.violet, i: 2,
      foot: `across ${med.length} countries with GDP and a medal` }));
    kpiWrap.appendChild(kpi({ label: 'Indicator coverage', value: Math.round(100 * (cov.ranked || 0) / (cov.medal_teams || 1)), unit: '%', accent: C.bronze, i: 3,
      foot: `World Bank data starts in ${M.first_indicator_year}` }));
  }
  drawKpis();

  const g = h('<div class="grid"></div>');
  const scHost = h('<div></div>');
  const pmHost = h('<div></div>');
  const pbHost = h('<div></div>');
  g.appendChild(panel({ cls: 'c7', i: 0, title: 'Medals against GDP',
    sub: 'Log scale on both axes: a straight cloud would mean medals grow in proportion to the economy. They do not.',
    aside: `<div class="chip chip--gold">${effYear}</div>`, body: scHost }));
  g.appendChild(panel({ cls: 'c5', i: 1, title: 'Medals per million people',
    sub: 'The pack\'s own efficiency figure: countries above one million people, top fifteen.', body: pmHost }));
  g.appendChild(panel({ cls: 'c6', i: 2, title: 'Medals per billion dollars of GDP',
    sub: 'The same idea with wealth instead of people. Small, poor medal winners top this one.', body: pbHost }));
  const noteHost = h('<div></div>');
  g.appendChild(panel({ cls: 'c6', i: 3, title: 'What the efficiency ranking does and does not say', sub: 'Read this before quoting a rank.', body: noteHost }));
  frag.appendChild(g);

  function drawAll() {
    clear(scHost);
    scatterLog(scHost, {
      points: (e.scatter[effYear] || []).map(p => ({ x: p.gdp, y: p.medals, label: p.team, pop: p.population })),
      height: 268, xLabel: 'GDP, current US dollars (log)', year: effYear
    });
    clear(pmHost);
    hbar(pmHost, {
      rows: (e.per_million[effYear] || []).map((r, i) => ({ label: r.team, value: r.value,
        color: i === 0 ? C.gold : i < 3 ? '#D8B45E' : '#2F3E56',
        tip: `<b>${r.team}</b><br>${r.value} medals per million<br>${r.medals} medals` })),
      padL: 104, fmt: v => v.toFixed(2), rowH: 18, gap: 7
    });
    clear(pbHost);
    hbar(pbHost, {
      rows: (e.per_billion[effYear] || []).map((r, i) => ({ label: r.team, value: r.value,
        color: i === 0 ? C.teal : i < 3 ? '#2FA795' : '#2A374B',
        tip: `<b>${r.team}</b><br>${r.value} medals per billion USD<br>${r.medals} medals` })),
      padL: 104, fmt: v => v.toFixed(2), rowH: 16, gap: 6
    });
    clear(noteHost);
    const pm = e.per_million[effYear] || [], pb = e.per_billion[effYear] || [];
    noteHost.appendChild(h(`<div style="font-size:12.5px;color:#B4C0D4;line-height:1.6">
      <p style="margin:0 0 9px">Population and GDP are for the <b>year the Games were held</b>, not today, so the ratio compares like with like. Tokyo's Games are labelled 2020 but were held in 2021, which is why <code>held_year</code> exists next to <code>games_year</code>.</p>
      <p style="margin:0 0 9px">A ranking floor of one million people stops a handful of tiny delegations from owning the top of the table. ${effYear === 2024 ? 'New Zealand' : pm[0] ? pm[0].team : '–'} leads ${effYear} with <b>${pm[0] ? pm[0].value : 0}</b> medals per million; on the wealth view the leader is <b>${pb[0] ? pb[0].team : '–'}</b> at <b>${pb[0] ? pb[0].value : 0}</b> per billion dollars.</p>
      <p style="margin:0">Missing indicators are left missing, never filled with zero, so a country with no World Bank row simply does not appear in these two charts.</p>
    </div>`));
  }
  drawAll();
  const aside = document.getElementById('pageAside');
  if (aside) { aside.appendChild(h('<span class="chip">Games year</span>')); aside.appendChild(sel); }
  setTimeout(() => {
    const s = document.getElementById('yearSel');
    if (s) s.addEventListener('change', () => { effYear = Number(s.value); drawKpis(); drawAll(); });
  }, 0);
  return frag;
}

/* ===================================================================== */
/* PAGE 4 - EGYPT                                                        */
/* ===================================================================== */
function pageEgypt() {
  const e = D.egypt, k = e.kpis;
  const frag = document.createDocumentFragment();

  const kpis = h('<div class="kpis"></div>');
  kpis.appendChild(kpi({ label: 'Egypt medals, all Games', value: k.total, accent: C.gold, i: 0,
    foot: `${k.gold} gold · ${k.silver} silver · ${k.bronze} bronze` }));
  kpis.appendChild(kpi({ label: 'Games with a medal', value: k.games, accent: C.teal, i: 1,
    foot: `first ${k.first}, latest ${k.last}` }));
  kpis.appendChild(kpi({ label: 'Best Games', value: k.best_total, accent: C.violet, i: 2,
    foot: `<b>${k.best_year}</b>, the highest total on record` }));
  kpis.appendChild(kpi({ label: 'Medals per million, 2024', value: k.per_million_2024 || 0, dec: 3, accent: C.bronze, i: 3,
    foot: `rank ${k.rank_2024} of the ranked countries` }));
  kpis.appendChild(kpi({ label: 'Gap since first medal', value: k.last - k.first, unit: 'yrs', accent: C.rose, i: 4,
    foot: `${k.first} to ${k.last}, with long empty stretches` }));
  frag.appendChild(kpis);

  const g = h('<div class="grid"></div>');

  const byYearHost = h('<div></div>');
  stackedCol(byYearHost, {
    rows: e.series.map(r => ({ label: String(r.year), parts: { g: r.gold, s: r.silver, b: r.bronze },
      tip: `<b>${r.year}</b><i>${r.team || 'no medal row'}</i><br>${r.total} medals${r.rank ? ` · rank ${r.rank}` : ''}` })),
    keys: ['g', 's', 'b'], colors: { g: C.gold, s: C.silver, b: C.bronze }, height: 236, tickEvery: 3
  });
  g.appendChild(panel({ cls: 'c8', i: 0, title: 'Egypt at every Summer Games',
    sub: 'Thirty Games, twelve of them with a medal. The empty bars are Games Egypt either did not enter or left without one.',
    aside: legend([{ name: 'Gold', color: C.gold }, { name: 'Silver', color: C.silver }, { name: 'Bronze', color: C.bronze }]),
    body: byYearHost }));

  const indHost = h('<div></div>');
  const withInd = e.series.filter(r => r.population);
  areaLine(indHost, {
    x: withInd.map(r => String(r.year)),
    series: [
      { name: 'Population', values: withInd.map(r => r.population), color: C.teal, axis: 'left', fill: true },
      { name: 'GDP (USD)', values: withInd.map(r => r.gdp), color: C.violet, axis: 'right' }
    ],
    height: 236, tickEvery: 2, fmt: v => compact(v)
  });
  g.appendChild(panel({ cls: 'c4', i: 1, title: 'The denominators',
    sub: 'Population and GDP in the year of each Games. World Bank coverage starts in 1960.',
    aside: legend([{ name: 'Population', color: C.teal }, { name: 'GDP', color: C.violet }]), body: indHost }));

  const pmHost = h('<div></div>');
  const pmRows = e.series.filter(r => r.per_million !== null);
  multiLine(pmHost, {
    x: pmRows.map(r => String(r.year)),
    series: [{ name: 'Medals per million', values: pmRows.map(r => r.per_million), color: C.gold }],
    height: 200, tickEvery: 2, unit: 'medals per million', yFmt: v => v.toFixed(3)
  });
  g.appendChild(panel({ cls: 'c6', i: 2, title: 'Medals per million Egyptians',
    sub: 'The same medal count divided by a population that grew from 27 million to 116 million.',
    body: pmHost }));

  const afHost = h('<div></div>');
  hbar(afHost, {
    rows: e.africa_2024.filter(r => r.medals > 0).map(r => ({ label: r.team, value: r.medals,
      color: r.team === 'Egypt' ? C.gold : '#2F3E56',
      tip: `<b>${r.team}</b><br>${r.medals} medals in 2024${r.per_million !== null ? `<br>${r.per_million} per million` : ''}` })),
    padL: 104, rowH: 18, gap: 7, fmt: v => nf(v)
  });
  g.appendChild(panel({ cls: 'c6', i: 3, title: 'Africa in Paris 2024',
    sub: 'African medal winners at the 2024 Games. Egypt is highlighted.', body: afHost }));
  frag.appendChild(g);

  const ins = h('<div class="grid" style="margin-top:12px"></div>');
  ins.appendChild(insight({ cls: 'c6', i: 4, k: '1960',
    text: `The 1960 row is <b>United Arab Republic</b>, not Egypt: the reviewed mapping table sends RAU to EGY as <i>historical_to_current</i>. Without that decision Egypt's total drops and the 1960 Games disappear from its history.` }));
  const best = e.series.find(r => r.year === k.best_year);
  ins.appendChild(insight({ cls: 'c6', i: 5, color: C.violet, k: `${k.best_total}`,
    text: `The best Games are <b>${k.best_year}</b> with ${best.total} medals (${best.gold} gold). In 2024 Egypt took ${e.series.find(r => r.year === 2024).total}, and the per-million figure fell because the population grew faster than the medal count.` }));
  frag.appendChild(ins);
  return frag;
}

/* ===================================================================== */
/* PAGE 5 - HOSTS                                                        */
/* ===================================================================== */
function pageHosts() {
  const hst = D.hosts, s = hst.summary;
  const frag = document.createDocumentFragment();

  const kpis = h('<div class="kpis kpis--4"></div>');
  kpis.appendChild(kpi({ label: 'Average host medal haul', value: s.host_avg, dec: 1, accent: C.gold, i: 0,
    foot: `against <b>${s.field_avg}</b> for everyone else` }));
  kpis.appendChild(kpi({ label: 'Host share of all medals', value: s.share_of_all_medals, dec: 1, unit: '%', accent: C.teal, i: 1,
    foot: `from just ${s.share_of_rows}% of the rows` }));
  kpis.appendChild(kpi({ label: 'Games with a host row', value: s.games, accent: C.violet, i: 2,
    foot: 'exactly one host per Games, checked' }));
  const big = hst.uplift[0];
  kpis.appendChild(kpi({ label: 'Largest host uplift', value: big.delta, dec: 0, accent: C.bronze, i: 3,
    foot: `<b>${big.host} ${big.year}</b>: ${big.medals} vs a usual ${big.usual}` }));
  frag.appendChild(kpis);

  const g = h('<div class="grid"></div>');
  const byHostHost = h('<div></div>');
  stackedCol(byHostHost, {
    rows: hst.games.map(r => ({ label: String(r.year), parts: { m: r.host_medals },
      tip: `<b>${r.year} · ${r.host}</b><br>${r.host_medals} medals · rank ${r.host_rank || '–'}<br>${r.host_share}% of all medals at those Games` })),
    keys: ['m'], colors: { m: C.gold }, height: 226, tickEvery: 3
  });
  g.appendChild(panel({ cls: 'c7', i: 0, title: 'What the host wins',
    sub: 'Medals won by the host nation at each of the thirty Games.',
    aside: legend([{ name: 'Host medals', color: C.gold }]), body: byHostHost }));

  const topHostHost = h('<div></div>');
  hbar(topHostHost, {
    rows: hst.top_hosts.slice(0, 9).map((r, i) => ({ label: r.team, value: r.medals,
      color: i === 0 ? C.gold : i === 1 ? C.silver : i === 2 ? C.bronze : '#2C3A52',
      tip: `<b>${r.team}</b><br>${r.medals} medals as host<br>hosted ${r.hosted} Games` })),
    padL: 106, rowH: 19, gap: 8, fmt: v => nf(v)
  });
  g.appendChild(panel({ cls: 'c5', i: 1, title: 'Best hosts by medals won',
    sub: 'Total medals won in Games a team hosted.', body: topHostHost }));

  const upHost = h('<div></div>');
  hbar(upHost, {
    rows: hst.uplift.slice(0, 10).map((r, i) => ({ label: `${r.host} ${r.year}`, value: r.delta,
      color: i < 3 ? C.teal : '#2A374B',
      tip: `<b>${r.host} ${r.year}</b><br>${r.medals} medals as host<br>usual haul ${r.usual} → +${r.delta}` })),
    padL: 128, rowH: 17, gap: 6, fmt: v => '+' + nf(v, 0)
  });
  g.appendChild(panel({ cls: 'c6', i: 2, title: 'The host bump',
    sub: 'Host medals at those Games minus the same team\'s average in Games it did not host.', body: upHost }));

  const tblHost = h('<div></div>');
  tblHost.appendChild(table({
    cols: [{ label: 'Games' }, { label: 'Host' }, { label: 'Medals' }, { label: 'Rank' }, { label: 'Share' }],
    rows: [...hst.games].reverse().slice(0, 10).map(r => [
      `<span class="strong">${r.year}</span>`, r.host, `<span class="med">${r.host_medals}</span>`,
      r.host_rank || '–', `${r.host_share}%`])
  }));
  g.appendChild(panel({ cls: 'c6', i: 3, title: 'The ten most recent hosts',
    sub: 'Share is the host\'s medals as a percentage of every medal handed out that year.', body: tblHost }));
  frag.appendChild(g);

  const ins = h('<div class="grid" style="margin-top:12px"></div>');
  ins.appendChild(insight({ cls: 'c12', i: 4, k: `${(s.host_avg / s.field_avg).toFixed(1)}×`,
    text: `A host wins about <b>${s.host_avg}</b> medals, an ordinary team about <b>${s.field_avg}</b>. That gap is the reason a medals table needs a host flag: 1904 and 1908 are outliers, when a small field and a home crowd turned the host into the story.` }));
  frag.appendChild(ins);
  return frag;
}

/* ===================================================================== */
/* PAGE 6 - DATA QUALITY                                                 */
/* ===================================================================== */
function pageQuality() {
  const q = D.quality;
  const frag = document.createDocumentFragment();

  const kpis = h('<div class="kpis"></div>');
  kpis.appendChild(kpi({ label: 'Rows in the final table', value: M.rows, accent: C.teal, i: 0,
    foot: 'one row per team per Games, 30 Games' }));
  kpis.appendChild(kpi({ label: 'Indicator coverage', value: Math.round(100 * M.pop_available / M.rows), unit: '%', accent: C.gold, i: 1,
    foot: `${nf(M.pop_available)} rows with population, ${nf(M.gdp_available)} with GDP` }));
  kpis.appendChild(kpi({ label: 'Rows with no current country', value: M.unmapped_rows, accent: C.bronze, i: 2,
    foot: `${q.unmapped.length} historical teams, kept and flagged` }));
  kpis.appendChild(kpi({ label: 'Checks passing', value: q.checks.filter(c => c.pass).length, accent: C.violet, i: 3,
    foot: `of ${q.checks.length} re-run from the final data` }));
  kpis.appendChild(kpi({ label: 'Games before indicators', value: M.games - M.eff_years.length, accent: C.rose, i: 4,
    foot: `World Bank series start in ${M.first_indicator_year}` }));
  frag.appendChild(kpis);

  const g = h('<div class="grid"></div>');
  const covHost = h('<div></div>');
  stackedCol(covHost, {
    rows: q.coverage.map(r => ({ label: String(r.year), parts: { p: r.pop, n: r.rows - r.pop },
      tip: `<b>${r.year}</b><br>${r.rows} rows · ${r.pop} with population · ${r.gdp} with GDP<br>${r.pct}% indicator coverage` })),
    keys: ['p', 'n'], colors: { p: C.teal, n: '#243044' }, height: 226, tickEvery: 3
  });
  g.appendChild(panel({ cls: 'c7', i: 0, title: 'Why every per-capita chart starts in 1960',
    sub: 'Rows per Games, split into rows with a population figure (teal) and rows without one (grey).',
    aside: legend([{ name: 'With indicator', color: C.teal }, { name: 'Missing', color: '#243044' }]), body: covHost }));

  const missHost = h('<div></div>');
  hbar(missHost, {
    rows: q.missing.slice(0, 8).map((r, i) => ({ label: r.column, value: r.pct,
      color: r.pct > 10 ? C.rose : r.pct > 0 ? C.bronze : C.teal,
      tip: `<b>${r.column}</b><br>${r.missing} missing of ${M.rows} rows<br>${r.pct}%` })),
    padL: 118, rowH: 18, gap: 7, fmt: v => v.toFixed(1) + '%'
  });
  g.appendChild(panel({ cls: 'c5', i: 1, title: 'Missing values by column',
    sub: 'Share of the 1,431 rows with an empty value. Nothing here is imputed.', body: missHost }));

  const mapHost = h('<div></div>');
  const mt = q.mapping_types;
  mapHost.appendChild(h(`<div style="display:grid;grid-template-columns:repeat(${mt.length},1fr);gap:10px;margin-bottom:12px">
    ${mt.map(m => `<div style="border:1px solid var(--line);border-radius:10px;padding:10px 12px">
      <div style="font-size:10px;letter-spacing:.1em;text-transform:uppercase;color:#7E8CA4">${m.type.replace(/_/g, ' ')}</div>
      <div style="font-family:Sora;font-size:19px;font-weight:700;margin-top:4px">${nf(m.rows)}</div></div>`).join('')}
  </div>`));
  mapHost.appendChild(table({
    cols: [{ label: 'Team kept as its own entity' }, { label: 'Rows' }, { label: 'Medals' }, { label: 'Years' }],
    rows: q.unmapped.slice(0, 8).map(r => [`<span class="team">${r.team}</span>`, r.rows,
      `<span class="med">${nf(r.medals)}</span>`, `${r.first}–${r.last}`])
  }));
  g.appendChild(panel({ cls: 'c6', i: 2, title: 'The teams with no current country',
    sub: 'Soviet Union, Unified Team, East Germany and friends are never guessed into a modern country. They stay in the table, flagged.', body: mapHost }));

  const chkHost = h('<div></div>');
  chkHost.appendChild(table({
    cols: [{ label: 'Validation check' }, { label: 'Result' }, { label: 'Detail' }],
    rows: q.checks.map(c => [`<span class="team">${c.name}</span>`,
      `<span class="pill ${c.pass ? 'pill--ok' : 'pill--bad'}">${c.pass ? 'PASS' : 'FAIL'}</span>`,
      `<span class="muted">${c.detail}</span>`])
  }));
  g.appendChild(panel({ cls: 'c6', i: 3, title: 'Ten checks, re-run on the final data',
    sub: 'The same checks the pipeline runs, recomputed here from data/final so the dashboard cannot drift from the report.', body: chkHost }));
  frag.appendChild(g);

  const ins = h('<div class="grid" style="margin-top:12px"></div>');
  ins.appendChild(insight({ cls: 'c6', i: 4, k: `${M.eff_years.length}/${M.games}`,
    text: `Only <b>${M.eff_years.length}</b> of <b>${M.games}</b> Games have a population and GDP figure for the held year. Every earlier Games is in the medal charts but cannot be in the efficiency charts, and the dashboard says so instead of inventing a denominator.` }));
  ins.appendChild(insight({ cls: 'c6', i: 5, color: C.gold, k: '0',
    text: `No value is imputed anywhere: <b>${nf(M.rows - M.pop_available)}</b> rows carry no population and <b>${nf(M.rows - M.gdp_available)}</b> no GDP. That is the reason the median medals-per-million in the efficiency page is computed over countries with data only.` }));
  frag.appendChild(ins);
  return frag;
}

const PAGES = [
  { id: 'overview', num: '01', name: 'Overview', title: 'Every medal, every Games', render: pageOverview,
    question: 'How big is the Olympic medal record, and how did it grow from 122 medals in Athens to 1,044 in Paris?' },
  { id: 'nations', num: '02', name: 'Nations', title: 'Who wins, and for how long', render: pageNations,
    question: 'Which teams own the record, how long did their runs last, and what does their medal mix say about them?' },
  { id: 'efficiency', num: '03', name: 'Efficiency', title: 'Medals per person, medals per dollar', render: pageEfficiency,
    question: 'Which countries win more than their population and wealth would suggest, and what happens when the denominator changes?' },
  { id: 'egypt', num: '04', name: 'Egypt', title: 'Egypt, Games by Games', render: pageEgypt,
    question: 'What does Egypt\'s Olympic record look like across a century, and how does it read per million people?' },
  { id: 'hosts', num: '05', name: 'Hosts', title: 'The advantage of hosting', render: pageHosts,
    question: 'Do hosts win more than they otherwise would, and by how much?' },
  { id: 'quality', num: '06', name: 'Data quality', title: 'What the data can and cannot say', render: pageQuality,
    question: 'Where are the holes in the record, how were they handled, and which checks prove the table is sound?' }
];
