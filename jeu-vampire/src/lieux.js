// Les lieux des défis, hors du château : le village de Kilbrae et son marché, le camp des chasseurs,
// le pont en ruine au-dessus du loch. Tout est bâti par le code, avec les matières du château.
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { texturer } from './ambiance.js';
import { creerFlammes } from './flammes.js';
import { solY } from './foret.js';
import { ajouterLieu } from './etages.js';

export const VILLAGE = [46, 34, 94, 74], CAMP = [-88, 50, -60, 76], PONT = { x0: -100, x1: -50, z: -51, y: 0 };
export const PUITS = { x: 70, z: 54 }, FEU_CAMP = { x: -74, z: 63 };
export const GRILLES = [[58.6, 52.4], [82, 56], [70.4, 65.4], [61, 45], [80, 45.4]]; // bouches d'égout du village
export const HERBES = [[-85.5, 53, 2.2], [-85, 72, 2.4], [-63.5, 72.5, 2.4], [-70, 52, 2.2], [-63, 53.5, 2]]; // on s'y cache

const COULEURS = { dalle1: 0x57524f, taille1: 0x6e6864, pierre: 0x77706c, platre: 0x8f8470, chaume: 0x5d4d30, toile_r: 0x7c1a18, toile_e: 0x9b9078, toile_t: 0x6a6148, fenetre: 0xffa850, lanterne_r: 0xff3a1c, lanterne_j: 0xffb04a, etal: 0x8a3018, herbe: 0x3d4a24, boue: 0x2c2218 };

function chantier(scene, zone) {
  const lots = {}, rects = [], dalles = [], feux = [], torches = [];
  const api = {
    rects, dalles, feux, torches,
    poser(m, g, x = 0, y = 0, z = 0, ry = 0) {
      if (ry) g.rotateY(ry);
      g.translate(x, y, z);
      if (g.index) g = g.toNonIndexed();
      for (const k of Object.keys(g.attributes)) if (k !== 'position' && k !== 'normal') g.deleteAttribute(k);
      (lots[m] ||= []).push(g);
    },
    boite(m, l, h, p, x, y, z, ry = 0, rx = 0, rz = 0) { api.poser(m, new THREE.BoxGeometry(l, h, p).rotateX(rx).rotateZ(rz), x, y, z, ry); },
    tube(m, r0, r1, h, x, y, z, n = 8, rx = 0, rz = 0, ry = 0) { api.poser(m, new THREE.CylinderGeometry(r0, r1, h, n).rotateX(rx).rotateZ(rz), x, y, z, ry); },
    solide(x, z, l, p, h, b = 0) { rects.push({ r: [x - l / 2, z - p / 2, x + l / 2, z + p / 2], b, h, mur: h - b > 2.4 }); },
    feu(x, y, z, h, lumiere = true) { feux.push([x, y, z, h]); if (lumiere) torches.push([x, y + 0.5, z]); },
    finir() {
      const groupe = new THREE.Group();
      for (const [nom, l] of Object.entries(lots)) {
        const lum = /fenetre|lanterne/.test(nom);
        const m = lum ? new THREE.MeshBasicMaterial({ color: COULEURS[nom] }) : new THREE.MeshStandardMaterial({ color: COULEURS[nom] ?? 0x8a8a8a, roughness: 0.95, side: /toile|etal|herbe/.test(nom) ? THREE.DoubleSide : THREE.FrontSide });
        m.name = nom;
        const o = new THREE.Mesh(mergeGeometries(l), m);
        groupe.add(o);
        if (!lum) { texturer(o); o.receiveShadow = true; o.castShadow = !/dalle|herbe/.test(nom); }
      }
      if (feux.length) groupe.add(creerFlammes(feux));
      scene.add(groupe);
      ajouterLieu(zone, rects, dalles);
      return { groupe, torches, zone, rects };
    },
  };
  return api;
}

