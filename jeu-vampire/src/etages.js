// Le château sur deux niveaux : planchers, escaliers, plafonds, pièces, et ce que chacune laisse voir.
import niveau from '../assets/niveau.json';
import { solY, tronc, eau } from './foret.js';

export const ETAGE = niveau.etage; // hauteur du plancher de l'étage
const RDC = [-20, 4.9], HAUT = [4.9, 10.45];
export const SALLES = {
  crypte: { nom: 'La Crypte', r: [-7, 9, 7, 21], y: RDC },
  hall: { nom: 'La Grande Salle', r: [-12, -9, 12, 9], y: [-20, 10.45], texte: 'Le banquet est servi. Deux escaliers, de part et d’autre, montent au balcon et aux appartements.' },
  biblio: { nom: 'La Bibliothèque', r: [-30, -9, -12, 9], y: RDC },
  chapelle: { nom: 'La Chapelle', r: [12, -9, 30, 9], y: RDC },
  gardes: { nom: 'La Salle des Gardes', r: [-12, -27, 12, -9], y: RDC },
  cave: { nom: 'La Cave', r: [-30, -27, -12, -9], y: RDC },
  cour: { nom: 'La Cour aux Corneilles', r: [12, -27, 30, -9], y: [-20, 6.2] },
  cuisine: { nom: 'Les Cuisines', r: [-19, 9, -7, 21], y: RDC, texte: 'On y prépare le banquet. Mieux vaut ne pas soulever les couvercles.' },
  cachots: { nom: 'Les Cachots', r: [7, 9, 19, 21], y: RDC, texte: 'Les derniers invités n’ont jamais trouvé la sortie.' },
  trone: { nom: 'La Salle du Trône', r: [-12, -27, 12, -9], y: HAUT, texte: 'Trois trônes : le vôtre, et ceux de vos fiancées.' },
  chambre: { nom: 'La Chambre du Comte', r: [-30, -9, -12, 1.5], y: HAUT, texte: 'Un lit pour les visiteurs. Vous, vous dormez dans l’autre.' },
  bain: { nom: 'Le Bain de Sang', r: [-30, 1.5, -12, 9], y: HAUT, texte: 'Approchez de la vasque et buvez (E).' },
  fiancees: { nom: 'La Chambre des Fiancées', r: [-30, -18, -12, -9], y: HAUT, texte: 'Trois cercueils. Deux sont ouverts.' },
  labo: { nom: 'Le Laboratoire', r: [-30, -27, -12, -18], y: HAUT, texte: 'Le cercle est encore tiède.' },
  portraits: { nom: 'La Galerie des Portraits', r: [12, -9, 30, 1.5], y: HAUT, texte: 'Cinq siècles d’ancêtres. Curieusement, tous ont le même visage.' },
  musique: { nom: 'Le Salon de Musique', r: [12, 1.5, 30, 9], y: HAUT, texte: 'Le grand orgue n’attend que vos doigts (E).' },
  terrasse: { nom: 'La Terrasse', r: [-19.4, 9, 19.4, 21.4], y: [4.9, 9], texte: 'La forêt s’étend à vos pieds. Envolez-vous (F).' },
};
const dedans = (x, z, r, m = 0) => x >= r[0] - m && x <= r[2] + m && z >= r[1] - m && z <= r[3] + m;
export const pieceDe = (x, y, z) => Object.keys(SALLES).find((k) => dedans(x, z, SALLES[k].r) && y >= SALLES[k].y[0] && y < SALLES[k].y[1]);

// ---------- volumes pleins : b = bas, h = haut
const rects = niveau.murs.filter((m) => m.bloque).map((m) => ({ r: m.rect, b: m.y, h: m.y + (m.m ? 6 : m.y ? 5.3 : 5.4), mur: true }))
  .concat(niveau.obstacles.map(([a, b, c, d, h, y = 0]) => ({ r: [a, b, c, d], b: y, h, mur: h - y > 4.4 })))
  // la cathédrale, derrière le château
  .concat([[-8.5, -56.5, 8.5, -51, 22], [-13, -55, -8.2, -50.3, 32], [8.2, -55, 13, -50.3, 32],
    [-17, -57.5, -11, -54.4, 12], [11, -57.5, 17, -54.4, 12], [-19.5, -57.5, -15.5, -53.5, 20],
    [15.5, -57.5, 19.5, -53.5, 20], [-7, -86, 7, -55, 17]].map(([a, b, c, d, h]) => ({ r: [a, b, c, d], b: 0, h, mur: true })));
