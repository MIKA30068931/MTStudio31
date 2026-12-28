// Relief des matières (normal mapping) : chaque surface reçoit une carte de normales.
//  - matières photographiées : la carte est tirée de l'image elle-même ;
//  - tissus, métaux, cuir, poil : motifs répétés, calculés au chargement ;
//  - modèles sans coordonnées de texture : projection selon la face, dans le repère du modèle.
import * as THREE from 'three';

const FORCE = { value: 1 };

// Une normale nulle (triangle vu par la tranche) vaut « pas un nombre », et la lueur l'étalerait à toute l'image : on la redresse.
{
  const C = THREE.ShaderChunk, droite = '\nif (!(dot(normal, normal) > .1)) normal = vec3(0., 0., 1.);\n';
  C.normal_fragment_begin = C.normal_fragment_begin.replace('vec3 nonPerturbedNormal = normal;', `${droite}vec3 nonPerturbedNormal = normal;`);
  for (const k of ['lights_physical_fragment', 'lights_lambert_fragment', 'lights_phong_fragment']) C[k] = droite + C[k];
}

/** Hauteurs (0..1) → carte de normales ; boucle sur les bords si motif répété. */
function carte(h, l, H, force, boucle) {
  const d = new Uint8Array(l * H * 4);
  const lire = boucle ? (x, y) => h[((y + H) % H) * l + ((x + l) % l)]
    : (x, y) => h[Math.min(H - 1, Math.max(0, y)) * l + Math.min(l - 1, Math.max(0, x))];
  for (let y = 0; y < H; y++) for (let x = 0; x < l; x++) {
    const a = (lire(x - 1, y) - lire(x + 1, y)) * force, b = (lire(x, y - 1) - lire(x, y + 1)) * force, n = 1 / Math.hypot(a, b, 1), i = (y * l + x) * 4;
    d[i] = (a * n * 0.5 + 0.5) * 255; d[i + 1] = (b * n * 0.5 + 0.5) * 255; d[i + 2] = (n * 0.5 + 0.5) * 255; d[i + 3] = 255;
  }
  const t = new THREE.DataTexture(d, l, H);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 4;
  t.needsUpdate = true;
  return t;
}

/** Relief tiré d'une image : les détails fins de la photo deviennent creux et bosses. */
export function reliefImage(texture, force = 3, max = 512) {
  const im = texture.image, l = Math.min(max, im.width), H = Math.min(max, im.height);
  const c = document.createElement('canvas');
  c.width = l; c.height = H;
  const g = c.getContext('2d', { willReadFrequently: true });
  if (texture.flipY) { g.translate(0, H); g.scale(1, -1); }
  g.drawImage(im, 0, 0, l, H);
  const p = g.getImageData(0, 0, l, H).data, h = new Float32Array(l * H), lent = new Float32Array(l * H);
  for (let i = 0; i < h.length; i++) h[i] = Math.sqrt((p[i * 4] * 0.3 + p[i * 4 + 1] * 0.59 + p[i * 4 + 2] * 0.11) / 255) * p[i * 4 + 3] / 255;
  // on retire les grandes taches de couleur : seul le grain compte
  const r = Math.max(2, l >> 6);
  for (let y = 0; y < H; y++) { let s = 0; for (let x = -r; x < l; x++) { s += h[y * l + Math.min(l - 1, x + r)] - (x - r - 1 >= 0 ? h[y * l + x - r - 1] : 0); if (x >= 0) lent[y * l + x] = s / (2 * r + 1); } }
  for (let i = 0; i < h.length; i++) h[i] -= lent[i] * 0.8;
  return carte(h, l, H, force, false);
}

