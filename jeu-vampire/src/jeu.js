import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import niveau from '../assets/niveau.json';
import chateauGlb from '../assets/chateau.glb';
import persosGlb from '../assets/personnages.glb';
import cathedraleGlb from '../assets/cathedrale.glb';
import { creerAmbiance, texturer } from './ambiance.js';
import { creerFlamme, animerFlammes } from './flammes.js';
import { creerForet, solY, horsLimites, tronc } from './foret.js';
import { creerFaune } from './faune.js';
import { chargerModeles, poserObjets, creerPerso } from './modeles.js';

const $ = (id) => document.getElementById(id);
const rand = (a, b) => a + Math.random() * (b - a);
const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);

// ------------------------------------------------------------------ rendu
const rendu = new THREE.WebGLRenderer({ canvas: $('scene'), antialias: true });
rendu.setPixelRatio(Math.min(devicePixelRatio, 1.6));
rendu.toneMapping = THREE.ACESFilmicToneMapping;
rendu.toneMappingExposure = 1.25;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(55, 1, 0.1, 500);
const ambiance3d = creerAmbiance(rendu, scene, camera);
function redim() {
  rendu.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight;
  camera.fov = camera.aspect < 1 ? 70 : 55;
  camera.updateProjectionMatrix();
  ambiance3d.redim(innerWidth, innerHeight);
}
addEventListener('resize', redim);
redim();
// Quelques lumières réelles, replacées sur les torches les plus proches.
const feux = Array.from({ length: 8 }, () => {
  const l = new THREE.PointLight(0xff8a35, 30, 16, 1.7);
  scene.add(l);
  return l;
});
const aura = new THREE.PointLight(0xc9b8ff, 6, 7, 1.5);
scene.add(aura);

// ------------------------------------------------------------------ son
let audio = null, muet = false;
function son(freq, duree = 0.15, type = 'sine', vol = 0.12, glisse = 0, delai = 0) {
  if (!audio || muet) return;
  const t = audio.currentTime + delai;
  const o = audio.createOscillator(), g = audio.createGain();
  o.type = type;
  o.frequency.setValueAtTime(freq, t);
  if (glisse) o.frequency.exponentialRampToValueAtTime(Math.max(20, freq + glisse), t + duree);
  g.gain.setValueAtTime(vol, t);
  g.gain.exponentialRampToValueAtTime(0.001, t + duree);
  o.connect(g).connect(audio.destination);
  o.start(t);
  o.stop(t + duree);
}
const SONS = {
  morsure: () => { son(180, 0.25, 'sawtooth', 0.2, -130); son(90, 0.3, 'square', 0.1, -40, 0.05); },
  gain: () => [440, 554, 659].forEach((f, i) => son(f, 0.25, 'triangle', 0.15, 0, i * 0.08)),
  sceau: () => [220, 330, 440, 660, 880].forEach((f, i) => son(f, 0.7, 'triangle', 0.14, 0, i * 0.11)),
  mal: () => son(130, 0.35, 'sawtooth', 0.2, -80),
  chauve: () => { son(1800, 0.08, 'square', 0.05, 900); son(2200, 0.08, 'square', 0.05, -600, 0.09); },
  note: (i) => son([294, 370, 440, 587][i], 0.4, 'triangle', 0.2),
};
function musique() {
  if (audio) return;
  audio = new (window.AudioContext || window.webkitAudioContext)();
  const g = audio.createGain();
  g.gain.value = 0.05;
  g.connect(audio.destination);
  for (const f of [55, 55.4, 82.5]) {
    const o = audio.createOscillator();
    o.type = 'triangle';
    o.frequency.value = f;
    o.connect(g);
    o.start();
  }
  setInterval(() => {
    if (J.dehors && Math.random() < 0.4) { // loup au loin ou chouette
      if (Math.random() < 0.5) { son(330, 0.9, 'sine', 0.035, 190); son(520, 2.2, 'sine', 0.035, -170, 0.8); }
      else { son(390, 0.25, 'sine', 0.04, -20); son(370, 0.7, 'sine', 0.04, -40, 0.45); }
    } else if (Math.random() < 0.35) son(rand(280, 420), 2.5, 'sine', 0.02, -90);
  }, 4000);
}

// ------------------------------------------------------------------ interface
let tMessage = 0;
function message(texte, duree = 3.5) {
  $('message').textContent = texte;
  $('message').classList.add('visible');
  tMessage = duree;
}

// ------------------------------------------------------------------ état
const SALLES = {
  crypte: { nom: 'La Crypte', r: [-7, 9, 7, 21] },
  hall: { nom: 'La Grande Salle', r: [-12, -9, 12, 9] },
  biblio: { nom: 'La Bibliothèque', r: [-30, -9, -12, 9] },
  chapelle: { nom: 'La Chapelle', r: [12, -9, 30, 9] },
  gardes: { nom: 'La Salle des Gardes', r: [-12, -27, 12, -9] },
  cave: { nom: 'La Cave', r: [-30, -27, -12, -9] },
  cour: { nom: 'La Cour aux Corneilles', r: [12, -27, 30, -9] },
};
const DEHORS = {
  foret: { nom: 'La Forêt de Glencairn', texte: 'Traquez cerfs, biches, renards et loups : leur sang vous nourrit. Approchez sans courir, ou fondez sur eux depuis le ciel (F).' },
  ciel: { nom: 'Le Ciel de Glencairn', texte: '' },
};
const DEFIS = {
  cave: { nom: 'La Soif', salle: 'cave', texte: 'Attrapez 8 rats en 45 s (touche E).' },
  biblio: { nom: 'Le Grimoire maudit', salle: 'biblio', texte: 'Au lutrin (E), retenez l’ordre des flammes.' },
  gardes: { nom: 'La Chasse', salle: 'gardes', texte: 'Mordez les 3 chasseurs par derrière, hors de leur regard.' },
  chapelle: { nom: 'Les Rayons de l’aube', salle: 'chapelle', texte: 'Évitez la lumière et prenez la relique sur l’autel.' },
  cour: { nom: 'Les Ailes de la nuit', salle: 'cour', texte: 'En chauve-souris (F), traversez les 7 anneaux.' },
};
const ORDRE = Object.keys(DEFIS);
const J = {
  x: 0, z: 15, angle: Math.PI, sang: 100, chauve: false, y: 0,
  sceaux: new Set(), temps: 0, alt: 0, vy: 0, dehors: false, proies: 0, actif: false, fini: false, chutes: 0,
};
let salle = 'crypte';
const dans = (p, [x0, z0, x1, z1]) => p.x >= x0 && p.x <= x1 && p.z >= z0 && p.z <= z1;

