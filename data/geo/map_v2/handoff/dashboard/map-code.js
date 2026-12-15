// ---- submarket map, quiet style (replaces the old mapSvg and mapCap blocks)
// Reads two datasets:
//   'geo'    -> submarket-boundaries.json  (same rows as before, plus: dallas, geom_dallas, shade, label, label_m, hint, anchor)
//   'mapctx' -> map-context.json          (one row per metro: {metro, ctx}; ctx = highways, frame, outlines, as a JSON string)
// Uses the dashboard's existing helpers: dash.draw, dash.data, dash.setParams, window.smSel, window.SMC, window.smTT.
// Views: Dallas market overview (default) and Dallas/Fort Worth overview (toggle on the map), and a zoomed page per submarket.
// A metro with no 'mapctx' row (Houston today) falls back to a plain version with no highways.
(function () {
  // The value of the 'submarket' param that means "back to the metro overview" in this dashboard. CHECK THIS.
  const OVERVIEW_PARAM = '';
  const PAL = ['#e4eef9', '#d0e1f3', '#bbd3ec', '#a6c4e4', '#91b5dc', '#7ca5d2'];   // six soft blues; neighbours never share one
  const KEEP = ['75', 'DNT'];                                                          // the only non-interstate highways drawn
  const NAME = { dal: 'Dallas market overview', dfw: 'Dallas/Fort Worth overview' };
  const NS = 'http://www.w3.org/2000/svg', K = Math.cos(32.9 * Math.PI / 180);
  const CSS = `
.smq{position:relative;width:100%;height:100%;background:#f7f8fa;overflow:hidden;font-family:Arial,Helvetica,sans-serif}
.smq svg{display:block;width:100%;height:100%}
.smq .sm{stroke:#fff;stroke-width:var(--bw,2.2);stroke-linejoin:round;cursor:pointer}
.smq .sm.off{fill:#eef0f3;stroke:#f7f8fa;cursor:default}
.smq .sm.hov{stroke:var(--teal);stroke-width:2.5}
.smq .ol{fill:none;stroke:#6d849d;stroke-width:var(--ow,1.6);stroke-linejoin:round;pointer-events:none}
.smq .selol{fill:none;stroke:#fff;stroke-width:3;stroke-linejoin:round;pointer-events:none}
.smq .rd{fill:none;stroke:#7d8a99;stroke-linecap:round;stroke-linejoin:round;pointer-events:none}
.smq .r1{stroke-width:var(--r1,2.6)}.smq .r2{stroke-width:var(--r2,2.2);stroke:#98a4b1}
.smq .rd.rdsel{stroke:#fff}
.smq .air{fill:#fff8e6;stroke:#6d849d;stroke-width:1.6;stroke-linejoin:round;pointer-events:none}
.smq .airt{fill:#7d8a99;font-weight:700;text-anchor:middle;paint-order:stroke;stroke:#fff8e6;stroke-width:3px;stroke-linejoin:round}
.smq .co{pointer-events:none}
.smq .lt{fill:#0a2540;font-weight:700;text-anchor:middle;paint-order:stroke;stroke:rgba(255,255,255,.85);stroke-width:3px;stroke-linejoin:round}
.smq .lbsel{fill:#fff}.smq .lts{fill:var(--navy);stroke:none}
.smq .ld{stroke:#0a2540;stroke-width:1.5;fill:none}.smq .ldot{fill:#0a2540;stroke:#fff;stroke-width:1}
.smq .pill{fill:#fff;stroke:#6d849d;stroke-width:1.2;stroke-linejoin:round}
.smq .st{font-weight:700;fill:#0a2540;text-anchor:middle}
.smq .smq-btn{position:absolute;top:10px;font:700 12px Arial,sans-serif;min-height:32px;padding:0 10px;border:1px solid #dfe5ec;background:#fff;color:var(--navy);cursor:pointer}
.smq .smq-back{left:10px}
.smq .smq-tog{right:10px;display:flex;padding:0;gap:0}
.smq .smq-tog button{font:700 12px Arial,sans-serif;min-height:32px;padding:0 10px;border:0;background:#fff;color:#5c6672;cursor:pointer}
.smq .smq-tog button[aria-pressed=true]{background:var(--navy);color:#fff}
.smq button:focus-visible{outline:3px solid var(--teal);outline-offset:1px}
@media print{.smq .smq-btn{display:none}.smq *{print-color-adjust:exact;-webkit-print-color-adjust:exact}}`;
  // faded neighbours: the blue mixed 15% into the grey of the surroundings, as a solid colour (no transparency, so nothing shows through)
  const fade = (h) => { const c = [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)), bg = [238, 240, 243]; return '#' + c.map((v, i) => Math.round(v * .15 + bg[i] * .85).toString(16).padStart(2, '0')).join(''); };
  const cache = new Map();
  const cv = document.createElement('canvas').getContext('2d');
  const bb = (ps) => { let b = [1e9, 1e9, -1e9, -1e9]; ps.forEach((p) => p[0].forEach(([x, y]) => { b = [Math.min(b[0], x), Math.min(b[1], y), Math.max(b[2], x), Math.max(b[3], y)]; })); return b; };
  const un = (a, s) => [Math.min(a[0], s.b[0]), Math.min(a[1], s.b[1]), Math.max(a[2], s.b[2]), Math.max(a[3], s.b[3])];
  const polysOf = (g) => !g ? null : g.type === 'Polygon' ? [g.coordinates] : g.coordinates;
  const parse = (s) => { try { return s ? JSON.parse(s) : null; } catch (e) { return null; } };

  // turn the dataset rows into what the drawing needs (cached per metro)
  function prep(geoRows, ctxRows, metro) {
    const ck = metro + '|' + geoRows.length + '|' + (ctxRows ? ctxRows.length : 0);
    if (cache.has(ck)) return cache.get(ck);
    const subs = geoRows.filter((r) => r.metro === metro).map((r) => {
      const p = polysOf(parse(r.geom)); if (!p) return null;
      const pd = polysOf(parse(r.geom_dallas));
      return { key: r.key, n: r.name, l: r.label || r.name, m: r.label_m || '', h: r.hint || '', d: r.dallas === true || r.dallas === 'true',
        q: Number.isFinite(+r.shade) && r.shade !== '' && r.shade != null ? +r.shade : 2, a: parse(r.anchor), p, pd };
    }).filter(Boolean);
    if (!subs.length) return null;
    subs.forEach((s) => { s.b = bb(s.p); s.b0 = bb([s.p[0]]); if (!s.a) s.a = [(s.b0[0] + s.b0[2]) / 2, (s.b0[1] + s.b0[3]) / 2]; });
    const crow = (ctxRows || []).find((r) => r.metro === metro), ctx = crow ? parse(crow.ctx) : null;
    const ALL = subs.reduce(un, [1e9, 1e9, -1e9, -1e9]);
    const D = { subs, ALL, ctx: !!ctx, roads: [], shields: [], oa: [], od: [], od0: [], box: [ALL[0] - .2, ALL[1] - .2, ALL[2] + .2, ALL[3] + .2], hasDal: false };
    if (ctx) {
      Object.assign(D, { box: ctx.box, cut: ctx.cut, frame: ctx.frame, oa: ctx.oa, od: ctx.od, od0: ctx.od0 || ctx.od,
        roads: ctx.roads.filter((r) => r.t === 1 || KEEP.includes(r.n)), shields: ctx.shields.filter((s) => s[1] === 1 || KEEP.includes(s[0])) });
      D.hasDal = !!ctx.frame && subs.some((s) => s.d);
      D.DAL = ctx.frame.slice();
      D.air = D.oa.flatMap((p) => p.slice(1)).map((r) => { const b = bb([[r]]); return { r, b, a: (b[2] - b[0]) * (b[3] - b[1]) }; })
        .sort((x, y) => y.a - x.a).slice(0, 2).map((o, i) => ({ ...o, n: i ? 'Love Field' : 'DFW Airport' }));
    } else D.air = [];
    cache.set(ck, D); return D;
  }

  function render(el) {
    const g = dash.data('geo'), cx = dash.data('mapctx'), sd = dash.data('subs'), sel = window.smSel();
    const C = window.SMC || {};
    const NAVY = C.navy || '#042743', TEAL = C.teal || '#0093AD';
    if (!g || g.status !== 'ok' || !sel) return;
    const D = prep(g.data, cx && cx.status === 'ok' ? cx.data : [], sel.metro);
    if (!D) { el.replaceChildren(); el.textContent = 'No submarket map for ' + sel.metro + ' yet.'; el.style.padding = '18px'; el.style.fontSize = '13px'; el.style.color = C.mute || '#5c6672'; return; }
    const st = el.__smq || (el.__smq = { mode: D.hasDal ? 'dal' : 'dfw', view: null, anim: 0, metro: sel.metro });
    if (st.metro !== sel.metro) { st.metro = sel.metro; st.view = null; st.mode = D.hasDal ? 'dal' : 'dfw'; }
    if (!D.hasDal) st.mode = 'dfw';
    const rows = sd && sd.status === 'ok' ? sd.data : [], byKey = new Map(rows.map((r) => [r.key, r]));
    const subIdx = sel.view === 'metro' ? -1 : D.subs.findIndex((s) => s.key === sel.metro + '|' + sel.name);
    const cur = subIdx >= 0 ? subIdx : st.mode;
    const isSub = typeof cur === 'number', parent = isSub ? (D.subs[cur].d && D.hasDal ? 'dal' : 'dfw') : cur;
    if (isSub) st.mode = parent;

    // build the frame once per draw
    el.replaceChildren();
    if (!document.getElementById('smq-css')) { const s = document.createElement('style'); s.id = 'smq-css'; s.textContent = CSS; document.head.appendChild(s); }
    const wrap = document.createElement('div'); wrap.className = 'smq'; wrap.style.setProperty('--navy', NAVY); wrap.style.setProperty('--teal', TEAL); el.appendChild(wrap);
    const svg = document.createElementNS(NS, 'svg'); svg.setAttribute('role', 'img'); wrap.appendChild(svg);
    svg.setAttribute('aria-label', isSub ? 'Map of ' + sel.metro + ' with ' + D.subs[cur].n + ' highlighted' : 'Map of ' + NAME[cur]);
    const mk = (t, a, p) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); (p || svg).appendChild(e); return e; };
    if (isSub) {
      const b = document.createElement('button'); b.type = 'button'; b.className = 'smq-btn smq-back'; b.textContent = '← ' + (D.ctx ? NAME[parent] : 'Overview');
      b.onclick = () => dash.setParams({ submarket: OVERVIEW_PARAM }); wrap.appendChild(b);
    } else if (D.hasDal) {
      const t = document.createElement('div'); t.className = 'smq-btn smq-tog'; t.setAttribute('role', 'group'); t.setAttribute('aria-label', 'Map view');
      [['dal', 'Dallas'], ['dfw', 'DFW']].forEach(([k, lab]) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = lab; b.setAttribute('aria-pressed', String(cur === k));
        b.onclick = () => { if (st.mode !== k) { st.mode = k; render(el); } }; t.appendChild(b); });
      wrap.appendChild(t);
    }
    const tt = window.smTT ? window.smTT(el) : { show() {}, hide() {} };
    const W = Math.max(240, el.clientWidth || 600), H = Math.max(200, el.clientHeight || Math.round(W / 1.3));
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);

    // views: centre + scale (px per degree of latitude)
    const fit = (b, fill) => ({ cx: (b[0] + b[2]) / 2, cy: (b[1] + b[3]) / 2, sc: Math.min(W / ((b[2] - b[0]) * K), H / (b[3] - b[1])) * fill });
    const clampV = (v) => { const B = D.box, hw = W / (2 * K * v.sc), hh = H / (2 * v.sc);
      v.cx = (2 * hw >= B[2] - B[0]) ? (B[0] + B[2]) / 2 : Math.max(B[0] + hw, Math.min(B[2] - hw, v.cx));
      v.cy = (2 * hh >= B[3] - B[1]) ? (B[1] + B[3]) / 2 : Math.max(B[1] + hh, Math.min(B[3] - hh, v.cy)); return v; };
    const target = () => {
      if (cur === 'dfw' || !D.hasDal) { if (!isSub) return clampV(fit(D.ALL, .96)); }
      // Dallas view: frame cut to the Dallas submarkets on both sides and the top, and to I-30 at the bottom
      const F = D.DAL, dal = D.hasDal ? { sc: Math.min(W / ((F[2] - F[0]) * K), H / (F[3] - F[1])), cx: (F[0] + F[2]) / 2 } : fit(D.ALL, .96);
      if (D.hasDal) dal.cy = F[1] + H / (2 * dal.sc);
      if (cur === 'dal') return dal;
      // every submarket zooms the same way: about 60% of the frame, held between 1.35x and 3.6x of the Dallas view
      const b = D.subs[cur].b, v = fit(b, .6); v.sc = Math.min(Math.max(v.sc, dal.sc * 1.35), dal.sc * 3.6, fit(b, .86).sc); return clampV(v);
    };

    function paint(v, labels) {
      const small = W < 430, X = (x) => W / 2 + (x - v.cx) * K * v.sc, Y = (y) => H / 2 - (y - v.cy) * v.sc, f = (n) => n.toFixed(1);
      const selI = isSub ? cur : -1, dalOnly = parent === 'dal', act = (s) => !dalOnly || s.d;
      svg.replaceChildren();
      wrap.style.setProperty('--bw', small ? 1.5 : 2.2); wrap.style.setProperty('--r1', small ? 1.8 : 2.6); wrap.style.setProperty('--r2', small ? 1.5 : 2.2); wrap.style.setProperty('--ow', small ? 1.2 : 1.6);
      const ring = (r) => 'M' + r.map((c) => f(X(c[0])) + ',' + f(Y(c[1]))).join('L') + 'Z';
      const dPoly = (s) => (cur === 'dal' && s.pd ? s.pd : s.p).map((p) => p.map(ring).join('')).join('');
      const R = D.roads.map((r) => ({ t: r.t, q: r.c.map((c) => [X(c[0]), Y(c[1])]) })), dR = (t) => R.filter((r) => r.t === t).map((r) => 'M' + r.q.map((c) => f(c[0]) + ',' + f(c[1])).join('L')).join('');
      const gF = mk('g', {}), PE = [];
      D.subs.forEach((s, i) => { const a = act(s);
        PE[i] = mk('path', { class: 'sm' + (a ? '' : ' off'), d: dPoly(s), 'fill-rule': 'evenodd', 'data-i': i,
          style: i === selI ? `fill:${NAVY}` : a ? `fill:${selI >= 0 ? fade(PAL[s.q % PAL.length]) : PAL[s.q % PAL.length]}` : '' }, gF); });
      D.subs.forEach((s, i) => { if (act(s)) gF.appendChild(PE[i]); }); if (selI >= 0) gF.appendChild(PE[selI]);
      const OL = dalOnly ? (cur === 'dal' ? D.od : D.od0) : D.oa, d2 = dR(2), d1 = dR(1);
      mk('path', { class: 'rd r2', d: d2 }); mk('path', { class: 'rd r1', d: d1 });
      if (OL.length) mk('path', { class: 'ol', d: OL.map((p) => p.map(ring).join('')).join('') });
      if (selI >= 0) { const dS = dPoly(D.subs[selI]), id = 'smqsel' + Math.random().toString(36).slice(2, 7); mk('path', { class: 'selol', d: dS });
        const c2 = mk('clipPath', { id }); mk('path', { d: dS, 'clip-rule': 'evenodd' }, c2); const gg = mk('g', { 'clip-path': `url(#${id})` });
        mk('path', { class: 'rd r2 rdsel', d: d2 }, gg); mk('path', { class: 'rd r1 rdsel', d: d1 }, gg); }
      const airIn = selI < 0 ? [] : D.air.filter((o) => X(o.b[2]) > 20 && X(o.b[0]) < W - 20 && Y(o.b[1]) > 20 && Y(o.b[3]) < H - 20);
      airIn.forEach((o) => mk('path', { class: 'air', d: ring(o.r) }));
      // events
      PE.forEach((p, i) => { const s = D.subs[i]; if (!act(s)) return; const row = byKey.get(s.key), has = row && typeof row.vac === 'number';
        p.addEventListener('mousemove', (e) => { p.classList.add('hov'); tt.show(e, s.n + (has ? ' · ' + row.vac.toFixed(1) + '% vacant' : '')); });
        p.addEventListener('mouseleave', () => { p.classList.remove('hov'); tt.hide(); });
        p.addEventListener('click', () => { tt.hide(); if (i === selI) dash.setParams({ submarket: OVERVIEW_PARAM }); else if (row) dash.setParams({ submarket: s.key }); });
        if (row) p.style.cursor = 'pointer'; else p.style.cursor = 'default'; });
      if (!labels) return;
      // labels: inside the submarket, at the spot nearest its middle that is clear of highways; tiny ones get a leader
      const SG = []; R.forEach((r) => { for (let i = 1; i < r.q.length; i++) { const a = r.q[i - 1], b = r.q[i]; if (Math.max(a[0], b[0]) < 0 || Math.min(a[0], b[0]) > W || Math.max(a[1], b[1]) < 0 || Math.min(a[1], b[1]) > H) continue; SG.push([a[0], a[1], b[0], b[1]]); } });
      const o3 = (x1, y1, x2, y2, x3, y3) => Math.sign((x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1));
      const cross = (a, b, c, d, p, q, r, s) => o3(a, b, c, d, p, q) !== o3(a, b, c, d, r, s) && o3(p, q, r, s, a, b) !== o3(p, q, r, s, c, d);
      const roadHits = (b) => { let n = 0; for (const s of SG) { if (Math.max(s[0], s[2]) < b[0] || Math.min(s[0], s[2]) > b[2] || Math.max(s[1], s[3]) < b[1] || Math.min(s[1], s[3]) > b[3]) continue;
        const inn = (x, y) => x >= b[0] && x <= b[2] && y >= b[1] && y <= b[3];
        if (inn(s[0], s[1]) || inn(s[2], s[3]) || cross(s[0], s[1], s[2], s[3], b[0], b[1], b[2], b[1]) || cross(s[0], s[1], s[2], s[3], b[2], b[1], b[2], b[3]) || cross(s[0], s[1], s[2], s[3], b[2], b[3], b[0], b[3]) || cross(s[0], s[1], s[2], s[3], b[0], b[3], b[0], b[1])) n++; } return n; };
      const gC = mk('g', { class: 'co' }), placed = [], hit = (b, m) => placed.some((q) => b[0] < q[2] + m && b[2] > q[0] - m && b[1] < q[3] + m && b[3] > q[1] - m), inside = (b) => b[0] >= 4 && b[1] >= 4 && b[2] <= W - 4 && b[3] <= H - 4;
      airIn.forEach((o) => { const x = Math.max(60, Math.min(W - 60, X((o.b[0] + o.b[2]) / 2))), y = Math.max(20, Math.min(H - 20, Y((o.b[1] + o.b[3]) / 2))), F = small ? 9 : 11.5;
        cv.font = `700 ${F}px Arial`; const t = '✈ ' + o.n, w = cv.measureText(t).width + 8; placed.push([x - w / 2, y - F, x + w / 2, y + F * .6]); mk('text', { class: 'airt', x, y: y + F * .36, 'font-size': F }, gC).textContent = t; });
      const pt = svg.createSVGPoint(), inFill = (i, x, y) => { pt.x = x; pt.y = y; return PE[i].isPointInFill(pt); };
      const fs = small ? 9 : (W < 700 ? 11.5 : 13), area = (s) => (s.b0[2] - s.b0[0]) * (s.b0[3] - s.b0[1]);
      const order = D.subs.map((s, i) => i).filter((i) => act(D.subs[i])).sort((a, b) => (a === selI ? -1 : b === selI ? 1 : 0) || (area(D.subs[a]) - area(D.subs[b])));
      order.forEach((i) => { const s = D.subs[i], on = i === selI, big = s.n === 'Dallas CBD', F = on ? fs + 2 : big ? fs + 2.5 : fs; let ax = X(s.a[0]), ay = Y(s.a[1]);
        cv.font = `700 ${F}px Arial`; const txt = (small && s.m) || s.l, one = txt.replace(/\|/g, ' ').replace(' / ', '/').replace('/ ', '/');
        const pw = (s.b0[2] - s.b0[0]) * K * v.sc, ph = (s.b0[3] - s.b0[1]) * v.sc, px = small ? 5 : 8, py = small ? 4 : 6; let best = null;
        for (const lines of (txt.includes('|') ? [[one], txt.split('|')] : [[one]])) {
          const w = Math.max(...lines.map((t) => cv.measureText(t).width)) + 2 * px, h = lines.length * (F + 3) - 3 + 2 * py;
          const x0 = Math.max(6, X(s.b[0])), x1 = Math.min(W - 6, X(s.b[2])), y0 = Math.max(6, Y(s.b[3])), y1 = Math.min(H - 6, Y(s.b[1]));
          const onScr = ax > 10 && ay > 10 && ax < W - 10 && ay < H - 10, mx = onScr ? ax : (x0 + x1) / 2, my = onScr ? ay : (y0 + y1) / 2, cand = [];
          for (let u = 0; u <= 16; u++) for (let q = 0; q <= 14; q++) cand.push([x0 + (x1 - x0) * u / 16, y0 + (y1 - y0) * q / 14]); if (onScr) cand.push([ax, ay]);
          for (const c of cand) { const b = [c[0] - w / 2, c[1] - h / 2, c[0] + w / 2, c[1] + h / 2, 0]; if (!inside(b) || hit(b, 3)) continue;
            if (!(inFill(i, c[0], c[1]) && inFill(i, b[0] + 2, b[1] + 2) && inFill(i, b[2] - 2, b[1] + 2) && inFill(i, b[0] + 2, b[3] - 2) && inFill(i, b[2] - 2, b[3] - 2))) continue;
            const sc = roadHits(b) * 400 + Math.hypot(c[0] - mx, c[1] - my) + (lines.length > 1 ? 30 : 0); if (!best || sc < best.sc) best = { sc, b, lines, w, h }; }
          if (best && best.sc < 400) break; }
        if (!best && ax > -10 && ay > -10 && ax < W + 10 && ay < H + 10) {
          { // leader dot: inside the submarket and off the highways
            const dS = (x, y, q) => { const dx = q[2] - q[0], dy = q[3] - q[1], l = dx * dx + dy * dy || 1, u = Math.max(0, Math.min(1, ((x - q[0]) * dx + (y - q[1]) * dy) / l)); return Math.hypot(x - q[0] - u * dx, y - q[1] - u * dy); };
            const rD = (x, y) => { let mn = 1e9; for (const q of SG) mn = Math.min(mn, dS(x, y, q)); return mn; };
            if (rD(ax, ay) < 6) { let bst = null; const x0 = X(s.b0[0]), x1 = X(s.b0[2]), y0 = Y(s.b0[3]), y1 = Y(s.b0[1]);
              for (let u = 0; u <= 24; u++) for (let q = 0; q <= 24; q++) { const x = x0 + (x1 - x0) * u / 24, y = y0 + (y1 - y0) * q / 24; if (!inFill(i, x, y) || !inFill(i, x + 2, y) || !inFill(i, x - 2, y)) continue;
                const sc = Math.min(rD(x, y), 9) * 12 - Math.hypot(x - ax, y - ay); if (!bst || sc > bst[0]) bst = [sc, x, y]; }
              if (bst) { ax = bst[1]; ay = bst[2]; } } }
          const lines = txt.includes('|') && pw < 60 ? [one] : txt.split('|'), w = Math.max(...lines.map((t) => cv.measureText(t).width)) + 2 * px, h = lines.length * (F + 3) - 3 + 2 * py, gp = Math.max(12, Math.min(pw, ph) / 2 + 8);
          const off = { E: [gp + w / 2, 0], W: [-gp - w / 2, 0], S: [0, gp + h / 2], N: [0, -gp - h / 2], SW: [-gp * .7 - w / 2, gp * .7 + h / 2], SE: [gp * .7 + w / 2, gp * .7 + h / 2], NE: [gp * .7 + w / 2, -gp * .7 - h / 2], NW: [-gp * .7 - w / 2, -gp * .7 - h / 2] };
          for (const k of [s.h, 'E', 'W', 'S', 'N', 'SE', 'SW', 'NE', 'NW', 'C']) { if (!k) continue; const o = off[k] || [0, 0], b = [ax + o[0] - w / 2, ay + o[1] - h / 2, ax + o[0] + w / 2, ay + o[1] + h / 2, k === 'C' ? 0 : 1];
            if (inside(b) && !hit(b, 3)) { best = { b, lines, w, h }; break; } } }
        if (!best) return; const b = best.b; placed.push(b);
        if (b[4]) { const bx = Math.max(b[0], Math.min(b[2], ax)), by = Math.max(b[1], Math.min(b[3], ay)); mk('path', { class: 'ld', d: `M${f(ax)},${f(ay)}L${f(bx)},${f(by)}` }, gC); mk('circle', { class: 'ldot', cx: ax, cy: ay, r: big ? 4.5 : 3 }, gC); }
        if (on) mk('rect', { class: 'lbsel', x: b[0], y: b[1], width: best.w, height: best.h }, gC);
        best.lines.forEach((t, j) => { mk('text', { class: 'lt' + (on ? ' lts' : ''), opacity: selI >= 0 && !on ? .45 : 1, x: (b[0] + b[2]) / 2, y: b[1] + py + F * .8 + j * (F + 3), 'font-size': F }, gC).textContent = t; }); });
      // shields: one per route, eight at most, never on a label
      const sf = small ? 8.5 : 10, gap = Math.min(W, H) * .55, gS = mk('g', { class: 'co' }); let nS = 0;
      D.shields.slice().sort((a, b) => a[1] - b[1]).forEach(([name, tier, pts]) => { const mine = []; cv.font = `700 ${sf}px Arial`; const w = Math.max(cv.measureText(name).width + 10, sf + 12), h = sf + 8;
        pts.map((p) => [X(p[0]), Y(p[1])]).filter((p) => p[0] > w && p[1] > h && p[0] < W - w && p[1] < H - h).sort((p, q) => Math.hypot(p[0] - W / 2, p[1] - H / 2) - Math.hypot(q[0] - W / 2, q[1] - H / 2)).forEach((p) => {
          if (mine.length >= 1 || nS >= 8 || mine.some((m) => Math.hypot(m[0] - p[0], m[1] - p[1]) < gap)) return; const b = [p[0] - w / 2, p[1] - h / 2, p[0] + w / 2, p[1] + h / 2]; if (hit(b, 6)) return;
          nS++; placed.push(b); mine.push(p);
          if (tier === 1) { const l = b[0], r = b[2], t = b[1], m = p[0], bt = b[3] + 2; mk('path', { class: 'pill', d: `M${f(l)},${f(t + 1)}Q${f(m)},${f(t - 3)} ${f(r)},${f(t + 1)}L${f(r)},${f(t + h * .5)}Q${f(r)},${f(bt - 2)} ${f(m)},${f(bt)}Q${f(l)},${f(bt - 2)} ${f(l)},${f(t + h * .5)}Z` }, gS); }
          else mk('rect', { class: 'pill', x: b[0], y: b[1], width: w, height: h, rx: h / 2 }, gS);
          mk('text', { class: 'st', x: p[0], y: p[1] + sf * .36, 'font-size': sf }, gS).textContent = name; }); });
      gC.parentNode.appendChild(gC);
    }

    // zoom: animate from the last view when the selection changes
    const t = target(); cancelAnimationFrame(st.anim);
    const jump = !st.view || st.W !== W || st.H !== H || (window.matchMedia && matchMedia('(prefers-reduced-motion:reduce)').matches);
    st.W = W; st.H = H;
    if (jump) { st.view = t; paint(t, true); }
    else { const a = { ...st.view }, t0 = performance.now(), dur = 520;
      const step = (now) => { const u = Math.min(1, (now - t0) / dur), e = u < .5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2;
        st.view = { cx: a.cx + (t.cx - a.cx) * e, cy: a.cy + (t.cy - a.cy) * e, sc: Math.exp(Math.log(a.sc) + (Math.log(t.sc) - Math.log(a.sc)) * e) }; paint(st.view, u === 1); if (u < 1) st.anim = requestAnimationFrame(step); };
      st.anim = requestAnimationFrame(step); }
    // redraw on resize
    if (!el.__smqRO && window.ResizeObserver) { let lw = el.clientWidth, lh = el.clientHeight;
      el.__smqRO = new ResizeObserver(() => { if (el.clientWidth !== lw || el.clientHeight !== lh) { lw = el.clientWidth; lh = el.clientHeight; render(el); } }); el.__smqRO.observe(el); }
  }

  dash.draw('mapSvg', (el) => render(el));
  dash.draw('mapCap', (el) => {
    const r = window.smSel();
    if (!r) { el.textContent = '—'; return; }
    const m = document.querySelector('.smq'), st = m && m.parentElement && m.parentElement.__smq;
    el.textContent = r.view === 'metro' ? (st && st.mode === 'dfw' ? NAME.dfw : r.metro === 'Dallas/Fort Worth' ? NAME.dal : r.metro + ' overview') : r.name;
  });
})();
