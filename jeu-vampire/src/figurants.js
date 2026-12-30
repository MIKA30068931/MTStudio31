// Les figurants des défis : villageois, nobles, invités masqués, soldats, inquisiteur… La plupart partent du même
// corps animé ; le code taille leurs habits, leurs coiffes et leurs armes. Les dames, les nobles et Maître Corvin
// ont leur propre corps habillé (`corps`), dont on teint les étoffes (`teintes` : nom de matière -> couleur).
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { TessellateModifier } from 'three/examples/jsm/modifiers/TessellateModifier.js';
import { creerPerso } from './modeles.js';
import { creerFlamme } from './flammes.js';
import { appui, bloque } from './etages.js';

export const ecart = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const GARDER = ['Skin', 'Skin details', 'Eyes', 'Eyebrows'];
const TISSUS = { 'Uniform shirt': 'habit', 'Biker vest leather': 'gilet', Wrapper: 'bas', Shoes: 'cuir', 'Boot shafts': 'cuir', Hair: 'cheveux' };

// ---------- petites pièces de costume, en coordonnées du corps debout (pieds à 0, regard vers +z)
const col = (g, c) => { // une couleur par pièce, portée par les sommets
  const k = new THREE.Color(c), n = g.attributes.position.count, a = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) k.toArray(a, i * 3);
  g = g.index ? g.toNonIndexed() : g; g.deleteAttribute('uv');
  const m = g.attributes.position.count, b = new Float32Array(m * 3);
  for (let i = 0; i < m; i++) k.toArray(b, i * 3);
  g.setAttribute('color', new THREE.BufferAttribute(b, 3));
  return g;
};
const boite = (c, l, h, p, x, y, z, rx = 0, rz = 0) => col(new THREE.BoxGeometry(l, h, p).rotateX(rx).rotateZ(rz).translate(x, y, z), c);
const tube = (c, r0, r1, h, x, y, z, n = 12, rx = 0, rz = 0) => col(new THREE.CylinderGeometry(r0, r1, h, n).rotateX(rx).rotateZ(rz).translate(x, y, z), c);
const bille = (c, r, x, y, z, sx = 1, sy = 1, sz = 1) => col(new THREE.SphereGeometry(r, 12, 9).scale(sx, sy, sz).translate(x, y, z), c);
const tour = (c, profil, x, y, z, n = 18) => col(new THREE.LatheGeometry(profil.map(([r, h]) => new THREE.Vector2(r, h)), n).translate(x, y, z), c);
const T = 1.8; // centre de la tête