// ------------------------------------------------------------------ collisions
// vol : absent = à pied, true = ne compter que murs et piliers, nombre = altitude de la chauve-souris
const rects = niveau.murs.filter((m) => m.bloque).map((m) => ({ r: m.rect, h: 5.7 }))
  .concat(niveau.obstacles.map(([a, b, c, d, h]) => ({ r: [a, b, c, d], h: h === 9 ? 10.2 : h })))
  // la cathédrale, derrière le château
  .concat([[-8.5, -56.5, 8.5, -51, 22], [-13, -55, -8.2, -50.3, 32], [8.2, -55, 13, -50.3, 32],
    [-17, -57.5, -11, -54.4, 12], [11, -57.5, 17, -54.4, 12], [-19.5, -57.5, -15.5, -53.5, 20],
    [15.5, -57.5, 19.5, -53.5, 20], [-7, -86, 7, -55, 17]].map(([a, b, c, d, h]) => ({ r: [a, b, c, d], h })));
const linteaux = niveau.murs.filter((m) => !m.bloque).map((m) => m.rect);
const touche = (x, z, r, rayon) => {
  const dx = x - Math.max(r[0], Math.min(x, r[2])), dz = z - Math.max(r[1], Math.min(z, r[3]));
  return dx * dx + dz * dz < rayon * rayon;
};
function bloque(x, z, rayon, vol) {
  const alt = typeof vol === 'number' ? vol : 0;
  for (const { r, h } of rects) {
    if (vol && (h < 5 || alt > h + 0.5)) continue; // la chauve-souris survole le mobilier
    if (touche(x, z, r, rayon)) return true;
  }
  if (alt > 3.6 && alt < 6.2 && linteaux.some((r) => touche(x, z, r, rayon))) return true;
  return vol !== true && tronc(x, z, rayon, alt);
}
function vue(a, b) { // ligne de vue dégagée (murs et piliers)
  const d = dist(a, b), n = Math.ceil(d / 0.4);
  for (let i = 1; i < n; i++) {
    if (bloque(a.x + (b.x - a.x) * i / n, a.z + (b.z - a.z) * i / n, 0.05, true)) return false;
  }
  return true;
}

// ------------------------------------------------------------------ modèles
let modeles = {};
let vampire, chauve, comte, foret, faune;
const lustres = [], meubles = [];
const halo = new THREE.Mesh(new THREE.RingGeometry(0.62, 0.76, 32),
  new THREE.MeshBasicMaterial({ color: 0xff2a3c, transparent: true, opacity: 0.28, depthWrite: false }));
halo.rotation.x = -Math.PI / 2;
scene.add(halo);
const cloner = (nom) => {
  const o = modeles[nom].clone(true);
  o.position.set(0, 0, 0);
  o.rotation.set(0, 0, 0);
  o.userData = {};
  o.traverse((c) => { if (c !== o) c.userData.base = c.position.clone(); });
  scene.add(o);
  return o;
};
const partie = (o, nom) => o.getObjectByName(nom) || o.children.find((c) => c.name.startsWith(nom));

// ------------------------------------------------------------------ défis
const effets = [];
function eclat(x, y, z, couleur = 0xd0001a, n = 14) {
  const geo = new THREE.SphereGeometry(0.07, 5, 4);
  const m = new THREE.MeshBasicMaterial({ color: couleur });
  for (let i = 0; i < n; i++) {
    const p = new THREE.Mesh(geo, m);
    p.position.set(x, y, z);
    p.userData.v = new THREE.Vector3(rand(-3, 3), rand(1, 5), rand(-3, 3));
    p.userData.vie = rand(0.4, 0.9);
    scene.add(p);
    effets.push(p);
  }
}
function gagner(id) {
  if (J.sceaux.has(id)) return;
  J.sceaux.add(id);
  J.sang = 100;
  SONS.sceau();
  eclat(J.x, 2, J.z, 0xffc84a, 30);
  const reste = ORDRE.length - J.sceaux.size;
  message(`Sceau obtenu : ${DEFIS[id].nom} !  ` +
    (reste ? `Encore ${reste}.` : 'Retournez à votre cercueil dans la crypte avant l’aube.'), 5);
  majSceaux();
}
function blesser(n, texte) {
  J.sang -= n;
  SONS.mal();
  $('voile').classList.add('rouge');
  setTimeout(() => $('voile').classList.remove('rouge'), 250);
  if (texte) message(texte);
}

// La Soif
const cave = {
  rats: [], reste: 0, pris: 0, attente: 0,
  lancer() {
    this.vider();
    this.pris = 0;
    this.reste = 45;
    for (let i = 0; i < 8; i++) {
      const o = comte.rat();
      o.scale.setScalar(5.5);
      let x, z, essais = 0;
      do { x = rand(-28, -14); z = rand(-25, -11); }
      while ((bloque(x, z, 0.5) || Math.hypot(x - J.x, z - J.z) < 5) && ++essais < 50);
      o.position.set(x, 0, z);
      o.userData = { cap: rand(0, 6.28), t: 0 };
      this.rats.push(o);
    }
    message('La Soif : 8 rats, 45 secondes. Mordez-les (E) !');
  },
  vider() { this.rats.forEach((r) => scene.remove(r)); this.rats = []; this.reste = 0; },
  maj(dt) {
    if (J.sceaux.has('cave')) return;
    this.attente -= dt;
    if (salle !== 'cave') { if (this.rats.length) this.vider(); return; }
    if (!this.rats.length) { if (this.attente <= 0) this.lancer(); return; }
    this.reste -= dt;
    for (const r of this.rats) {
      const u = r.userData, d = dist(r.position, J);
      u.t -= dt;
      if (d < 4) u.cap = Math.atan2(r.position.x - J.x, r.position.z - J.z) + Math.sin(J.temps * 3) * 0.6;
      else if (u.t <= 0) { u.cap = rand(0, 6.28); u.t = rand(0.5, 2); }
      const v = (d < 4 ? 4.6 : 2) * dt;
      const x = r.position.x + Math.sin(u.cap) * v, z = r.position.z + Math.cos(u.cap) * v;
      if (bloque(x, z, 0.3) || !dans({ x, z }, [-29.3, -26.3, -12.7, -9.7])) u.cap += rand(1.5, 4.5);
      else r.position.set(x, 0, z);
      r.rotation.y = u.cap;
    }
    if (this.reste <= 0) {
      this.vider();
      this.attente = 3;
      blesser(15, 'Trop lent… les rats se sont cachés. Nouvel essai dans un instant.');
    }
  },
  action() {
    const i = this.rats.findIndex((r) => dist(r.position, J) < 1.6);
    if (i < 0) return false;
    const [r] = this.rats.splice(i, 1);
    scene.remove(r);
    eclat(r.position.x, 0.4, r.position.z);
    SONS.morsure();
    J.sang = Math.min(100, J.sang + 6);
    if (++this.pris === 8) { this.reste = 0; gagner('cave'); }
    return true;
  },
  info() { return this.rats.length ? `Rats ${this.pris}/8 — ${Math.ceil(this.reste)} s` : ''; },
};

