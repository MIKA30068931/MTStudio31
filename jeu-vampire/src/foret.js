// La forêt autour du château : relief, sentiers, arbres, sous-bois et cimetière.
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { photo } from './ambiance.js';
import { reliefImage } from './relief.js';
import solT from '../assets/textures/foret.jpg';
import solN from '../assets/textures/foret_normal.jpg';
import ecorceT from '../assets/textures/ecorce.jpg';
import ecorceN from '../assets/textures/ecorce_normal.jpg';
import pierreT from '../assets/textures/taille.jpg';
import pierreN from '../assets/textures/taille_normal.jpg';

// hasard reproductible : la forêt est la même à chaque partie
let graine = 4242;
const alea = (a = 0, b = 1) => a + (graine = (graine * 16807) % 2147483647) / 2147483647 * (b - a);

const X0 = -124, X1 = 124, Z0 = -131, Z1 = 117, PAS = 2;
const NX = (X1 - X0) / PAS, NZ = (Z1 - Z0) / PAS;
export const horsLimites = (x, z) => x < -112 || x > 112 || z < -119 || z > 105;

const rectDist = (x, z, [a, b, c, d]) => Math.hypot(Math.max(a - x, 0, x - c), Math.max(b - z, 0, z - d));
const PLATS = [[-30, -27, 30, 9], [-19, 9, 19, 21], [-20, -86, 20, -46],
  [46, 34, 94, 74], [-88, 50, -60, 76]]; // le village, le camp des chasseurs
const ecartBati = (x, z) => Math.min(...PLATS.map((r) => rectDist(x, z, r)));

const SENTIERS = [
  [[0, 21], [0, 36], [-24, 42], [-44, 30], [-46, 0], [-46, -34], [-24, -42], [0, -40], [0, -49]],
  [[-30, 0], [-46, 0], [-70, -8], [-98, 4]],
  [[0, 36], [22, 48], [30, 78], [14, 98]],
  [[0, -40], [34, -42], [52, -20], [50, 14], [22, 48]],
  [[22, 48], [36, 53], [46, 54]], [[30, 78], [70, 82], [70, 74]], [[-44, 30], [-52, 52], [-60, 62]],
];
function ecartSentier(x, z) {
  let min = 1e9;
  for (const s of SENTIERS) {
    for (let i = 1; i < s.length; i++) {
      const [ax, az] = s[i - 1], [bx, bz] = s[i], ux = bx - ax, uz = bz - az;
      const t = Math.max(0, Math.min(1, ((x - ax) * ux + (z - az) * uz) / (ux * ux + uz * uz)));
      min = Math.min(min, Math.hypot(x - ax - ux * t, z - az - uz * t));
    }
  }
  return min;
}