const jupe = (c, large = 0.46) => tour(c, [[large, 0.02], [large * 0.93, 0.32], [large * 0.72, 0.7], [0.215, 1.08], [0.17, 1.22]], 0, 0, 0);
const chignon = (c) => [bille(c, 0.125, 0, T + 0.05, -0.025, 1, 1, 1.02), bille(c, 0.075, 0, T + 0.13, -0.11)];
/** Demi-masque vénitien : une feuille découpée (yeux ouverts, pointes relevées) puis moulée sur le visage. */
const RELIEF = [[0, 0.127], [0.02, 0.124], [0.035, 0.117], [0.05, 0.108], [0.065, 0.094], [0.08, 0.07], [0.105, 0.026]]; // profondeur du visage selon l'écart au nez
const surVisage = (x) => { const a = Math.abs(x), k = Math.max(1, RELIEF.findIndex(([q]) => q >= a)), [x0, z0] = RELIEF[k - 1], [x1, z1] = RELIEF[k]; return z0 + (z1 - z0) * Math.min(1, (a - x0) / (x1 - x0)); };
const loup = (c, plume, dy = 0, dz = 0) => {
  const Y = T - 0.007 + dy, demi = [[0, 0.02], [0.03, 0.028], [0.066, 0.038], [0.099, 0.05], [0.087, 0.01], [0.07, -0.018], [0.042, -0.026], [0.018, -0.02], [0, -0.008]];
  const bord = new THREE.CatmullRomCurve3([...demi, ...demi.slice(1, -1).reverse().map(([x, y]) => [-x, y])].map(([x, y]) => new THREE.Vector3(x, y, 0)), true, 'catmullrom', 0.35).getPoints(72);
  const f = new THREE.Shape(bord.map((p) => new THREE.Vector2(p.x, p.y)));
  for (const k of [-1, 1]) { const o = new THREE.Path(); o.absellipse(k * 0.032, 0, 0.0165, 0.0095, 0, Math.PI * 2, false, k * 0.16); f.holes.push(o); }
  const g = new TessellateModifier(0.014, 5).modify(new THREE.ShapeGeometry(f, 16)), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) p.setXYZ(i, p.getX(i), p.getY(i) + Y, surVisage(p.getX(i)) + dz);
  g.computeVertexNormals();
  const galon = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(bord.slice(0, -1).map((q) => new THREE.Vector3(q.x, q.y + Y, surVisage(q.x) + dz + 0.001)), true), 72, 0.0021, 5, true);
  return [col(g, c), col(galon, '#c9a24a'), bille('#c9a24a', 0.0075, 0, Y + 0.018, surVisage(0) + dz), ...(plume ? [0, 1, 2].map((k) => penne(plume, 0.2 - k * 0.03, -0.25 - k * 0.42).translate(0.078, Y + 0.03, 0.075 + dz - k * 0.008)) : [])];
};
/** Une plume : lame souple, recourbée vers l'arrière. */
const penne = (c, h, penche) => {
  const g = new THREE.PlaneGeometry(1, h, 4, 10).translate(0, h / 2, 0), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) { const t = p.getY(i) / h, u = p.getX(i) * 2, l = 0.004 + 0.03 * Math.sin(Math.PI * Math.min(1, t * 0.86 + 0.1)) ; p.setXYZ(i, u * l, p.getY(i) - Math.abs(u) * 0.012 * t, -0.08 * t * t + 0.008 * (1 - u * u)); }
  g.rotateZ(penche); g.computeVertexNormals(); return col(g, c);
};
const cape = (c) => { // drap plissé, les plis s'ouvrent vers le bas
  const g = new THREE.CylinderGeometry(0.2, 0.38, 1.2, 44, 5, true, Math.PI * 0.55, Math.PI * 0.9), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) { const bas = 0.5 - p.getY(i) / 1.2, a = Math.atan2(p.getX(i), p.getZ(i)), k = 1 + 0.1 * bas * Math.cos(a * 15); p.setX(i, p.getX(i) * k); p.setZ(i, p.getZ(i) * k); }
  g.computeVertexNormals(); return col(g.translate(0, 0.97, 0.02), c);
};
const tricorne = (c, bord = '#a8853c') => { // calotte ronde, bord relevé sur trois côtés
  const anneau = (r0, r1, e) => { const g = new THREE.RingGeometry(r0, r1, 60, 5).rotateX(-Math.PI / 2), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), d = Math.hypot(x, z), a = Math.atan2(x, z), t = Math.max(0, (d - 0.095) / 0.105), leve = 0.5 - 0.5 * Math.cos(3 * a), k = 1 - 0.34 * leve * t; p.setXYZ(i, x * k, 0.085 * t * leve + 0.012 * t + e, z * k * 1.06); }
    g.computeVertexNormals(); return g.translate(0, T + 0.062, 0.005); };
  return [bille(c, 0.1, 0, T + 0.075, 0.003, 0.96, 0.82, 1.1), tube(c, 0.097, 0.099, 0.05, 0, T + 0.07, 0.003, 24), col(anneau(0.08, 0.2, 0), c), col(anneau(0.192, 0.2, 0.004), bord)];
};
const beret = (c) => [bille(c, 0.135, 0.02, T + 0.1, -0.02, 1.1, 0.42, 1.1), bille('#8a1820', 0.025, 0.02, T + 0.16, -0.02)];
const largeBord = (c) => [tube(c, 0.24, 0.25, 0.018, 0, T + 0.085, -0.01, 20), tube(c, 0.09, 0.115, 0.17, 0, T + 0.17, -0.015, 14), tube('#5c1018', 0.118, 0.12, 0.035, 0, T + 0.105, -0.015, 14)];
const capuche = (c) => [col(new THREE.SphereGeometry(0.155, 14, 10, Math.PI * 0.83, Math.PI * 1.34).translate(0, T + 0.02, -0.02), c), tour(c, [[0.2, -0.16], [0.13, -0.05]], 0, T - 0.05, -0.02)];
const casque = (c) => [col(new THREE.SphereGeometry(0.135, 14, 8, 0, 6.3, 0, 1.75).translate(0, T + 0.03, -0.015), c), boite(c, 0.018, 0.12, 0.02, 0, T, 0.12), tube(c, 0.004, 0.02, 0.1, 0, T + 0.2, -0.015, 6)];
const plastron = (c) => [bille(c, 0.205, 0, 1.37, 0.015, 0.98, 1.1, 0.66), tube(c, 0.17, 0.2, 0.12, 0, 1.13, 0, 14)];
const epaules = (c) => [-1, 1].map((s) => bille(c, 0.095, s * 0.21, 1.57, 0.01, 1.1, 0.8, 1));
/** Cravate de dentelle : un col froncé et un jabot en trois volants. */
const fraise = (c = '#d9d2c0') => {
  const col1 = new THREE.CylinderGeometry(0.066, 0.1, 0.05, 96, 3, true), p = col1.attributes.position;
  for (let i = 0; i < p.count; i++) { const a = Math.atan2(p.getX(i), p.getZ(i)), t = 0.5 - p.getY(i) / 0.05; p.setY(i, p.getY(i) + 0.007 * t * Math.sin(a * 16)); }
  const volant = (l, h, y, z) => { const g = new THREE.PlaneGeometry(1, h, 28, 3), q = g.attributes.position; for (let i = 0; i < q.count; i++) { const u = q.getX(i), t = 0.5 - q.getY(i) / h; q.setXYZ(i, u * l * (0.45 + 0.55 * t), q.getY(i) - 0.012 * t * Math.cos(u * 6), 0.014 * t * Math.cos(u * 34) + 0.012 * t - u * u * 0.05); } g.computeVertexNormals(); return col(g.translate(0, y, z), c); };
  col1.computeVertexNormals();
  return [col(col1.translate(0, T - 0.185, 0.045), c), volant(0.17, 0.12, 1.47, 0.15), volant(0.15, 0.11, 1.53, 0.148), volant(0.12, 0.09, 1.575, 0.138)];
};
const tablier = (c) => boite(c, 0.3, 0.62, 0.02, 0, 0.82, 0.17);
const croix = (c, y = 1.32, z = 0.155) => [boite(c, 0.035, 0.2, 0.015, 0, y, z), boite(c, 0.13, 0.035, 0.015, 0, y + 0.03, z)];