// Le Grimoire maudit
const biblio = {
  flammes: [], suite: [], manche: 0, rang: 0, joue: false, t: 0, i: 0,
  init() {
    const couleurs = [0xff3040, 0x40a0ff, 0x50ff80, 0xd060ff];
    niveau.candelabres.forEach(([x, z], i) => {
      const f = creerFlamme(0.8, couleurs[i]);
      f.position.set(x, 2.3, z);
      const socle = new THREE.Mesh(new THREE.TorusGeometry(0.75, 0.06, 6, 24),
        new THREE.MeshBasicMaterial({ color: couleurs[i] }));
      socle.rotation.x = -Math.PI / 2;
      socle.position.set(x, 0.05, z);
      scene.add(f, socle);
      this.flammes.push({ f, eclat: 0 });
    });
  },
  allumer(i) { this.flammes[i].eclat = 0.45; SONS.note(i); },
  montrer() { this.joue = true; this.i = 0; this.t = 1; this.rang = 0; },
  demarrer() {
    this.manche = 1;
    this.suite = Array.from({ length: 3 }, () => Math.floor(Math.random() * 4));
    this.montrer();
    message('Regardez bien l’ordre des flammes…');
  },
  maj(dt) {
    this.flammes.forEach((c, i) => {
      c.eclat -= dt;
      const s = c.eclat > 0 ? 1.9 : 0.55 + Math.sin(J.temps * 7 + i) * 0.06;
      c.f.scale.setScalar(s);
    });
    if (salle !== 'biblio') { this.manche = 0; this.joue = false; return; }
    if (!this.joue) return;
    this.t -= dt;
    if (this.t > 0) return;
    if (this.i < this.suite.length) { this.allumer(this.suite[this.i++]); this.t = 0.75; }
    else { this.joue = false; message('À vous : touchez les candélabres (E) dans le même ordre.'); }
  },
  action() {
    if (J.sceaux.has('biblio')) return false;
    if (dist(J, { x: niveau.lutrin[0], z: niveau.lutrin[1] }) < 2) {
      if (!this.manche) this.demarrer();
      else if (!this.joue) { this.montrer(); message('Le grimoire répète la séquence…'); }
      return true;
    }
    const i = niveau.candelabres.findIndex(([x, z]) => dist(J, { x, z }) < 2);
    if (i < 0) return false;
    if (!this.manche || this.joue) { message('Consultez d’abord le grimoire au centre.'); return true; }
    this.allumer(i);
    if (i !== this.suite[this.rang]) {
      this.manche = 0;
      blesser(15, 'Le grimoire hurle ! Recommencez au lutrin.');
    } else if (++this.rang === this.suite.length) {
      if (this.manche === 3) { this.manche = 0; gagner('biblio'); }
      else {
        this.manche++;
        this.suite.push(Math.floor(Math.random() * 4));
        this.montrer();
        this.t = 1.4;
        SONS.gain();
        message(`Bien ! Manche ${this.manche}/3.`);
      }
    }
    return true;
  },
  info() { return this.manche ? `Grimoire : manche ${this.manche}/3 — ${this.rang}/${this.suite.length}` : ''; },
};

