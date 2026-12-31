// Tous les objets du jeu, fabriqués avec des formes simples.
// Convention : un modèle tient dans un rayon de 1, posé sur y = 0.
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

const geos = {
  boite: new THREE.BoxGeometry(1, 1, 1),
  boule: new THREE.SphereGeometry(1, 16, 12),
  cylindre: new THREE.CylinderGeometry(1, 1, 1, 12),
  cone: new THREE.ConeGeometry(1, 1, 12),
  tore: new THREE.TorusGeometry(1, 0.06, 6, 40),
  roche: new THREE.IcosahedronGeometry(1, 0),
};
const mats = new Map();
export function mat(couleur, lumineux = false) {
  const cle = couleur + (lumineux ? 'l' : '');
  if (!mats.has(cle)) {
    mats.set(cle, lumineux
      ? new THREE.MeshBasicMaterial({ color: couleur })
      : new THREE.MeshLambertMaterial({ color: couleur, flatShading: true }));
  }
  return mats.get(cle);
}
function p(g, forme, couleur, [x, y, z], [sx, sy, sz], lumineux) {
  const m = new THREE.Mesh(geos[forme], mat(couleur, lumineux));
  m.position.set(x, y, z);
  m.scale.set(sx, sy, sz);
  g.add(m);
  return m;
}
const hasard = (liste) => liste[Math.floor(Math.random() * liste.length)];

function vampire(g, cape = 0x2b0b3a, doublure = 0xb3122e) {
  p(g, 'cone', cape, [0, 0.7, 0], [0.75, 1.4, 0.75]);
  p(g, 'cone', doublure, [0, 0.62, 0.12], [0.55, 1.2, 0.55]);
  p(g, 'boule', 0xe9e2f2, [0, 1.55, 0], [0.42, 0.45, 0.42]);
  p(g, 'boule', 0x14101c, [0, 1.75, -0.06], [0.45, 0.32, 0.45]);
  for (const x of [-0.16, 0.16]) p(g, 'boule', 0xff2a2a, [x, 1.6, 0.39], [0.07, 0.07, 0.05], true);
  for (const x of [-0.08, 0.08]) p(g, 'cone', 0xffffff, [x, 1.36, 0.38], [0.04, 0.14, 0.04]).rotation.x = Math.PI;
}

// ---------- Le diablotin jaune, d'après l'image fournie par le joueur ----------
const lisse = (color, roughness = 0.45) => new THREE.MeshStandardMaterial({ color, roughness });
const PEAU = lisse(0xe2a22c), CORNE = lisse(0x4a1f1a, 0.3), OEIL = lisse(0xd81e14, 0.2), NOIR = lisse(0x14060c, 0.6), DENT = lisse(0xcfc9c4, 0.4);

function corne(cote) {
  const courbe = new THREE.CatmullRomCurve3([[0.42, 1.8, 0], [0.76, 2.1, 0], [0.92, 2.44, 0], [0.82, 2.82, 0]]
    .map(([x, y, z]) => new THREE.Vector3(x * cote, y, z)));
  const anneaux = 20, faces = 10;
  const geo = new THREE.TubeGeometry(courbe, anneaux, 0.19, faces, false);
  const pos = geo.attributes.position, v = new THREE.Vector3(), centre = new THREE.Vector3();
  // La corne s'affine jusqu'à la pointe.
  for (let i = 0; i <= anneaux; i++) {
    courbe.getPointAt(i / anneaux, centre);
    for (let j = 0; j <= faces; j++) {
      const k = i * (faces + 1) + j;
      v.fromBufferAttribute(pos, k).sub(centre).multiplyScalar(1 - (i / anneaux) * 0.95).add(centre);
      pos.setXYZ(k, v.x, v.y, v.z);
    }
  }
  geo.computeVertexNormals();
  return geo;
}

// Point posé sur la face avant de la tête (sphère de rayon 1 centrée en y = 1).
const surFace = (x, y, k = 1) => [x * k, 1 + y * k, Math.sqrt(Math.max(0, 1 - x * x - y * y)) * k];
const L = 0.66;
const levreHaute = (x) => -0.22 + (x / L) ** 2 * 0.28;
const levreBasse = (x) => -0.66 + (x / L) ** 2 * 0.72;

