// Ce qui vit dans les pièces : portraits d'ancêtres peints par le code, bain de sang, grand orgue.
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { pieceDe, ETAGE } from './etages.js';

const CASE = [256, 320], COLONNES = 5;
// fond, habit, col, vernis : cinq siècles de mode, le même visage
const ANCETRES = [
  ['#1d1510', '#3a0d12', 'fraise', 'rgba(150,96,30,.34)'], ['#12161c', '#15151a', 'jabot', 'rgba(110,86,50,.3)'],
  ['#1a1016', '#54121a', 'fourrure', 'rgba(140,70,40,.3)'], ['#0f1712', '#1c2a20', 'jabot', 'rgba(110,110,50,.32)'],
  ['#191208', '#4a3a16', 'fraise', 'rgba(160,110,30,.36)'], ['#141018', '#2a1838', 'haut', 'rgba(110,70,90,.3)'],
  ['#100e14', '#101014', 'haut', 'rgba(90,80,90,.34)'], ['#1b130d', '#3c2412', 'fourrure', 'rgba(150,100,40,.34)'],
  ['#170c0c', '#600c14', 'haut', 'rgba(140,50,40,.3)'],
];
const alea = (g) => () => { g = (g * 16807) % 2147483647; return g / 2147483647; };

function peindre(g, image, i) {
  const [L, H] = CASE, [fond, habit, col, vernis] = ANCETRES[i % ANCETRES.length], r = alea(i * 97 + 13);
  const f = g.createRadialGradient(L * 0.4, H * 0.32, 10, L / 2, H / 2, H * 0.62);
  f.addColorStop(0, '#4a3a2a'); f.addColorStop(0.5, fond); f.addColorStop(1, '#050304');
  g.fillStyle = f; g.fillRect(0, 0, L, H);
  // buste
  const b = g.createLinearGradient(40, 0, 220, 0);
  b.addColorStop(0, habit); b.addColorStop(0.35, habit); b.addColorStop(1, '#060406');
  g.fillStyle = b; g.beginPath(); g.moveTo(8, H); g.bezierCurveTo(14, 236, 60, 222, 96, 208); g.lineTo(160, 208); g.bezierCurveTo(196, 222, 242, 236, 248, H); g.fill();
  // visage, fondu dans l'ombre
  const v = document.createElement('canvas'); v.width = v.height = 180;
  const c = v.getContext('2d'); c.drawImage(image, 0, 0, 180, 180);
  c.globalCompositeOperation = 'destination-in';
  const m = c.createRadialGradient(90, 92, 48, 90, 92, 88); m.addColorStop(0, '#000'); m.addColorStop(0.72, '#000'); m.addColorStop(1, '#0000');
  c.fillStyle = m; c.fillRect(0, 0, 180, 180);
  g.drawImage(v, 38, 42);
  // col
  if (col === 'fraise') for (let k = -9; k <= 9; k++) {
    g.fillStyle = k % 2 ? '#b9ae9a' : '#e2d9c4'; g.beginPath(); g.ellipse(128 + k * 9, 216 + (81 - k * k) * 0.22, 7, 15, k * 0.09, 0, 7); g.fill();
  } else if (col === 'jabot') for (let k = 0; k < 5; k++) {
    g.fillStyle = k % 2 ? '#a89f8e' : '#d8cfbb'; g.beginPath(); g.ellipse(128, 214 + k * 17, 26 - k * 2, 11, 0, 0, 7); g.fill();
  } else if (col === 'haut') for (const s of [-1, 1]) {
    g.fillStyle = s < 0 ? '#7a1018' : '#40070d'; g.beginPath(); g.moveTo(128 + s * 14, 236); g.quadraticCurveTo(128 + s * 50, 210, 128 + s * 86, 132); g.quadraticCurveTo(128 + s * 100, 200, 128 + s * 70, 250); g.fill();
  } else for (let k = 0; k < 260; k++) {
    const a = r() * 3.14, d = 74 + r() * 26; g.strokeStyle = r() < 0.5 ? '#4a3626' : '#1e140e'; g.lineWidth = 2;
    g.beginPath(); g.moveTo(128 + Math.cos(a) * d, 200 + Math.sin(a) * d * 0.62); g.lineTo(128 + Math.cos(a) * (d + 9), 200 + Math.sin(a) * (d + 9) * 0.62 + 5); g.stroke();
  }
  g.fillStyle = '#c9a03c'; g.beginPath(); g.arc(128, 262, 7, 0, 7); g.fill(); g.fillStyle = '#a00818'; g.beginPath(); g.arc(128, 262, 4, 0, 7); g.fill();
  // matière : touches de pinceau, vernis jauni, craquelures
  g.globalCompositeOperation = 'overlay';
  for (let k = 0; k < 700; k++) { g.strokeStyle = r() < 0.5 ? 'rgba(255,230,190,.07)' : 'rgba(0,0,0,.1)'; g.lineWidth = 1 + r() * 3; const x = r() * L, y = r() * H, a = r() * 6; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * 14, y + Math.sin(a) * 14); g.stroke(); }
  g.globalCompositeOperation = 'source-over';
  g.fillStyle = vernis; g.fillRect(0, 0, L, H);
  g.strokeStyle = 'rgba(0,0,0,.28)'; g.lineWidth = 0.7;
  for (let k = 0; k < 46; k++) { let x = r() * L, y = r() * H; g.beginPath(); g.moveTo(x, y); for (let n = 0; n < 6; n++) { x += (r() - 0.5) * 26; y += (r() - 0.5) * 26; g.lineTo(x, y); } g.stroke(); }
}