// La Chasse
const PORTEE = 7, DEMI_ANGLE = 0.62;
const gardes = {
  liste: [], immunite: 0,
  init() {
    const rondes = [
      [[-9, -24], [-9, -12]],
      [[9, -12], [9, -24], [3.5, -24], [3.5, -12]],
      [[-3, -20.5], [3, -20.5], [3, -16], [-3, -16]],
    ];
    for (const ronde of rondes) {
      const perso = comte.chasseur();
      const o = perso.o;
      const cone = new THREE.Mesh(
        new THREE.CircleGeometry(PORTEE, 20, -Math.PI / 2 - DEMI_ANGLE, DEMI_ANGLE * 2),
        new THREE.MeshBasicMaterial({ color: 0xffc040, transparent: true, opacity: 0.2, depthWrite: false }));
      cone.rotation.x = -Math.PI / 2;
      scene.add(cone);
      this.liste.push({ o, cone, ronde, perso });
    }
    this.reinit();
  },
  reinit() {
    for (const g of this.liste) {
      g.i = 1; g.pause = 0; g.mort = false; g.alerte = 0;
      g.o.position.set(g.ronde[0][0], 0, g.ronde[0][1]);
      g.o.rotation.set(0, 0, 0);
      g.perso.jouer('Idle');
      g.angle = Math.atan2(g.ronde[1][0] - g.ronde[0][0], g.ronde[1][1] - g.ronde[0][1]);
      g.cone.visible = true;
    }
  },
  maj(dt) {
    this.immunite -= dt;
    for (const g of this.liste) {
      if (g.mort) continue;
      const p = g.o.position;
      const [cx, cz] = g.ronde[g.i];
      const d = Math.hypot(cx - p.x, cz - p.z);
      const vise = Math.atan2(cx - p.x, cz - p.z);
      let ecart = Math.atan2(Math.sin(vise - g.angle), Math.cos(vise - g.angle));
      g.angle += Math.sign(ecart) * Math.min(Math.abs(ecart), 2.6 * dt);
      if (g.pause > 0) g.pause -= dt;
      else if (d < 0.2) { g.i = (g.i + 1) % g.ronde.length; g.pause = 1; }
      else if (Math.abs(ecart) < 0.4) {
        p.x += (cx - p.x) / d * 1.9 * dt;
        p.z += (cz - p.z) / d * 1.9 * dt;
      }
      g.o.rotation.y = g.angle;
      g.perso.jouer(g.pause > 0 ? 'Idle' : 'Walk', 1.25);
      g.cone.position.set(p.x, 0.06, p.z);
      g.cone.rotation.z = g.angle;

      const dj = dist(p, J);
      const a = Math.atan2(J.x - p.x, J.z - p.z) - g.angle;
      const face = Math.abs(Math.atan2(Math.sin(a), Math.cos(a))) < DEMI_ANGLE;
      const vu = salle === 'gardes' && this.immunite <= 0 && !J.sceaux.has('gardes') &&
        ((dj < PORTEE && face) || dj < 1) && vue(p, J);
      g.alerte = vu ? g.alerte + dt : Math.max(0, g.alerte - dt);
      g.cone.material.color.set(vu ? 0xff2020 : 0xffc040);
      if (g.alerte > 0.35) {
        g.alerte = 0;
        this.immunite = 2;
        blesser(30, 'Repéré ! Le chasseur brandit son pieu…');
        J.x = 0; J.z = -7; J.chauve = false;
        this.reinit();
        break;
      }
    }
  },
  action() {
    const g = this.liste.find((h) => !h.mort && dist(h.o.position, J) < 2);
    if (!g) return false;
    const p = g.o.position;
    const a = Math.atan2(J.x - p.x, J.z - p.z) - g.angle;
    if (Math.abs(Math.atan2(Math.sin(a), Math.cos(a))) < 1.6) {
      message('Il faut le surprendre par derrière.');
      return true;
    }
    g.mort = true;
    g.cone.visible = false;
    g.perso.jouer('Death', 1.3, true);
    eclat(p.x, 1.6, p.z);
    SONS.morsure();
    J.sang = Math.min(100, J.sang + 20);
    if (this.liste.every((h) => h.mort)) gagner('gardes');
    else message('Délicieux. Au suivant.');
    return true;
  },
  info() {
    return salle === 'gardes' && !J.sceaux.has('gardes')
      ? `Chasseurs ${this.liste.filter((h) => h.mort).length}/3` : '';
  },
};

// Les Rayons de l'aube
const chapelle = {
  rayons: [], relique: null, brule: 0,
  init() {
    const defs = [[15, 4.5, 1.1], [18, 6.5, 1.5], [21, 6.5, 1.9], [24, 6, 2.3], [26.2, 3.2, 1.6]];
    defs.forEach(([x, amp, vit], i) => {
      const g = new THREE.Group();
      const colonne = new THREE.Mesh(new THREE.CylinderGeometry(0.7, 1.15, 7, 20, 1, true),
        new THREE.MeshBasicMaterial({ color: 0xffedb0, transparent: true, opacity: 0.09,
          side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending }));
      colonne.position.y = 3.5;
      const tache = new THREE.Mesh(new THREE.CircleGeometry(1.15, 24),
        new THREE.MeshBasicMaterial({ color: 0xffe49a, transparent: true, opacity: 0.3, depthWrite: false }));
      tache.rotation.x = -Math.PI / 2;
      tache.position.y = 0.08;
      g.add(colonne, tache);
      scene.add(g);
      this.rayons.push({ g, x, amp, vit, phase: i * 1.9 });
    });
    this.relique = cloner('sceau');
    this.relique.position.set(niveau.relique[0], 1.4, niveau.relique[1]);
  },
  maj(dt) {
    const fait = J.sceaux.has('chapelle');
    this.relique.visible = !fait;
    this.relique.rotation.set(0.5, J.temps * 1.5, 0);
    this.brule -= dt;
    for (const r of this.rayons) {
      r.g.visible = !fait;
      r.g.position.set(r.x, 0, Math.sin(J.temps * r.vit + r.phase) * r.amp);
      if (!fait && salle === 'chapelle' && dist(r.g.position, J) < 1.25) {
        J.sang -= 38 * dt;
        if (this.brule <= 0) { this.brule = 0.6; SONS.mal(); message('La lumière vous consume !', 1.2); }
        eclat(J.x, 1.5, J.z, 0xffa030, 1);
      }
    }
  },
  action() {
    if (J.sceaux.has('chapelle') || dist(J, { x: niveau.relique[0], z: niveau.relique[1] }) > 2.2) return false;
    gagner('chapelle');
    return true;
  },
  info() { return ''; },
};

// Les Ailes de la nuit
const cour = {
  anneaux: [], pris: 0,
  init() {
    const pos = [[18.5, -16], [23, -15], [27.5, -18], [25, -22], [27, -25], [20.5, -24.5], [18, -20]];
    for (const [x, z] of pos) {
      const a = new THREE.Mesh(new THREE.TorusGeometry(0.85, 0.09, 8, 28),
        new THREE.MeshBasicMaterial({ color: 0x66e0ff }));
      a.position.set(x, 2.2, z);
      scene.add(a);
      this.anneaux.push(a);
    }
  },
  reinit() { this.pris = 0; this.anneaux.forEach((a) => { a.visible = true; }); },
  maj(dt) {
    const fait = J.sceaux.has('cour');
    this.anneaux.forEach((a) => { a.rotation.y += dt * 1.2; if (fait) a.visible = false; });
    if (fait) return;
    if (salle !== 'cour') { if (this.pris) this.reinit(); return; }
    if (!J.chauve) return;
    for (const a of this.anneaux) {
      if (a.visible && dist(a.position, J) < 1.1 && Math.abs(J.alt - 2.2) < 1.4) {
        a.visible = false;
        this.pris++;
        J.sang = Math.min(100, J.sang + 10);
        SONS.gain();
        if (this.pris === 7) gagner('cour');
      }
    }
  },
  action() { return false; },
  info() { return salle === 'cour' && !J.sceaux.has('cour') ? `Anneaux ${this.pris}/7` : ''; },
};