// ---------- motifs répétés
const N = 256;
let graine = 77;
const alea = () => (graine = (graine * 16807) % 2147483647) / 2147483647;
function bruit(px, py = px) { // bruit doux qui boucle
  const g = Array.from({ length: px * py }, alea), f = (t) => t * t * (3 - 2 * t);
  return (x, y) => {
    const u = x / N * px, v = y / N * py, i = Math.floor(u), j = Math.floor(v), a = f(u - i), b = f(v - j);
    const q = (m, n) => g[((n % py + py) % py) * px + ((m % px + px) % px)];
    return (q(i, j) * (1 - a) + q(i + 1, j) * a) * (1 - b) + (q(i, j + 1) * (1 - a) + q(i + 1, j + 1) * a) * b;
  };
}
function cellules(n) { // distance au germe le plus proche, et au suivant
  const p = Array.from({ length: n * n }, () => [alea(), alea()]);
  return (x, y) => {
    const u = x / N * n, v = y / N * n, i = Math.floor(u), j = Math.floor(v);
    let a = 9, b = 9;
    for (let m = i - 1; m <= i + 1; m++) for (let k = j - 1; k <= j + 1; k++) {
      const q = p[((k + n) % n) * n + ((m + n) % n)], d = Math.hypot(u - m - q[0], v - k - q[1]);
      if (d < a) { b = a; a = d; } else if (d < b) b = d;
    }
    return [a, b];
  };
}
const FAIRE = {
  toile: () => { // armure de la laine tissée : fils dessus, fils dessous
    const f = bruit(64), k = Math.PI * 2 / 16;
    return [5, (x, y) => { const dessus = (Math.floor(x / 8) + Math.floor(y / 8)) & 1;
      return (dessus ? Math.abs(Math.sin(y * k)) * (0.6 + 0.4 * Math.abs(Math.sin(x * k))) : Math.abs(Math.sin(x * k)) * (0.6 + 0.4 * Math.abs(Math.sin(y * k)))) * 0.5 + f(x, y) * 0.35; }];
  },
  velours: () => { const a = bruit(128), b = bruit(20), c = bruit(6); return [4, (x, y) => a(x, y) * 0.3 + b(x, y) * 0.6 + c(x, y) * 1.6]; },
  cuir: () => { const c = cellules(26), f = bruit(90); return [5, (x, y) => { const [a, b] = c(x, y); return Math.min(1, (b - a) * 2.4) * 0.6 + f(x, y) * 0.15; }]; },
  peau: () => { const c = cellules(44), f = bruit(18); return [2.2, (x, y) => { const [a, b] = c(x, y); return Math.min(1, (b - a) * 2) * 0.4 + f(x, y) * 0.5; }]; },
  metal: () => { const c = cellules(9), f = bruit(70); return [7, (x, y) => c(x, y)[0] ** 2 * 1.1 + f(x, y) * 0.06]; },
  poil: () => { const a = bruit(110, 9), b = bruit(48, 5), c = bruit(8); return [5, (x, y) => a(x, y) * 0.7 + b(x, y) * 0.7 + c(x, y) * 0.8]; },
  vagues: () => { const a = bruit(7), b = bruit(15), c = bruit(34); return [16, (x, y) => a(x, y) * 1.1 + b(x, y) * 0.45 + c(x, y) * 0.14]; },
};
const prets = {};
export function motif(nom) {
  if (prets[nom]) return prets[nom];
  const [force, f] = FAIRE[nom](), h = new Float32Array(N * N);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) h[y * N + x] = f(x, y);
  return (prets[nom] = carte(h, N, N, force, true));
}
export function motifRepete(nom, fois) {
  const t = motif(nom).clone();
  t.repeat.set(fois, fois);
  t.needsUpdate = true;
  return t;
}