function bouche(L, haut, bas) {
  const nx = 24, ny = 8, pos = [], idx = [];
  for (let i = 0; i <= nx; i++) for (let j = 0; j <= ny; j++) {
    const x = -L + (2 * L * i) / nx;
    pos.push(...surFace(x, bas(x) + ((haut(x) - bas(x)) * j) / ny, 1.012));
  }
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
    const a = i * (ny + 1) + j, b = a + ny + 1;
    idx.push(a, b, a + 1, b, b + 1, a + 1);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array((pos.length / 3) * 2), 2));
  geo.setIndex(idx);
  geo.computeVertexNormals();
  return geo;
}

// Tête relevée autour de son centre, pour que le sourire se voie d'en haut.
function tete(racine) {
  const pivot = new THREE.Group(), g = new THREE.Group();
  pivot.position.y = 1;
  pivot.rotation.x = -0.45;
  g.position.y = -1;
  pivot.add(g);
  racine.add(pivot);
  return (geo, matiere, position = [0, 0, 0], echelle = [1, 1, 1]) => {
    const x = new THREE.Mesh(geo, matiere);
    x.position.set(...position);
    x.scale.set(...echelle);
    g.add(x);
    return x;
  };
}

function diablotin(racine) {
  const piece = tete(racine);
  piece(new THREE.SphereGeometry(1, 48, 36), PEAU, [0, 1, 0]);
  piece(bouche(L, levreHaute, levreBasse), NOIR);
  for (const x of [-0.42, -0.15, 0.13, 0.41])
    piece(new THREE.ConeGeometry(0.085, 0.2, 10), DENT, surFace(x, levreHaute(x) - 0.08, 1.035)).rotation.x = Math.PI;
  for (const x of [-0.27, 0, 0.27])
    piece(new THREE.ConeGeometry(0.085, 0.2, 10), DENT, surFace(x, levreBasse(x) + 0.08, 1.035));
  for (const s of [-1, 1]) {
    piece(corne(s), CORNE);
    piece(geos.boule, OEIL, surFace(s * 0.31, 0.34, 0.97), [0.2, 0.2, 0.13]);
    piece(geos.boule, NOIR, surFace(s * 0.29, 0.33, 1.1), [0.055, 0.11, 0.04]);
    piece(geos.boule, DENT, surFace(s * 0.33, 0.39, 1.15), [0.028, 0.028, 0.02]);
    // Sourcils froncés : plus bas vers le nez.
    piece(new THREE.CylinderGeometry(0.05, 0.05, 0.42, 10), CORNE, surFace(s * 0.33, 0.6, 1.04)).rotation.set(0, s * 0.3, Math.PI / 2 + s * 0.45);
  }
}

// ---------- Bouloche, le garde du corps, d'après l'image fournie par le joueur ----------
const BLEU = Object.assign(lisse(0x2f9fc4), { emissive: new THREE.Color(0x06384a) }), ROUGE = lisse(0xd9483b, 0.4), BLANC = lisse(0xc9c6c8, 0.3);

function bouloche(racine) {
  const piece = tete(racine);
  const large = 0.52;
  const haut = (x) => -0.2 - (x / large) ** 2 * 0.2;
  const bas = (x) => -0.66 + (x / large) ** 2 * 0.26;
  piece(new THREE.SphereGeometry(1, 48, 36), BLEU, [0, 1, 0]);
  piece(bouche(large, haut, bas), NOIR);
  piece(geos.boule, ROUGE, surFace(0, -0.57, 1.01), [0.23, 0.085, 0.09]);
  for (const s of [-1, 1]) {
    piece(new THREE.ConeGeometry(0.065, 0.2, 10), BLANC, surFace(s * 0.27, haut(0.27) - 0.08, 1.035)).rotation.x = Math.PI;
    piece(new THREE.ConeGeometry(0.2, 0.55, 16), ROUGE, [s * 0.62, 1.9, 0]).rotation.z = -s * 0.42;
    piece(geos.boule, BLANC, surFace(s * 0.36, 0.3, 0.95), [0.27, 0.31, 0.15]);
    piece(geos.boule, NOIR, surFace(s * 0.33, 0.27, 1.085), [0.13, 0.16, 0.06]);
    piece(geos.boule, BLANC, surFace(s * 0.38, 0.33, 1.15), [0.04, 0.04, 0.025]);
  }
}