const BAIN = { x: -24.6, z: 5.4 }, ORGUE = { x: 26.9, z: 5.2 };
// Bach, Toccata et fugue en ré mineur (vers 1705) : demi-tons et durées
const AIR = [[0, 0.14], [-2, 0.14], [0, 1.1], [-2, 0.13], [-4, 0.13], [-5, 0.13], [-7, 0.13], [-8, 0.5], [-7, 1.3]];

export function creerDecors(scene, vis, niveau) {
  const tableaux = niveau.tableaux, toile = document.createElement('canvas');
  toile.width = CASE[0] * COLONNES; toile.height = CASE[1] * Math.ceil(tableaux.length / COLONNES);
  const tex = new THREE.CanvasTexture(toile);
  tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
  const peinture = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.42, emissive: 0xffffff, emissiveMap: tex, emissiveIntensity: 0.1 });
  const dorure = new THREE.MeshStandardMaterial({ color: 0x9a7430, metalness: 0.75, roughness: 0.42 });
  const parPiece = {};
  tableaux.forEach(([x, y, z, ry, l, h], i) => {
    const pose = new THREE.Matrix4().makeRotationY(ry).setPosition(x, y, z), lot = (parPiece[pieceDe(x, y, z)] ||= { t: [], c: [] });
    const p = new THREE.PlaneGeometry(l, h).translate(0, 0, 0.05), uv = p.attributes.uv, nl = toile.height / CASE[1];
    for (let k = 0; k < 4; k++) uv.setXY(k, (i % COLONNES + uv.getX(k)) / COLONNES, 1 - (Math.floor(i / COLONNES) + 1 - uv.getY(k)) / nl);
    lot.t.push(p.applyMatrix4(pose));
    const barre = (cx, cy, lx, ly, e, d) => lot.c.push(new THREE.BoxGeometry(lx, ly, e).translate(cx, cy, d).applyMatrix4(pose));
    for (const s of [-1, 1]) {
      barre(s * (l / 2 + 0.07), 0, 0.17, h + 0.31, 0.14, 0.05); barre(0, s * (h / 2 + 0.07), l + 0.31, 0.17, 0.14, 0.05);
      barre(s * (l / 2 - 0.02), 0, 0.05, h, 0.1, 0.05); barre(0, s * (h / 2 - 0.02), l, 0.05, 0.1, 0.05);
      for (const t of [-1, 1]) barre(s * (l / 2 + 0.07), t * (h / 2 + 0.07), 0.27, 0.27, 0.2, 0.05);
    }
    barre(0, -h / 2 - 0.08, 0.44, 0.1, 0.2, 0.06);
  });
  for (const [piece, { t, c }] of Object.entries(parPiece)) {
    for (const o of [new THREE.Mesh(mergeGeometries(t), peinture), new THREE.Mesh(mergeGeometries(c), dorure)]) { scene.add(o); vis.ajouter(piece, o); }
  }
  // vapeur du bain : quelques voiles qui montent
  const vapeur = [];
  const v = document.createElement('canvas'); v.width = v.height = 64;
  const g = v.getContext('2d'), d = g.createRadialGradient(32, 32, 0, 32, 32, 32); d.addColorStop(0, '#fff'); d.addColorStop(1, '#fff0'); g.fillStyle = d; g.fillRect(0, 0, 64, 64);
  const brume = new THREE.CanvasTexture(v);
  for (let i = 0; i < 7; i++) {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: brume, color: 0xb05058, transparent: true, opacity: 0, depthWrite: false }));
    s.userData.t = i / 7; scene.add(s); vis.ajouter('bain', s); vapeur.push(s);
  }
  let bain = 0, orgue = 0;
  return {
    peindre(image) {
      const c = toile.getContext('2d');
      tableaux.forEach((_, i) => { c.save(); c.translate((i % COLONNES) * CASE[0], Math.floor(i / COLONNES) * CASE[1]); c.beginPath(); c.rect(0, 0, ...CASE); c.clip(); peindre(c, image, i); c.restore(); });
      tex.needsUpdate = true;
    },
    maj(dt) {
      bain -= dt; orgue -= dt;
      vapeur.forEach((s, i) => {
        const u = s.userData; u.t = (u.t + dt * 0.09) % 1;
        s.position.set(BAIN.x + Math.sin(i * 2.4) * 1.5, ETAGE + 0.9 + u.t * 2, BAIN.z + Math.cos(i * 1.7) * 0.8);
        s.scale.setScalar(1.2 + u.t * 1.8); s.material.opacity = Math.sin(u.t * Math.PI) * 0.1;
      });
    },
    /** touche E dans une pièce qui a son propre décor à utiliser */
    action(salle, J, SONS, message, sons) {
      const pres = (p, r) => Math.hypot(p.x - J.x, p.z - J.z) < r;
      if (salle === 'bain' && pres(BAIN, 4)) {
        if (bain > 0) message('Laissez la vasque se remplir…', 2);
        else { bain = 45; J.sang = Math.min(100, J.sang + 60); SONS.boire(); message('Le bain vous rend votre jeunesse (+60).', 3); }
        return true;
      }
      if (salle === 'musique' && pres(ORGUE, 2.6)) {
        if (orgue <= 0) {
          let t = 0;
          for (const [n, duree] of AIR) { for (const octave of [0.5, 1]) sons.jouer('note', { i: 0, vitesse: octave * 2 ** (n / 12), delai: t, vol: 0.8 }); t += duree; }
          orgue = t + 0.5;
        }
        return true;
      }
      return false;
    },
  };
}
