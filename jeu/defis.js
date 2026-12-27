// Défis de course : épreuves, tracés, rivaux et médailles (sans affichage).
export const DEFIS = [
  { id: 'duel', type: 'course', nom: 'Duel au feu vert', texte: 'Un contre un, le premier au bout gagne tout.',
    portes: [[2, 3], [4, 3], [4, 1], [1, 1], [1, 4], [3, 4], [3, 1]], rivaux: 1, force: 0.9 },
  { id: 'boucle', type: 'course', nom: 'Boucle du marché', texte: 'Trois tours du centre contre trois rivaux.',
    portes: [[1, 1], [3, 1], [3, 3], [1, 3]], boucle: true, tours: 3, rivaux: 3, force: 0.96 },
  { id: 'express', type: 'chrono', nom: 'Livraison express', texte: 'Contre-la-montre au milieu de la circulation.',
    portes: [[2, 1], [4, 1], [4, 4], [1, 4], [1, 2], [0, 2], [0, 0], [3, 0], [3, 3], [1, 3]] },
  { id: 'derive', type: 'derive', nom: 'Maître du dérapage', texte: '60 secondes pour marquer un maximum en glisse. Un choc annule la série.',
    portes: [[2, 3], [2, 4]], duree: 60, seuils: [3000, 7000, 12000] },
  { id: 'radar', type: 'radar', nom: 'Radar du front de mer', texte: 'Franchis la porte le plus vite possible.',
    portes: [[5, 0], [5, 4]], seuils: [170, 190, 210] },
  { id: 'nuit', type: 'course', nom: 'Grand Prix de minuit', texte: 'Trois longs tours de nuit contre les meilleurs.',
    portes: [[5, 1], [5, 4], [3, 4], [3, 2], [1, 2], [1, 0], [4, 0], [4, 1]], boucle: true, tours: 3, rivaux: 3, force: 1.04, nuit: true },
];
export const MEDAILLES = ['', '🥉', '🥈', '🥇'];

const CORDE = 11; // début du virage avant le carrefour, en mètres

// Trajectoire échantillonnée tous les mètres environ, avec l'abscisse de chaque porte
export function tracer(rues, defi) {
  const p = defi.portes, liste = [];
  for (let t = 0; t < (defi.boucle ? defi.tours : 1); t++) liste.push(...p);
  if (defi.boucle) liste.push(p[0]);
  const noeuds = liste.map(([i, j]) => [rues[i], rues[j]]);
  const dir = (a, b) => { const d = Math.hypot(b[0] - a[0], b[1] - a[1]); return [(b[0] - a[0]) / d, (b[1] - a[1]) / d]; };
  const n = noeuds.length, avant = dir(noeuds[n - 2], noeuds[n - 1]);
  // au-delà de l'arrivée : tour suivant, ou tout droit
  const suite = defi.boucle ? noeuds[1] : [noeuds[n - 1][0] + avant[0] * 45, noeuds[n - 1][1] + avant[1] * 45];
  const tous = [...noeuds, suite];
  const pts = [], portes = [0];
  let s = 0;
  const ajouter = (x, z) => {
    if (pts.length) {
      const q = pts[pts.length - 1], d = Math.hypot(x - q.x, z - q.z);
      if (d < 0.01) return;
      s += d;
    }
    pts.push({ x, z, s });
  };
  let depart = noeuds[0];
  for (let k = 1; k < tous.length; k++) {
    const a = tous[k - 1], b = tous[k], d = dir(a, b), fin = k === tous.length - 1;
    const bout = [b[0] - d[0] * CORDE, b[1] - d[1] * CORDE], m = Math.ceil(Math.hypot(bout[0] - depart[0], bout[1] - depart[1]));
    for (let u = 0; u <= m; u++) ajouter(depart[0] + (bout[0] - depart[0]) * u / m, depart[1] + (bout[1] - depart[1]) * u / m);
    if (fin) break;
    const e = dir(b, tous[k + 1]), sortie = [b[0] + e[0] * CORDE, b[1] + e[1] * CORDE];
    for (let u = 1; u <= 20; u++) {
      const t = u / 20, w = 1 - t;
      ajouter(w * w * bout[0] + 2 * w * t * b[0] + t * t * sortie[0], w * w * bout[1] + 2 * w * t * b[1] + t * t * sortie[1]);
      if (u === 10) portes.push(s);
    }
    depart = sortie;
  }
  pts.forEach((q, i) => {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)];
    q.cap = Math.atan2(b.x - a.x, b.z - a.z);
  });
  pts.forEach((q, i) => {
    const a = pts[Math.max(0, i - 2)], b = pts[Math.min(pts.length - 1, i + 2)];
    const v = Math.atan2(Math.sin(b.cap - a.cap), Math.cos(b.cap - a.cap));
    q.courbure = Math.abs(v) / Math.max(0.5, b.s - a.s);
  });
  return { noeuds, portes, pts, total: portes[n - 1] };
}