/** Les rôles. habit, gilet, bas, cuir, cheveux : couleurs du corps ; tete, buste, hanches : ce qu'on accroche ; arme en main droite. */
const ROLES = {
  villageois: { habit: '#7d6a4c', gilet: '#4b3524', bas: '#3b3a34', tete: () => beret('#38465a') },
  villageois2: { habit: '#8b8474', gilet: '#3e4a34', bas: '#4a3a28', tete: () => largeBord('#4a3c26') },
  villageoise: { habit: '#9a8a70', gilet: '#5a2a28', femme: 1, tete: () => [...chignon('#5a3216'), tour('#c9c0ac', [[0.15, 0], [0.13, 0.1], [0.02, 0.17]], 0, T + 0.03, -0.03)], hanches: () => [jupe('#5b3b30', 0.4), tablier('#b9b09a')] },
  villageoise2: { habit: '#6f7c80', gilet: '#33424c', femme: 1, tete: () => chignon('#2a1c12'), hanches: () => [jupe('#38505a', 0.4), tablier('#9d927c')] },
  marchand: { habit: '#7c2f22', gilet: '#5a3b16', bas: '#33291f', tete: () => [bille('#b8862c', 0.15, 0, T + 0.09, -0.02, 1.05, 0.6, 1.05)], hanches: () => [tablier('#a39577')] },
  milicien: { habit: '#3b4450', gilet: '#22262e', bas: '#2c2c30', tete: () => tricorne('#1c1c22'), buste: () => [boite('#8c7436', 0.05, 0.62, 0.02, 0.02, 1.28, 0.16, 0, 0.6)], arme: 'pique' },
  soldat: { habit: '#5c1a1c', gilet: '#3b3f46', bas: '#26262a', tete: () => casque('#7f848c'), buste: () => [...plastron('#6c7178'), ...epaules('#5f646c')], arme: 'epee' },
  capitaine: { habit: '#5c1a1c', gilet: '#6b5a2c', bas: '#26262a', tete: () => [...casque('#b08c3c'), ...[0, 1, 2].map((k) => bille('#a01420', 0.05, 0, T + 0.2 - k * 0.03, -0.03 - k * 0.07, 0.6, 1.2, 1.2))], buste: () => [...plastron('#a28442'), ...epaules('#8f7236'), cape('#6a0f18')], arme: 'epee' },
  archer: { habit: '#33402c', gilet: '#4a3520', bas: '#2e2a20', tete: () => capuche('#2c3826'), buste: () => [tube('#4a3018', 0.055, 0.045, 0.5, -0.08, 1.3, -0.17, 10, 0, 0.35)], arme: 'arc' },
  inquisiteur: { habit: '#d0c8b4', gilet: '#7a0e16', bas: '#1c1416', tete: () => largeBord('#5a0a12'), buste: () => [cape('#7a0e16'), ...croix('#d8b24a')], hanches: () => [jupe('#7a0e16', 0.34)], arme: 'cierge' },
  duc: { corps: 'noble', teintes: { Overcoat: '#23306a', 'Suit trousers': '#d2c8b0', 'Suit trousers creases': '#d2c8b0' }, tete: () => tricorne('#1a2248'), buste: () => [fraise(), bille('#d8b24a', 0.022, 0, 1.6, 0.145, 1.3, 1, 0.5)] },
  alchimiste: { habit: '#2e4a3a', gilet: '#1e3528', femme: 1, bas: '#1e3528', tete: () => [...chignon('#7a2c12'), tube('#8c6a2a', 0.035, 0.035, 0.03, -0.045, T + 0.07, 0.1, 10, 1.57), tube('#8c6a2a', 0.035, 0.035, 0.03, 0.045, T + 0.07, 0.1, 10, 1.57)], hanches: () => [jupe('#234334', 0.4), boite('#5a3b1c', 0.4, 0.05, 0.3, 0, 1.03, 0), tube('#40d070', 0.025, 0.035, 0.09, 0.15, 0.97, 0.13, 8), tube('#d02038', 0.025, 0.035, 0.09, -0.12, 0.97, 0.15, 8)] },
  serviteur: { habit: '#b9b2a2', gilet: '#2b2b30', bas: '#1f1f24', hanches: () => [tablier('#c6bfae')] },
  majordome: { habit: '#d8d2c4', gilet: '#141418', bas: '#141418', buste: () => [bille('#101014', 0.03, 0, T - 0.17, 0.09, 1.6, 0.7, 0.8)], hanches: () => [boite('#141418', 0.3, 0.5, 0.03, 0, 0.8, -0.16)], arme: 'lanterne' },
  pillard: { habit: '#5a4a38', gilet: '#33261a', bas: '#3a3026', tete: () => capuche('#4a3526'), arme: 'dague' },
  bourreau: { habit: '#4a3528', gilet: '#1a1210', bas: '#241a16', gros: 1.16, tete: () => [col(new THREE.SphereGeometry(0.15, 12, 9).scale(0.95, 1.12, 1).translate(0, T, 0), '#1c0c0c'), ...[-1, 1].map((s) => bille('#ff7a20', 0.014, s * 0.045, T + 0.02, 0.142))], buste: () => epaules('#3a2018'), arme: 'fleau' },
  renegat: { habit: '#22252e', gilet: '#101218', bas: '#191a20', tete: () => capuche('#181a22'), buste: () => [cape('#1c1e28')], arme: 'dague' },
  boss: { corps: 'corvin', teintes: { Hair: '#5c5c62', Beard: '#6a6a70', Eyebrows: '#5c5c62' }, gros: 1.12, buste: () => [cape('#4a0c12')], arme: 'hallebarde' },
  musicien: { habit: '#d8d2c4', gilet: '#3a1c40', bas: '#1c1420', tete: () => [bille('#cfc8ba', 0.14, 0, T + 0.045, -0.03, 1.02, 0.98, 1)], arme: 'violon' },
};
const BAL = [['#7c1020', '#e0b050'], ['#1c2c66', '#e4e0d4'], ['#1d5040', '#d0a030'], ['#4a1a5c', '#c02848'], ['#8a6a20', '#201820'], ['#202028', '#d8d8e0'], ['#8a3a50', '#40a0b0'], ['#38506a', '#d05820']];
BAL.forEach(([c, m], i) => {
  ROLES[`dame${i}`] = { corps: 'dame', teintes: { 'Wedding gown': c, 'Wedding gown skirt': c, Hair: [['#ffffff', 1], ['#6a5a50', 1], ['#ffd9a0', 2.1]][i % 3] }, tete: () => loup(m, i % 2 ? m : null, -0.009, -0.014), hanches: () => [tour(new THREE.Color(c).multiplyScalar(0.8), [[0.32, 0.18], [0.315, 0.25], [0.28, 0.42], [0.22, 0.6]], 0, 0, 0, 40).scale(1.3, 1, 0.9)] };
  ROLES[`noble${i}`] = { corps: 'noble', teintes: { Overcoat: c, 'Suit trousers': i % 2 ? '#d0c8b4' : '#201c22', 'Suit trousers creases': i % 2 ? '#d0c8b4' : '#201c22' }, tete: () => [...(i % 2 ? tricorne(c) : []), ...loup(m, i % 3 ? null : m)], buste: () => [fraise()] };
});
export const COULEURS_BAL = BAL;