const linteaux = niveau.murs.filter((m) => !m.bloque).map((m) => ({ r: m.rect, b: m.y + 4, h: m.y + (m.m ? 6 : 5.4) }));
const dalles = niveau.dalles.map(([a, b, c, d, bas, h]) => ({ r: [a, b, c, d], b: bas, h }));
const volees = niveau.escaliers.map(([x0, haut, x1, bas]) => ({ r: [x0, haut, x1, bas], haut, bas }));
const touche = (x, z, r, rayon) => {
  const dx = x - Math.max(r[0], Math.min(x, r[2])), dz = z - Math.max(r[1], Math.min(z, r[3]));
  return dx * dx + dz * dz < rayon * rayon;
};
const PENTE = ETAGE / (volees[0].bas - volees[0].haut), NB = 30;
const rampe = (v, z) => Math.max(0, Math.min(ETAGE, (v.bas - z) * PENTE));
const dessous = (v, z) => (z > 2 ? -1 : rampe(v, z) - 0.55); // massif plein en bas, passage libre sous le haut

// ---------- lieux bâtis par le jeu (village, camp, pont) : consultés seulement quand on s'y trouve
const lieux = [], RIEN = { rects: [], dalles: [] };
export const ajouterLieu = (zone, r, d) => lieux.push({ zone, rects: r, dalles: d });
const ici = (x, z) => (x > -33 && x < 33 && z < 24 && z > -90 ? CHATEAU : lieux.find((l) => dedans(x, z, l.zone, 2)) || RIEN);
const CHATEAU = { rects, dalles };
/** Volumes posés le temps d'un défi ; renvoie de quoi les ôter. */
export function ajouterVolumes(r = [], d = []) {
  const [a, b, c, e] = (r[0] || d[0]).r, lieu = ici((a + c) / 2, (b + e) / 2);
  lieu.rects.push(...r); lieu.dalles.push(...d);
  return () => { for (const o of r) { const i = lieu.rects.indexOf(o); if (i >= 0) lieu.rects.splice(i, 1); } for (const o of d) { const i = lieu.dalles.indexOf(o); if (i >= 0) lieu.dalles.splice(i, 1); } };
}
export const fantome = { actif: () => false }; // changé en brume, le Comte passe entre les pieux

/** Le sol sous les pieds pour qui se tient à la hauteur y (marches de moins de 60 cm comprises). */
export function appui(x, z, y = 0) {
  let s = solY(x, z);
  const { rects, dalles } = ici(x, z);
  for (const d of dalles) if (d.h <= y + 0.6 && d.h > s && dedans(x, z, d.r)) s = d.h;
  for (const v of volees) if (dedans(x, z, v.r)) { const h = rampe(v, z); if (h <= y + 0.6 && h > s) s = h; }
  for (const o of rects) if (o.h - o.b <= 0.62 && o.h <= y + 0.45 && o.h > s && dedans(x, z, o.r)) s = o.h; // estrades
  return s;
}
/** Hauteur exacte de la marche sous un pied (la démarche y pose la semelle). */
export function marche(x, z, y) {
  for (const v of volees) if (dedans(x, z, v.r)) {
    const h = Math.min(NB, Math.max(0, Math.ceil((v.bas + 0.03 - z) * PENTE / ETAGE * NB))) * ETAGE / NB;
    if (Math.abs(h - y) < 0.7) return h;
  }
  return appui(x, z, y);
}
/** Le plafond au-dessus de y. */
export function plafond(x, z, y) {
  let p = Infinity;
  for (const d of ici(x, z).dalles) if (d.b > y && d.b < p && dedans(x, z, d.r)) p = d.b;
  for (const v of volees) if (dedans(x, z, v.r)) { const b = dessous(v, z); if (b > y && b < p) p = b; }
  return p;
}
/** Un point à l'altitude alt est-il dans la pierre ? Pour le vol et la caméra ; marge verticale m. */
export function plein(x, z, rayon, alt, m = 0.45) {
  const { rects, dalles } = ici(x, z);
  for (const o of rects) if (o.mur && alt > o.b - m && alt < o.h + m && touche(x, z, o.r, rayon)) return true;
  for (const o of linteaux) if (alt > o.b - m && alt < o.h + m && touche(x, z, o.r, rayon)) return true;
  for (const o of dalles) if (alt > o.b - m && alt < o.h + m && touche(x, z, o.r, rayon * 0.6)) return true;
  for (const v of volees) if (dedans(x, z, v.r, rayon * 0.6) && alt < rampe(v, z) + m && alt > dessous(v, z) - m) return true;
  return false;
}
/** vol : absent = à pied, true = regard (murs et piliers seulement), nombre = altitude de la chauve-souris ; pied = hauteur des pieds. */
export function bloque(x, z, rayon, vol, pied = 0) {
  const { rects } = ici(x, z);
  if (typeof vol === 'number') return plein(x, z, rayon, vol) || tronc(x, z, rayon, vol);
  if (vol) return rects.some((o) => o.mur && o.b < pied + 1.5 && o.h > pied + 1.5 && touche(x, z, o.r, rayon));
  if (rayon > 0.1 && pied < 3 && eau(x, z)) return true; // l'eau arrête le pas, pas le regard
  const brume = fantome.actif();
  for (const o of rects) if (!(brume && o.fente) && o.b < pied + 1.6 && o.h > pied + 0.45 && touche(x, z, o.r, rayon)) return true;
  for (const v of volees) {
    if (!dedans(x, z, v.r, rayon * 0.7)) continue;
    const zz = Math.max(v.haut, Math.min(v.bas, z)), h = rampe(v, zz);
    if (h > pied + 0.6 && dessous(v, zz) < pied + 1.75) return true;
  }
  return pied - solY(x, z) < 2 && tronc(x, z, rayon, 0);
}
/** La chauve-souris peut-elle reprendre forme humaine ici ? Elle tombe à la verticale jusqu'au premier plancher. */
export function posable(x, z, alt) {
  const p = appui(x, z, alt);
  if (bloque(x, z, 0.45, undefined, p)) return false;
  return ![...ici(x, z).rects, ...linteaux].some((o) => o.h > p + 0.45 && o.b < alt && o.b > p && touche(x, z, o.r, 0.45));
}
/** À pied, on ne tombe ni du balcon ni des toits : il faut s'envoler. */
export const vide = (x, z, y) => y - solY(x, z) > 0.9 && appui(x, z, y) < y - 0.9;