// point de la trajectoire à l'abscisse s, décalé vers la droite
export function situer(trace, s, decalage = 0, i = 0) {
  const { pts } = trace;
  while (i < pts.length - 2 && pts[i + 1].s <= s) i++;
  const a = pts[i], b = pts[i + 1], t = Math.max(0, Math.min(1, (s - a.s) / (b.s - a.s)));
  const cap = a.cap + Math.atan2(Math.sin(b.cap - a.cap), Math.cos(b.cap - a.cap)) * t;
  return { x: a.x + (b.x - a.x) * t - Math.cos(cap) * decalage, z: a.z + (b.z - a.z) * t + Math.sin(cap) * decalage, cap, i };
}

// place de départ : grille par rangées de deux
export const grille = (rang) => ({ s: 24 - 7 * Math.floor(rang / 2), decalage: rang % 2 ? -2.6 : 2.6 });

export function creerRival(trace, force, rang) {
  const place = grille(rang), accel = 13 * force, vmax = 47 * force, { pts } = trace;
  const limite = pts.map((p) => Math.min(vmax, Math.sqrt((15 * force) / Math.max(p.courbure, 1e-4))));
  for (let i = pts.length - 2; i >= 0; i--) { // freinage anticipé
    limite[i] = Math.min(limite[i], Math.sqrt(limite[i + 1] ** 2 + 2 * 17 * force * (pts[i + 1].s - pts[i].s)));
  }
  const arret = trace.total + 25 - 7 * rang;
  return {
    s: place.s, v: 0, i: 0, decalage: place.decalage, temps: null, ...situer(trace, place.s, place.decalage),
    avancer(dt, temps, sJoueur = this.s) {
      // l'écart avec le joueur ajuste un peu le rythme, pour garder du suspense
      const ecart = this.s - sJoueur, elan = ecart > 50 ? 0.9 : ecart < -50 ? 1.07 : 1;
      let but = limite[this.i] * elan;
      if (this.temps !== null) but = Math.min(but, Math.sqrt(2 * 14 * Math.max(0, arret - this.s)));
      this.v += Math.max(-26 * dt, Math.min(accel * (1 - this.v / (vmax * 1.25)) * dt, but - this.v));
      this.v = Math.max(0, this.v);
      this.s += this.v * dt;
      if (this.temps === null && this.s >= trace.total) this.temps = temps;
      Object.assign(this, situer(trace, this.s, this.decalage, this.i));
    },
  };
}

// temps d'un pilote automatique seul sur le tracé : sert d'étalon aux médailles
export function tempsEtalon(trace, force) {
  const r = creerRival(trace, force, 0);
  let t = 0;
  while (r.temps === null && t < 600) r.avancer(1 / 60, t += 1 / 60);
  return r.temps;
}

export const seuilsChrono = (trace) => [0.72, 0.86, 1].map((f) => Math.ceil(tempsEtalon(trace, f)));

// 0 = rien, 1 = bronze, 2 = argent, 3 = or
export function medaille(defi, valeur, seuils) {
  if (defi.type === 'course') return defi.rivaux === 1 ? (valeur === 1 ? 3 : 0) : Math.max(0, 4 - valeur);
  const mieux = defi.type === 'chrono' ? (s) => valeur <= s : (s) => valeur >= s;
  return seuils.filter(mieux).length;
}