const lisse = (a, b, v) => { const t = Math.max(0, Math.min(1, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
// ---------- le loch, au nord du sentier de l'ouest : la lune s'y reflète
const LOCH = { x: -74, z: -42, rx: 17, rz: 14, y: 0.4 };
function rive(x, z) { // 1 sur la rive, moins dans l'eau
  const a = (x - LOCH.x) / LOCH.rx, b = (z - LOCH.z) / LOCH.rz, t = Math.atan2(b, a);
  return Math.hypot(a, b) * (1 + 0.12 * Math.sin(3 * t + 1) + 0.07 * Math.sin(5 * t));
}
/** L'eau est trop profonde pour y marcher. */
export const eau = (x, z) => rive(x, z) < 1.2 && solY(x, z) < LOCH.y - 0.3;
/** Ce qu'on survole : le sol, ou la surface du loch. */
export const surface = (x, z) => (rive(x, z) < 1.2 ? Math.max(LOCH.y, solY(x, z)) : solY(x, z));

function relief(x, z) {
  const d = ecartBati(x, z);
  if (d <= 0) return -0.05;
  const h = Math.sin(x * 0.045 + 1.3) * Math.cos(z * 0.052) * 2.6 + Math.sin(x * 0.11 + z * 0.07) * 0.9 +
    Math.cos(z * 0.13 - x * 0.05) * 0.6 + 1.4;
  const bord = Math.max(Math.abs(x) - 92, Math.abs(z + 7) - 92, 0); // les collines ferment l'horizon
  const base = -0.05 + h * lisse(5, 34, d) + bord * bord * 0.012, r = rive(x, z);
  if (r > 1.7) return base;
  const cuvette = LOCH.y + (r < 1 ? -1.9 * (1 - r * r) : (r - 1) * 1.6);
  return cuvette + (base - cuvette) * lisse(1.05, 1.7, r);
}
const hauteurs = new Float32Array((NX + 1) * (NZ + 1));
for (let j = 0; j <= NZ; j++) for (let i = 0; i <= NX; i++) hauteurs[j * (NX + 1) + i] = relief(X0 + i * PAS, Z0 + j * PAS);

/** Hauteur du sol, lue sur les mêmes triangles que le terrain affiché. */
export function solY(x, z) {
  const u = (x - X0) / PAS, v = (z - Z0) / PAS, i = Math.floor(u), j = Math.floor(v);
  if (i < 0 || j < 0 || i >= NX || j >= NZ) return 0;
  if (rectDist(x, z, PLATS[0]) < 0.4 || rectDist(x, z, PLATS[1]) < 0.4) return 0; // dallage
  const k = j * (NX + 1) + i, a = hauteurs[k], b = hauteurs[k + 1], c = hauteurs[k + NX + 1], d = hauteurs[k + NX + 2];
  const fx = u - i, fz = v - j;
  return fx + fz <= 1 ? a + (b - a) * fx + (c - a) * fz : d + (c - d) * (1 - fx) + (b - d) * (1 - fz);
}

// troncs et rochers : grille de recherche rapide
const casiers = new Map();
function planter(x, z, r, h) {
  const k = `${Math.floor(x / 4)},${Math.floor(z / 4)}`;
  if (!casiers.has(k)) casiers.set(k, []);
  casiers.get(k).push({ x, z, r, h: solY(x, z) + h });
}
export function tronc(x, z, rayon, alt) {
  const i = Math.floor(x / 4), j = Math.floor(z / 4);
  for (let a = i - 1; a <= i + 1; a++) for (let b = j - 1; b <= j + 1; b++) {
    for (const t of casiers.get(`${a},${b}`) || []) {
      if (alt && alt > t.h) continue;
      if (Math.hypot(x - t.x, z - t.z) < rayon + t.r) return true;
    }
  }
  return false;
}

// ---------- branche de sapin dessinée aiguille par aiguille
function textureBranche() {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 512;
  const g = c.getContext('2d');
  const rameau = (x, y, a, l, e) => {
    const ex = x + Math.sin(a) * l, ey = y - Math.cos(a) * l;
    for (let k = 0; k < l / 1.6; k++) {
      const t = k / (l / 1.6), px = x + (ex - x) * t, py = y + (ey - y) * t;
      for (const s of [-1, 1]) {
        const an = a + s * alea(0.55, 1.05), n = e * (1 - t * 0.55) * alea(0.7, 1.1), v = alea(0.55, 1.15);
        g.strokeStyle = `rgb(${70 * v | 0},${108 * v | 0},${76 * v | 0})`;
        g.lineWidth = 2;
        g.beginPath(); g.moveTo(px, py); g.lineTo(px + Math.sin(an) * n, py - Math.cos(an) * n); g.stroke();
      }
    }
    g.strokeStyle = '#3a2a1e'; g.lineWidth = 2.5;
    g.beginPath(); g.moveTo(x, y); g.lineTo(ex, ey); g.stroke();
  };
  for (let y = 490; y > 60; y -= 21) {
    const l = Math.min(112, (520 - y) * 0.9 + 26, (y - 10) * 0.42 + 18);
    for (const s of [-1, 1]) rameau(128, y, s * alea(0.75, 1.0), l * alea(0.85, 1.1), 17);
  }
  rameau(128, 508, 0, 490, 20);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

function fut(h, r, seg = 7) {
  const g = new THREE.CylinderGeometry(r * 0.12, r, h, seg, 5, true).translate(0, h / 2 - 0.4, 0);
  const p = g.attributes.position, uv = g.attributes.uv;
  for (let i = 0; i < p.count; i++) {
    const y = p.getY(i) / h;
    if (y < 0.05) { p.setX(i, p.getX(i) * 1.5); p.setZ(i, p.getZ(i) * 1.5); } // empattement
    p.setX(i, p.getX(i) + Math.sin(y * 4) * 0.12);
    uv.setXY(i, uv.getX(i) * 2, uv.getY(i) * h / 2);
  }
  g.computeVertexNormals();
  return g;
}

function sapin(h, large, etages) {
  const pos = [], nor = [], uv = [], idx = [];
  const v = new THREE.Vector3(), n = new THREE.Vector3();
  for (let e = 0; e < etages; e++) {
    const t = e / (etages - 1), y = h * (0.27 + 0.67 * t), l = large * (1 - t) ** 0.85 + 0.5;
    const nb = t > 0.8 ? 4 : 6;
    for (let k = 0; k < nb; k++) {
      const a = (k / nb) * Math.PI * 2 + e * 1.1 + alea(-0.25, 0.25), L = l * alea(0.85, 1.15), w = L * 0.3 + 0.25;
      const dx = Math.cos(a), dz = Math.sin(a), chute = 0.32 + 0.25 * (1 - t), b = pos.length / 3;
      for (let i = 0; i < 3; i++) { // la branche plie sous son poids
        const s = i / 2, py = y - chute * L * s * s + 0.12 * L * s;
        for (const c of [-1, 1]) {
          v.set(dx * L * s - dz * w * c, py - 0.12 * w, dz * L * s + dx * w * c);
          pos.push(v.x, v.y, v.z);
          n.set(dx * 0.7, 0.75, dz * 0.7).normalize();
          nor.push(n.x, n.y, n.z);
          uv.push(c > 0 ? 1 : 0, s);
        }
      }
      idx.push(b, b + 1, b + 2, b + 1, b + 3, b + 2, b + 2, b + 3, b + 4, b + 3, b + 5, b + 4);
    }
  }
  for (let k = 0; k < 3; k++) { // flèche
    const a = k * Math.PI / 3, b = pos.length / 3, dx = Math.cos(a) * 0.5, dz = Math.sin(a) * 0.5;
    for (const [c, y] of [[-1, 0.87], [1, 0.87], [-1, 1.04], [1, 1.04]]) {
      pos.push(dx * c, h * y, dz * c); nor.push(0, 1, 0); uv.push(c > 0 ? 1 : 0, y > 1 ? 1 : 0);
    }
    idx.push(b, b + 1, b + 2, b + 1, b + 3, b + 2);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  return g;
}

function arbreMort(h) {
  const parts = [fut(h, 0.34)];
  for (let i = 0; i < 11; i++) {
    const l = alea(1.2, 3) * (1 - i / 16), y = h * (0.28 + i * 0.055), a = i * 2.4;
    const b = new THREE.CylinderGeometry(0.015, 0.09, l, 4, 1, true).translate(0, l / 2, 0);
    b.rotateZ(-alea(0.7, 1.25)).rotateY(a).translate(0, y, 0);
    const p = new THREE.CylinderGeometry(0.008, 0.04, l * 0.6, 3, 1, true).translate(0, l * 0.3, 0);
    p.rotateZ(-0.35).rotateY(a + 0.5).translate(Math.cos(a) * l * 0.5, y + l * 0.3, -Math.sin(a) * l * 0.5);
    parts.push(b, p);
  }
  return mergeGeometries(parts);
}

// herbe : touffe de brins croisés
function textureHerbe() {
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const g = c.getContext('2d');
  for (let i = 0; i < 90; i++) {
    const x = alea(14, 114), h = alea(40, 120), v = alea(0.5, 1.1), d = (x - 64) * 0.35 + alea(-12, 12);
    g.strokeStyle = `rgb(${96 * v | 0},${104 * v | 0},${58 * v | 0})`;
    g.lineWidth = alea(1.6, 3);
    g.beginPath(); g.moveTo(x, 128); g.quadraticCurveTo(x, 128 - h * 0.6, x + d, 128 - h); g.stroke();
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

export function creerForet(scene, modeles, gouffre, leger, ambiance) {
  const groupe = new THREE.Group();
  scene.add(groupe);
  const vent = { value: 0 };

  // ---------- terrain
  const geo = new THREE.BufferGeometry();
  const pos = [], uv = [], col = [], idx = [];
  for (let j = 0; j <= NZ; j++) for (let i = 0; i <= NX; i++) {
    const x = X0 + i * PAS, z = Z0 + j * PAS;
    pos.push(x, hauteurs[j * (NX + 1) + i], z);
    uv.push(x / 4, z / 4);
    const chemin = 1 - lisse(0.8, 3, ecartSentier(x, z)), v = 0.8 + 0.2 * Math.sin(x * 0.31) * Math.cos(z * 0.27);
    const mousse = 0.5 + 0.5 * Math.sin(x * 0.09 + z * 0.13);
    col.push((0.5 - 0.14 * mousse) * v + chemin * 0.36, (0.52 + 0.04 * mousse) * v + chemin * 0.26, (0.46 - 0.12 * mousse) * v + chemin * 0.2);
  }
  for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) {
    const x = X0 + (i + 0.5) * PAS, z = Z0 + (j + 0.5) * PAS;
    if (x > gouffre[0] && x < gouffre[2] && z > gouffre[1] && z < gouffre[3]) continue; // le gouffre reste ouvert
    const k = j * (NX + 1) + i;
    idx.push(k, k + NX + 1, k + 1, k + 1, k + NX + 1, k + NX + 2);
  }
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  geo.setIndex(idx);
  geo.computeVertexNormals();
  const terrain = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({
    map: photo(solT, true), normalMap: photo(solN), vertexColors: true, roughness: 1 }));
  terrain.receiveShadow = true;
  groupe.add(terrain);

  // ---------- semis par parcelles, pour n'afficher que ce que la caméra voit
  const libre = (x, z, bati, chemin) => !horsLimites(x * 0.97, z * 0.97) && ecartBati(x, z) > bati && ecartSentier(x, z) > chemin;
  const semer = (nb, bati, chemin, ecart) => {
    const pts = [];
    for (let e = 0; e < nb * 12 && pts.length < nb; e++) {
      const x = alea(-116, 116), z = alea(-123, 109);
      if (!libre(x, z, bati, chemin) || pts.some((p) => Math.hypot(p[0] - x, p[1] - z) < ecart)) continue;
      pts.push([x, z]);
    }
    return pts.filter(([x, z]) => rive(x, z) > 1.06); // rien ne pousse dans l'eau
  };
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e3 = new THREE.Euler(), s3 = new THREE.Vector3(), p3 = new THREE.Vector3();
  const lots = []; // [maillage, centre, portée d'affichage]
  const instancier = (pieces, places, ombre = true, portee = 60) => {
    const parcelles = new Map();
    for (const pl of places) {
      const k = `${Math.floor(pl.x / 48)},${Math.floor(pl.z / 48)}`;
      if (!parcelles.has(k)) parcelles.set(k, []);
      parcelles.get(k).push(pl);
    }
    for (const lot of parcelles.values()) for (const [g, m] of pieces) {
      const im = new THREE.InstancedMesh(g, m, lot.length);
      lot.forEach((pl, i) => im.setMatrixAt(i, m4.compose(p3.set(pl.x, solY(pl.x, pl.z) + (pl.dy || 0), pl.z),
        q.setFromEuler(e3.set(pl.rx || 0, pl.r, pl.rz || 0)), s3.setScalar(pl.s))));
      im.castShadow = ombre;
      im.receiveShadow = true;
      im.computeBoundingSphere();
      groupe.add(im);
      lots.push({ im, c: im.boundingSphere, portee, ombre });
    }
  };
  const balancer = (m, force) => { // le vent
    m.onBeforeCompile = (sh) => {
      sh.uniforms.vent = vent;
      sh.vertexShader = 'uniform float vent;\n' + sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
        vec3 ou = instanceMatrix[3].xyz;
        transformed.xz += ${force} * uv.y * vec2(sin(vent * 1.3 + ou.x * .6 + position.y), cos(vent * 1.1 + ou.z * .6 + position.y));`);
      // les feuilles trop proches de la caméra s'effacent en pointillés ; pas de face noire au revers
      sh.fragmentShader = sh.fragmentShader.replace('#include <alphatest_fragment>', `#include <alphatest_fragment>
        if (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) > smoothstep(2., 6.5, length(vViewPosition))) discard;`)
        .replace('#include <normal_fragment_begin>', THREE.ShaderChunk.normal_fragment_begin.replace('gl_FrontFacing ? 1.0 : - 1.0', '1.0'));
    };
    return m;
  };

  const ecorce = new THREE.MeshStandardMaterial({ map: photo(ecorceT, true), normalMap: photo(ecorceN), roughness: 1 });
  ecorce.onBeforeCompile = (sh) => { // un tronc collé à la caméra ne doit pas boucher la vue
    sh.fragmentShader = sh.fragmentShader.replace('#include <alphatest_fragment>', `#include <alphatest_fragment>
      if (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) > smoothstep(1., 2.8, length(vViewPosition))) discard;`);
  };
  ecorce.customProgramCacheKey = () => 'ecorce';
  const branche = textureBranche(), brins = textureHerbe();
  const aiguilles = balancer(new THREE.MeshLambertMaterial({ map: branche, normalMap: reliefImage(branche, 2.5), color: 0xd8f0e0, alphaTest: 0.4, side: THREE.DoubleSide }), '.07');
  const essences = [
    { h: 15, r: 0.36, pieces: [[fut(15, 0.36), ecorce], [sapin(15, 3.7, 15), aiguilles]], lot: [] },
    { h: 11.5, r: 0.28, pieces: [[fut(11.5, 0.28), ecorce], [sapin(11.5, 3.1, 12), aiguilles]], lot: [] },
    { h: 9, r: 0.34, pieces: [[arbreMort(9), ecorce]], lot: [] },
  ];
  for (const [x, z] of semer(leger ? 420 : 760, 7, 2.6, 3.4)) {
    const t = alea(), es = essences[t < 0.5 ? 0 : t < 0.88 ? 1 : 2], s = alea(0.75, 1.3);
    if (Math.abs(x - LOCH.x - (z + 28) * 0.12) < 12 && z > LOCH.z && z < -3 || rive(x, z) < 1.25) continue; // clairière ouverte sur le loch
    es.lot.push({ x, z, s, r: alea(0, 6.28) });
    planter(x, z, es.r * s, es.h * s * 0.9);
  }
  for (const es of essences) instancier(es.pieces, es.lot, true, 170);

  const pieces = (nom, teinte = 1) => {
    const l = [];
    modeles[nom].scene.updateMatrixWorld(true);
    modeles[nom].scene.traverse((o) => {
      if (!o.isMesh) return;
      const g = o.geometry.clone();
      for (const n of Object.keys(g.attributes)) { // les attributs compacts redeviennent flottants
        const a = g.attributes[n], f = new Float32Array(a.count * a.itemSize);
        for (let i = 0; i < a.count; i++) for (let k = 0; k < a.itemSize; k++) f[i * a.itemSize + k] = a.getComponent(i, k);
        g.setAttribute(n, new THREE.BufferAttribute(f, a.itemSize));
      }
      const m = o.material.clone();
      m.metalness = 0; m.metalnessMap = null; m.roughness = 1; m.roughnessMap = null;
      m.color.multiplyScalar(teinte);
      if (m.transparent || m.alphaTest) { m.transparent = false; m.alphaTest = 0.4; m.side = THREE.DoubleSide; }
      l.push([g.applyMatrix4(o.matrixWorld), m]);
    });
    return l;
  };
  const poser = (nb, ecart, taille) => semer(nb, 4, 2, ecart).map(([x, z]) => ({ x, z, r: alea(0, 6.28), s: alea(...taille) }));
  instancier(pieces('fougere', 0.8), poser(leger ? 160 : 380, 1.5, [0.9, 1.9]), false, 40);
  const rochers = poser(70, 5, [4, 13]).map((p) => ({ ...p, dy: -0.02 * p.s, rx: alea(-0.3, 0.3) }));
  rochers.forEach((p) => planter(p.x, p.z, p.s * 0.1, p.s * 0.14));
  instancier(pieces('rocher', 1.5), rochers);
  const souches = poser(34, 6, [0.8, 1.4]);
  souches.forEach((p) => planter(p.x, p.z, p.s * 0.5, 0.6));
  instancier(pieces('souche', 0.8), souches);
  instancier(pieces('tronc', 0.8), poser(28, 7, [1.2, 2]));
  const brin = new THREE.PlaneGeometry(1, 0.7).translate(0, 0.32, 0);
  const touffe = mergeGeometries([0, 1, 2].map((i) => brin.clone().rotateY(i * Math.PI / 3)));
  const nh = touffe.attributes.normal;
  for (let i = 0; i < nh.count; i++) nh.setXYZ(i, 0, 1, 0);
  instancier([[touffe, balancer(new THREE.MeshLambertMaterial({ map: brins, normalMap: reliefImage(brins, 2), alphaTest: 0.35, side: THREE.DoubleSide }), '.1')]],
    semer(leger ? 700 : 2200, 1.2, 1.3, 0).map(([x, z]) => ({ x, z, r: alea(0, 6.28), s: alea(0.6, 1.5) })), false, 45);

  // ---------- vieux cimetière entre le château et la cathédrale
  const arrondi = new THREE.Shape();
  arrondi.moveTo(-0.38, -0.3); arrondi.lineTo(0.38, -0.3); arrondi.lineTo(0.38, 0.75);
  arrondi.absarc(0, 0.75, 0.38, 0, Math.PI, false);
  const stele = new THREE.ExtrudeGeometry(arrondi, { depth: 0.16, bevelEnabled: true, bevelSize: 0.03, bevelThickness: 0.03, bevelSegments: 1 });
  const croix = mergeGeometries([new THREE.BoxGeometry(0.2, 1.7, 0.16).translate(0, 0.55, 0), new THREE.BoxGeometry(0.9, 0.2, 0.16).translate(0, 0.95, 0),
    new THREE.TorusGeometry(0.3, 0.05, 5, 16).translate(0, 0.95, 0), new THREE.BoxGeometry(0.7, 0.3, 0.5).translate(0, 0, 0)]);
  const pierre = new THREE.MeshStandardMaterial({ map: photo(pierreT, true), normalMap: photo(pierreN), normalScale: new THREE.Vector2(1.6, 1.6), color: 0xa8a8b4, roughness: 1 });
  const tombes = [[], []];
  for (const s of [-1, 1]) for (let i = 0; i < 6; i++) for (let j = 0; j < 2; j++) {
    const x = s * (4 + i * 2.6) + alea(-0.3, 0.3), z = -34.5 - j * 3.1 + (Math.abs(i) > 3 ? 0 : 0) + alea(-0.3, 0.3);
    if (alea() < 0.15 || ecartSentier(x, z) < 1.6) continue;
    tombes[alea() < 0.35 ? 1 : 0].push({ x, z, s: alea(0.85, 1.15), r: alea(-0.15, 0.15), rz: alea(-0.09, 0.09), rx: alea(-0.08, 0.08) });
    planter(x, z, 0.35, 1.3);
  }
  instancier([[stele, pierre]], tombes[0]);
  instancier([[croix, pierre]], tombes[1]);

  // ---------- surface du loch
  const nappe = new THREE.PlaneGeometry(LOCH.rx * 2.6, LOCH.rz * 2.6, 44, 36).rotateX(-Math.PI / 2).translate(LOCH.x, LOCH.y, LOCH.z);
  const pn = nappe.attributes.position;
  nappe.setAttribute('prof', new THREE.Float32BufferAttribute(Array.from({ length: pn.count }, (_, i) =>
    (rive(pn.getX(i), pn.getZ(i)) > 1.25 ? 0 : Math.max(0, LOCH.y - solY(pn.getX(i), pn.getZ(i))))), 1));
  const onde = new THREE.Mesh(nappe, ambiance.miroir.matiereEau());
  onde.layers.set(1);
  groupe.add(onde);
  ambiance.eau = { hauteur: LOCH.y, sphere: new THREE.Sphere(new THREE.Vector3(LOCH.x, LOCH.y, LOCH.z), 21) };

  return { groupe, maj(dt, enJeu, cam, dehors) {
    groupe.visible = enJeu;
    vent.value += dt;
    for (const l of lots) { // rien de ce qui est loin, ni le sous-bois vu de l'intérieur
      const d = Math.hypot(l.c.center.x - cam.x, l.c.center.z - cam.z) - l.c.radius;
      l.im.visible = d < l.portee && (dehors || l.portee > 100);
      l.im.castShadow = l.ombre && dehors && d < 22;
    }
  } };
}