const defis = [cave, biblio, gardes, chapelle, cour];

// Coupes de sang pour se ressourcer
const coupes = [];
function poserCoupes() {
  for (const [x, y, z] of [[-3, 1.05, 2.6], [3, 1.05, 2.6], [-10, 0, -1], [0, 1.05, -23.5], [13.5, 0, -11]]) {
    const o = cloner('coupe');
    o.position.set(x, y, z);
    if (!y) o.scale.setScalar(1.6);
    coupes.push({ o, t: 0 });
  }
}

// ------------------------------------------------------------------ actions
function agir() {
  if (!J.actif) return;
  if (J.chauve) { message('Reprenez forme humaine (F) pour cela.', 2); return; }
  if (J.y > solY(J.x, J.z) + 1) return; // en pleine chute
  J.morsure = 0.55;
  for (const d of defis) if (d.action()) return;
  if (J.dehors) { mordreAnimal(); return; }
  const c = coupes.find((k) => k.o.visible && dist(k.o.position, J) < 2);
  if (c) {
    c.o.visible = false;
    c.t = 30;
    J.sang = Math.min(100, J.sang + 30);
    SONS.gain();
    message('Le sang réchauffe vos veines (+30).', 2);
    return;
  }
  if (dist(J, { x: niveau.cercueil[0], z: niveau.cercueil[1] }) < 2.8) {
    if (J.sceaux.size === ORDRE.length) victoire();
    else message(`Il vous manque ${ORDRE.length - J.sceaux.size} sceau(x) avant de vous reposer.`);
  }
}
function mordreAnimal() {
  const a = faune.mordre(J);
  if (!a) return;
  J.proies++;
  J.sang = Math.min(100, J.sang + a.sang);
  eclat(a.x, a.y + 0.8, a.z);
  SONS.morsure();
  message(`${a.nom} : le sang chaud vous rend vos forces (+${a.sang}).`, 2.5);
}
function transformer() {
  if (!J.actif) return;
  if (J.chauve) {
    if (bloque(J.x, J.z, 0.45) || (J.alt > 3.6 && linteaux.some((r) => touche(J.x, J.z, r, 0.45)))) {
      message('Impossible de se poser ici.', 1.5);
      return;
    }
    J.chauve = false; // on retombe sur ses pieds, sans dommage
    J.vy = 0;
  } else {
    if (J.sang < 10) { message('Trop faible pour vous transformer.', 2); return; }
    J.chauve = true;
    J.alt = Math.max(J.y, solY(J.x, J.z)) + 2.2;
    if (J.temps - (J.astuce || -99) > 40) message('Espace : monter — C : descendre — F : redevenir humain.', 4);
    J.astuce = J.temps;
  }
  eclat(J.x, 1.3, J.z, 0x552266, 18);
  SONS.chauve();
}
function chuter() {
  J.chauve = false;
  blesser(25, 'Le gouffre ! Vous remontez, meurtri.');
  J.x = 14; J.z = -11; J.y = 0; J.vy = 0;
  cour.reinit();
}
function torpeur() {
  J.sang = 60; J.chauve = false; J.x = 0; J.z = 15; J.y = 0; J.vy = 0; J.chutes++;
  cave.vider(); biblio.manche = 0; cour.reinit();
  if (!J.sceaux.has('gardes')) gardes.reinit();
  message('Vous tombez en torpeur… et vous réveillez près de votre cercueil. Vos sceaux sont intacts.', 5);
}
function victoire() {
  J.actif = false; J.fini = true;
  SONS.sceau();
  const m = Math.floor(J.temps / 60), s = String(Math.floor(J.temps % 60)).padStart(2, '0');
  $('titre-ecran').textContent = 'Le Comte repose en paix';
  $('texte-ecran').textContent =
    `Les cinq sceaux de Glencairn sont à vous. Temps : ${m} min ${s} s — torpeurs : ${J.chutes}.`;
  $('jouer').textContent = 'Rejouer';
  $('aide').hidden = true;
  $('ecran').hidden = false;
}
function majSceaux() {
  $('sceaux').innerHTML = ORDRE.map((id) =>
    `<li class="${J.sceaux.has(id) ? 'ok' : ''}${DEFIS[id].salle === salle ? ' ici' : ''}">` +
    `${DEFIS[id].nom}<small>${SALLES[DEFIS[id].salle].nom}</small></li>`).join('');
}

// ------------------------------------------------------------------ commandes
const touches = new Set();
let yaw = 0, pitch = 0.3, zoom = 1, pincee = null;
addEventListener('keydown', (e) => {
  if (e.code.startsWith('Arrow') || e.code === 'Space') e.preventDefault();
  touches.add(e.code);
  if (e.repeat) return;
  if (e.code === 'KeyE' || (e.code === 'Space' && !J.chauve)) agir();
  if (e.code === 'KeyF') transformer();
  if (e.code === 'KeyM') muet = !muet;
});
addEventListener('keyup', (e) => touches.delete(e.code));
addEventListener('blur', () => touches.clear());
addEventListener('wheel', (e) => { zoom = Math.min(1.6, Math.max(0.55, zoom + e.deltaY * 0.001)); });