/** Lame découpée dans le plan (avant, haut), légèrement épaisse. */
const fer3 = (pts, c = '#b0b6be') => col(new THREE.ExtrudeGeometry(new THREE.Shape(pts.map(([z, y]) => new THREE.Vector2(z, y))), { depth: 0.006, bevelThickness: 0.005, bevelSize: 0.006, bevelSegments: 1, steps: 1 }).translate(0, 0, -0.003).rotateY(-Math.PI / 2), c);
const ARMES = {
  pique: () => [tube('#4a3420', 0.016, 0.016, 2.1, 0, 0.35, 0), col(new THREE.ConeGeometry(0.035, 0.24, 6).translate(0, 1.5, 0), '#aab0b8')],
  hallebarde: () => [tube('#3a2818', 0.02, 0.02, 2.2, 0, 0.35, 0), col(new THREE.ConeGeometry(0.03, 0.34, 6).translate(0, 1.6, 0), '#c0c6ce'), fer3([[0.01, 1.36], [0.1, 1.34], [0.27, 1.45], [0.31, 1.27], [0.27, 1.07], [0.1, 1.2], [0.01, 1.18]]), fer3([[-0.01, 1.32], [-0.09, 1.3], [-0.21, 1.2], [-0.1, 1.24], [-0.01, 1.22]]), tube('#6a5a30', 0.027, 0.027, 0.07, 0, 1.42, 0, 8)],
  epee: () => [boite('#c0c6ce', 0.045, 0.82, 0.012, 0, 0.5, 0), boite('#8a6a2a', 0.2, 0.03, 0.03, 0, 0.09, 0), tube('#2a1a10', 0.015, 0.015, 0.16, 0, 0, 0, 7)],
  dague: () => [boite('#c0c6ce', 0.03, 0.27, 0.01, 0, 0.2, 0), boite('#4a3a20', 0.1, 0.02, 0.02, 0, 0.06, 0), tube('#2a1a10', 0.013, 0.013, 0.12, 0, 0, 0, 7)],
  arc: () => [col(new THREE.TorusGeometry(0.62, 0.014, 5, 20, 2.1).rotateZ(-1.05).rotateY(-1.57).translate(0, 0, -0.42), '#5a3a1c'), boite('#d8d0c0', 0.004, 1.07, 0.004, 0, 0, -0.11)],
  fleau: () => [tube('#3a2818', 0.02, 0.024, 0.8, 0, 0.3, 0), ...[0, 1, 2, 3].map((k) => bille('#55585f', 0.022, 0, 0.72 + k * 0.045, 0.02 * k)), bille('#3c3e44', 0.1, 0, 0.98, 0.09)],
  cierge: () => [tube('#c8a040', 0.018, 0.018, 1.9, 0, 0.25, 0), ...croix('#d8b24a', 1.3, 0)],
  lanterne: () => [boite('#2a2018', 0.13, 0.02, 0.13, 0, -0.06, 0), boite('#ffb860', 0.09, 0.16, 0.09, 0, -0.16, 0), boite('#2a2018', 0.13, 0.02, 0.13, 0, -0.25, 0)],
  violon: () => [bille('#7a3410', 0.1, 0, 0.1, 0.05, 0.8, 1.3, 0.3), boite('#2a1408', 0.025, 0.3, 0.02, 0, 0.36, 0.05)],
};

