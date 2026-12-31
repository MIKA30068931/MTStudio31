// Habillage des niveaux : sols peints, ciels, décor non mangeable, lueurs et effets.
import * as THREE from 'three';
import { mat } from './modeles.js';
import { Reflector } from 'three/examples/jsm/objects/Reflector.js';
import { rayon, brume as nappe } from './volume.js';

const al = (a, b) => a + Math.random() * (b - a);
const choix = (l) => l[Math.floor(Math.random() * l.length)];

function toile(taille, peindre) {
  const c = document.createElement('canvas');
  c.width = c.height = taille;
  peindre(c.getContext('2d'), taille);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}
function taches(g, s, couleurs, n, min, max) {
  for (let i = 0; i < n; i++) {
    g.fillStyle = choix(couleurs);
    g.beginPath();
    g.arc(al(0, s), al(0, s), al(min, max), 0, 7);
    g.fill();
  }
}
function halo(g, x, y, r, couleur) {
  const d = g.createRadialGradient(x, y, 0, x, y, r);
  d.addColorStop(0, couleur);
  d.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = d;
  g.fillRect(x - r, y - r, r * 2, r * 2);
}

// ---------- sols ----------
const SOLS = {
  dalles: (g, s) => {
    g.fillStyle = '#16111f';
    g.fillRect(0, 0, s, s);
    const p = s / 4;
    for (let y = 0; y < 4; y++) for (let x = -1; x < 4; x++) {
      g.fillStyle = choix(['#453a58', '#3c324d', '#4c4061', '#372e47']);
      g.beginPath();
      g.roundRect(x * p + (y % 2) * p / 2 + 3, y * p + 3, p - 6, p - 6, 9);
      g.fill();
    }
    taches(g, s, ['#ffffff0a', '#00000022'], 900, 1, 4);
  },
  herbe: (g, s) => {
    g.fillStyle = '#2c4a33';
    g.fillRect(0, 0, s, s);
    taches(g, s, ['#35593b55', '#23402d66', '#3f663f44'], 500, 4, 26);
    taches(g, s, ['#5f8a4a99'], 900, 1, 2.2);
    taches(g, s, ['#d9c7ff88', '#ffe9a388'], 45, 1.5, 3);
  },
  rues: (g, s) => {
    g.fillStyle = '#565a66';
    g.fillRect(0, 0, s, s);
    taches(g, s, ['#ffffff0c', '#00000018'], 1400, 1, 3);
    g.fillStyle = '#8b8f9b';
    g.fillRect(0, 0, s, 130); g.fillRect(0, 0, 130, s);
    g.fillStyle = '#33353f';
    g.fillRect(0, 18, s, 94); g.fillRect(18, 0, 94, s);
    g.fillStyle = '#ffd35a';
    for (let i = 130; i < s; i += 64) { g.fillRect(i, 62, 34, 6); g.fillRect(62, i, 6, 34); }
    g.fillStyle = '#e8e8ee';
    for (let i = 24; i < 108; i += 18) { g.fillRect(138, i, 34, 9); g.fillRect(i, 138, 9, 34); }
  },
  ocean: (g, s) => {
    g.fillStyle = '#1b5f97';
    g.fillRect(0, 0, s, s);
    taches(g, s, ['#2473ad33', '#154c7d44', '#2f89c022'], 160, 12, 60);
    g.strokeStyle = '#bfe8ff44';
    g.lineWidth = 2.5;
    for (let i = 0; i < 150; i++) {
      g.beginPath();
      g.arc(al(10, s - 10), al(10, s - 10), al(5, 12), 3.6, 5.8);
      g.stroke();
    }
  },
};

const pierre = (() => {
  let t;
  return () => t ??= toile(256, (g, s) => {
    g.fillStyle = '#1c1728';
    g.fillRect(0, 0, s, s);
    for (let y = 0; y < 8; y++) for (let x = -1; x < 5; x++) {
      g.fillStyle = choix(['#5b5174', '#4f4666', '#665b80']);
      g.fillRect(x * 64 + (y % 2) * 32 + 2, y * 32 + 2, 60, 28);
    }
    taches(g, s, ['#00000030', '#ffffff10'], 400, 1, 3);
  });
})();

let lueur;
export function halosprite(couleur, taille, opacite = 0.8) {
  lueur ??= toile(64, (g) => halo(g, 32, 32, 32, 'rgba(255,255,255,1)'));
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: lueur, color: couleur, transparent: true, opacity: opacite, blending: THREE.AdditiveBlending, depthWrite: false }));
  s.scale.setScalar(taille);
  return s;
}