const manette = { id: null, x: 0, y: 0, ox: 0, oy: 0 };
const toile = $('scene');
toile.addEventListener('pointerdown', (e) => {
  if (e.pointerType === 'touch' && e.clientX < innerWidth / 2) {
    Object.assign(manette, { id: e.pointerId, ox: e.clientX, oy: e.clientY, x: 0, y: 0 });
  } else pincee = { id: e.pointerId, x: e.clientX, y: e.clientY };
});
addEventListener('pointermove', (e) => {
  if (e.pointerId === manette.id) {
    manette.x = Math.max(-1, Math.min(1, (e.clientX - manette.ox) / 55));
    manette.y = Math.max(-1, Math.min(1, (e.clientY - manette.oy) / 55));
  } else if (pincee && e.pointerId === pincee.id) {
    yaw -= (e.clientX - pincee.x) * 0.006;
    pitch = Math.min(1.05, Math.max(0.05, pitch + (e.clientY - pincee.y) * 0.004));
    pincee.x = e.clientX;
    pincee.y = e.clientY;
  }
});
function lacher(e) {
  if (e.pointerId === manette.id) Object.assign(manette, { id: null, x: 0, y: 0 });
  if (pincee && e.pointerId === pincee.id) pincee = null;
}
addEventListener('pointerup', lacher);
addEventListener('pointercancel', lacher);
$('b-agir').addEventListener('pointerdown', (e) => { e.preventDefault(); agir(); });
for (const [id, code] of [['b-monter', 'Space'], ['b-descendre', 'KeyC']]) {
  $(id).addEventListener('pointerdown', (e) => { e.preventDefault(); touches.add(code); });
  for (const fin of ['pointerup', 'pointercancel', 'pointerleave']) $(id).addEventListener(fin, () => touches.delete(code));
}
$('b-vol').addEventListener('pointerdown', (e) => { e.preventDefault(); transformer(); });
$('b-carte').addEventListener('click', (e) => { $('carte').classList.toggle('masque'); e.currentTarget.blur(); });
$('b-quetes').addEventListener('click', (e) => { $('quetes').hidden = !$('quetes').hidden; e.currentTarget.blur(); });
$('b-son').addEventListener('click', (e) => { muet = !muet; e.currentTarget.classList.toggle('coupe', muet); e.currentTarget.blur(); });
$('jouer').addEventListener('click', () => {
  if (J.fini) { location.reload(); return; }
  musique();
  J.actif = true;
  document.body.classList.add('enjeu');
  if (innerWidth < 700) $('quetes').hidden = true;
  $('ecran').hidden = true;
  $('jouer').blur();
  message('Cinq sceaux vous attendent dans le château. Derrière votre cercueil, une porte mène à la forêt.', 6);
});

// ------------------------------------------------------------------ boucle
function deplacer(dt) {
  const k = (...c) => c.some((x) => touches.has(x));
  // e.code désigne la position physique : ZQSD sur AZERTY = WASD.
  let h = (k('KeyD', 'ArrowRight') ? 1 : 0) - (k('KeyA', 'ArrowLeft') ? 1 : 0) + manette.x;
  let v = (k('KeyS', 'ArrowDown') ? 1 : 0) - (k('KeyW', 'ArrowUp') ? 1 : 0) + manette.y;
  if (J.chauve) { // altitude
    const monte = (k('Space') ? 1 : 0) - (k('KeyC') ? 1 : 0);
    const bas = solY(J.x, J.z) + 1.6;
    const alt = Math.min(45, Math.max(bas, J.alt + monte * 8 * dt));
    if (alt >= J.alt || !bloque(J.x, J.z, 0.45, alt)) J.alt = alt;
  }
  const n = Math.hypot(h, v);
  if (n < 0.15) return 0;
  if (n > 1) { h /= n; v /= n; }
  const vite = J.chauve ? (J.dehors ? 13 : 8.5) : k('ShiftLeft', 'ShiftRight') || n > 0.95 && manette.id !== null ? 7.5 : 5;
  const dx = (h * Math.cos(yaw) + v * Math.sin(yaw)) * vite * dt;
  const dz = (-h * Math.sin(yaw) + v * Math.cos(yaw)) * vite * dt;
  const vol = J.chauve ? J.alt : undefined;
  if (!bloque(J.x + dx, J.z, 0.45, vol) && !horsLimites(J.x + dx, J.z)) J.x += dx;
  if (!bloque(J.x, J.z + dz, 0.45, vol) && !horsLimites(J.x, J.z + dz)) J.z += dz;
  if (horsLimites(J.x + dx * 3, J.z + dz * 3) && tMessage <= 0) message('Au-delà, l’aube vous surprendrait. Votre domaine s’arrête ici.', 2);
  J.angle = Math.atan2(dx, dz);
  return vite;
}

function animerPersonnage(vitesse, dt) {
  vampire.visible = !J.chauve;
  chauve.visible = J.chauve;
  const sol = solY(J.x, J.z);
  if (J.chauve) J.y = J.alt + Math.sin(J.temps * 9) * 0.15;
  else if (J.y > sol + 0.3 || J.vy) { // chute après le vol
    J.vy -= 24 * dt;
    J.y += J.vy * dt;
    if (J.y <= sol) { J.y = sol; J.vy = 0; if (dans(J, niveau.gouffre)) chuter(); }
  } else {
    J.y = sol;
    if (dans(J, niveau.gouffre)) chuter();
  }
  const o = J.chauve ? chauve : vampire;
  o.position.set(J.x, J.y, J.z);
  const cap = J.chauve ? J.angle + Math.PI : J.angle;
  o.rotation.y += Math.atan2(Math.sin(cap - o.rotation.y), Math.cos(cap - o.rotation.y)) * Math.min(1, dt * 14);
  if (J.chauve) {
    const b = Math.sin(J.temps * 18) * 0.75;
    partie(chauve, 'aile_g').rotation.z = -b;
    partie(chauve, 'aile_d').rotation.z = b;
    return;
  }
  J.morsure = Math.max(0, (J.morsure || 0) - dt);
  if (J.morsure) comte.perso.jouer('Punch', 1.5, true);
  else if (vitesse > 3) comte.perso.jouer('Run', vitesse / 5.5);
  else if (vitesse) comte.perso.jouer('Walk', vitesse / 1.8);
  else comte.perso.jouer('Idle');
  comte.cape.rotation.x = vitesse * 0.07 + Math.sin(J.temps * 3) * 0.03;
}