let matCorps, matAccessoire;
const moules = new Map(), armes = new Map(), teints = new Map();
const INUTILES = ['Eyelashes', 'Heel soles', 'Shirt backing'];
/** La même matière, teinte : couleur, ou [couleur, éclat] pour éclaircir une texture sombre. */
function teinte(m, t) {
  const cle = `${m.uuid}|${t}`;
  if (!teints.has(cle)) { const c = m.clone(), [couleur, eclat] = Array.isArray(t) ? t : [t, 1]; c.color.set(couleur).multiplyScalar(eclat); teints.set(cle, c); }
  return teints.get(cle);
}
/** Prépare une fois le corps commun : les vêtements fondus en un seul maillage, colorés par sommet. */
export function creerFigurants(scene, modele, corpsReels = {}) {
  // où sont la tête, le buste et les hanches de chaque corps, par rapport au corps commun : les coiffes suivent
  const repere = (gltf, os) => { gltf.scene.updateMatrixWorld(true); return gltf.scene.getObjectByName(os).getWorldPosition(new THREE.Vector3()); };
  const decalage = (corps, os) => (corps ? repere(corpsReels[corps], os).sub(repere(modele, os)) : new THREE.Vector3());
  modele.scene.traverse((o) => { if (o.isSkinnedMesh) o.geometry.boundingSphere ||= new THREE.Sphere(new THREE.Vector3(0, 0.9, 0), 1.6); });
  matCorps ||= new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.86 });
  matAccessoire ||= new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.62, metalness: 0.12, side: THREE.DoubleSide });
  const lot = [], zones = [];
  modele.scene.traverse((o) => {
    if (!o.isSkinnedMesh || !TISSUS[o.material.name]) return;
    const g = new THREE.BufferGeometry();
    for (const k of ['position', 'normal', 'skinIndex', 'skinWeight']) g.setAttribute(k, o.geometry.attributes[k]);
    const s = o.geometry.index ? (g.setIndex(o.geometry.index), g.toNonIndexed()) : g;
    lot.push(s); zones.push([TISSUS[o.material.name], s.attributes.position.count]);
  });
  const corps = mergeGeometries(lot);
  function moule(nom) {
    if (moules.has(nom)) return moules.get(nom);
    const r = { cuir: '#2a1c12', cheveux: '#4a3018', bas: '#2c2a28', ...ROLES[nom] };
    const g = new THREE.BufferGeometry(), c = new Float32Array(corps.attributes.position.count * 3), k = new THREE.Color();
    for (const n in corps.attributes) g.setAttribute(n, corps.attributes[n]);
    let i = 0;
    for (const [zone, n] of zones) { k.set(r[zone]); for (let q = 0; q < n; q++, i++) { const v = 0.86 + 0.14 * Math.sin(i * 12.9); c[i * 3] = k.r * v; c[i * 3 + 1] = k.g * v; c[i * 3 + 2] = k.b * v; } }
    g.setAttribute('color', new THREE.BufferAttribute(c, 3));
    const pieces = {};
    for (const [os, cle] of [['Head', 'tete'], ['Spine2', 'buste'], ['Hips', 'hanches']]) if (r[cle]) { const d = decalage(r.corps, os); pieces[os] = mergeGeometries([r[cle]()].flat(3)).translate(d.x, d.y, d.z + (os === 'Head' ? 0.045 : 0)); }
    const m = { r, g, pieces };
    moules.set(nom, m);
    return m;
  }
  const liste = [];
  let numero = 0;
  /** Crée un figurant : f.x, f.z, f.cap, f.anime ; o = { ronde, vue, flambeau, nom, vie } */
  function creer(role, x, z, o = {}) {
    const { r, g, pieces } = moule(role), perso = creerPerso(r.corps ? corpsReels[r.corps] : modele), corpsO = perso.o.children[0];
    const jeter = [];
    let pose = false;
    corpsO.traverse((c) => {
      if (!c.isMesh) return;
      c.castShadow = false;
      if (r.corps) { // un corps déjà habillé : on teint ses étoffes
        c.frustumCulled = false;
        if (INUTILES.includes(c.material.name)) jeter.push(c); else if (r.teintes?.[c.material.name]) c.material = teinte(c.material, r.teintes[c.material.name]);
      } else if (!pose && TISSUS[c.material.name]) { c.geometry = g; c.material = matCorps; c.frustumCulled = false; pose = true; } else if (!GARDER.includes(c.material.name)) jeter.push(c);
    });
    jeter.forEach((c) => c.removeFromParent());
    for (const [os, geo] of Object.entries(pieces)) perso.accrocher(new THREE.Mesh(geo, matAccessoire), os);
    const os = {};
    corpsO.traverse((c) => { if (c.isBone) os[c.name] = c; });
    const f = {
      role, r, perso, os, o: perso.o, x, z, y: o.y ?? 0, cap: o.cap ?? 0, vie: 1, ronde: null, i: 0, pause: 0, soupcon: 0, sommeil: 0, etourdi: 0, sang: 100, mort: false, t: 0, detour: 0, cote: 0,
      anime: null, cadence: 1, num: numero++, ...o,
    };
    f.o.scale.setScalar((r.gros || (r.femme ? 0.95 : 1)) * (o.taille || 1));
    f.o.rotation.y = f.cap;
    if (r.arme && o.arme !== false) {
      if (!armes.has(r.arme)) armes.set(r.arme, mergeGeometries(ARMES[r.arme]()));
      f.arme = new THREE.Mesh(armes.get(r.arme), matAccessoire);
      f.arme.scale.setScalar(r.gros || 1);
      scene.add(f.arme);
    }
    if (o.flambeau || r.arme === 'fleau') { f.flamme = creerFlamme(0.4, undefined, true); scene.add(f.flamme); f.feu = new THREE.Vector3(); }
    if (o.vue) {
      f.cone = new THREE.Mesh(new THREE.CircleGeometry(o.vue, 18, -Math.PI / 2 - (o.demi || 0.6), (o.demi || 0.6) * 2),
        new THREE.MeshBasicMaterial({ color: 0xffc040, transparent: true, opacity: 0.16, depthWrite: false }));
      f.cone.rotation.x = -Math.PI / 2;
      scene.add(f.cone);
    }
    scene.add(f.o);
    perso.jouer('Idle', 0.9 + (f.num % 5) * 0.06);
    perso.mixer.update((f.num * 0.37) % 2);
    liste.push(f);
    return f;
  }
  function retirer(f) {
    for (const m of [f.o, f.arme, f.flamme, f.cone, f.signe]) if (m) scene.remove(m);
    f.cone?.geometry.dispose(); f.cone?.material.dispose();
    const i = liste.indexOf(f);
    if (i >= 0) liste.splice(i, 1);
  }
  /** Marche vers un point en longeant les murs ; renvoie la distance restante. */
  function aller(f, x, z, v, dt) {
    const dx = x - f.x, dz = z - f.z, d = Math.hypot(dx, dz);
    f.detour -= dt;
    if (f.detour <= 0) { const e = ecart(Math.atan2(dx, dz) - f.cap); f.cap += Math.sign(e) * Math.min(Math.abs(e), 7 * dt); }
    const pas = Math.min(v * dt, d), nx = f.x + Math.sin(f.cap) * pas, nz = f.z + Math.cos(f.cap) * pas;
    if (bloque(nx, nz, 0.35, undefined, f.y)) { f.cap += (f.cote ||= f.num % 2 ? 1 : -1) * 0.45; f.detour = 0.35; if ((f.heurts = (f.heurts || 0) + 1) > 40) { f.heurts = 0; f.cote *= -1; } } else {
      f.x = nx; f.z = nz;
      if (f.detour < -1.2) { f.cote = 0; f.heurts = 0; }
    }
    f.anime = v > 3.2 ? 'Run' : 'Walk'; f.cadence = v > 3.2 ? v / 5.6 : v / 1.5;
    return d;
  }
  /** Suit sa ronde, avec une pause à chaque étape. */
  function patrouiller(f, dt, v = 1.5, pause = 1.4) {
    if (!f.ronde) return;
    if (f.pause > 0) { f.pause -= dt; f.cap += Math.sin(f.pause * 2.2) * 0.7 * dt; return; }
    if (aller(f, ...f.ronde[f.i], v, dt) < 0.5) { f.i = (f.i + 1) % f.ronde.length; f.pause = pause; }
  }
  const v1 = new THREE.Vector3(), v2 = new THREE.Vector3(), q1 = new THREE.Quaternion(), q2 = new THREE.Quaternion();
  /** Oriente un os pour que son enfant pointe dans la direction donnée (repère du corps). */
  function viser(f, nom, enfant, x, y, z) {
    const a = f.os[nom], b = f.os[enfant];
    a.getWorldPosition(v1); b.getWorldPosition(v2); v2.sub(v1).normalize();
    v1.set(x, y, z).normalize().applyAxisAngle(new THREE.Vector3(0, 1, 0), f.o.rotation.y);
    q1.setFromUnitVectors(v2, v1);
    a.parent.getWorldQuaternion(q2);
    a.quaternion.premultiply(q2.clone().invert().multiply(q1).multiply(q2));
    a.updateMatrixWorld(true);
  }
  function maj(dt, camera) {
    // les poursuivants gardent leurs distances au lieu de se superposer
    const meute = liste.filter((f) => f.colere > 0 && !f.mort);
    meute.forEach((f, i) => {
      for (const q of meute.slice(i + 1)) {
        let dx = q.x - f.x, dz = q.z - f.z; const d = Math.hypot(dx, dz);
        if (d >= 0.95) continue;
        if (d < 0.02) { dx = Math.cos(f.num); dz = Math.sin(f.num); } else { dx /= d; dz /= d; }
        const e = (0.95 - d) * 0.5 * Math.min(1, dt * 7);
        for (const [k, sens] of [[f, -1], [q, 1]]) { const x = k.x + dx * e * sens, z = k.z + dz * e * sens; if (!bloque(x, z, 0.35, undefined, k.y)) { k.x = x; k.z = z; } }
      }
    });
    for (const f of liste) {
      if (!f.mort && f.y !== undefined && !f.fixe) f.y = appui(f.x, f.z, f.y);
      const o = f.o, pres = Math.hypot(camera.position.x - f.x, camera.position.z - f.z) < 75;
      o.position.set(f.x, f.y - (f.enfonce || 0), f.z);
      o.rotation.y += ecart(f.cap - o.rotation.y) * Math.min(1, dt * 9);
      const vivant = !f.mort;
      o.visible = pres;
      f.sommeil = Math.max(0, f.sommeil - dt); f.etourdi = Math.max(0, f.etourdi - dt);
      if (vivant) f.perso.jouer(f.anime || 'Idle', f.anime ? f.cadence : 1);
      f.anime = null;
      if (pres) f.perso.mixer.update(f.sommeil > 0 && vivant ? dt * 0.25 : dt);
      if (pres && vivant && (f.bras || f.sommeil > 0 || f.r.arme === 'arc' && f.vise)) {
        o.updateMatrixWorld(true);
        if (f.sommeil > 0) { f.os.Neck && viser(f, 'Neck', 'Head', 0.12, 0.8, 0.55); }
        else if (f.bras === 'valse') { viser(f, 'LeftArm', 'LeftForeArm', 0.75, -0.1, 0.62); viser(f, 'LeftForeArm', 'LeftHand', 0.35, 0.25, 0.9); viser(f, 'RightArm', 'RightForeArm', -0.6, -0.55, 0.5); viser(f, 'RightForeArm', 'RightHand', 0.35, 0.1, 0.9); }
        else if (f.bras === 'violon') { viser(f, 'LeftArm', 'LeftForeArm', 0.5, -0.4, 0.75); viser(f, 'LeftForeArm', 'LeftHand', 0.1, 0.75, 0.6); viser(f, 'RightArm', 'RightForeArm', -0.55, -0.5, 0.65); viser(f, 'RightForeArm', 'RightHand', 0.45 + 0.3 * Math.sin(performance.now() / 260 + f.num), 0.55, 0.6); }
        else if (f.bras === 'garde') { viser(f, 'RightArm', 'RightForeArm', -0.4, -0.5, 0.75); viser(f, 'RightForeArm', 'RightHand', 0.2, 0.55, 0.8); }
        else if (f.bras === 'leve') { viser(f, 'RightArm', 'RightForeArm', -0.35, 0.8, 0.3); viser(f, 'RightForeArm', 'RightHand', 0.05, 0.9, -0.2); }
        if (f.vise) { viser(f, 'LeftArm', 'LeftForeArm', 0.15, 0.02, 1); viser(f, 'LeftForeArm', 'LeftHand', 0, 0.02, 1); viser(f, 'RightArm', 'RightForeArm', -0.8, 0.05, 0.4); viser(f, 'RightForeArm', 'RightHand', 0.7, 0.05, 0.6); }
      }
      if (f.arme) {
        f.arme.visible = pres && vivant;
        if (f.arme.visible) {
          o.updateMatrixWorld(true);
          f.os[f.r.arme === 'arc' || f.r.arme === 'violon' ? 'LeftHand' : 'RightHand'].getWorldPosition(f.arme.position);
          const haut = f.bras === 'leve' ? -0.9 : f.bras === 'garde' ? 0.7 : f.anime === 'Punch' ? 1.2 : f.r.arme === 'epee' || f.r.arme === 'dague' ? 1.9 : 0.12;
          f.arme.rotation.set(f.r.arme === 'arc' ? 0 : haut, o.rotation.y, f.r.arme === 'violon' ? 0.9 : 0, 'YXZ');
        }
      }
      if (f.flamme) {
        f.flamme.visible = pres && vivant && !f.eteint;
        if (f.r.arme === 'fleau') f.flamme.position.set(0, 0.98 * f.r.gros, 0.1).applyEuler(f.arme.rotation).add(f.arme.position);
        else { o.updateMatrixWorld(true); f.os.LeftHand.getWorldPosition(f.flamme.position); f.flamme.position.y += 0.12; }
        f.feu.copy(f.flamme.position); f.feu.y += 0.7;
      }
      if (f.cone) {
        f.cone.visible = pres && vivant && !f.sommeil && !f.etourdi && !f.aveugle;
        f.cone.position.set(f.x, f.y + 0.06, f.z); f.cone.rotation.z = o.rotation.y;
        f.cone.material.color.set(f.soupcon > 0.3 ? 0xff3020 : 0xffc040);
      }
      if (f.marque) { // éclat au-dessus de la tête : cible, hypnose, conversation
        f.signe ||= (() => { const s = new THREE.Mesh(new THREE.OctahedronGeometry(0.1), new THREE.MeshBasicMaterial({ fog: false })); scene.add(s); return s; })();
        f.signe.material.color.set(f.marque);
        f.signe.position.set(f.x, f.y + 2.25 * (f.r.gros || 1) + 0.06 * Math.sin(performance.now() / 250), f.z);
        f.signe.rotation.y += dt * 3;
      }
      if (f.signe) f.signe.visible = !!f.marque && vivant && pres;
    }
  }
  return {
    liste, creer, retirer, aller, patrouiller, maj, ROLES,
    /** Vision sanguine : la foule en gris, les sangs nobles en or écarlate. */
    teindre(f, mode) {
      const gris = mode === 'gris';
      f.o.traverse((c) => { if (!c.isMesh) return; c.material = c.material.clone(); if (gris) { c.material.vertexColors = false; c.material.map = null; c.material.color?.set(0x4a4c52); } else { c.material.emissive?.set(0x9a3408); c.material.emissiveIntensity = 0.55; } });
      if (f.arme) { f.arme.material = f.arme.material.clone(); if (gris) { f.arme.material.vertexColors = false; f.arme.material.color.set(0x55575e); } }
    },
    vider() { while (liste.length) retirer(liste[liste.length - 1]); },
    tuer(f) { f.mort = true; f.marque = null; f.perso.jouer('Death', 1.25, true); },
  };
}