export const MODELES = {
  bouloche,
  diablotin,
  vampire: (g) => vampire(g),
  seigneur: (g) => vampire(g, 0x8a0f1f, 0x1a0508),
  chandelle(g) {
    p(g, 'cylindre', 0xc9a227, [0, 0.15, 0], [0.5, 0.3, 0.5]);
    p(g, 'cylindre', 0xf5ecd0, [0, 0.8, 0], [0.22, 1.1, 0.22]);
    p(g, 'cone', 0xffb733, [0, 1.6, 0], [0.18, 0.45, 0.18], true);
  },
  chaise(g) {
    const bois = 0x7a4a26;
    p(g, 'boite', 0x8c1c2b, [0, 0.7, 0], [1.1, 0.18, 1.1]);
    p(g, 'boite', bois, [0, 1.35, -0.48], [1.1, 1.2, 0.14]);
    for (const x of [-0.45, 0.45]) for (const z of [-0.45, 0.45]) p(g, 'boite', bois, [x, 0.32, z], [0.14, 0.64, 0.14]);
  },
  cercueil(g) {
    p(g, 'boite', 0x4a2a18, [0, 0.35, 0], [0.9, 0.6, 1.9]);
    p(g, 'boite', 0x5e3820, [0, 0.72, 0], [0.75, 0.16, 1.75]);
    p(g, 'boite', 0xd4af37, [0, 0.82, 0], [0.12, 0.06, 0.9]);
    p(g, 'boite', 0xd4af37, [0, 0.82, -0.2], [0.5, 0.06, 0.12]);
  },
  table(g) {
    p(g, 'boite', 0x8a5a30, [0, 0.85, 0], [1.9, 0.16, 1.1]);
    for (const x of [-0.82, 0.82]) for (const z of [-0.42, 0.42]) p(g, 'boite', 0x5b3418, [x, 0.4, z], [0.16, 0.8, 0.16]);
    p(g, 'cylindre', 0xd4af37, [0, 1.1, 0], [0.12, 0.35, 0.12]);
  },
  bibliotheque(g) {
    p(g, 'boite', 0x4b2c16, [0, 1, 0], [1.6, 2, 0.6]);
    for (let e = 0; e < 3; e++) for (let i = 0; i < 6; i++)
      p(g, 'boite', hasard([0x9b2335, 0x1f6f8b, 0x2e7d32, 0xc9a227]), [-0.6 + i * 0.24, 0.45 + e * 0.6, 0.3], [0.18, 0.42, 0.08]);
  },
  trone(g) {
    p(g, 'boite', 0xd4af37, [0, 0.35, 0], [1.4, 0.7, 1.2]);
    p(g, 'boite', 0x8c1c2b, [0, 1.25, -0.5], [1.3, 1.8, 0.25]);
    for (const x of [-0.68, 0.68]) {
      p(g, 'boite', 0xd4af37, [x, 0.95, 0], [0.2, 0.5, 1.1]);
      p(g, 'cone', 0xd4af37, [x, 2.4, -0.5], [0.18, 0.6, 0.18]);
    }
  },
  gargouille(g) {
    p(g, 'boite', 0x6d6a7a, [0, 0.3, 0], [1, 0.6, 1]);
    p(g, 'roche', 0x8b879b, [0, 1.05, 0], [0.55, 0.55, 0.55]);
    for (const s of [-1, 1]) p(g, 'cone', 0x57546a, [s * 0.65, 1.35, 0], [0.3, 0.8, 0.12]).rotation.z = -s * 1.1;
  },
  mur(g) {
    p(g, 'boite', 0x77728a, [0, 0.55, 0], [1.9, 1.1, 0.55]);
    for (const x of [-0.72, 0, 0.72]) p(g, 'boite', 0x8c87a0, [x, 1.28, 0], [0.42, 0.38, 0.55]);
  },
  tour(g) {
    p(g, 'cylindre', 0x8c87a0, [0, 0.9, 0], [0.6, 1.8, 0.6]);
    p(g, 'cone', 0x6a1b3a, [0, 2.25, 0], [0.8, 0.95, 0.8]);
    p(g, 'boite', 0xffc94d, [0, 1.2, 0.59], [0.18, 0.34, 0.06], true);
  },
  donjon(g) {
    p(g, 'boite', 0x827d96, [0, 0.7, 0], [1.3, 1.4, 1.3]);
    for (const x of [-0.65, 0.65]) for (const z of [-0.65, 0.65]) {
      p(g, 'cylindre', 0x9892ad, [x, 0.95, z], [0.25, 1.9, 0.25]);
      p(g, 'cone', 0x6a1b3a, [x, 2.2, z], [0.34, 0.65, 0.34]);
    }
    p(g, 'cone', 0x6a1b3a, [0, 1.9, 0], [0.8, 1, 0.8]);
    p(g, 'boite', 0x2a1608, [0, 0.35, 0.66], [0.4, 0.7, 0.05]);
  },
  lampadaire(g) {
    p(g, 'cylindre', 0x33333d, [0, 0.9, 0], [0.09, 1.8, 0.09]);
    p(g, 'boule', 0xffe28a, [0, 1.9, 0], [0.26, 0.26, 0.26], true);
  },
  arbre(g) {
    p(g, 'cylindre', 0x6b4423, [0, 0.4, 0], [0.2, 0.8, 0.2]);
    p(g, 'roche', hasard([0x2e7d32, 0x3f9142, 0x5a9e3a]), [0, 1.35, 0], [0.8, 0.9, 0.8]);
  },
  voiture(g) {
    const c = hasard([0xe53935, 0x1e88e5, 0xfdd835, 0xf4f4f4, 0x8e24aa]);
    p(g, 'boite', c, [0, 0.45, 0], [1, 0.4, 1.9]);
    p(g, 'boite', 0x9fd8ff, [0, 0.82, -0.1], [0.9, 0.36, 0.95]);
    for (const x of [-0.52, 0.52]) for (const z of [-0.6, 0.6])
      p(g, 'cylindre', 0x161616, [x, 0.26, z], [0.26, 0.14, 0.26]).rotation.z = Math.PI / 2;
  },
  maison(g) {
    p(g, 'boite', hasard([0xf0d9b5, 0xd9a57b, 0xc8d6e5]), [0, 0.6, 0], [1.3, 1.2, 1.3]);
    p(g, 'cone', 0xa8432a, [0, 1.6, 0], [1.1, 0.8, 1.1]).rotation.y = Math.PI / 4;
    p(g, 'boite', 0x5b3418, [0, 0.35, 0.66], [0.3, 0.7, 0.04]);
  },
  immeuble(g) {
    const h = 2.2 + Math.random();
    p(g, 'boite', hasard([0x5b6b8c, 0x8a7f9e, 0x4f7a78]), [0, h / 2, 0], [1.2, h, 1.2]);
    for (let y = 0.4; y < h - 0.2; y += 0.45) p(g, 'boite', 0xffe9a3, [0, y, 0.61], [0.9, 0.16, 0.02], true);
  },
  gratteciel(g) {
    p(g, 'boite', 0x3d5a80, [0, 1.3, 0], [1.1, 2.6, 1.1]);
    p(g, 'boite', 0x4f6f99, [0, 2.95, 0], [0.75, 0.8, 0.75]);
    p(g, 'cylindre', 0xdddddd, [0, 3.75, 0], [0.04, 0.9, 0.04]);
    for (let y = 0.3; y < 2.5; y += 0.34) p(g, 'boite', 0xbfe9ff, [0, y, 0.56], [0.9, 0.12, 0.02], true);
  },
  village(g) {
    for (let i = 0; i < 6; i++) {
      const a = i * 1.05, x = Math.cos(a) * 0.65, z = Math.sin(a) * 0.65;
      p(g, 'boite', 0xf0d9b5, [x, 0.17, z], [0.36, 0.34, 0.36]);
      p(g, 'cone', 0xa8432a, [x, 0.46, z], [0.3, 0.26, 0.3]);
    }
    p(g, 'cylindre', 0xd8d0c0, [0, 0.35, 0], [0.14, 0.7, 0.14]);
    p(g, 'cone', 0x44506b, [0, 0.9, 0], [0.2, 0.45, 0.2]);
  },
  montagne(g) {
    p(g, 'cone', 0x6f6257, [0, 0.7, 0], [1, 1.4, 1]);
    p(g, 'cone', 0xffffff, [0, 1.17, 0], [0.36, 0.5, 0.36]);
  },
  grandeville(g) {
    p(g, 'cylindre', 0x555a66, [0, 0.06, 0], [1, 0.12, 1]);
    for (let i = 0; i < 16; i++) {
      const a = i * 2.4, d = 0.2 + (i % 5) * 0.16, h = 0.25 + Math.random() * 0.7;
      p(g, 'boite', hasard([0x8da2c0, 0x5b6b8c, 0xc9ced9]), [Math.cos(a) * d, h / 2, Math.sin(a) * d], [0.2, h, 0.2]);
    }
  },
  pays(g) {
    const c = hasard([0x6ab04c, 0xf0932b, 0xeb4d4b, 0x22a6b3, 0xbe2edd, 0xf6e58d]);
    for (let i = 0; i < 5; i++) {
      const a = i * 1.26, d = i ? 0.55 : 0;
      p(g, 'cylindre', c, [Math.cos(a) * d, 0.1, Math.sin(a) * d], [0.5, 0.2 + i * 0.006, 0.5]);
    }
    p(g, 'cylindre', 0x333333, [0, 0.55, 0], [0.03, 0.8, 0.03]);
    p(g, 'boite', 0xffffff, [0.2, 0.82, 0], [0.4, 0.26, 0.03]);
  },
  terre(g) {
    p(g, 'boule', 0x1e6fd9, [0, 1, 0], [1, 1, 1]);
    for (let i = 0; i < 14; i++) {
      const y = 1 - (i + 0.5) / 7, a = i * 2.4, c = Math.sqrt(1 - y * y);
      p(g, 'roche', 0x4caf50, [Math.cos(a) * c * 0.86, 1 + y * 0.86, Math.sin(a) * c * 0.86], [0.27, 0.27, 0.27]);
    }
  },
  meteorite: (g) => p(g, 'roche', hasard([0x8d7b6a, 0x6d5f57]), [0, 1, 0], [1, 0.85, 0.9]),
  lune(g) {
    p(g, 'boule', 0xbfbfc7, [0, 1, 0], [1, 1, 1]);
    for (let i = 0; i < 5; i++) p(g, 'boule', 0x8e8e99, [Math.cos(i * 2) * 0.6, 1.62, Math.sin(i * 2) * 0.6], [0.2, 0.2, 0.2]);
  },
  planete(g) {
    p(g, 'boule', hasard([0xe07a3f, 0xd1495b, 0x3fc1c9, 0x9b5de5, 0xe9c46a]), [0, 1, 0], [1, 1, 1]);
    p(g, 'tore', 0xffffff, [0, 1, 0], [0.99, 0.99, 0.8]).rotation.x = 1.2;
  },
  anneaux(g) {
    p(g, 'boule', 0xe3c58a, [0, 1, 0], [0.8, 0.8, 0.8]);
    for (const r of [1.05, 1.22]) p(g, 'tore', 0xc9a86a, [0, 1, 0], [r, r, 1.5]).rotation.x = 1.35;
  },
  etoile(g) {
    const c = hasard([0xfff3a0, 0xffb347, 0x9ad8ff, 0xff7a6b]);
    p(g, 'boule', c, [0, 1, 0], [0.7, 0.7, 0.7], true);
    for (let i = 0; i < 3; i++) p(g, 'boite', c, [0, 1, 0], [2, 0.06, 0.06], true).rotation.y = i * 1.05;
  },
  nebuleuse(g) {
    for (let i = 0; i < 9; i++) {
      const a = i * 2.4, d = i * 0.09;
      p(g, 'roche', hasard([0x8a2be2, 0xd63af9, 0x3a86ff]), [Math.cos(a) * d, 0.6 + (i % 3) * 0.2, Math.sin(a) * d], [0.34, 0.34, 0.34]);
    }
  },
  galaxie(g) {
    const c = hasard([0xfff1c1, 0xa9d6ff, 0xffb3e6]);
    p(g, 'boule', 0xffffff, [0, 0.4, 0], [0.24, 0.2, 0.24], true);
    for (let bras = 0; bras < 3; bras++) for (let i = 1; i < 13; i++) {
      const a = bras * 2.09 + i * 0.3, d = i * 0.08, t = 0.11 - i * 0.005;
      p(g, 'roche', c, [Math.cos(a) * d, 0.4, Math.sin(a) * d], [t, t, t], true);
    }
  },
  amas(g) {
    for (let i = 0; i < 5; i++) {
      const s = new THREE.Group();
      MODELES.galaxie(s);
      s.scale.setScalar(0.45);
      s.position.set(Math.cos(i * 1.26) * 0.6, (i % 2) * 0.3, Math.sin(i * 1.26) * 0.6);
      g.add(s);
    }
  },
  univers(g) {
    p(g, 'boule', 0x2a0a5e, [0, 1, 0], [0.55, 0.55, 0.55], true);
    for (let i = 0; i < 3; i++) p(g, 'tore', 0x8affff, [0, 1, 0], [1, 1, 1]).rotation.set(i * 1.05, i * 0.7, 0);
    for (let i = 0; i < 40; i++) {
      const y = 1 - (i + 0.5) / 20, a = i * 2.4, c = Math.sqrt(1 - y * y) * 0.8;
      p(g, 'roche', 0xffffff, [Math.cos(a) * c, 1 + y * 0.8, Math.sin(a) * c], [0.05, 0.05, 0.05], true);
    }
  },
};

