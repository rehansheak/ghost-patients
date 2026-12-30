// The same checks as ghost_patients/checks.py, for the web page. No network, no libraries.
const Ghost = (() => {
  const MAX_ROWS = 2000, MAX_COLUMNS = 25, MIN_ROWS = 300, FEW_LINKS = 0.05, HALF = 0.5, MANY_COPIES = 0.30;
  const DEEP_ROWS = 10000, DEEP_MIN = 500, IN_GROUP = 100, RANDOM = 2, FEW_COLUMNS = 8, IMPOSSIBLE = 0.01;
  const EMPTY = new Set(['', '#N/A', '#N/A N/A', '#NA', '-1.#IND', '-1.#QNAN', '-NaN', '-nan', '1.#IND', '1.#QNAN', '<NA>', 'N/A', 'NA', 'NULL', 'NaN', 'None', 'n/a', 'nan', 'null', 'inf', '-inf', 'Inf', '-Inf']);

  // ---- reading the file ----
  function split(text, sep, limit = Infinity) {
    const rows = []; let row = [], cell = '', quoted = false, i = text.charCodeAt(0) === 0xFEFF ? 1 : 0;
    for (; i < text.length; i++) {
      const ch = text[i];
      if (quoted) { if (ch === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else quoted = false; } else cell += ch; }
      else if (ch === '"' && cell === '') quoted = true;
      else if (ch === sep) { row.push(cell); cell = ''; }
      else if (ch === '\n' || ch === '\r') { if (ch === '\r' && text[i + 1] === '\n') i++; row.push(cell); cell = ''; if (row.length > 1 || row[0] !== '') rows.push(row); row = []; if (rows.length >= limit) return rows; }
      else cell += ch;
    }
    if (cell !== '' || row.length) { row.push(cell); rows.push(row); }
    return rows;
  }
  function parse(text) {
    let sep = ',', best = 0;
    for (const s of [',', ';', '\t', '|']) { const w = split(text, s, 20).map(r => r.length), k = w[0] > 1 && w.every(x => x === w[0]) ? w[0] + 1000 : w[0] || 0; if (k > best) { best = k; sep = s; } }
    const all = split(text, sep), head = all[0] || [], body = all.slice(1);
    const used = {}, names = head.map((h, i) => { let n = h.trim() || `column ${i + 1}`; if (used[n]) n = `${n} (${++used[n]})`; else used[n] = 1; return n; });
    return { rows: body.length, columns: names.map((name, i) => ({ name, cells: body.map(r => { const v = r[i] ?? ''; return EMPTY.has(v.trim()) ? null : v; }) })) };
  }
  const asNumber = v => { const s = v.trim(); return /^[+-]?(\d+\.?\d*|\.\d+)(e[+-]?\d+)?$/i.test(s) ? Number(s) : NaN; };

  // ---- a little statistics ----
  function random(seed) { return () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function lnGamma(x) { const g = [76.18009172947146, -86.50532032941677, 24.01409824083091, -1.231739572450155, .1208650973866179e-2, -.5395239384953e-5]; let y = x, s = 1.000000000190015; const t = x + 5.5 - (x + .5) * Math.log(x + 5.5); for (const c of g) s += c / ++y; return -t + Math.log(2.5066282746310005 * s / x); }
  function chiTail(x, k) { // chance of a chi-square value at least x with k degrees of freedom
    const a = k / 2, z = x / 2; if (z <= 0) return 1;
    if (z < a + 1) { let s = 1 / a, d = s, n = a; for (let i = 0; i < 2000; i++) { d *= z / ++n; s += d; if (d < s * 1e-14) break; } return Math.max(0, 1 - s * Math.exp(-z + a * Math.log(z) - lnGamma(a))); }
    let b = z + 1 - a, c = 1e300, d = 1 / b, h = d; for (let i = 1; i < 2000; i++) { const q = -i * (i - a); b += 2; d = 1 / (q * d + b || 1e-300); c = b + q / c || 1e-300; const e = d * c; h *= e; if (Math.abs(e - 1) < 1e-14) break; }
    return Math.exp(-z + a * Math.log(z) - lnGamma(a)) * h;
  }
  function flatChance(x) { // Kolmogorov-Smirnov test against an even spread from lowest to highest
    x = [...x].sort((a, b) => a - b); const n = x.length, lo = x[0], w = x[n - 1] - lo; let D = 0;
    for (let i = 0; i < n; i++) { const u = (x[i] - lo) / w; D = Math.max(D, (i + 1) / n - u, u - i / n); }
    const r = Math.sqrt(n), z = (r + .12 + .11 / r) * D; if (z < .2) return 1; let p = 0;
    for (let k = 1; k < 101; k++) p += 2 * (k % 2 ? 1 : -1) * Math.exp(-2 * k * k * z * z);
    return Math.min(1, Math.max(0, p));
  }

  // ---- the checks ----
  function prepare(t, most = MAX_ROWS) {
    let pick = null;
    if (t.rows > most) { const rnd = random(7), ix = Uint32Array.from({ length: t.rows }, (_, i) => i); for (let i = 0; i < most; i++) { const j = i + Math.floor(rnd() * (t.rows - i)); [ix[i], ix[j]] = [ix[j], ix[i]]; } pick = ix.slice(0, most); }
    const measured = [], groups = [];
    for (const c of t.columns) {
      const v = pick ? Array.from(pick, i => c.cells[i]) : c.cells, filled = v.filter(x => x !== null);
      if (filled.length < .5 * v.length) continue;
      const num = v.map(x => x === null ? NaN : asNumber(x)), good = num.filter(x => !Number.isNaN(x));
      const numeric = good.length > .99 * filled.length, distinct = new Set(numeric ? good : filled).size;
      if (distinct < 2) continue;
      if (distinct <= 12) { groups.push({ name: c.name, cells: numeric ? num.map(x => Number.isNaN(x) ? null : x) : v }); continue; }
      if (!numeric) continue;
      if (good.every(x => Number.isInteger(x)) && distinct > .95 * filled.length) continue; // a row number or a patient ID
      measured.push({ name: c.name, x: num });
    }
    return { measured: measured.slice(0, MAX_COLUMNS), groups: groups.slice(0, MAX_COLUMNS) };
  }
  function codes(col) {
    if (col.cells) { const m = new Map(); return { k: 0, c: col.cells.map(v => v === null ? -1 : (m.has(v) || m.set(v, m.size), m.get(v))), get size() { return m.size; } }; }
    const s = col.x.filter(v => !Number.isNaN(v)).sort((a, b) => a - b), q = p => { const h = (s.length - 1) * p, i = Math.floor(h); return s[i] + (h - i) * ((s[i + 1] ?? s[i]) - s[i]); };
    const edge = [...new Set([0, .2, .4, .6, .8, 1].map(q))];
    return { c: col.x.map(v => { if (Number.isNaN(v)) return -1; for (let i = 1; i < edge.length; i++) if (v <= edge[i]) return i - 1; return edge.length - 2; }), size: edge.length - 1 };
  }
  function links(measured, groups) {
    const cols = [...measured, ...groups], cs = cols.map(codes), pairs = [];
    for (let i = 0; i < cs.length; i++) for (let j = 0; j < i; j++) {
      const A = cs[i], B = cs[j], g = Array.from({ length: A.size }, () => new Float64Array(B.size)); let n = 0;
      for (let r = 0; r < A.c.length; r++) if (A.c[r] >= 0 && B.c[r] >= 0) { g[A.c[r]][B.c[r]]++; n++; }
      if (n < 200) continue;
      const sum = a => a.reduce((x, y) => x + y, 0), rows = g.filter(r => sum(r) >= 10), keep = [...Array(B.size).keys()].filter(k => sum(g.map(r => r[k])) >= 10);
      if (rows.length < 2 || keep.length < 2) continue;
      const m = rows.map(r => keep.map(k => r[k])), rs = m.map(sum), cc = keep.map((_, k) => sum(m.map(r => r[k]))), N = sum(rs);
      if (rs.some(v => !v) || cc.some(v => !v)) continue;
      let x = 0; m.forEach((r, a) => r.forEach((o, b) => { const e = rs[a] * cc[b] / N; x += (o - e) ** 2 / e; }));
      pairs.push({ i, j, p: chiTail(x, (rs.length - 1) * (cc.length - 1)), strength: Math.sqrt(x / N / (Math.min(rs.length, cc.length) - 1)) });
    }
    pairs.sort((a, b) => a.p - b.p); let last = 0; pairs.forEach((q, k) => { if (q.p <= .01 * (k + 1) / pairs.length) last = k + 1; });
    pairs.forEach((q, k) => { q.linked = k < last; });
    return { names: cols.map(c => c.name), pairs, share: pairs.length ? last / pairs.length : NaN };
  }
  function flat(measured) {
    const rnd = random(11), out = [];
    for (const c of measured) {
      let x = c.x.filter(v => !Number.isNaN(v)); const u = [...new Set(x)].sort((a, b) => a - b);
      if (x.length < 200 || u.length < 20) continue;
      let step = Infinity; for (let i = 1; i < u.length; i++) step = Math.min(step, u[i] - u[i - 1]);
      if ((u[u.length - 1] - u[0]) / step < 5000) x = x.map(v => v + rnd() * step);
      if (flatChance(x) > .01) out.push(c.name);
    }
    return out;
  }
  function even(groups) {
    return groups.filter(g => { const m = new Map(); let n = 0; for (const v of g.cells) if (v !== null) { m.set(v, (m.get(v) || 0) + 1); n++; } if (n < 200) return false; const e = n / m.size; let x = 0; for (const o of m.values()) x += (o - e) ** 2 / e; return chiTail(x, m.size - 1) > .01; }).map(g => g.name);
  }
  function copies(t) {
    const keep = t.columns.filter(c => new Set(c.cells).size <= .95 * t.rows); if (!keep.length) return { share: 0, used: 0 };
    const seen = new Set(); let d = 0; for (let r = 0; r < t.rows; r++) { const k = keep.map(c => c.cells[r] === null ? '\u0000' : c.cells[r]).join('\u0001'); if (seen.has(k)) d++; else seen.add(k); } return { share: d / t.rows, used: keep.length };
  }

  // Measurements that behave like a random number generator, even inside groups. See random_columns() in checks.py.
  function evenness(x, rnd) {
    const m = new Map(); for (const v of x) m.set(v, (m.get(v) || 0) + 1);
    const u = [...m.keys()].sort((a, b) => a - b), n = x.length; if (u.length < 4) return null;
    if (u.length <= 40 && n / u.length >= 8) { const e = n / u.length; let c = 0; for (const o of m.values()) c += (o - e) ** 2 / e; return chiTail(c, u.length - 1); }
    let step = Infinity; for (let i = 1; i < u.length; i++) step = Math.min(step, u[i] - u[i - 1]);
    return flatChance((u[u.length - 1] - u[0]) / step < 5000 ? x.map(v => v + rnd() * step) : x);
  }
  function tied(a, b, group, inside) {
    let total = 0, freedom = 0; const sum = v => v.reduce((x, y) => x + y, 0);
    for (const g of inside) {
      const m = Array.from({ length: a.size }, () => new Float64Array(b.size)); let n = 0;
      for (let r = 0; r < group.length; r++) if (group[r] === g && a.c[r] >= 0 && b.c[r] >= 0) { m[a.c[r]][b.c[r]]++; n++; }
      if (n < IN_GROUP) continue;
      const keep = [...Array(b.size).keys()].filter(k => sum(m.map(r => r[k])) >= 10), k = m.filter(r => sum(r) >= 10).map(r => keep.map(j => r[j]));
      if (k.length < 2 || keep.length < 2) continue;
      const rs = k.map(sum), cs = keep.map((_, j) => sum(k.map(r => r[j]))), N = sum(rs); if (rs.some(v => !v) || cs.some(v => !v)) continue;
      k.forEach((r, i) => r.forEach((o, j) => { const e = rs[i] * cs[j] / N; total += (o - e) ** 2 / e; })); freedom += (rs.length - 1) * (cs.length - 1);
    }
    return freedom ? chiTail(total, freedom) : null;
  }
  function randomColumns(t) {
    let best = { names: [], held: null }; if (t.rows < DEEP_MIN) return best;
    const { measured, groups } = prepare(t, DEEP_ROWS); if (measured.length < 2) return best;
    const n = measured[0].x.length, rnd = random(31), mc = measured.map(codes), gc = groups.map(codes);
    for (let h = -1; h < groups.length; h++) {
      const group = h < 0 ? new Array(n).fill(0) : gc[h].c, size = new Map(); for (const g of group) if (g >= 0) size.set(g, (size.get(g) || 0) + 1);
      const inside = [...size.keys()].filter(g => size.get(g) >= IN_GROUP); if (inside.reduce((a, g) => a + size.get(g), 0) < .8 * n || (h >= 0 && inside.length < 2)) continue;
      const found = [];
      measured.forEach((c, i) => {
        if (new Set(c.x.filter(v => !Number.isNaN(v))).size < 8) return;
        const parts = inside.map(g => c.x.filter((v, r) => group[r] === g && !Number.isNaN(v))), ev = parts.map(p => p.length >= IN_GROUP ? evenness(p, rnd) : null);
        if (ev.includes(null) || Math.min(...ev) * ev.length < .001) return;
        const ties = [...mc.filter((_, j) => j !== i), ...gc.filter((_, j) => j !== h)].map(o => tied(mc[i], o, group, inside)).filter(p => p !== null);
        if (ties.length >= 2 && Math.min(...ties) * ties.length >= .01) found.push(c.name);
      });
      if (found.length > best.names.length) best = { names: found, held: h < 0 ? null : groups[h].name };
    }
    return best;
  }

  // Things a body cannot do.
  function impossible(t) {
    const get = re => { for (const c of t.columns) if (re.test(c.name)) { const x = c.cells.map(v => v === null ? NaN : asNumber(v)); if (x.filter(v => !Number.isNaN(v)).length > .5 * x.length) return x; } return null; };
    const out = [], add = (a, wrong, text) => { let both = 0, off = 0; for (let i = 0; i < t.rows; i++) if (a.every(x => !Number.isNaN(x[i]))) { both++; if (wrong(i)) off++; } if (both) out.push({ off, both, text }); };
    const hi = get(/systolic|sys_?bp|\bsbp|^ap_hi$/i), lo = get(/diastolic|dia_?bp|\bdbp|^ap_lo$/i);
    if (hi && lo) add([hi, lo], i => lo[i] >= hi[i], 'have a lower blood pressure number as high as the upper one, or higher');
    const H = get(/^height/i), W = get(/^weight/i), B = get(/^bmi$/i);
    if (H && W && B) { const s = H.filter(v => !Number.isNaN(v)).sort((a, b) => a - b), mid = s[s.length >> 1]; if (mid > 1 && mid < 250) { const k = mid > 3 ? 100 : 1; add([H.map(v => v > 0 ? v : NaN), W, B], i => Math.abs(W[i] / (H[i] / k) ** 2 - B[i]) > 2, 'have a BMI that does not match their height and weight'); } }
    return out;
  }
  // Links a real body can't help having. Names and limits are the same as in checks.py, where they are explained.
  const MEASURES = {
    "upper blood pressure": /systolic|sys_?bp|\bsbp|^ap_hi$|^sys$|8480-6/i,
    "lower blood pressure": /diastolic|dia_?bp|\bdbp|^ap_lo$|^dia$|8462-4/i,
    "height": /^height|8302-2|bmxht$/i,
    "weight": /^weight|29463-7|bmxwt$/i,
    "BMI": /^bmi$|bmxbmi|39156-5|body.?mass/i,
    "waist": /^waist(?!.?(to|hip|height))|bmxwaist/i,
    "total cholesterol": /^(total.?)?chol(es(terol)?)?(.?total)?$|totchol|lbxtc$|2093-3/i,
    "LDL": /^ldl|cholesterol.?ldl|ldl.?chol|18262-6|lbdldl$/i,
    "HDL": /^hdl|cholesterol.?hdl|hdl.?chol|2085-9|lbdhdd$/i,
    "triglycerides": /^triglycer|^trig$|2571-8|lbxtr$/i,
    "blood sugar": /glucose|blood.?sugar|2339-0|lbxglu$/i,
    "HbA1c": /a1c|glycohemo|4548-4|lbxgh$/i,
    "AST": /^s?ast$|aspartate|\bsgot|lbxsassi|1920-8/i,
    "ALT": /^s?alt$|alanine|alamine|\bsgpt|lbxsatsi|1742-6/i,
    "hemoglobin": /^ha?emoglobin(_|$| )|^hgb$|^hb$|^hemo$|\b718-7|lbxhgb/i,
    "hematocrit": /^ha?ematocrit|^hct$|^pcv$|4544-3|lbxhct/i,
    "red cells": /^rbc$|^rc$|^red.?(blood.?)?cells?|789-8|lbxrbcsi/i,
    "cell size (MCV)": /^mcv$|mean corpuscular volume|787-2|lbxmcvsi/i,
    "creatinine": /^(serum.?)?creatinine|^sc$|2160-0|lbxscr$/i,
    "urea": /^bun|blood.?urea|^bu$|urea.?nitrogen|3094-0|lbxsbu$/i };
  const LINKS = [["upper blood pressure", "lower blood pressure", 0.15], ["height", "weight", 0.17], ["weight", "BMI", 0.33], ["waist", "BMI", 0.33], ["waist", "weight", 0.38], ["total cholesterol", "LDL", 0.45], ["triglycerides", "HDL", -0.22], ["blood sugar", "HbA1c", 0.16], ["AST", "ALT", 0.35], ["hemoglobin", "hematocrit", 0.47], ["hemoglobin", "red cells", 0.28], ["creatinine", "urea", 0.16]], BROKEN = 2, SIZES = { height: 250, weight: 700 };
  function recognize(t) {
    const out = {}, taken = new Set();
    for (const what in MEASURES) for (const c of t.columns) {
      if (taken.has(c) || !MEASURES[what].test(c.name.trim())) continue;
      const x = c.cells.map(v => { const n = v === null ? NaN : asNumber(v); return n > 0 ? n : NaN; }), ok = x.filter(v => !Number.isNaN(v));
      if (SIZES[what] && ok.length && ok.sort((a, b) => a - b)[Math.floor(.95 * (ok.length - 1))] > SIZES[what]) continue;   // survey weights are not body weights
      if (ok.length >= MIN_ROWS && new Set(ok).size >= 10) { out[what] = x; taken.add(c); break; }
    }
    return out;
  }
  function ranks(v) { const o = v.map((_, i) => i).sort((a, b) => v[a] - v[b]), r = new Float64Array(v.length); for (let i = 0; i < o.length;) { let j = i; while (j < o.length && v[o[j]] === v[o[i]]) j++; for (let k = i; k < j; k++) r[o[k]] = (i + j - 1) / 2; i = j; } return r; }
  function rankCorrelation(a, b) { const p = ranks(a), q = ranks(b), m = (a.length - 1) / 2; let x = 0, y = 0, z = 0; for (let i = 0; i < p.length; i++) { x += (p[i] - m) * (q[i] - m); y += (p[i] - m) ** 2; z += (q[i] - m) ** 2; } return y && z ? x / Math.sqrt(y * z) : 0; }
  function bodyLinks(t) {
    const x = recognize(t), has = (...k) => k.every(w => x[w]), out = [];
    const pairs = LINKS.filter(([a, b]) => has(a, b)).map(([a, b, limit]) => [`${a} and ${b}`, x[a], x[b], limit]);
    if (has('total cholesterol', 'LDL', 'HDL', 'triglycerides')) pairs.push(['LDL and the formula it comes from', x.LDL, x.LDL.map((_, i) => x['total cholesterol'][i] - x.HDL[i] - x.triglycerides[i] / 5), .5]);
    if (has('cell size (MCV)', 'hematocrit', 'red cells')) pairs.push(['MCV and the formula it comes from', x['cell size (MCV)'], x.hematocrit.map((v, i) => v / x['red cells'][i]), .5]);
    for (const [name, a, b, limit] of pairs) {
      const ok = a.map((_, i) => i).filter(i => !Number.isNaN(a[i]) && !Number.isNaN(b[i])); if (ok.length < MIN_ROWS) continue;
      const r = rankCorrelation(ok.map(i => a[i]), ok.map(i => b[i]));
      out.push({ name, r, n: ok.length, broken: Math.abs(limit) - r * Math.sign(limit) > 2.6 / Math.sqrt(ok.length) });
    }
    return out;
  }

  // Where did the table come from? Same rules as source.py.
  const QUESTIONS = {"who": "Does it name the people or the hospital who collected it?", "when": "Does it say where and when the people were measured?", "how": "Does it say how each column was measured, with units?", "permission": "Does it mention an ethics approval, consent, or a public survey?", "paper": "Did the people who collected it write about it themselves? Papers that only used the file don't count.", "original": "Can you get to the original source, and not only a copy?"};
  const BAD = new Set(["Doesn't add up medically", "Looks generated", "Padded with invented rows", "Some columns look generated"]);
  function risk(verdict, answers) {
    const no = Object.keys(QUESTIONS).filter(q => !answers[q]);
    if (BAD.has(verdict)) return ['High', 'The numbers themselves have a problem. A good source can explain one, so ask them before you use it.'];
    if (no.includes('who')) return ['High', 'Nobody is named, so there is nobody to ask. That matters more than how good the numbers look.'];
    if (verdict === 'Look closer') return ['Medium', 'The numbers show one strong sign. The people who collected it should be able to explain it.'];
    if (no.length >= 2) return ['Medium', `${no.length} of ${Object.keys(QUESTIONS).length} questions have no answer yet.`];
    return ['Low', 'The numbers look normal and somebody stands behind them. Low is not zero: write to them if a lot depends on it.'];
  }
  const endless = measured => measured.filter(c => { const x = c.x.filter(v => !Number.isNaN(v)); return x.length && x.filter(v => Math.abs(v - Math.round(v * 1e5) / 1e5) > 1e-9).length / x.length > .9; }).map(c => c.name);

  // Rows that sit exactly between two other rows: how SMOTE pads a small group. See blended_rows() in checks.py.
  const SPACING = x => { x = Math.abs(x); return x < 1e-300 ? 0 : Math.pow(2, Math.floor(Math.log2(x)) - 52); };
  function places(x) { for (let k = 0; k < 13; k++) { const m = 10 ** k; let ok = 0; for (const v of x) if (Math.abs(v - Math.round(v * m) / m) <= 4 * SPACING(v) + 1e-14) ok++; if (ok / x.length > .995) return k; } return 13; }
  function corr(a, b) { const n = a.length; let ma = 0, mb = 0; for (let i = 0; i < n; i++) { ma += a[i]; mb += b[i]; } ma /= n; mb /= n; let ab = 0, aa = 0, bb = 0; for (let i = 0; i < n; i++) { const u = a[i] - ma, v = b[i] - mb; ab += u * v; aa += u * u; bb += v * v; } return Math.abs(ab / Math.sqrt(aa * bb)); }
  function ranks(a) { const o = [...a.keys()].sort((i, j) => a[i] - a[j]), r = new Float64Array(a.length); for (let i = 0; i < o.length;) { let j = i; while (j + 1 < o.length && a[o[j + 1]] === a[o[i]]) j++; for (let k = i; k <= j; k++) r[o[k]] = (i + j) / 2; i = j + 1; } return r; }
  function blended(t, look = 200, pool = 10000) {
    const rnd = random(23), none = { share: NaN, used: 0 }; let ix = [...Array(t.rows).keys()];
    if (t.rows > pool) { for (let i = 0; i < pool; i++) { const j = i + Math.floor(rnd() * (t.rows - i)); [ix[i], ix[j]] = [ix[j], ix[i]]; } ix = ix.slice(0, pool); }
    let cols = [];
    for (const c of t.columns) { const x = ix.map(i => c.cells[i] === null ? NaN : asNumber(c.cells[i])), good = x.filter(v => !Number.isNaN(v)), d = new Set(good).size; if (good.length < .95 * x.length || d < 3 || (d > .95 * good.length && good.every(Number.isInteger))) continue; cols.push({ x, d }); }
    if (cols.length < 4) return none;
    let rows = ix.map((_, i) => i).filter(i => cols.every(c => !Number.isNaN(c.x[i]))); const seen = new Set(); rows = rows.filter(i => { const k = cols.map(c => c.x[i]).join(); return !seen.has(k) && seen.add(k); });
    const n = rows.length; if (n < 200) return none;
    const kept = [];
    for (const c of cols) { c.v = Float64Array.from(rows, i => c.x[i]); if (new Set(c.v).size < 2) continue; c.r = ranks(c.v); if (kept.every(k => corr(c.v, k.v) < .98 && corr(c.r, k.r) < .98)) kept.push(c); }
    const m = kept.length; if (m < 4) return none;
    for (const c of kept) { const mu = c.v.reduce((a, b) => a + b, 0) / n; c.sd = Math.sqrt(c.v.reduce((a, b) => a + (b - mu) ** 2, 0) / n); const k = places(c.v); c.lo = .5 * 10 ** -k / c.sd + 1e-13; c.hi = k === 0 ? 2 * c.lo : c.lo; c.z = c.v.map(v => v / c.sd); c.u = new Set(c.v).size; }
    const [P, Q] = [...kept].sort((a, b) => b.u - a.u), test = Math.min(look, n), order = [...Array(n).keys()]; for (let i = 0; i < test; i++) { const j = i + Math.floor(rnd() * (n - i)); [order[i], order[j]] = [order[j], order[i]]; }
    let hits = 0, example = null;
    for (const r of order.slice(0, test)) {
      const far = []; for (let i = 0; i < n; i++) { const a = P.z[i] - P.z[r], b = Q.z[i] - Q.z[r]; if (Math.abs(a) > P.lo && Math.abs(b) > Q.lo) far.push({ i, th: Math.atan2(b, a), tol: (P.hi + Q.hi) / Math.hypot(a, b) + 1e-12 }); }
      far.sort((a, b) => a.th - b.th); const th = Float64Array.from(far, f => f.th), at = v => { let l = 0, h = th.length; while (l < h) { const k = (l + h) >> 1; if (th[k] < v) l = k + 1; else h = k; } return l; };
      let tried = 0, found = false;
      for (const f of far) {
        if (f.th > 0 || found || tried > 200000) break;
        for (let k = at(f.th + Math.PI - f.tol); k < th.length && th[k] <= f.th + Math.PI + f.tol; k++) {
          if (++tried > 200000) break; const g = far[k].i; let low = -Infinity, high = Infinity, fits = true; const odds = new Map();
          for (const c of kept) { const A = c.z[f.i] - c.z[r], B = c.z[g] - c.z[r], V = B - A;
            if (Math.abs(V) > 1e-9) { const e1 = (-c.lo - A) / V, e2 = (c.hi - A) / V; low = Math.max(low, Math.min(e1, e2)); high = Math.min(high, Math.max(e1, e2)); if (low > high) { fits = false; break; } if (Math.abs(A) > c.lo && Math.abs(B) > c.lo) { const step = (V * c.sd).toFixed(6); if (!odds.has(step)) odds.set(step, Math.log10(Math.min(1, (c.lo + c.hi) / Math.abs(V)))); } }
            else if (Math.abs(A) > c.hi) { fits = false; break; } }
          if (!fits || high <= .02 || low >= .98 || odds.size < 4) continue;
          const o = [...odds.values()]; if (o.reduce((a, b) => a + b, 0) - Math.min(...o) + 2 * Math.log10(n) < -9) { hits++; found = true; example ??= { row: ix[rows[r]] + 1, one: ix[rows[f.i]] + 1, two: ix[rows[g]] + 1, part: (Math.max(low, 0) + Math.min(high, 1)) / 2 }; break; }
        }
      }
    }
    return { share: hits / test, used: m, example };
  }

  function inspect(t) {
    const { measured, groups } = prepare(t), web = links(measured, groups), nm = measured.length, ng = groups.length, f = [], pct = x => `${Math.round(x * 100)}%`;
    const enough = web.pairs.length >= 6;
    if (enough) f.push({ check: 'Nothing is related', flagged: web.share < FEW_LINKS, text: `${pct(web.share)} of ${web.pairs.length} column pairs are related.` });
    const fl = flat(measured); if (nm >= 3) f.push({ check: 'Flat measurements', flagged: fl.length >= 3 && fl.length / nm >= HALF, text: `${fl.length} of ${nm} measurements are spread evenly from lowest to highest.`, columns: fl });
    const ev = even(groups); if (ng >= 3) f.push({ check: 'Equal groups', flagged: ev.length >= 3 && ev.length / ng >= HALF, text: `${ev.length} of ${ng} categories have the same number of people in every group.`, columns: ev });
    const lo = endless(measured); if (nm >= 3) f.push({ check: 'Endless decimals', flagged: lo.length >= 3 && lo.length / nm >= HALF, text: `${lo.length} of ${nm} measurements carry six or more decimals.`, columns: lo });
    if (t.rows >= DEEP_MIN && nm >= 2) { const q = randomColumns(t); f.push({ check: 'Random columns', flagged: q.names.length >= RANDOM, text: `${q.names.length} of ${nm} measurements look like random numbers${q.held ? ` among people with the same ${q.held}` : ''}: spread evenly, and unrelated to every other column.`, columns: q.names }); }
    const bl = bodyLinks(t), bad = bl.filter(q => q.broken); if (bl.length) f.push({ check: 'Medical links', flagged: bad.length > 0, text: `${bad.length} of ${bl.length} links that every real body has are missing here.`, columns: bad.map(q => `${q.name} (${q.r.toFixed(2)})`) });
    const cp = copies(t); f.push({ check: 'Copied rows', flagged: cp.share >= MANY_COPIES && cp.used >= FEW_COLUMNS, text: `${pct(cp.share)} of rows repeat an earlier row once ID columns are ignored.${cp.share >= MANY_COPIES && cp.used < FEW_COLUMNS ? ` With only ${cp.used} columns to compare, some of that can be luck.` : ''}` });
    for (const q of impossible(t)) f.push({ check: "Can't be true", flagged: q.off / q.both >= IMPOSSIBLE, text: `${q.off.toLocaleString('en-US')} of ${q.both.toLocaleString('en-US')} people ${q.text}.` });
    const mix = t.rows < MIN_ROWS ? { share: NaN } : blended(t), num = x => x.toLocaleString('en-US');
    if (!Number.isNaN(mix.share)) f.push({ check: 'Blended rows', flagged: mix.share >= .05, text: `${pct(mix.share)} of the rows tested sit exactly between two other rows.${mix.example ? ` Row ${num(mix.example.row)} is ${pct(mix.example.part)} of the way from row ${num(mix.example.one)} to row ${num(mix.example.two)} in every number.` : ''}` });
    const s = new Set(f.filter(x => x.flagged).map(x => x.check));
    const verdict = t.rows < MIN_ROWS ? 'Too few rows to tell' : s.has('Nothing is related') && s.size >= 2 ? 'Looks generated' : bad.length >= BROKEN ? "Doesn't add up medically" : s.has('Blended rows') ? 'Padded with invented rows' : s.has('Random columns') ? 'Some columns look generated' : s.has('Nothing is related') || s.has('Flat measurements') || s.has('Medical links') ? 'Look closer' : !enough ? 'Not enough columns to tell' : 'No sign found';
    return { rows: t.rows, columns: t.columns.length, verdict, findings: f, web, used: nm + ng };
  }
  return { parse, inspect, blended, randomColumns, impossible, bodyLinks, risk, QUESTIONS, chiTail, flatChance, random };
})();
if (typeof module !== 'undefined') module.exports = Ghost;
