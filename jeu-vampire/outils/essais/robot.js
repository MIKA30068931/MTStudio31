// robot joueur : vraies touches, vrai chemin
window.R = (() => { const g = window.__jeu, { J, touches: T } = g, D = g.defi, PAS = 1 / 30; let clics = 0;
  const E = () => D.E, d2 = (a, b = J) => Math.hypot(a.x - b.x, a.z - b.z), ec = (a) => Math.atan2(Math.sin(a), Math.cos(a));
  const lib = (x, z, y, m = 0.5) => { const s = g.appui(x, z, y); return Math.abs(s - y) > 0.62 || g.bloque(x, z, m, undefined, s) ? null : s; };
  const vus = (x, z, y = J.y) => { let n = 0; for (const f of g.figurants.liste) if (f.cone && f.vue && !f.mort && Math.abs(f.y - y) < 2.5 && (E().voit(f, { x, z, y }, f.vue + 1) || Math.hypot(f.x - x, f.z - z) < 1.6)) n++; return n; };
  function chemin(x, z, { cout, prudent, y } = {}) { // A* au pas de 45 cm, à travers les étages
    const q = 0.45, k = (i, j, h) => i + ',' + j + ',' + Math.round(h / 1.3), tas = [], vu = new Map(), pousse = (n) => { let i = tas.push(n) - 1; while (i && tas[(i - 1) >> 1].f > tas[i].f) { const p = (i - 1) >> 1; [tas[p], tas[i]] = [tas[i], tas[p]]; i = p; } }, tire = () => { const r = tas[0], l = tas.pop(); if (tas.length) { tas[0] = l; let i = 0; for (;;) { let m = i; for (const c of [2 * i + 1, 2 * i + 2]) if (c < tas.length && tas[c].f < tas[m].f) m = c; if (m === i) break; [tas[m], tas[i]] = [tas[i], tas[m]]; i = m; } } return r; };
    let best = null, n = 0; const h0 = (a, b, hy) => Math.hypot(a - x, b - z) + (y !== undefined && Math.abs(hy - y) > 2 ? 12 : 0);
    pousse({ x: J.x, z: J.z, y: J.y, g: 0, f: 0, i: 0, j: 0 });
    while (tas.length && n++ < 26000) { const c = tire(), id = k(c.i, c.j, c.y); if (vu.has(id)) continue; vu.set(id, 1); const h = h0(c.x, c.z, c.y); if (!best || h < best.h) { best = c; c.h = h; } if (h < 0.5) break;
      for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) { const i = c.i + a, j = c.j + b, X = J.x + i * q, Z = J.z + j * q, s = lib(X, Z, c.y); if (s === null || vu.has(k(i, j, s)) || (a && b && (lib(X, c.z, c.y) === null || lib(c.x, Z, c.y) === null))) continue; const w = Math.hypot(a, b) * q * (1 + (cout ? cout(X, Z, s) : 0) + (prudent && Math.hypot(X - J.x, Z - J.z) < 12 ? vus(X, Z, s) * 14 : 0)); pousse({ x: X, z: Z, y: s, g: c.g + w, f: c.g + w + h0(X, Z, s), i, j, p: c }); } }
    const r = []; for (let c = best; c; c = c.p) r.unshift(c); return { r, h: best.h }; }
  function pas(a, o = {}) { T.delete('KeyW'); T.delete('ShiftLeft'); J.auPas = !!o.lent; if (a !== null) { g.tourner(a + Math.PI); T.add('KeyW'); if (o.court) T.add('ShiftLeft'); } g.avancer(PAS); if (o.tick) o.tick(); }
  const attendre = (s, o = {}) => { for (let t = 0; t < s && !E()?.fini; t += PAS) { pas(null, o); if (o.jusqua?.()) return true; } return false; };
  function aller(p, o = {}) { let ch = null, t = 0, tc = 0, patience = 0; const max = o.max || 60;
    while (t < max && !E()?.fini) { const c = typeof p === 'function' ? p() : p; if (!c) return false; const x = c.x ?? c[0], z = c.z ?? c[1], y = c.y; if (Math.hypot(J.x - x, J.z - z) < (o.r || 0.5) && (y === undefined || Math.abs(J.y - y) < 1.6)) { return true; } if (o.jusqua?.()) return true;
      if (tc <= 0) { ch = chemin(x, z, { ...o, y }).r; tc = o.replan || 0.6; }
      while (ch.length > 1 && Math.hypot(ch[0].x - J.x, ch[0].z - J.z) < 0.3) ch.shift(); const n = ch[0], a = Math.atan2(n.x - J.x, n.z - J.z); let cap = a;
      if (o.prudent && patience < (o.patience || 9)) { const ici = vus(J.x, J.z), la = [0.9, 1.8].some((k) => vus(J.x + Math.sin(a) * k, J.z + Math.cos(a) * k)); if (la && !ici) { cap = null; patience += PAS; } else if (!la) patience = Math.max(0, patience - PAS / 2); }
      if (o.attend?.(J.x + Math.sin(a) * 0.9, J.z + Math.cos(a) * 0.9)) cap = null;
      const bruit = o.prudent && g.figurants.liste.some((f) => f.cone && !f.mort && d2(f) < 7.5 && Math.abs(f.y - J.y) < 2.5);
      pas(cap, { ...o, court: o.court && !bruit }); t += PAS; tc -= PAS; }
    return false; }
  const agir = () => { g.agir(); clics++; }, dos = (f) => Math.abs(ec(Math.atan2(J.x - f.x, J.z - f.z) - f.cap)) > 1.2;
  /** Prendre quelqu'un : hypnose si besoin, puis morsure ; tenir = durée de la prise. */
  function prendre(f, o = {}) { if (!E()?.fini && !f.mort && !o.sans) { const ok = () => d2(f) < 6.6 && g.J.y - f.y < 3 && E().vue(J, f, J.y); aller(() => f, { ...o, jusqua: ok, max: 40 }); for (let i = 0; i < 4 && !(f.sommeil > 0) && !E().fini && !f.mort; i++) { g.tourner(Math.atan2(f.x - J.x, f.z - J.z) + Math.PI); g.avancer(PAS); g.camera.position.set(J.x - (f.x - J.x), J.y + 2, J.z - (f.z - J.z)); D.hypnose(); attendre(1.5, { jusqua: () => f.sommeil > 0 }); } }
    aller(() => f, { ...o, r: 1.5, max: 25 }); if (E().fini || f.mort) return; if (o.tenir) T.add('KeyE'); agir(); if (o.tenir) { attendre(o.tenir); T.delete('KeyE'); } attendre(0.4); }
  /** Endort le garde le plus menaçant dès qu'il est à portée. */
  let repos = 0; const dormir = (e) => { repos -= PAS; if (repos > 0 || J.sang < 12) return; const f = g.figurants.liste.filter((q) => q.cone && !q.mort && !(q.sommeil > 0) && d2(q) < 7.3 && Math.abs(q.y - J.y) < 3 && e.vue(J, q, J.y)).sort((a, b) => d2(a) - d2(b))[0]; if (f) { D.hypnose(); repos = 1.45; } };
  const voler = (x, z, alt) => { if (!J.chauve) g.transformer(); for (let i = 0; i < 30 * 40 && !E()?.fini; i++) { T.delete('Space'); T.delete('KeyC'); if (J.alt < alt - 0.4) T.add('Space'); else if (J.alt > alt + 0.4) T.add('KeyC'); const loin = Math.hypot(x - J.x, z - J.z); if (loin < 0.5 && Math.abs(J.alt - alt) < 0.8) break; pas(loin < 0.4 || J.alt < alt - 6 ? null : Math.atan2(x - J.x, z - J.z)); } T.delete('Space'); T.delete('KeyC'); T.delete('KeyW'); };
  const lancer = (id) => { if (E()) D.quitter(); T.clear(); D.lancer(id); g.avancer(0.6); D.passer(); g.avancer(PAS); return E(); };
  const bilan = () => { const e = E(); const r = { fini: e.fini, fin: e.fin, t: +e.t.toFixed(1), sang: Math.round(J.sang), pos: [J.x, J.y, J.z].map((v) => +v.toFixed(1)), objectif: e.texte, vivants: e.vivants.length }; T.clear(); return r; };
  return { dormir, E, J, T, D, g, d2, ec, lib, vus, chemin, pas, attendre, aller, agir, dos, prendre, voler, lancer, bilan };
})();