export function fabriquer(nom) {
  const g = new THREE.Group();
  MODELES[nom](g);
  return fusionner(g);
}

// Fusionne les pièces de même matière : bien moins d'appels de dessin.
function fusionner(g) {
  g.updateMatrixWorld(true);
  const parMatiere = new Map();
  g.traverse((n) => {
    if (!n.isMesh) return;
    const geo = n.geometry.index ? n.geometry.toNonIndexed() : n.geometry.clone();
    geo.applyMatrix4(n.matrixWorld);
    if (!parMatiere.has(n.material)) parMatiere.set(n.material, []);
    parMatiere.get(n.material).push(geo);
  });
  const resultat = new THREE.Group();
  for (const [matiere, geos] of parMatiere) {
    const m = new THREE.Mesh(mergeGeometries(geos), matiere);
    geos.forEach((x) => x.dispose());
    m.castShadow = !matiere.isMeshBasicMaterial;
    m.receiveShadow = true;
    resultat.add(m);
  }
  return resultat;
}

// Gloup : boule de poils verte à cornes, personnage original du jeu.
export function gloup() {
  const g = new THREE.Group();
  p(g, 'boule', 0x35d07f, [0, 1, 0], [1, 0.96, 1]);
  for (let i = 0; i < 26; i++) {
    const y = 0.9 - i / 20, a = i * 2.4, c = Math.sqrt(1 - y * y);
    if (Math.cos(a) < 0.5) p(g, 'roche', 0x2bb56c, [Math.sin(a) * c * 0.93, 1 + y * 0.9, Math.cos(a) * c * 0.93], [0.17, 0.17, 0.17]);
  }
  for (const s of [-1, 1]) {
    p(g, 'cone', 0xffe08a, [s * 0.55, 1.95, 0], [0.18, 0.55, 0.18]).rotation.z = -s * 0.45;
    p(g, 'boule', 0xb4bac4, [s * 0.33, 1.42, 0.8], [0.25, 0.29, 0.18], true);
    p(g, 'boule', 0x10131f, [s * 0.3, 1.42, 0.98], [0.11, 0.14, 0.06], true);
  }
  const bouche = new THREE.Group();
  bouche.position.set(0, 0.74, 0.88);
  p(bouche, 'boule', 0x3a0716, [0, 0, 0], [0.55, 0.3, 0.16], true);
  for (const x of [-0.3, -0.1, 0.1, 0.3]) p(bouche, 'cone', 0xb4bac4, [x, 0.17, 0.13], [0.08, 0.17, 0.06], true).rotation.x = Math.PI;
  g.add(bouche);
  g.userData.bouche = bouche;
  return g;
}