const cible = new THREE.Vector3(0, 1.6, 15);
let tFeux = 0, recul = 4.6, envol = 1;
function placerCamera(dt) {
  if (!J.actif && !J.fini) { // écran titre : le parvis devant la cathédrale
    ambiance3d.cadrerTitre(camera, performance.now() / 1000);
    return;
  }
  cible.lerp(new THREE.Vector3(J.x, J.y + (J.chauve ? 0.4 : 1.6), J.z), Math.min(1, dt * 12));
  if (touches.has('KeyR')) yaw -= dt * 1.8;
  if (touches.has('KeyT')) yaw += dt * 1.8;
  // bras de caméra : on se rapproche quand un mur s'interpose
  envol += ((J.chauve && J.dehors ? 1.7 : 1) - envol) * Math.min(1, dt * 2);
  const voulu = 4.8 * zoom * envol, h = Math.cos(pitch), sx = Math.sin(yaw), sz = Math.cos(yaw);
  let libre = voulu;
  for (let d = 0.3; d <= voulu; d += 0.15) {
    const y = cible.y + Math.sin(pitch) * d;
    if (y < 5.3 && bloque(cible.x + sx * h * d, cible.z + sz * h * d, 0.3, true)) { libre = Math.max(0.9, d - 0.35); break; }
  }
  recul += (libre - recul) * Math.min(1, dt * (libre < recul ? 25 : 4));
  // à bout de bras trop court, la caméra s'élève au lieu d'entrer dans le personnage
  const monte = Math.max(0, voulu - recul) * 0.42;
  camera.position.set(cible.x + sx * h * recul, cible.y + Math.sin(pitch) * recul + monte,
    cible.z + sz * h * recul);
  camera.position.y = Math.max(camera.position.y, solY(camera.position.x, camera.position.z) + 0.5);
  camera.lookAt(cible.x - sx * 1.2, cible.y + 0.25 - monte * 0.3, cible.z - sz * 1.2);
  const sol = solY(J.x, J.z);
  halo.position.set(J.x, sol + (J.dehors ? 0.2 : 0.07), J.z);
  for (const m of meubles) m.visible = camera.position.distanceTo(m.position) < (J.chauve ? 40 : 27);
  for (const l of lustres) l.visible = l.visible && camera.position.distanceTo(l.position) > 2.5;
  for (const g of gardes.liste) {
    g.o.visible = dist(g.o.position, J) < 40;
    if (!g.mort) g.cone.visible = g.o.visible;
  }
  aura.position.set(J.x, J.y + 3, J.z + 0.5);
  tFeux -= dt;
  if (tFeux <= 0) {
    tFeux = 0.25;
    const proches = [...niveau.torches].sort((a, b) =>
      Math.hypot(a[0] - J.x, a[2] - J.z) - Math.hypot(b[0] - J.x, b[2] - J.z));
    feux.forEach((f, i) => f.position.set(...proches[i]));
  }
  feux.forEach((f, i) => { f.intensity = 22 + Math.sin(J.temps * 11 + i * 2.1) * 3 + rand(-1.5, 1.5); });
}

const carte = $('carte').getContext('2d');
function carteForet() { // carte centrée sur le vampire
  const s = 1.3, X = (x) => 93 + (x - J.x) * s, Y = (z) => 75 + (z - J.z) * s;
  carte.fillStyle = '#121a14';
  carte.fillRect(0, 0, 186, 150);
  carte.fillStyle = '#4a3a50';
  carte.fillRect(X(-19), Y(-57), 38 * s, 7 * s);
  carte.fillRect(X(-7), Y(-86), 14 * s, 30 * s);
  carte.fillStyle = '#a89c90';
  for (const m of niveau.murs) if (m.bloque) {
    const [x0, z0, x1, z1] = m.rect;
    carte.fillRect(X(x0), Y(z0), Math.max(1.5, (x1 - x0) * s), Math.max(1.5, (z1 - z0) * s));
  }
  for (const a of faune.liste) if (!a.mort) {
    carte.fillStyle = a.fuite > 0 ? '#ffd060' : '#7fe08a';
    carte.beginPath(); carte.arc(X(a.x), Y(a.z), 2.4, 0, 7); carte.fill();
  }
  carte.save();
  carte.translate(93, 75);
  carte.rotate(-J.angle);
  carte.fillStyle = '#ff2a3c';
  carte.beginPath(); carte.moveTo(0, 6); carte.lineTo(-4, -4); carte.lineTo(4, -4); carte.fill();
  carte.restore();
}
function dessinerCarte() {
  if (J.dehors) { carteForet(); return; }
  const s = 3, X = (x) => (x + 31) * s, Y = (z) => (z + 28) * s;
  carte.clearRect(0, 0, 186, 150);
  for (const [id, sa] of Object.entries(SALLES)) {
    const [x0, z0, x1, z1] = sa.r;
    carte.fillStyle = J.sceaux.has(id) ? '#5a4a18' : id === salle ? '#4a2030' : '#1c1a28';
    carte.fillRect(X(x0), Y(z0), (x1 - x0) * s, (z1 - z0) * s);
  }
  carte.fillStyle = '#a89c90';
  for (const m of niveau.murs) if (m.bloque) {
    const [x0, z0, x1, z1] = m.rect;
    carte.fillRect(X(x0), Y(z0), Math.max(1, (x1 - x0) * s), Math.max(1, (z1 - z0) * s));
  }
  carte.fillStyle = '#ff2a3c';
  carte.beginPath();
  carte.arc(X(J.x), Y(J.z), 3.5, 0, 7);
  carte.fill();
  for (const g of gardes.liste) if (!g.mort) {
    const p = g.o.position, a = Math.PI / 2 - g.angle;
    carte.fillStyle = 'rgba(255,190,60,.35)';
    carte.beginPath();
    carte.moveTo(X(p.x), Y(p.z));
    carte.arc(X(p.x), Y(p.z), PORTEE * s, a - DEMI_ANGLE, a + DEMI_ANGLE);
    carte.fill();
  }
}

// qualité adaptée à la machine : on baisse la finesse, puis les ombres, tant que l'image saccade
let palier = 0, images = 0, depuis = 0;
function adapter(t) {
  rendu.shadowMap.needsUpdate = images % 2 === 0; // ombres recalculées une image sur deux
  if (!J.actif || !images++) { depuis = t; images = J.actif ? 1 : 0; return; }
  if (images < 45) return;
  const ms = (t - depuis) / (images - 1);
  images = 0;
  if (ms < 34 || ms > 1500 || palier === 3) return;
  palier++;
  if (palier < 3) rendu.setPixelRatio(Math.min(rendu.getPixelRatio(), [0, 1, 0.7][palier]));
  else ambiance3d.sansOmbres();
  redim();
}

