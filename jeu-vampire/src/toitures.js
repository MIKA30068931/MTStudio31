// Les toits de Glencairn, vus du ciel : ardoises posées en rangs, faîtage de fer forgé, lucarnes éclairées,
// cheminées, girouettes, flèches évasées des tours et terrasses de plomb.
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { reliefImage } from './relief.js';

/** Petit hasard reproductible : le château garde la même toiture d'une partie à l'autre. */
function suite(graine) { let s = graine; return () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646; }
function toile(n, dessiner) {
  const c = document.createElement('canvas'); c.width = c.height = n;
  dessiner(c.getContext('2d'), n);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return t;
}
let ardoises, plombs;
/** Ardoises d'Écosse : rangs décalés, teintes mêlées, bas usé, quelques lichens. Un carreau couvre 3,2 m. */
export const texturesArdoise = () => (ardoises ||= (() => {
  const h = suite(4711), map = toile(1024, (g, n) => {
    const rangs = 12, cols = 9, H = n / rangs, L = n / cols;
    g.fillStyle = '#15161d'; g.fillRect(0, 0, n, n);
    for (let r = 0; r < rangs; r++) for (let c = -1; c <= cols; c++) {
      const graine = suite(977 + r * 131 + ((c + cols) % cols) * 17), x = c * L + (r % 2) * L / 2 + (graine() - 0.5) * 5, y = r * H;
      const clair = 88 + graine() * 58, chaud = graine(), usure = graine() < 0.07 ? 0.62 : 1, k = clair * usure;
      const teinte = chaud > 0.86 ? [1.06, 0.95, 1.05] : chaud > 0.7 ? [0.92, 1.02, 1] : [0.93, 0.98, 1.16];
      const d = g.createLinearGradient(0, y, 0, y + H);
      const ton = (v) => `rgb(${teinte.map((q) => Math.round(Math.min(255, k * q * v))).join()})`;
      d.addColorStop(0, ton(0.5)); d.addColorStop(0.25, ton(0.86)); d.addColorStop(0.88, ton(1.12)); d.addColorStop(1, ton(1.4));
      g.fillStyle = d;
      const coin = 5 + graine() * 9, bas = y + H - 4 - graine() * 5;
      g.beginPath(); g.moveTo(x + 2, y); g.lineTo(x + L - 2, y); g.lineTo(x + L - 2, bas - coin * graine()); g.lineTo(x + L - 2 - coin, bas); g.lineTo(x + 2 + coin, bas); g.lineTo(x + 2, bas - coin * graine()); g.fill();
      g.strokeStyle = 'rgba(12,12,18,.55)'; g.lineWidth = 1.5; // feuilletage de la pierre
      for (let i = 0; i < 2; i++) { const yy = y + H * (0.3 + graine() * 0.5); g.beginPath(); g.moveTo(x + 6 + graine() * 20, yy); g.lineTo(x + L * (0.5 + graine() * 0.4), yy + (graine() - 0.5) * 7); g.globalAlpha = 0.35; g.stroke(); g.globalAlpha = 1; }
    }
    for (let i = 0; i < 130; i++) { const x = h() * n, y = h() * n, r = 2 + h() * 9; g.fillStyle = h() < 0.6 ? `rgba(112,124,84,${0.1 + h() * 0.22})` : `rgba(176,172,150,${0.08 + h() * 0.14})`; g.beginPath(); g.ellipse(x, y, r, r * 0.7, h() * 3, 0, 7); g.fill(); }
  });
  return [map, reliefImage(map, 5, 1024)];
})());
/** Terrasses de plomb : longues feuilles, ourlets saillants, coulures et mousse. Un carreau couvre 4 m. */
const texturesPlomb = () => (plombs ||= (() => {
  const h = suite(90210), map = toile(1024, (g, n) => {
    const L = n / 5;
    for (let c = 0; c < 5; c++) for (let r = 0; r < 2; r++) { const k = 92 + h() * 24, y = (r + (c % 2) * 0.5) * n / 2; for (const yy of [y, y - n]) { g.fillStyle = `rgb(${k * 0.95 | 0},${k | 0},${k * 1.12 | 0})`; g.fillRect(c * L, yy, L, n / 2); g.fillStyle = 'rgba(20,22,32,.75)'; g.fillRect(c * L, yy, L, 4); g.fillStyle = 'rgba(190,196,214,.35)'; g.fillRect(c * L, yy + 4, L, 5); } }
    for (let i = 0; i < 260; i++) { const x = h() * n, y = h() * n, r = 14 + h() * 70, d = g.createRadialGradient(x, y, 0, x, y, r), a = 0.05 + h() * 0.14, q = h(); const t = q < 0.45 ? '26,28,40' : q < 0.75 ? '168,176,192' : '74,92,66'; d.addColorStop(0, `rgba(${t},${a})`); d.addColorStop(1, `rgba(${t},0)`); g.fillStyle = d; g.fillRect(x - r, y - r, r * 2, r * 2); }
    for (let c = 0; c < 5; c++) { const x = c * L; const d = g.createLinearGradient(x - 14, 0, x + 14, 0); d.addColorStop(0, 'rgba(16,18,28,0)'); d.addColorStop(0.3, 'rgba(16,18,28,.85)'); d.addColorStop(0.5, 'rgba(178,186,206,1)'); d.addColorStop(0.7, 'rgba(120,128,148,1)'); d.addColorStop(0.8, 'rgba(16,18,28,.85)'); d.addColorStop(1, 'rgba(16,18,28,0)'); g.fillStyle = d; g.fillRect(x - 14, 0, 28, n); if (!c) { g.save(); g.translate(n, 0); g.fillRect(-14, 0, 28, n); g.restore(); } }
  });
  return [map, reliefImage(map, 4, 1024)];
})());

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const nue = (g) => { const q = g.index ? g.toNonIndexed() : g; for (const k of Object.keys(q.attributes)) if (k !== 'position') q.deleteAttribute(k); q.computeVertexNormals(); return q; };
/** Poutre à section carrée d'un point à un autre. */
const barre = (a, b, l, h = l) => { const d = b.clone().sub(a), g = new THREE.BoxGeometry(l, h, d.length()), m = new THREE.Matrix4().lookAt(b, a, Math.abs(d.y) > d.length() * 0.98 ? V(1, 0, 0) : V(0, 1, 0)); return g.applyMatrix4(m).translate((a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2); };
/** Plaque d'épaisseur e, du bord bas (a, b) au bord haut (d, c), posée au-dessus. */
const pan = (a, b, c, d, e) => { const n = b.clone().sub(a).cross(d.clone().sub(a)).normalize(); if (n.y < 0) n.negate(); n.multiplyScalar(e); const p = [a, b, c, d], q = p.map((v) => v.clone().add(n)), t = [], tri = (...l) => l.forEach((v) => t.push(v.x, v.y, v.z)); const quad = (w, x, y, z) => { tri(w, x, y); tri(w, y, z); };
  const sens = b.clone().sub(a).cross(d.clone().sub(a)).dot(n) > 0; const f = sens ? quad : (w, x, y, z) => quad(z, y, x, w); f(...q); f(p[3], p[2], p[1], p[0]); for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; f(p[i], p[j], q[j], q[i]); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(t, 3)); return g; };