/** Maison à colombages : rez-de-chaussée de pierre, étage en encorbellement, toit pentu. cote = façade (0 sud, 1 est, 2 nord, 3 ouest). */
function maison(c, x, z, l, p, cote, r) {
  const ry = cote * Math.PI / 2, cs = Math.cos(ry), sn = Math.sin(ry), y0 = -0.1, h1 = 2.7, h2 = 2.5, ov = 0.35;
  const P = (u, w) => [x + u * cs + w * sn, z - u * sn + w * cs];
  const b = (m, lu, h, pr, u, y, w, rx = 0, rz = 0) => { const [X, Z] = P(u, w); c.boite(m, lu, h, pr, X, y, Z, ry, rx, rz); };
  b('pierre', l, h1, p, 0, y0 + h1 / 2, 0);
  b('platre', l + ov * 2, h2, p + ov * 2, 0, h1 + h2 / 2, 0);
  const fz = p / 2 + ov + 0.03, fx = l / 2 + ov + 0.03;
  for (const s of [-1, 1]) {
    for (const y of [h1 + 0.08, h1 + h2 - 0.08]) { b('bois_fonce', l + ov * 2 + 0.12, 0.18, 0.1, 0, y, s * fz); b('bois_fonce', 0.1, 0.18, p + ov * 2 + 0.1, s * fx, y, 0); }
    const n = Math.round(l / 1.5);
    for (let i = 0; i <= n; i++) b('bois_fonce', 0.14, h2, 0.1, -l / 2 - ov + 0.07 + i * (l + ov * 2 - 0.14) / n, h1 + h2 / 2, s * fz);
    for (const t of [-1, 1]) { b('bois_fonce', 0.12, 2.4, 0.08, t * (l / 2 - 0.55), h1 + h2 / 2, s * fz, 0, t * 0.62); b('bois_fonce', 0.1, h2, 0.14, s * fx, h1 + h2 / 2, t * (p / 4)); }
  }
  for (let i = 0; i < Math.round(l / 1.2); i++) b('bois_fonce', 0.16, 0.2, 0.5, -l / 2 + 0.4 + i * 1.2, h1 - 0.12, p / 2 + 0.2);
  // toit : deux pans et pignons
  const ht = p * 0.72, pl = Math.hypot(p / 2 + ov + 0.35, ht), a = Math.atan2(ht, p / 2 + ov + 0.35), y1 = h1 + h2;
  for (const s of [-1, 1]) b(r % 3 ? 'ardoise' : 'chaume', l + ov * 2 + 0.7, r % 3 ? 0.14 : 0.3, pl + 0.1, 0, y1 + ht / 2, s * (p / 2 + ov + 0.35) / 2, s * a);
  const f = new THREE.Shape([new THREE.Vector2(-p / 2 - ov, 0), new THREE.Vector2(p / 2 + ov, 0), new THREE.Vector2(0, ht - 0.05)]);
  { const [X, Z] = P(0, 0); c.poser('platre', new THREE.ExtrudeGeometry(f, { depth: l + ov * 2 - 0.05, bevelEnabled: false }).translate(0, 0, -(l + ov * 2 - 0.05) / 2).rotateY(Math.PI / 2), X, y1, Z, ry); }
  b('pierre', 0.8, 2.6, 0.7, l * (r % 2 ? 0.28 : -0.3), y1 + ht * 0.72, -0.5); b('bois_fonce', 0.1, 0.1, 0.1, 0, y1 + ht, 0);
  // porte et fenêtres
  const dp = (r % 3 - 1) * l * 0.2;
  b('bois_fonce', 1.25, 2.2, 0.12, dp, 1.0, p / 2 + 0.03); b('taille1', 1.6, 0.22, 0.24, dp, 2.2, p / 2 + 0.05); b('taille1', 1.7, 0.14, 0.6, dp, 0.02, p / 2 + 0.3);
  for (const u of [-l * 0.34, l * 0.34]) if (Math.abs(u - dp) > 1.3) { b((r + (u > 0)) % 3 ? 'fenetre' : 'bois', 0.85, 0.85, 0.06, u, 1.45, p / 2 + 0.01); b('bois_fonce', 0.06, 0.9, 0.1, u, 1.45, p / 2 + 0.02); b('bois_fonce', 1.0, 0.07, 0.12, u, 1.0, p / 2 + 0.02); b('bois_fonce', 0.9, 0.05, 0.1, u, 1.45, p / 2 + 0.02); }
  for (const u of [-l * 0.27, l * 0.27]) { b((r * 2 + (u > 0)) % 4 ? 'fenetre' : 'bois', 0.8, 0.95, 0.06, u, h1 + 1.3, fz); b('bois_fonce', 0.06, 1.0, 0.1, u, h1 + 1.3, fz + 0.02); b('bois_fonce', 0.85, 0.05, 0.1, u, h1 + 1.35, fz + 0.02); }
  const [lx, lz] = P(dp + 1.05, p / 2 + 0.28);
  c.boite('fer', 0.04, 0.04, 0.5, ...[P(dp + 1.05, p / 2 + 0.2)].flatMap(([X, Z]) => [X, 2.35, Z]), ry); c.boite('lanterne_j', 0.16, 0.24, 0.16, lx, 2.12, lz); c.torches.push([lx, 2.1, lz]);
  const lg = cote % 2 ? p : l, pg = cote % 2 ? l : p;
  c.solide(x, z, lg, pg, h1 + 0.4); c.solide(x, z, lg + ov * 2, pg + ov * 2, y1 + ht * 0.55, h1 - 0.1);
}