let dernier = performance.now();
function boucle(maintenant) {
  const dt = Math.min(0.05, (maintenant - dernier) / 1000);
  dernier = maintenant;
  if (J.actif) {
    J.temps += dt;
    const vitesse = deplacer(dt);
    const s = J.y > 6.2 ? 'ciel' : Object.keys(SALLES).find((k) => dans(J, SALLES[k].r)) || 'foret';
    if (s !== salle) {
      salle = s;
      J.dehors = s in DEHORS;
      majSceaux();
      $('lieu').textContent = (SALLES[s] || DEHORS[s]).nom;
      if (s === 'foret' && !J.foretVue) { J.foretVue = true; message(DEHORS.foret.texte, 7); }
      const d = ORDRE.find((id) => DEFIS[id].salle === s);
      if (d && !J.sceaux.has(d)) message(`${DEFIS[d].nom} — ${DEFIS[d].texte}`, 5);
    }
    for (const d of defis) d.maj(dt);
    for (const c of coupes) {
      c.t -= dt;
      if (c.t <= 0) c.o.visible = true;
      c.o.rotation.y += dt;
    }
    if (J.chauve) {
      J.sang -= (J.dehors ? 1.5 : 4.5) * dt;
      if (J.sang < 1 && !bloque(J.x, J.z, 0.45)) transformer();
    } else if (J.sang < 35) J.sang += dt; // lente régénération quand on est faible
    if (J.sang <= 0) torpeur();
    animerPersonnage(vitesse, dt);
    faune.maj(dt, J, vitesse);
    document.body.classList.toggle('envol', J.chauve);
    tMessage -= dt;
    if (tMessage <= 0) $('message').classList.remove('visible');
    $('jauge').style.width = `${Math.max(0, J.sang)}%`;
    $('pv').textContent = Math.max(0, Math.round(J.sang));
    $('compte').textContent = `${J.sceaux.size}/${ORDRE.length}`;
    $('info').textContent = defis.map((d) => d.info()).find(Boolean) || (J.dehors ? `Proies mordues : ${J.proies}` : '');
    dessinerCarte();
  }
  for (let i = effets.length - 1; i >= 0; i--) {
    const p = effets[i];
    p.userData.vie -= dt;
    p.userData.v.y -= 9 * dt;
    p.position.addScaledVector(p.userData.v, dt);
    if (p.userData.vie <= 0) { scene.remove(p); effets.splice(i, 1); }
  }
  placerCamera(dt);
  halo.visible = J.actif && !J.chauve;
  if (foret) foret.maj(dt, J.actif || J.fini, camera.position, J.dehors);
  adapter(maintenant);
  comte?.animer(dt);
  animerFlammes(dt);
  ambiance3d.rendre(dt, J);
  requestAnimationFrame(boucle);
}

// ------------------------------------------------------------------ chargement
async function demarrer() {
  const chargeur = new GLTFLoader();
  const charger = (octets) => chargeur.parseAsync(octets().buffer, '');
  const [chateau, persos] = await Promise.all([charger(chateauGlb), charger(persosGlb)]);
  const cath = (await charger(cathedraleGlb)).scene;
  const modelesReels = await chargerModeles(chargeur);
  chateau.scene.traverse((o) => {
    if (o.isMesh) texturer(o);
  });
  scene.add(chateau.scene);
  for (const [x, y, z, h] of niveau.flammes) {
    const f = creerFlamme(h);
    f.position.set(x, y, z);
    scene.add(f);
  }
  chateau.scene.updateMatrixWorld(true);
  for (const o of persos.scene.children) modeles[o.name] = o;
  persos.scene.traverse((o) => { if (o.isMesh) o.castShadow = true; });
  const poses = poserObjets(scene, modelesReels, niveau.objets);
  lustres.push(...poses.lustres);
  meubles.push(...poses.tous);
  const persosCrees = [];
  const nouveau = (gltf) => { const p = creerPerso(gltf); persosCrees.push(p); scene.add(p.o); return p; };
  const capeModele = modeles.vampire.children.find((c) => c.name.startsWith('cape'));
  const habiller = (p) => { p.cape = p.porterCape(capeModele); return p; };
  comte = {
    animer: (dt) => persosCrees.forEach((p) => p.mixer.update(dt)),
    chasseur: () => nouveau(modelesReels.chasseur).lanterne(),
    rat: () => {
      const r = new THREE.Group(), corps = modelesReels.street_rat.scene.clone(true);
      const lueur = new THREE.Mesh(new THREE.RingGeometry(0.07, 0.085, 20),
        new THREE.MeshBasicMaterial({ color: 0xff3040, transparent: true, opacity: 0.7, depthWrite: false }));
      lueur.rotation.x = -Math.PI / 2;
      lueur.position.y = 0.004;
      r.add(corps, lueur);
      scene.add(r);
      return r;
    },
  };
  comte.perso = habiller(nouveau(modelesReels.comte));
  comte.cape = comte.perso.cape;
  vampire = comte.perso.o;
  chauve = cloner('chauve_souris');
  chauve.scale.setScalar(1.3);
  const heros = habiller(nouveau(modelesReels.comte));
  heros.jouer('Idle');
  ambiance3d.installer(cath, chateau.scene, heros.o);
  ambiance3d.portrait(habiller(creerPerso(modelesReels.comte)), $('portrait'));
  foret = creerForet(scene, modelesReels, niveau.gouffre, matchMedia('(pointer: coarse)').matches);
  faune = creerFaune(scene, modelesReels, (x, z) => bloque(x, z, 0.6) || horsLimites(x, z) ||
    (x > -34 && x < 34 && z > -31 && z < 25), matchMedia('(pointer: coarse)').matches);
  biblio.init();
  gardes.init();
  chapelle.init();
  cour.init();
  poserCoupes();
  majSceaux();
  animerPersonnage(0, 1);
  $('jouer').disabled = false;
  $('jouer').textContent = 'Entrer dans le château';
  // accès pour les tests automatiques
  window.__jeu = { scene, camera, rendu, ambiance3d, J, agir, transformer, gardes, cave, biblio, cour, niveau, bloque, faune, solY, tourner: (a, p) => { yaw = a; pitch = p ?? pitch; }, touches };
  requestAnimationFrame(boucle);
  // le pelage se prépare pendant que l'écran titre est affiché
  setTimeout(() => rendu.compileAsync(faune.groupe, camera, scene).catch(() => {}), 400);
}
demarrer().catch((e) => {
  console.error(e);
  $('texte-ecran').textContent = `Chargement impossible : ${e.message}`;
});