// ---------- pièces affichées selon l'endroit où l'on est
const EN_HAUT = ['trone', 'chambre', 'bain', 'fiancees', 'labo', 'portraits', 'musique'];
const EN_BAS = ['crypte', 'biblio', 'chapelle', 'gardes', 'cave', 'cuisine', 'cachots'];
const DEPUIS_HALL = ['crypte', 'biblio', 'chapelle', 'gardes', 'trone', 'chambre', 'portraits'];
const vueDe = (salle) => new Set(salle === 'hall' ? ['hall', ...DEPUIS_HALL]
  : EN_HAUT.includes(salle) ? ['hall', 'terrasse', ...EN_HAUT, ...(salle === 'bain' || salle === 'musique' ? ['toits'] : [])]
    : salle === 'terrasse' ? ['terrasse', 'toits', 'cour', 'bain', 'musique']
      : EN_BAS.includes(salle) ? ['hall', 'cour', ...EN_BAS, 'toits'] : salle === 'cour' ? ['cour', 'toits', 'gardes', 'chapelle', 'hall'] : ['terrasse', 'toits', 'cour', 'crypte', 'biblio']);
export function creerVisibilite() {
  const lots = new Map(), murs = []; // pièce -> objets
  let avant;
  return {
    ailleurs: [], // décor des autres pièces : inutile dans les reflets
    ajouter(piece, o) { if (!lots.has(piece)) lots.set(piece, []); lots.get(piece).push(o); },
    /** Range le décor exporté de Blender : z_<pièce>, éventuellement suivi d'un numéro de complément. */
    decor(racine) { for (const o of racine.children) { const m = /^z_([a-z]+)/.exec(o.name); if (m && !['sols', 'dalles', 'divers'].includes(m[1])) this.ajouter(m[1], o); const w = /^murs_(\d)([a-z])/.exec(o.name); if (w) murs.push([+w[1], w[2], o]); } },
    vues: new Set(),
    maj(salle) {
      if (salle === avant) return;
      avant = salle;
      this.vues = vueDe(salle);
      for (const [p, l] of lots) for (const o of l) o.visible = this.vues.has(p);
      this.ailleurs = [...lots].filter(([p]) => p !== salle && !(salle === 'hall' && p === 'toits')).flatMap(([, l]) => l);
      const haut = EN_HAUT.includes(salle), bas = EN_BAS.includes(salle);
      for (const [etage, aile, o] of murs) o.visible = etage ? !bas : !haut || aile === 'c';
    },
  };
}