function etal(c, x, z, ry, k) {
  const cs = Math.cos(ry), sn = Math.sin(ry), P = (u, w) => [x + u * cs + w * sn, z - u * sn + w * cs];
  const b = (m, l, h, p, u, y, w, rx = 0) => { const [X, Z] = P(u, w); c.boite(m, l, h, p, X, y, Z, ry, rx); };
  b('bois', 2.6, 0.1, 1.1, 0, 0.9, 0); b('etal', 2.6, 0.7, 0.04, 0, 0.5, 0.55);
  for (const u of [-1.25, 1.25]) for (const w of [-0.6, 0.6]) b('bois_fonce', 0.08, w > 0 ? 2.15 : 2.5, 0.08, u, w > 0 ? 1.05 : 1.25, w);
  for (let i = 0; i < 6; i++) b(i % 2 ? 'toile_r' : 'toile_e', 0.48, 0.03, 1.75, -1.2 + i * 0.48, 2.32, 0.12, 0.26);
  for (let i = 0; i < 9; i++) {
    const [X, Z] = P(-1.05 + i * 0.26, -0.15 + 0.22 * (i % 3)), R = 0.075 + 0.02 * (i % 3);
    if (k % 3 === 0) c.poser(['chaume', 'etal', 'herbe'][i % 3], new THREE.SphereGeometry(R, 8, 6), X, 1.0, Z); // fruits et légumes
    else if (k % 3 === 1) c.poser(i % 2 ? 'velours' : 'os', new THREE.SphereGeometry(R, 8, 6).scale(1, 0.7, 1.8), X, 1.0, Z); // viandes
    else c.tube(['toile_r', 'chaume', 'or'][i % 3], R * 0.8, R, 0.2, X, 1.04, Z, 8); // épices et pots
  }
  for (const u of [-0.9, 0.9]) { const [X, Z] = P(u, 0.85); c.poser(u < 0 ? 'lanterne_r' : 'lanterne_j', new THREE.SphereGeometry(0.13, 10, 8).scale(1, 1.25, 1), X, 1.95, Z); }
  const [tx, tz] = P(0, 0.9); c.torches.push([tx, 2.0, tz]);
  const t = Math.abs(sn) > 0.5; c.solide(x, z, t ? 1.3 : 2.7, t ? 2.7 : 1.3, 1.2);
}