function ciel(haut, bas) {
  return toile(512, (g, s) => {
    const d = g.createLinearGradient(0, 0, 0, s);
    d.addColorStop(0, haut);
    d.addColorStop(1, bas);
    g.fillStyle = d;
    g.fillRect(0, 0, s, s);
  });
}
function cosmos(fond, nuages) {
  return toile(1024, (g, s) => {
    g.fillStyle = fond;
    g.fillRect(0, 0, s, s);
    for (let i = 0; i < 26; i++) halo(g, al(0, s), al(0, s), al(80, 280), choix(nuages));
    taches(g, s, ['#ffffffcc', '#bcd4ffaa', '#ffe2b8aa'], 700, 0.4, 1.3);
  });
}

// ---------- construction ----------
export function habiller(niveau, demi) {
  const groupe = new THREE.Group();
  const anims = [];
  const jetables = [];
  const garder = (x) => { jetables.push(x); return x; };
  const poser = (objet, x, y, z) => { objet.position.set(x, y, z); groupe.add(objet); return objet; };
  const forme = (geo, couleur, x, y, z, lumineux) => {
    const m = poser(new THREE.Mesh(garder(geo), mat(couleur, lumineux)), x, y, z);
    m.castShadow = !lumineux;
    m.receiveShadow = true;
    return m;
  };
  const lueurA = (couleur, taille, x, y, z, op) => {
    const s = poser(halosprite(couleur, taille, op), x, y, z);
    garder(s.material);
    return s;
  };
  const plan = (texture, largeur, profondeur, x, y, z, repetitions, options = {}) => {
    if (repetitions) {
      texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
      texture.repeat.set(...repetitions);
    }
    const m = poser(new THREE.Mesh(garder(new THREE.PlaneGeometry(largeur, profondeur)),
      garder(new THREE.MeshLambertMaterial({ map: texture, ...options }))), x, y, z);
    m.rotation.x = -Math.PI / 2;
    m.receiveShadow = true;
    return m;
  };
  const sol = (nom, repetitions) => plan(garder(toile(512, SOLS[nom])), demi * 2, demi * 2, 0, 0, 0, [repetitions, repetitions]);
  const terrainAutour = (couleur) => {
    const m = forme(new THREE.PlaneGeometry(demi * 8, demi * 8), couleur, 0, -0.3, 0);
    m.rotation.x = -Math.PI / 2;
    m.castShadow = false;
  };
  const autour = (n, marge, fn) => {
    for (let i = 0; i < n; i++) {
      const cote = i % 3, t = al(-demi - 20, demi + 20), e = demi + al(3, marge);
      if (cote === 0) fn(t, -e);
      else fn(cote === 1 ? -e : e, t);
    }
  };
  const particules = (n, couleur, taille, hauteur, vitesse) => {
    const pos = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) pos.set([al(-demi, demi), al(0.5, hauteur), al(-demi, demi)], i * 3);
    const geo = garder(new THREE.BufferGeometry());
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const pts = poser(new THREE.Points(geo, garder(new THREE.PointsMaterial({ color: couleur, size: taille, transparent: true, opacity: 0.8, blending: THREE.AdditiveBlending, depthWrite: false }))), 0, 0, 0);
    pts.frustumCulled = false;
    anims.push((t) => { pts.position.y = Math.sin(t * vitesse) * 0.8; pts.position.x = Math.sin(t * vitesse * 0.4) * 2; });
  };

  const miroirs = [];
  // Reflet planaire : un miroir juste sous un sol légèrement transparent.
  const refleter = (surface, opacite, teinte) => {
    const m = poser(new Reflector(garder(new THREE.PlaneGeometry(demi * 2, demi * 2)),
      { textureWidth: 768, textureHeight: 768, color: teinte, clipBias: 0.003 }), 0, -0.04, 0);
    m.rotation.x = -Math.PI / 2;
    jetables.push(m);
    surface.material.transparent = true;
    miroirs.push({ m, surface, opacite });
  };
  const volume = (m, force) => {
    groupe.add(m);
    jetables.push(m.geometry, m.material);
    m.renderOrder = 2;
    anims.push((t) => { m.material.uniforms.temps.value = t; });
    return m;
  };

  let fond, lumiere = { ciel: 0xcfd8ff, sol: 0x3a2a4a, amb: 1.5, sun: 0xfff1d6, fort: 1.8 };

  if (niveau === 0) { // La crypte
    fond = '#0b0712';
    lumiere = { ciel: 0x9c8cff, sol: 0x2a1420, amb: 1.6, sun: 0xffc98a, fort: 1.7 };
    refleter(sol('dalles', 9), 0.8, 0x8a86a0);
    plan(garder(toile(256, (g, s) => {
      g.fillStyle = '#7d1128'; g.fillRect(0, 0, s, s);
      g.strokeStyle = '#d4af37'; g.lineWidth = 10; g.strokeRect(14, -20, s - 28, s + 40);
      g.lineWidth = 3; g.beginPath(); g.moveTo(128, 40); g.lineTo(190, 128); g.lineTo(128, 216); g.lineTo(66, 128); g.closePath(); g.stroke();
    })), 18, demi * 2 - 4, 0, 0.05, 0, [1, 8]);
    const mur = (l, p, h, x, z) => {
      const t = garder(pierre().clone());
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.repeat.set(Math.max(l, p) / 10, h / 10);
      const m = poser(new THREE.Mesh(garder(new THREE.BoxGeometry(l, h, p)), garder(new THREE.MeshLambertMaterial({ map: t }))), x, h / 2, z);
      m.receiveShadow = true;
    };
    mur(demi * 2 + 4, 2, 16, 0, -demi - 1);
    mur(2, demi * 2, 12, -demi - 1, 0);
    mur(2, demi * 2, 12, demi + 1, 0);
    mur(demi * 2 + 4, 2, 1.5, 0, demi + 1);
    // Vitraux
    for (let x = -60; x <= 60; x += 30) {
      const c = choix([0xff3b6b, 0x7b5cff, 0x2fd6c3]);
      forme(new THREE.PlaneGeometry(5, 8), c, x, 8, -demi + 0.1, true);
      forme(new THREE.CircleGeometry(2.5, 20), c, x, 12, -demi + 0.1, true);
      forme(new THREE.BoxGeometry(0.3, 11, 0.2), 0x1c1728, x, 8.5, -demi + 0.2);
      lueurA(c, 18, x, 9, -demi + 1, 0.45);
      volume(rayon([x, 11, -demi + 0.5], [x + 7, 0, -demi + 24], 2.4, 6.5, c, 0.3));
      plan(garder(toile(64, (g) => halo(g, 32, 32, 32, '#ffffff'))), 12, 26, x, 0.08, -demi + 14, null,
        { color: c, transparent: true, opacity: 0.22, blending: THREE.AdditiveBlending, depthWrite: false });
    }
    // Colonnes, torches et bannières
    for (const cote of [-1, 1]) for (let z = -60; z <= 60; z += 24) {
      const x = cote * (demi - 1.2);
      forme(new THREE.CylinderGeometry(1.6, 1.9, 14, 10), 0x6b6086, x, 7, z);
      forme(new THREE.BoxGeometry(4, 1, 4), 0x80749c, x, 14, z);
      const flamme = forme(new THREE.ConeGeometry(0.5, 1.6, 8), 0xffc24a, x - cote * 2.2, 6.4, z, true);
      forme(new THREE.BoxGeometry(1.2, 0.3, 0.3), 0x2b1c10, x - cote * 1.7, 5.4, z);
      const h = lueurA(0xff8a2a, 11, x - cote * 2.3, 6.5, z, 0.75);
      const au = plan(garder(toile(64, (g) => halo(g, 32, 32, 32, '#ffffff'))), 22, 22, x - cote * 6, 0.09, z, null,
        { color: 0xff7a22, transparent: true, opacity: 0.25, blending: THREE.AdditiveBlending, depthWrite: false });
      const phase = al(0, 6);
      anims.push((t) => {
        const k = 1 + Math.sin(t * 11 + phase) * 0.12 + Math.sin(t * 23 + phase) * 0.07;
        flamme.scale.set(k, k * k, k);
        h.scale.setScalar(11 * k);
        au.material.opacity = 0.22 * k;
      });
      const b = forme(new THREE.PlaneGeometry(4, 7), 0x8c1c2b, cote * (demi - 0.05), 7, z + 12, true);
      b.rotation.y = -cote * Math.PI / 2;
    }
    particules(260, 0xffb45a, 0.35, 12, 0.5);
    // Puits de lumière au-dessus de l'allée
    for (let z = -36; z <= 36; z += 36) for (const x of [-30, 30]) volume(rayon([x - 6, 30, z - 8], [x, 0, z], 1.5, 8, 0x9a8cff, 0.2));
    volume(nappe(demi * 2, 0.5, 0x6a5aa8, 0.16));
  } else if (niveau === 1) { // Le château, de nuit
    fond = ciel('#0d0a2b', '#4a2d6b');
    lumiere = { ciel: 0x8fa4ff, sol: 0x14261c, amb: 1.7, sun: 0xc9d8ff, fort: 1.8 };
    sol('herbe', 6);
    terrainAutour(0x1b2e22);
    forme(new THREE.SphereGeometry(16, 24, 18), 0xfff3cf, -60, 18, -demi - 90, true);
    lueurA(0xffe6a8, 90, -60, 18, -demi - 85, 0.7);
    autour(70, 26, (x, z) => {
      const h = al(7, 16);
      forme(new THREE.CylinderGeometry(0.6, 0.9, h * 0.4, 6), 0x241a18, x, h * 0.2, z);
      forme(new THREE.ConeGeometry(h * 0.28, h, 7), choix([0x14302a, 0x1b3b33]), x, h * 0.85, z);
    });
    autour(90, 6, (x, z) => {
      forme(new THREE.BoxGeometry(1.6, 2.2, 0.5), 0x77738a, x, 1.1, z).rotation.z = al(-0.15, 0.15);
      forme(new THREE.CylinderGeometry(0.8, 0.8, 0.5, 10), 0x77738a, x, 2.2, z).rotation.x = Math.PI / 2;
    });
    for (let i = 0; i < 14; i++) {
      const bat = new THREE.Group();
      const aile = garder(new THREE.ConeGeometry(0.22, 0.9, 3));
      for (const s of [-1, 1]) {
        const a = new THREE.Mesh(aile, mat(0x0a0612, true));
        a.rotation.z = s * Math.PI / 2;
        a.position.x = s * 0.45;
        bat.add(a);
      }
      poser(bat, 0, 0, 0);
      const r = al(15, 60), v = al(0.15, 0.45), p = al(0, 6), y = al(9, 18);
      anims.push((t) => {
        bat.position.set(Math.cos(t * v + p) * r, y + Math.sin(t * 2 + p), Math.sin(t * v + p) * r);
        bat.rotation.y = -t * v - p;
        bat.children.forEach((a, k) => { a.rotation.x = Math.sin(t * 12 + p) * 0.6 * (k ? 1 : -1); });
      });
    }
    particules(220, 0xc7ff6a, 0.45, 7, 0.7);
    for (let i = 0; i < 7; i++) {
      const x = al(-55, 55), z = al(-55, 55);
      volume(rayon([x - 18, 48, z - 26], [x, 0, z], 2, al(6, 10), 0xaabfff, 0.17));
    }
    volume(nappe(demi * 3, 0.6, 0x8aa0e0, 0.24));
    volume(nappe(demi * 3, 1.7, 0x7088c8, 0.12));
  } else if (niveau === 2) { // La ville au soleil couchant
    fond = ciel('#4a6fc4', '#ffb27a');
    lumiere = { ciel: 0xffe3cc, sol: 0x4a4050, amb: 1.6, sun: 0xffc27a, fort: 2.4 };
    refleter(sol('rues', 6), 0.84, 0x777788);
    terrainAutour(0x3d3f4a);
    autour(150, 45, (x, z) => {
      const l = al(5, 9), h = al(7, 28);
      forme(new THREE.BoxGeometry(l, h, l), choix([0x6b5b8c, 0x8c6a7a, 0x4f6488, 0xa57f6a]), x, h / 2, z);
      for (let y = 2; y < h - 1; y += 3) forme(new THREE.PlaneGeometry(l * 0.75, 0.9), 0xffd98a, x, y, z + l / 2 + 0.02, true);
    });
    forme(new THREE.CircleGeometry(30, 32), 0xffd37a, 90, 6, -demi - 140, true);
    lueurA(0xff9a55, 150, 90, 6, -demi - 135, 0.6);
    for (let i = 0; i < 6; i++) {
      const x = -55 + i * 22;
      volume(rayon([x + 22, 45, -demi], [x, 0, al(-35, 30)], 1.5, al(5, 9), 0xffb070, 0.12));
    }
  } else if (niveau === 3) { // La carte du monde
    fond = ciel('#06122b', '#2a6aa8');
    lumiere = { ciel: 0xdaf0ff, sol: 0x1a3a55, amb: 1.7, sun: 0xfff4dd, fort: 2 };
    const mer = sol('ocean', 5);
    refleter(mer, 0.82, 0x6a9ac0);
    anims.push((t) => mer.material.map.offset.set(Math.sin(t * 0.08) * 0.05, t * 0.006));
    terrainAutour(0x14466f);
    for (let i = 0; i < 26; i++) {
      const nuage = new THREE.Group();
      for (let k = 0; k < 5; k++) {
        const n = lueurA(0xffffff, al(8, 15), 0, 0, 0, 0.13);
        n.material.blending = THREE.NormalBlending;
        n.position.set(k * 4 - 8, al(-1, 1), al(-3, 3));
        nuage.add(n);
      }
      const x = al(-demi, demi), z = al(-demi, demi), v = al(1, 3);
      poser(nuage, x, al(14, 22), z);
      anims.push((t) => { nuage.position.x = ((x + t * v + demi) % (demi * 2)) - demi; });
    }
  } else { // L'espace
    fond = [
      () => cosmos('#04040f', ['#1b2f6b55', '#3a1b5c44']),
      () => cosmos('#08031a', ['#6b1f7a55', '#1f4f8c55', '#8c2f4f33']),
      () => cosmos('#02010a', ['#0f5c6b44', '#4a1c8c55', '#8c3a7a33']),
    ][niveau - 4]();
    lumiere = { ciel: 0xb9c6ff, sol: 0x2a1650, amb: 1.4, sun: 0xfff0d0, fort: 2.4 };
    const pos = [], coul = [], c = new THREE.Color();
    for (let i = 0; i < 2600; i++) {
      pos.push(al(-260, 260), al(-110, -12), al(-260, 260));
      c.set(choix([0xffffff, 0x9fc4ff, 0xffd9a0, 0xff9ad5]));
      coul.push(c.r, c.g, c.b);
    }
    const geo = garder(new THREE.BufferGeometry());
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    geo.setAttribute('color', new THREE.Float32BufferAttribute(coul, 3));
    const etoiles = poser(new THREE.Points(geo, garder(new THREE.PointsMaterial({ size: 1.1, vertexColors: true, fog: false }))), 0, 0, 0);
    anims.push((t) => { etoiles.rotation.y = t * 0.006; });
    for (let i = 0; i < 9; i++) lueurA(choix([0x6a2cff, 0x2c8cff, 0xff2c9c]), al(60, 130), al(-demi, demi), -40, al(-demi, demi), 0.16);
    // Bord du terrain
    const bord = forme(new THREE.TorusGeometry(demi * 1.02, 0.14, 6, 4), 0x5a4bb0, 0, -1, 0, true);
    bord.rotation.set(Math.PI / 2, 0, Math.PI / 4);
    bord.scale.setScalar(Math.SQRT2);
  }

  const texture = typeof fond === 'string' ? null : garder(fond);
  return {
    groupe,
    fond: texture ?? new THREE.Color(fond),
    brume: [0x0b0712, 0x3a2556, 0xd9967f, 0x1f517f][niveau] ?? null,
    lumiere,
    animer: (t) => anims.forEach((a) => a(t)),
    reflets(actifs) {
      for (const { m, surface, opacite } of miroirs) {
        m.visible = actifs;
        surface.material.opacity = actifs ? opacite : 1;
      }
    },
    liberer: () => jetables.forEach((j) => j.dispose()),
  };
}

