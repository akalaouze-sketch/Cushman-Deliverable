// ---- map from the submarket boundaries
dash.draw('mapSvg', (el) => {
  el.replaceChildren();
  const g = dash.data('geo'), sd = dash.data('subs'), sel = window.smSel();
  if (g.status !== 'ok' || !sel) return;
  const C = window.SMC;
  const feats = g.data.filter((r) => r.metro === sel.metro).map((r) => { let geom = null; try { geom = JSON.parse(r.geom); } catch (e) { geom = null; } return {key: r.key, name: r.name, geom}; }).filter((f) => f.geom);
  if (!feats.length) { el.textContent = 'No submarket map for ' + sel.metro + ' yet.'; el.style.padding = '18px'; el.style.fontSize = '13px'; el.style.color = C.mute; return; }
  const polys = (f) => f.geom.type === 'Polygon' ? [f.geom.coordinates] : f.geom.coordinates;
  const pts = feats.flatMap((f) => polys(f).flatMap((p) => p.flat()));
  const lon0 = d3.min(pts, (p) => p[0]), lon1 = d3.max(pts, (p) => p[0]), lat0 = d3.min(pts, (p) => p[1]), lat1 = d3.max(pts, (p) => p[1]);
  const k = Math.cos(((lat0 + lat1) / 2) * Math.PI / 180);
  const w = Math.max(240, el.clientWidth || 380), h = Math.max(260, el.clientHeight || 340), pad = 4;
  const gw = (lon1 - lon0) * k, gh = lat1 - lat0;
  // fill the panel's height; the far east and west edges may crop rather than leave empty bands above and below
  const sc = Math.min((h - 2 * pad) / gh, ((w - 2 * pad) / gw) * 1.45);
  let cxg = gw / 2, cyg = gh / 2;
  if (sel.view !== 'metro') {
    const sf = feats.find((f) => f.key === sel.metro + '|' + sel.name);
    if (sf) { const pp = polys(sf).flatMap((p) => p.flat()); cxg = (d3.mean(pp, (p) => p[0]) - lon0) * k; cyg = lat1 - d3.mean(pp, (p) => p[1]); }
  }
  const clamp = (v, lo, hi) => lo > hi ? (lo + hi) / 2 : Math.max(lo, Math.min(hi, v));
  const ox = clamp(w / 2 - cxg * sc, w - pad - gw * sc, pad), oy = clamp(h / 2 - cyg * sc, h - pad - gh * sc, pad);
  const X = (lon) => ox + (lon - lon0) * k * sc, Y = (lat) => oy + (lat1 - lat) * sc;
  const dOf = (f) => polys(f).map((poly) => poly.map((ring) => 'M' + ring.map((p) => X(p[0]).toFixed(1) + ',' + Y(p[1]).toFixed(1)).join('L') + 'Z').join('')).join('');
  const rows = sd.status === 'ok' ? sd.data : [];
  const byKey = new Map(rows.map((r) => [r.key, r]));
  const ramp = ['#DCE3E9', '#B8C7D3', '#8293A1', '#3E5A73', '#042743'];
  const bin = (v) => v < 15 ? 0 : v < 20 ? 1 : v < 25 ? 2 : v < 30 ? 3 : 4;
  const metroView = sel.view === 'metro';
  const selKey = sel.metro + '|' + sel.name;
  const svg = d3.select(el).append('svg').attr('width', w).attr('height', h).attr('role', 'img')
    .attr('aria-label', metroView ? 'Map of ' + sel.metro + ' office submarkets shaded by vacancy' : 'Map of ' + sel.metro + ' with ' + sel.name + ' highlighted');
  const tt = window.smTT(el);
  feats.forEach((f) => {
    const row = byKey.get(f.key);
    const has = row && typeof row.vac === 'number';
    const selected = !metroView && f.key === selKey;
    const fill = metroView ? (has ? ramp[bin(row.vac)] : '#E6EBEF') : (selected ? C.navy : '#D3DCE3');
    const p = svg.append('path').attr('d', dOf(f)).attr('fill-rule', 'evenodd').style('fill', fill).style('stroke', '#FFFFFF').style('stroke-width', selected ? 1.5 : 1)
      .style('cursor', row ? 'pointer' : 'default');
    p.on('mousemove', (event) => { p.style('stroke', C.teal).style('stroke-width', 2.5).raise(); tt.show(event, f.name + (has ? ' \u00b7 ' + row.vac.toFixed(1) + '% vacant' : row ? '' : ' \u00b7 no stats row')); })
     .on('mouseleave', () => { p.style('stroke', '#FFFFFF').style('stroke-width', selected ? 1.5 : 1); tt.hide(); })
     .on('click', () => { if (row) dash.setParams({submarket: f.key}); });
  });
});
dash.draw('mapCap', (el) => {
  const r = window.smSel();
  if (!r) { el.textContent = '—'; return; }
  el.textContent = r.view === 'metro' ? 'Shaded by ' + (r.cls === 'All Classes' ? '' : r.cls + ' ') + 'vacancy \u00b7 darker is higher' : r.name;
});