function village(scene) {
  const c = chantier(scene, VILLAGE);
  c.boite('dalle1', 48, 0.1, 40, 70, -0.075, 54);
  // rangées de maisons : la place au centre, des venelles entre elles, une rue de ronde le long de la palissade
  [[55.6, 40, 7.6, 6, 0], [65.4, 39.8, 8, 6.2, 0], [75.4, 40, 8, 6, 0], [85, 40.2, 7.4, 6, 0], [55.6, 68, 7.6, 6, 2], [65.2, 68.2, 7.8, 6, 2], [76, 68, 8, 6.2, 2], [85.6, 67.8, 7.4, 6, 2],
    [53, 48.8, 5.6, 5.4, 1], [53, 59.6, 5.6, 5.4, 1], [87.4, 48.6, 5.8, 5.4, 3], [87.4, 59.4, 5.8, 5.4, 3]].forEach((m, i) => maison(c, ...m, i + 1));
  [[64, 49.2, 0], [70, 48.2, 0], [76, 49.2, 0], [64, 58.8, Math.PI], [76, 58.8, Math.PI], [79.6, 54, -Math.PI / 2]].forEach(([x, z, r], i) => etal(c, x, z, r, i));
  // le puits-fontaine
  c.tube('taille1', 1.55, 1.7, 0.85, 70, 0.35, 54, 12); c.tube('taille0', 1.75, 1.75, 0.14, 70, 0.8, 54, 12); c.tube('sang_eau', 1.3, 1.3, 0.05, 70, 0.84, 54, 12);
  c.tube('taille2', 0.2, 0.3, 2.2, 70, 1.3, 54, 8); c.tube('taille0', 0.6, 0.18, 0.3, 70, 2.45, 54, 10); c.poser('taille1', new THREE.ConeGeometry(0.2, 0.7, 8), 70, 2.95, 54);
  c.solide(70, 54, 3.4, 3.4, 1.2);
  // guirlandes de lanternes au-dessus de la place
  for (const [ax, az, bx, bz] of [[61, 46, 79, 62], [79, 46, 61, 62], [61, 54, 70, 62.5], [79, 54, 70, 45.6]]) for (let i = 0; i < 9; i++) {
    const t = i / 8, x = ax + (bx - ax) * t, z = az + (bz - az) * t, y = 4.4 - 1.1 * Math.sin(Math.PI * t);
    c.poser(i % 2 ? 'lanterne_r' : 'lanterne_j', new THREE.SphereGeometry(0.15, 8, 6).scale(1, 1.3, 1), x, y, z);
    if (i < 8) { const u = (i + 1) / 8, X = ax + (bx - ax) * u, Z = az + (bz - az) * u, Y = 4.4 - 1.1 * Math.sin(Math.PI * u), d = Math.hypot(X - x, Z - z); c.boite('fer', 0.02, 0.02, Math.hypot(d, Y - y), (x + X) / 2, (y + Y) / 2 + 0.2, (z + Z) / 2, Math.atan2(X - x, Z - z), -Math.atan2(Y - y, d)); }
  }
  for (const [x, z] of [[61, 46], [79, 46], [61, 62], [79, 62], [70, 62.5], [70, 45.6]]) { c.tube('bois_fonce', 0.07, 0.09, 4.7, x, 2.3, z, 7); c.solide(x, z, 0.3, 0.3, 4.6); c.torches.push([x, 3.4, z]); }
  // palissade, deux portes : à l'ouest vers la forêt, au sud
  const pal = (ax, az, bx, bz) => { const d = Math.hypot(bx - ax, bz - az), n = Math.round(d / 0.36); for (let i = 0; i <= n; i++) { const t = i / n, h = 3 + 0.25 * Math.sin(i * 7.3); c.tube('bois', 0.02, 0.17, h, ax + (bx - ax) * t, h / 2 - 0.1, az + (bz - az) * t, 5); } c.solide((ax + bx) / 2, (az + bz) / 2, Math.abs(bx - ax) + 0.4, Math.abs(bz - az) + 0.4, 3); };
  pal(46, 34, 94, 34); pal(94, 34, 94, 74); pal(94, 74, 72.4, 74); pal(67.6, 74, 46, 74); pal(46, 74, 46, 56.4); pal(46, 51.6, 46, 34);
  for (const [x, z, t] of [[46, 54, 0], [70, 74, 1]]) for (const s of [-1, 1]) {
    const X = x + (t ? s * 2.6 : 0), Z = z + (t ? 0 : s * 2.6); c.boite('taille1', 0.9, 4, 0.9, X, 1.9, Z); c.boite('taille0', 1.15, 0.25, 1.15, X, 4, Z); c.solide(X, Z, 0.9, 0.9, 4.2); c.feu(X, 4.15, Z, 0.8);
    if (s > 0) c.boite('bois_fonce', t ? 5.4 : 0.35, 0.4, t ? 0.35 : 5.4, x, 3.5, z);
  }
  // désordre des ruelles : charrettes, tonneaux, linge, grilles d'égout
  for (const [x, z, r] of [[58.5, 64, 0.5], [82.5, 44.2, 2.2], [89.5, 54.2, 1.6]]) {
    c.boite('bois', 1.2, 0.12, 2.1, x, 0.75, z, r); for (const s of [-1, 1]) { const X = x + Math.cos(r) * s * 0.7, Z = z - Math.sin(r) * s * 0.7; c.poser('bois_fonce', new THREE.TorusGeometry(0.5, 0.06, 6, 16).rotateY(Math.PI / 2), X, 0.5, Z, r); c.boite('bois', 0.06, 0.4, 2.1, X, 0.98, Z, r); }
    c.solide(x, z, 1.7, 1.8, 1.1);
  }
  for (const [x, z] of [[60.4, 43.6], [61.2, 43.9], [70.8, 43.6], [80.4, 64.6], [49.5, 64.2], [91.6, 63.8], [91.8, 44.6], [59.8, 71.6]]) { c.tube('bois', 0.32, 0.32, 0.9, x, 0.4, z, 10); for (const y of [0.15, 0.65]) c.tube('fer', 0.335, 0.335, 0.05, x, y, z, 10); c.solide(x, z, 0.7, 0.7, 0.95); }
  for (const [x, z, l] of [[60.2, 40, 2.6], [70.4, 68, 2.6], [80.6, 40, 2.4]]) for (let i = 0; i < 4; i++) c.boite(i % 2 ? 'toile_e' : 'toile_t', l / 4 - 0.08, 0.8, 0.02, x - l / 2 + (i + 0.5) * l / 4, 3.5, z);
  for (const [x, z] of GRILLES) { c.tube('fer', 0.75, 0.75, 0.04, x, -0.01, z, 16); for (let i = -3; i <= 3; i++) c.boite('abime', 0.09, 0.05, 1.3 - Math.abs(i) * 0.14, x + i * 0.19, 0.0, z); }
  return c.finir();
}