// ---------- éclats quand Gloup avale ----------
export function creerEclats(scene) {
  const liste = [];
  const geo = new THREE.IcosahedronGeometry(1, 0);
  return {
    lancer(x, z, r, couleurs) {
      for (let i = 0; i < 14; i++) {
        const m = new THREE.Mesh(geo, mat(choix(couleurs), true));
        m.position.set(x, r, z);
        const a = al(0, 6.28), v = al(3, 8) * (0.5 + r * 0.3);
        scene.add(m);
        liste.push({ m, vx: Math.cos(a) * v, vy: al(3, 9) * (0.5 + r * 0.25), vz: Math.sin(a) * v, t: 0.7, taille: r * al(0.08, 0.18) });
      }
    },
    avancer(dt, cible) {
      for (let i = liste.length - 1; i >= 0; i--) {
        const e = liste[i];
        e.t -= dt;
        if (e.t <= 0) { scene.remove(e.m); liste.splice(i, 1); continue; }
        e.vy -= 20 * dt;
        e.m.position.x += e.vx * dt;
        e.m.position.y += e.vy * dt;
        e.m.position.z += e.vz * dt;
        // Les éclats finissent aspirés par la bouche.
        if (e.t < 0.45) e.m.position.lerp(cible, Math.min(1, dt * 9));
        e.m.scale.setScalar(e.taille * Math.min(1, e.t * 2.5));
      }
    },
  };
}