/** Relief sans coordonnées de texture : la carte est projetée sur la face dominante. echelle = motifs par unité du modèle. */
export function reliefProjete(m, nom, echelle, force = 1) {
  if (m.userData.relief) return m;
  m.userData.relief = true;
  const avant = m.onBeforeCompile, cle = m.customProgramCacheKey();
  m.onBeforeCompile = (sh, r) => {
    avant.call(m, sh, r);
    Object.assign(sh.uniforms, { tRelief: { value: motif(nom) }, pasRelief: { value: echelle }, creux: { value: force }, relief: FORCE });
    sh.vertexShader = 'varying vec3 vRelief; uniform float pasRelief;\n' + sh.vertexShader.replace('#include <begin_vertex>', 'vRelief = position * pasRelief;\n#include <begin_vertex>');
    sh.fragmentShader = 'varying vec3 vRelief; uniform sampler2D tRelief; uniform float creux, relief;\n' + sh.fragmentShader.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      {
        vec3 gx = dFdx(vRelief), gy = dFdy(vRelief), f = abs(cross(gx, gy));
        vec2 uvr = vRelief.xy, ux = gx.xy, uy = gy.xy;
        if (f.x > f.y && f.x > f.z) { uvr = vRelief.zy; ux = gx.zy; uy = gy.zy; } else if (f.y > f.z) { uvr = vRelief.xz; ux = gx.xz; uy = gy.xz; }
        vec3 mr = textureGrad(tRelief, uvr, ux, uy).xyz * 2. - 1.;
        vec3 e0 = dFdx(-vViewPosition), e1 = dFdy(-vViewPosition), p1 = cross(e1, normal), p0 = cross(normal, e0);
        vec3 T = p1 * ux.x + p0 * uy.x, B = p1 * ux.y + p0 * uy.y;
        float det = max(dot(T, T), dot(B, B)), k = det == 0. ? 0. : inversesqrt(det);
        #if defined(DOUBLE_SIDED) && !defined(FLAT_SHADED)
          k *= faceDirection;
        #endif
        normal = normalize((T * mr.x + B * mr.y) * k * creux * relief + normal * mr.z);
      }`);
  };
  m.customProgramCacheKey = () => `${cle}|relief`;
  return m;
}

// matières des personnages et du mobilier dessinés sous Blender : motif, motifs par mètre, force
const MATIERES = { velours: ['velours', 1.6, 0.9], fourrure: ['poil', 3, 1], or: ['metal', 4, 0.6], fer: ['metal', 4, 0.8], acier: ['metal', 5, 0.4],
  bois: ['poil', 1.5, 0.6], bois_fonce: ['poil', 1.5, 0.6], membrane: ['cuir', 2.2, 1], cuir: ['cuir', 4, 0.9], manteau: ['toile', 5, 0.8], gilet: ['toile', 6, 0.7], noir: ['toile', 4, 0.6], cire: ['velours', 2, 0.3] };
export function relieferParNom(racine) {
  racine.traverse((o) => {
    if (!o.isMesh || o.material.normalMap) return;
    const r = o.material.name.startsWith('tartan') ? ['toile', 5, 0.9] : MATIERES[o.material.name];
    if (r) reliefProjete(o.material, ...r);
  });
}

/** Personnages réalistes : peau, manteau, bottes et cheveux n'avaient que leur couleur. */
export function relieferPerso(racine) {
  racine.traverse((o) => {
    const m = o.material;
    if (!o.isMesh || !m || m.normalMap || m.userData.relief) return;
    m.userData.relief = true;
    const n = m.name;
    const pose = (t, f) => { m.normalMap = t; m.normalScale.set(f, f); m.needsUpdate = true; };
    if (/^(Skin|Mouth|Hair)$/.test(n) && m.map) pose(reliefImage(m.map, n === 'Hair' ? 1.6 : 2.6), 1);
    else if (n === 'Uniform shirt') pose(reliefImage(m.map, 4), 1); // brocart
    else if (/Overcoat$/.test(n)) { m.userData.relief = false; reliefProjete(m, 'toile', 32, 0.45); }
    else if (/Shoes|vest|Epaulettes/i.test(n)) pose(motifRepete('cuir', 5), 0.7);
  });
}

/** Compare avec et sans relief. */
export function basculerRelief(scene) {
  const oui = (FORCE.value = 1 - FORCE.value) === 1;
  scene.traverse((o) => {
    for (const m of [o.material].flat()) {
      if (!m?.normalMap) continue;
      m.userData.creux ||= m.normalScale.clone();
      if (oui) m.normalScale.copy(m.userData.creux); else m.normalScale.set(0, 0);
    }
  });
  return oui;
}