function camp(scene) {
  const c = chantier(scene, CAMP), { x: fx, z: fz } = FEU_CAMP;
  for (const [x, z, r] of [[-82, 57.5, 0.7], [-74, 54.8, 0], [-66.5, 58, -0.8], [-82, 68.5, 2.4], [-74, 71.8, 3.14], [-66.2, 68.5, -2.3]]) {
    const cs = Math.cos(r), sn = Math.sin(r);
    for (const s of [-1, 1]) c.boite('toile_t', 0.05, 3.0, 3.8, x + cs * s * 0.82, 1.15, z - sn * s * 0.82, r, 0, s * 0.62);
    for (const w of [-1.9, 1.9]) c.tube('bois_fonce', 0.05, 0.05, 2.7, x + sn * w, 1.25, z + cs * w, 6);
    c.solide(x, z, 2.5, 3.2, 2.3);
  }
  for (let i = 0; i < 12; i++) { const a = i / 12 * 6.283; c.poser('taille2', new THREE.DodecahedronGeometry(0.24), fx + Math.cos(a) * 1.05, 0.05, fz + Math.sin(a) * 1.05); }
  for (let i = 0; i < 5; i++) c.tube('bois_fonce', 0.09, 0.09, 1.3, fx, 0.2, fz, 7, 1.3, 0, i * 1.26);
  c.solide(fx, fz, 1.9, 1.9, 0.7);
  for (const [x, z, r] of [[-71, 63.5, 1.57], [-77, 62.5, 1.57], [-74, 66.3, 0]]) { c.tube('bois', 0.2, 0.2, 1.9, x, 0.18, z, 8, 0, 1.57, r); }
  for (const [x, z] of [[-86, 62], [-62, 63.6]]) { // miradors
    for (const a of [-1, 1]) for (const b of [-1, 1]) c.tube('bois_fonce', 0.1, 0.12, 4.6, x + a * 0.95, 2.2, z + b * 0.95, 7);
    c.boite('bois', 2.5, 0.14, 2.5, x, 3.6, z); for (const s of [-1, 1]) { c.boite('bois', 2.5, 0.12, 0.1, x, 4.4, z + s * 1.2); c.boite('bois', 0.1, 0.12, 2.5, x + s * 1.2, 4.4, z); }
    c.poser('toile_t', new THREE.ConeGeometry(2, 1.1, 4).rotateY(0.785), x, 5.4, z); c.solide(x, z, 2.2, 2.2, 3.4); c.dalles.push({ r: [x - 1.25, z - 1.25, x + 1.25, z + 1.25], b: 3.5, h: 3.67 }); c.feu(x, 4.5, z + 1.2, 0.4);
  }
  const n = 104; // palissade ovale, avec l'entrée à l'est et une brèche basse à l'ouest
  for (let i = 0; i < n; i++) { const a = i / n * 6.283, x = -74 + Math.cos(a) * 13.6, z = 63 + Math.sin(a) * 12.6; if (Math.abs(Math.sin(a)) < 0.17 && Math.cos(a) > 0 || i > 50 && i < 54) continue; const h = 2.4 + 0.3 * Math.sin(i * 5.1); c.tube('bois', 0.03, 0.18, h, x, h / 2 - 0.15, z, 5); c.rects.push({ r: [x - 0.45, z - 0.45, x + 0.45, z + 0.45], b: 0, h: 2.3, mur: false, fente: true }); }
  for (const [x, z] of [[-79, 60.5], [-70, 58.6], [-68.6, 66.2], [-79.6, 65.8]]) { c.boite('bois', 0.9, 0.8, 0.9, x, 0.35, z, x); c.boite('bois_fonce', 0.95, 0.08, 0.95, x, 0.4, z, x); c.solide(x, z, 1.1, 1.1, 0.8); }
  for (const [x, z] of [[-77.6, 57.2], [-70.4, 69.4]]) { for (const s of [-0.7, 0.7]) c.tube('bois_fonce', 0.05, 0.05, 1.3, x + s, 0.6, z, 6); c.boite('bois_fonce', 1.6, 0.07, 0.07, x, 1.1, z); for (let i = 0; i < 4; i++) c.tube('fer', 0.012, 0.02, 1.7, x - 0.5 + i * 0.33, 0.85, z + 0.12, 5, 0.12); c.solide(x, z, 1.7, 0.5, 1.2); }
  for (const [x, z, r] of HERBES) for (let i = 0; i < 90; i++) { const a = i * 2.4, d = r * Math.sqrt(i / 90), h = 0.8 + 0.5 * Math.abs(Math.sin(i * 3.7)); c.poser('herbe', new THREE.PlaneGeometry(0.09, h).translate(0, h / 2, 0).rotateX(0.18 * Math.sin(i)), x + Math.cos(a) * d, solY(x, z) - 0.05, z + Math.sin(a) * d, a); }
  return c.finir();
}