const ciel = { faite: 17.6, egout: 10.7, demi: 12.4, long: 9.2 };
const pente = (x) => ciel.egout + (ciel.demi - Math.abs(x)) * (ciel.faite - ciel.egout) / ciel.demi; // hauteur du grand comble

/** Une chauve-souris découpée dans la tôle, pour les girouettes. */
function girouette(e = 1) {
  const s = new THREE.Shape([[0, 0.16], [0.05, 0.27], [0.1, 0.17], [0.3, 0.3], [0.72, 0.24], [0.6, 0.08], [0.5, 0.12], [0.38, -0.04], [0.26, 0.04], [0.1, -0.16], [0, -0.22]].flatMap(([x, y], i, l) => (i ? [[x, y]] : [[x, y]])).concat([[-0.1, -0.16], [-0.26, 0.04], [-0.38, -0.04], [-0.5, 0.12], [-0.6, 0.08], [-0.72, 0.24], [-0.3, 0.3], [-0.1, 0.17], [-0.05, 0.27]]).map(([x, y]) => new THREE.Vector2(x * e, y * e)));
  return new THREE.ExtrudeGeometry(s, { depth: 0.03, bevelEnabled: false });
}

/** Pose la toiture ; `texturer` habille les matières du château, `tours` = [x, z, hauteur du mur]. */
export function creerToitures(scene, chateau, vis, texturer) {
  const lots = { toits: {}, tours: {} };
  let ou = 'toits';
  const mettre = (m, ...g) => (lots[ou][m] ||= []).push(...g.map(nue));
  // ---- grand comble
  const { faite, long, demi } = ciel;
  mettre('plomb', new THREE.CylinderGeometry(0.17, 0.17, long * 2, 8).rotateX(Math.PI / 2).translate(0, faite, 0));
  for (let z = -8.6; z <= 8.61; z += 0.43) { // crête de fer forgé
    mettre('fer', new THREE.ConeGeometry(0.035, 0.62, 4).translate(0, faite + 0.42, z), new THREE.TorusGeometry(0.1, 0.018, 4, 10).rotateY(Math.PI / 2).translate(0, faite + 0.26, z + 0.215));
  }
  mettre('fer', barre(V(0, faite + 0.4, -8.7), V(0, faite + 0.4, 8.7), 0.035));
  for (const s of [-1, 1]) {
    const z = s * (long + 0.02);
    for (const c of [-1, 1]) { // rives de pierre et crochets gothiques
      mettre('taille1', barre(V(c * demi, 10.75, z), V(0, faite + 0.12, z), 0.42, 0.34));
      for (let k = 1; k < 8; k++) { const x = c * demi * (1 - k / 8); mettre('taille1', new THREE.DodecahedronGeometry(0.17).scale(1, 1.35, 0.8).translate(x, pente(x) + 0.4, z)); }
    }
    mettre('taille1', new THREE.CylinderGeometry(0.2, 0.34, 0.9, 8).translate(0, faite + 0.5, z), new THREE.DodecahedronGeometry(0.3).translate(0, faite + 1.1, z));
    mettre('fer', new THREE.CylinderGeometry(0.03, 0.05, 1.9, 6).translate(0, faite + 2.2, z), girouette(s > 0 ? 1 : 0.8).rotateY(0.5 * s).translate(0, faite + 2.75, z));
    mettre('or', new THREE.SphereGeometry(0.09, 8, 6).translate(0, faite + 3.2, z));
    mettre('plomb', barre(V(s * (demi - 0.05), 10.78, -long), V(s * (demi - 0.05), 10.78, long), 0.34, 0.16)); // chéneau
  }
  for (const s of [-1, 1]) for (const z of [-5.6, 0, 5.6]) { // lucarnes à pignon
    const P = (d, y, u) => V(s * d, y, z + u), av = 8.7, l = 0.85, bas = pente(av) - 0.1, mur = bas + 1.75, haut = mur + 1.05, fond = (y) => demi - (y - ciel.egout) * demi / (faite - ciel.egout);
    const face = new THREE.Shape([[-l, bas], [l, bas], [l, mur], [0, haut], [-l, mur]].map(([u, y]) => new THREE.Vector2(u, y)));
    mettre('facade', new THREE.ExtrudeGeometry(face, { depth: av - fond(mur), bevelEnabled: false }).rotateY(-Math.PI / 2).scale(s, 1, 1).translate(s * av, 0, z));
    for (const c of [-1, 1]) {
      mettre('ardoise', pan(P(av + 0.25, mur - 0.16, c * (l + 0.2)), P(fond(mur) - 0.3, mur - 0.16, c * (l + 0.2)), P(fond(haut) - 0.2, haut + 0.03, 0), P(av + 0.25, haut + 0.03, 0), 0.09));
      mettre('taille1', barre(P(av + 0.12, bas, c * l), P(av + 0.12, mur, c * l), 0.2), barre(P(av + 0.22, mur - 0.1, c * (l + 0.16)), P(av + 0.22, haut + 0.06, 0), 0.14, 0.16));
    }
    mettre('taille1', barre(P(av + 0.14, bas + 0.1, -l - 0.12), P(av + 0.14, bas + 0.1, l + 0.12), 0.26, 0.2));
    mettre('fer', new THREE.ConeGeometry(0.06, 0.8, 5).translate(s * (av + 0.2), haut + 0.45, z));
    const w = 0.42, v = new THREE.Shape(); v.moveTo(-w, 0); v.lineTo(w, 0); v.lineTo(w, 0.85); v.quadraticCurveTo(w * 0.85, 1.25, 0, 1.55); v.quadraticCurveTo(-w * 0.85, 1.25, -w, 0.85);
    mettre('verre_rouge', new THREE.ShapeGeometry(v, 6).rotateY(s * Math.PI / 2).translate(s * (av + 0.03), bas + 0.28, z));
    mettre('fer', barre(P(av + 0.05, bas + 0.28, 0), P(av + 0.05, bas + 1.8, 0), 0.05));
  }
  const pots = (x, y, z, n, e) => { for (let i = 0; i < n; i++) mettre('terre', new THREE.CylinderGeometry(0.15, 0.2, 0.7, 8, 1).translate(x, y + 0.35, z + (i - (n - 1) / 2) * e), new THREE.CylinderGeometry(0.19, 0.19, 0.1, 8).translate(x, y + 0.7, z + (i - (n - 1) / 2) * e)); };
  for (const [x, z] of [[-4.6, -2.8], [4.6, 2.8], [4.6, -7.2], [-4.6, 7.2]]) { // souches du comble
    const b = pente(x) - 0.8, h = 18.5;
    mettre('taille1', new THREE.BoxGeometry(1, h - b, 1.9).translate(x, (h + b) / 2, z)); mettre('facade', new THREE.BoxGeometry(1.25, 0.2, 2.15).translate(x, h - 0.5, z), new THREE.BoxGeometry(1.35, 0.22, 2.25).translate(x, h, z));
    mettre('plomb', barre(V(x - Math.sign(x) * -0.62, pente(Math.abs(x) + 0.6) + 0.1, z - 1.05), V(x - Math.sign(x) * -0.62, pente(Math.abs(x) + 0.6) + 0.1, z + 1.05), 0.3, 0.14));
    pots(x, h + 0.1, z, 3, 0.58);
  }
  for (const x of [-24, 24]) pots(x, 13.42, -3, 2, 0.6);
  // ---- terrasses de plomb, à fleur des dalles où l'on se pose
  for (const [x0, z0, x1, z1] of [[-30, -27, -12.05, 9], [12.05, -9, 30, 9], [-12.05, -27, 12, -9.45]]) mettre('plomb', new THREE.PlaneGeometry(x1 - x0, z1 - z0).rotateX(-Math.PI / 2).translate((x0 + x1) / 2, 10.712, (z0 + z1) / 2));
  // ---- flèches des tours d'angle : elles remplacent les cônes du modèle
  ou = 'tours';
  chateau.traverse((o) => {
    if (!o.isMesh || o.material.name !== 'tartan_bleu' || !/^z_sols/.test(o.parent?.name + o.name) && !/^z_sols/.test(o.name)) return;
    o.updateWorldMatrix(true, false);
    const p = o.geometry.attributes.position, v = V(), pointes = [], q = [];
    for (let i = 0; i < p.count; i++) q.push(v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld).toArray());
    for (const [x, y, z] of q) { const t = pointes.find((k) => Math.hypot(k.x - x, k.z - z) < 3.4); if (!t) pointes.push({ x, z, x0: x, x1: x, z0: z, z1: z, y0: y, y1: y }); else { t.x0 = Math.min(t.x0, x); t.x1 = Math.max(t.x1, x); t.z0 = Math.min(t.z0, z); t.z1 = Math.max(t.z1, z); t.y0 = Math.min(t.y0, y); t.y1 = Math.max(t.y1, y); t.x = (t.x0 + t.x1) / 2; t.z = (t.z0 + t.z1) / 2; } }
    o.visible = false;
    pointes.forEach(({ x, z, y0 }, n) => {
      mettre('ardoise', new THREE.LatheGeometry([[2.42, 0], [2.1, 0.3], [1.72, 0.95], [1.3, 1.95], [0.86, 3.2], [0.4, 4.7], [0.09, 5.9]].map(([r, y]) => new THREE.Vector2(r, y)), 16).translate(x, y0 - 0.12, z));
      mettre('taille1', new THREE.CylinderGeometry(2.36, 2.2, 0.16, 16).translate(x, y0 - 0.16, z));
      for (let i = 0; i < 16; i++) { const a = (i + 0.5) / 16 * Math.PI * 2; mettre('taille1', new THREE.BoxGeometry(0.2, 0.36, 0.42).rotateY(a).translate(x + Math.sin(a) * 2.02, y0 - 0.42, z + Math.cos(a) * 2.02)); }
      mettre('plomb', new THREE.CylinderGeometry(0.1, 0.24, 0.5, 8).translate(x, y0 + 5.6, z));
      mettre('fer', new THREE.CylinderGeometry(0.03, 0.045, 1.7, 5).translate(x, y0 + 6.6, z), girouette(0.75).rotateY(0.4 + n * 0.21).translate(x, y0 + 7.05, z));
      mettre('or', new THREE.SphereGeometry(0.12, 8, 6).translate(x, y0 + 6.05, z), new THREE.SphereGeometry(0.06, 6, 5).translate(x, y0 + 7.45, z));
      for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2 + Math.PI / 4, r = 1.42; mettre('facade', new THREE.BoxGeometry(0.52, 0.75, 0.9).translate(0, 1.55, r - 0.2).rotateY(a).translate(x, y0, z)); mettre('ardoise', new THREE.ConeGeometry(0.52, 0.75, 4).rotateY(Math.PI / 4).scale(0.9, 1, 1.35).translate(0, 2.28, r - 0.2).rotateY(a).translate(x, y0, z)); mettre('verre_rouge', new THREE.PlaneGeometry(0.28, 0.46).translate(0, 1.55, r + 0.27).rotateY(a).translate(x, y0, z)); }
    });
  });
  // ---- matières
  const [pm, pn] = texturesPlomb(), std = (nom, o) => Object.assign(new THREE.MeshStandardMaterial(o), { name: nom });
  const mats = { ardoise: std('ardoise', {}), taille1: std('taille1', { color: 0x8a8494 }), facade: std('facade', {}), verre_rouge: std('verre_rouge', {}), fer: std('ferronnerie', { color: 0x16141c, metalness: 0.7, roughness: 0.45 }), or: std('dorure', { color: 0xb8862c, metalness: 0.85, roughness: 0.3 }), terre: std('terre_cuite', { color: 0x7c4430, roughness: 0.9 }), plomb: std('plomb', { color: 0x9698a8, map: pm, normalMap: pn, roughness: 0.62, metalness: 0.25 }) };
  for (const [lieu, parMat] of Object.entries(lots)) for (const [nom, l] of Object.entries(parMat)) {
    const m = new THREE.Mesh(mergeGeometries(l), mats[nom]); m.name = `toiture_${lieu}_${nom}`; m.receiveShadow = true;
    if (nom === 'plomb') { const p = m.geometry.attributes.position, uv = new Float32Array(p.count * 2); for (let i = 0; i < p.count; i++) { uv[i * 2] = p.getX(i) / 4; uv[i * 2 + 1] = p.getZ(i) / 4; } m.geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); } else texturer(m);
    if (nom !== 'verre_rouge' && nom !== 'plomb') m.castShadow = true;
    scene.add(m);
    if (lieu === 'toits') vis.ajouter('toits', m);
  }
}