function pont(scene) {
  let y = 0;
  for (let x = PONT.x0; x <= PONT.x1; x += 2) y = Math.max(y, solY(x, PONT.z), solY(x, PONT.z - 2.4), solY(x, PONT.z + 2.4));
  y = PONT.y = Math.max(3.4, y + 0.9);
  const c = chantier(scene, [PONT.x0 - 6, PONT.z - 6, PONT.x1 + 6, PONT.z + 6]), Z = PONT.z, fin = PONT.x0 + 8;
  const travee = (a, b) => { c.boite('dalle1', b - a, 0.5, 5, (a + b) / 2, y - 0.25, Z); c.dalles.push({ r: [a, Z - 2.5, b, Z + 2.5], b: y - 0.5, h: y }); };
  travee(fin, PONT.x1);
  for (let x = PONT.x1 - 4; x > fin; x -= 9) { c.boite('pierre', 2.2, y + 3, 5.2, x, (y - 0.4) / 2 - 1.5, Z); for (const s of [-1, 1]) c.tube('taille1', 0.2, 1.1, 1.6, x, y - 1.2, Z + s * 2.7, 6); c.boite('taille2', 4.6, 0.7, 4.9, x, y - 0.8, Z); }
  for (const s of [-1, 1]) {
    for (let x = PONT.x1, i = 0; x > fin; x -= 1.1, i++) { if ([7, 8, 19, 20, 21, 33].includes(i) && s > 0 || [13, 14, 28, 29].includes(i) && s < 0) continue; c.boite('taille1', 1.08, i % 2 ? 1.35 : 0.85, 0.4, x - 0.5, y + (i % 2 ? 0.67 : 0.42), Z + s * 2.35); }
    c.rects.push({ r: [fin, Z + s * 2.35 - 0.25, PONT.x1, Z + s * 2.35 + 0.25], b: y, h: y + 1.4, mur: false });
  }
  // porte-tour au départ, herse et pont-levis à l'arrivée
  for (const x of [PONT.x1 + 0.6, fin + 3.4]) for (const s of [-1, 1]) { c.boite('pierre', 1.8, y + 7, 1.8, x, y / 2 + 1.5, Z + s * 2.7); c.boite('taille0', 2.1, 0.4, 2.1, x, y + 5, Z + s * 2.7); c.solide(x, Z + s * 2.7, 1.8, 1.8, y + 5, 0); c.feu(x - 1, y + 2.4, Z + s * 1.85, 0.6); }
  c.boite('pierre', 1.5, 1.6, 4, fin + 3.4, y + 4.2, Z); c.boite('pierre', 1.6, y + 5, 4.2, PONT.x1 + 1.4, y / 2 + 1.5, Z); c.solide(PONT.x1 + 1.4, Z, 1.6, 4.2, y + 4, 0);
  for (let i = -5; i <= 5; i++) c.tube('fer', 0.04, 0.04, 1.4, fin + 3.4, y + 3.4, Z + i * 0.33, 5);
  c.boite('bois', 5, 0.2, 3.6, fin - 1.7, y + 1.6, Z, 0, 0, -0.85); for (const s of [-1, 1]) c.boite('fer', 5.4, 0.05, 0.05, fin + 0.4, y + 3.3, Z + s * 1.7, 0, 0, 0.15);
  // chariots renversés, braises mourantes, éboulis
  for (const [x, s] of [[-59, 1], [-68.5, -1], [-78, 1], [-86, -1]]) { c.boite('bois', 2.2, 0.12, 1.3, x, y + 0.6, Z + s * 1.4, 0.3, 1.1); c.poser('bois_fonce', new THREE.TorusGeometry(0.5, 0.06, 6, 16), x + 0.7, y + 0.55, Z + s * 0.75, 0.3); c.poser('bois_fonce', new THREE.TorusGeometry(0.5, 0.06, 6, 16).rotateX(1.4), x - 1.3, y + 0.1, Z + s * 0.9); c.rects.push({ r: [x - 1.2, Z + s * 1.4 - 0.7, x + 1.2, Z + s * 1.4 + 0.7], b: y, h: y + 1.2, mur: false }); }
  for (const [x, s] of [[-63.5, -1], [-73, 1], [-82.5, -1]]) { for (let i = 0; i < 4; i++) c.tube('bois_fonce', 0.06, 0.06, 0.8, x, y + 0.1, Z + s * 1.4, 6, 1.3, 0, i * 1.57); c.feu(x, y + 0.05, Z + s * 1.4, 0.55); }
  for (let i = 0; i < 26; i++) c.poser('taille2', new THREE.DodecahedronGeometry(0.12 + 0.13 * Math.abs(Math.sin(i * 4.1))), fin + 6 + i * 1.5, y + 0.08, Z + Math.sin(i * 9.7) * 2);
  return c.finir();
}

export function creerLieux(scene, niveau) {
  const sites = [village(scene), camp(scene), pont(scene)];
  for (const s of sites) niveau.torches.push(...s.torches);
  return {
    village: sites[0], camp: sites[1], pont: sites[2], sites,
    maj(camera, dehors) { for (const s of sites) { const [a, b, c, d] = s.zone; s.groupe.visible = dehors && Math.hypot(Math.max(a - camera.position.x, 0, camera.position.x - c), Math.max(b - camera.position.z, 0, camera.position.z - d)) < 75; } },
  };
}
