import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import niveau from '../assets/niveau.json';
import chateauGlb from '../assets/chateau.glb';
import persosGlb from '../assets/personnages.glb';
import portrait from '../assets/persos/portrait.jpg';
import cathedraleGlb from '../assets/cathedrale.glb';
import { creerAmbiance, texturer } from './ambiance.js';
import { creerFlamme, creerFlammes, animerFlammes } from './flammes.js';
import { matiereFaisceau } from './volumetrie.js';
import { creerForet, solY, horsLimites, eau, surface } from './foret.js';
import { SALLES, ETAGE, pieceDe, appui, marche, plafond, plein, bloque, vide, posable, creerVisibilite } from './etages.js';
import { creerDecors } from './decors.js';
import { creerFigurants } from './figurants.js';
import { creerToitures } from './toitures.js';
import { creerLieux } from './lieux.js';
import { creerDefis } from './defis.js';
import { creerPresentations } from './presentations.js';
import { basculerRelief, relieferParNom, relieferPerso } from './relief.js';
import { creerFaune } from './faune.js';
import { creerChasseurs, VUE, DEMI } from './chasseurs.js';
import { creerSons } from './sons.js';
import { sauvegarde } from './sauvegarde.js';
import { creerDemarche } from './demarche.js';
import { creerCape, creerMeches } from './habits.js';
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
const ambiance3d = creerAmbiance(rendu, scene, camera, matchMedia('(pointer: coarse)').matches);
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
const sons = creerSons();
const SONS = {
  morsure: () => { J.eclair = 1; sons.jouer('morsure'); sons.jouer('boire', { delai: 0.22 }); },
  gain: () => sons.jouer('cloche', { vol: 0.5, vitesse: 1.7 }),
  boire: () => sons.jouer('boire', { vitesse: 0.85 }),
  sceau: () => { sons.jouer('glas', { vitesse: 0.9, vol: 0.8 }); [0, 1, 2, 3].forEach((i) => sons.jouer('note', { i, vitesse: 1, delai: 0.15 + i * 0.16 })); },
  mal: () => { sons.jouer('coup'); sons.jouer('souffle', { vol: 0.7, vitesse: 0.85, delai: 0.05 }); },
  brule: () => sons.jouer('brule'),
  chauve: () => { sons.jouer('envol'); sons.jouer('siffle', { vol: 0.5, vitesse: 0.7 }); },
  note: (i) => sons.jouer('note', { i, vitesse: 1 }),
};
function couperSon(oui) {
  sons.couper(oui);
  sauvegarde.muet = oui;
  $('b-son').classList.toggle('coupe', oui);
}

// ------------------------------------------------------------------ interface
let tMessage = 0;
function message(texte, duree = 3.5) {
  $('message').textContent = texte;
  $('message').classList.add('visible');
  tMessage = duree;
}

// ------------------------------------------------------------------ état
const DEHORS = {
  foret: { nom: 'La Forêt de Glencairn', texte: 'Traquez cerfs, biches et renards sans courir. Méfiez-vous des meutes de loups et des chasseurs à la torche : l’envol (F) vous sauve.' },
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
  sol: [0, 15], // dernier endroit sûr, pour la sauvegarde
};
let salle = 'crypte';
const dans = (p, [x0, z0, x1, z1]) => p.x >= x0 && p.x <= x1 && p.z >= z0 && p.z <= z1;

// ------------------------------------------------------------------ collisions
function vue(a, b, pied = 0) { // ligne de vue dégagée (murs et piliers)
  const d = dist(a, b), n = Math.ceil(d / 0.4);
  for (let i = 1; i < n; i++) {
    if (bloque(a.x + (b.x - a.x) * i / n, a.z + (b.z - a.z) * i / n, 0.05, true, pied)) return false;
  }
  return true;
}

// ------------------------------------------------------------------ modèles
let modeles = {};
let vampire, chauve, comte, foret, faune, chasseurs;
const lustres = [], vis = creerVisibilite();
let decors, figurants, lieux, defi, presentations; // defi : le Livre des seize défis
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
  sauver();
}
function blesser(n, texte) {
  if (J.esquive > 0 || defi?.blesse(n, texte)) return;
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
    if (salle !== 'biblio' || J.sceaux.has('biblio')) return false;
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
        sons.jouer('lame');
        blesser(30, 'Repéré ! Le chasseur brandit son pieu…');
        J.x = 0; J.z = -7; J.chauve = false;
        this.reinit();
        break;
      }
    }
  },
  action() {
    if (salle !== 'gardes') return false;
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
    sons.jouer('souffle', p);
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
    this.air = matiereFaisceau(0xffd890, 1.12);
    defs.forEach(([x, amp, vit], i) => {
      const g = new THREE.Group();
      const colonne = new THREE.Mesh(new THREE.CylinderGeometry(1.15, 1.15, 4.9, 24, 1, true),
        this.air);
      colonne.position.y = 2.45;
      const tache = new THREE.Mesh(new THREE.CircleGeometry(1.15, 24),
        new THREE.MeshBasicMaterial({ color: 0xffe49a, transparent: true, opacity: 0.22, depthWrite: false }));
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
    this.relique.visible = !fait && vis.vues.has('chapelle');
    this.relique.rotation.set(0.5, J.temps * 1.5, 0);
    this.brule -= dt;
    this.air.uniforms.temps.value = J.temps;
    for (const r of this.rayons) {
      r.g.visible = this.relique.visible;
      r.g.position.set(r.x, 0, Math.sin(J.temps * r.vit + r.phase) * r.amp);
      if (!fait && salle === 'chapelle' && dist(r.g.position, J) < 1.25) {
        J.sang -= 38 * dt;
        if (this.brule <= 0) { this.brule = 0.6; SONS.brule(); message('La lumière vous consume !', 1.2); }
        eclat(J.x, 1.5, J.z, 0xffa030, 1);
      }
    }
  },
  action() {
    if (salle !== 'chapelle' || J.sceaux.has('chapelle') || dist(J, { x: niveau.relique[0], z: niveau.relique[1] }) > 2.2) return false;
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
  for (const [x, y, z] of [[-0.62, 1.04, 2.9], [0.62, 1.04, -0.75], [-10.3, 0, -5.8], [0, 1.05, -23.5], [13.5, 0, -11],
    [-11.2, 1.02, 15.3], [-9.6, ETAGE, -10.4], [-21.4, ETAGE, 0.4], [28.6, ETAGE, -7.2]]) {
    const o = cloner('coupe');
    o.position.set(x, y, z);
    if (y === 0 || y === ETAGE) o.scale.setScalar(1.6);
    coupes.push({ o, t: 0, piece: pieceDe(x, y + 0.1, z) });
  }
}

// ------------------------------------------------------------------ actions
function agir() {
  if (!J.actif || J.pause) return;
  if (defi.passer()) return;
  if (J.chauve) { message('Reprenez forme humaine (F) pour cela.', 2); return; }
  if (J.chute > 1) return; // en pleine chute
  if (!defi.E) J.morsure = 0.55;
  if (defi.agir()) return;
  for (const d of defis) if (d.action()) return;
  if (J.dehors) {
    if (salle === 'terrasse' || mordreChasseur()) return;
    if (dist(J, PORTAIL) < 3) entrer(); else mordreAnimal();
    return;
  }
  if (decors.action(salle, J, SONS, message, sons)) return;
  const c = coupes.find((k) => k.o.visible && dist(k.o.position, J) < 2.2 && Math.abs(k.o.position.y - J.y - 0.5) < 1.6);
  if (c) {
    c.o.visible = false;
    c.t = 30;
    J.sang = Math.min(100, J.sang + 30);
    SONS.boire();
    message('Le sang réchauffe vos veines (+30).', 2);
    return;
  }
  if (J.y < 2 && dist(J, { x: niveau.cercueil[0], z: niveau.cercueil[1] }) < 2.8) {
    if (J.sceaux.size === ORDRE.length) victoire();
    else message(`Il vous manque ${ORDRE.length - J.sceaux.size} sceau(x) avant de vous reposer.`);
  }
}
// Le grand portail de la cathédrale, au nord : on entre par lui dans la Grande Salle.
const PORTAIL = { x: 0, z: -49.4 };
function entrer() {
  $('voile').classList.add('noir');
  setTimeout(() => $('voile').classList.remove('noir'), 700);
  sons.jouer('grille');
  Object.assign(J, { x: 0, z: 7.4, y: 0, vy: 0, angle: Math.PI });
  yaw = 0;
  cible.set(J.x, 1.6, J.z);
  message('Vous entrez dans la Grande Salle. Le couvert est mis.', 4);
}
/** Fondu au noir, puis réapparition ailleurs. */
function passage([x, y, z]) {
  $('voile').classList.add('noir');
  setTimeout(() => $('voile').classList.remove('noir'), 600);
  sons.jouer('souffle');
  Object.assign(J, { x, y, z, vy: 0 });
  recadrer();
}
function recadrer() { yaw = J.angle + Math.PI; pitch = 0.3; cible.set(J.x, J.y + 1.6, J.z); recul = 3.5; }
function mordreChasseur() {
  const c = chasseurs.mordre(J);
  if (!c || c === true) return c;
  J.proies++;
  J.sang = Math.min(100, J.sang + 40);
  eclat(c.x, c.y + 1.5, c.z);
  SONS.morsure();
  message('Le chasseur devient la proie (+40).', 2.5);
  return true;
}
/** Nuit après nuit sans repos, le manteau se tache et se ternit. */
function user(n) {
  vampire.traverse((o) => { const m = o.isMesh && o.material; if (!m?.color || /skin|eye|visage|tete|head|hair|corps_peau/i.test(m.name + o.name)) return; m.userData.neuf ||= m.color.clone(); m.color.copy(m.userData.neuf).lerp(new THREE.Color(0x3a0a08), n * 0.2); });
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
  if (!J.actif || J.gel || J.pause) return;
  if (!J.chauve && !defi.permis('vol')) return;
  if (J.chauve) {
    if (!posable(J.x, J.z, J.alt)) {
      message('Impossible de se poser ici.', 1.5);
      return;
    }
    J.chauve = false; // on retombe sur ses pieds, sans dommage
    J.vy = 0;
  } else {
    if (J.sang < 10) { message('Trop faible pour vous transformer.', 2); return; }
    J.chauve = true;
    J.alt = Math.min(J.y + 2.2, plafond(J.x, J.z, J.y) - 0.9);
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
  faune.oublier(); chasseurs.oublier();
  if (!J.sceaux.has('gardes')) gardes.reinit();
  message('Vous tombez en torpeur… et vous réveillez près de votre cercueil. Vos sceaux sont intacts.', 5);
}
function sauver() {
  if (!J.actif || defi?.E) return; // un défi ne touche pas à la partie
  const sur = !J.chauve && J.y === appui(J.x, J.z, J.y) && !bloque(J.x, J.z, 0.45, undefined, J.y) && !(J.y < 1 && dans(J, niveau.gouffre));
  if (sur) J.sol = [J.x, J.z, J.y];
  sauvegarde.ecrire(J);
}
addEventListener('pagehide', sauver);
document.addEventListener('visibilitychange', () => { if (document.hidden) sauver(); });
function victoire() {
  J.actif = false; J.fini = true;
  sauvegarde.effacer();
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
  if (e.code === 'KeyL' || (e.code === 'Escape' && (defi?.livre.ouvert || defi?.E))) { if (defi?.livre.ouvert) defi.fermer(); else if (defi) defi.ouvrir(); return; }
  if (defi?.livre.dialogue) { if (/^(Digit|Numpad)[1-3]$/.test(e.code)) defi.livre.repondre(+e.code.slice(-1) - 1); return; }
  if (J.actif && defi?.E?.intro) { defi.passer(); return; }
  if (presentations?.actif) { presentations.passer(); return; }
  if (e.code === 'KeyK' && J.actif && !defi?.E && !J.chauve) { if (!presentations.basculer(salle)) message('Présentations des pièces coupées (K pour les revoir)', 3); return; }
  if (e.code === 'KeyH') defi?.hypnose();
  if (e.code === 'KeyV') defi?.brume();
  if (e.code === 'KeyC' && !J.chauve) defi?.bond();
  if (e.code === 'KeyE' || (e.code === 'Space' && !J.chauve)) agir();
  if (e.code === 'KeyF') transformer();
  if (e.code === 'KeyM') couperSon(!sons.muet);
  if (e.code === 'KeyX') { J.auPas = !J.auPas; message(J.auPas ? 'Au pas' : 'Allure libre', 1.5); }
  if (e.code === 'KeyN') message(basculerRelief(scene) ? 'Relief des matières' : 'Sans relief', 1.5);
  if (e.code === 'KeyB') {
    const m = ambiance3d.miroir;
    message((m.actif = !m.actif) ? 'Reflets' : 'Sans reflets', 1.5);
  }
  if (e.code === 'KeyG') {
    const e3 = ambiance3d.etalonnage;
    e3.actif = !e3.actif;
    message(e3.actif ? 'Étalonnage cinéma' : 'Image brute, sans étalonnage', 1.5);
  }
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
$('b-agir').addEventListener('pointerdown', (e) => { e.preventDefault(); touches.add('KeyE'); agir(); });
for (const fin of ['pointerup', 'pointercancel', 'pointerleave']) $('b-agir').addEventListener(fin, () => touches.delete('KeyE'));
toile.addEventListener('pointerdown', () => { if (defi?.E?.intro) defi.passer(); });
for (const [id, code] of [['b-monter', 'Space'], ['b-descendre', 'KeyC']]) {
  $(id).addEventListener('pointerdown', (e) => { e.preventDefault(); touches.add(code); });
  for (const fin of ['pointerup', 'pointercancel', 'pointerleave']) $(id).addEventListener(fin, () => touches.delete(code));
}
$('b-vol').addEventListener('pointerdown', (e) => { e.preventDefault(); transformer(); });
$('b-carte').addEventListener('click', (e) => { $('carte').classList.toggle('masque'); e.currentTarget.blur(); });
$('b-quetes').addEventListener('click', (e) => { $('quetes').hidden = !$('quetes').hidden; e.currentTarget.blur(); });
$('b-son').addEventListener('click', (e) => { couperSon(!sons.muet); e.currentTarget.blur(); });
if (sauvegarde.muet) couperSon(true);
const partieSauvee = sauvegarde.lire(ORDRE);
function commencer(reprise) {
  sons.demarrer();
  if (reprise) {
    const { sceaux, x, z, y: haut, ...reste } = reprise, y = appui(x, z, haut);
    Object.assign(J, reste);
    sceaux.forEach((id) => J.sceaux.add(id));
    J.vues = new Set(reprise.vues);
    if (!bloque(x, z, 0.45, undefined, y) && !horsLimites(x, z) && !(y < 1 && dans({ x, z }, niveau.gouffre))) Object.assign(J, { x, z, y, sol: [x, z, y] });
    yaw = J.angle + Math.PI;
    cible.set(J.x, J.y + 1.6, J.z);
    majSceaux();
  } else sauvegarde.effacer();
  J.actif = true;
  document.body.classList.add('enjeu');
  if (innerWidth < 700) $('quetes').hidden = true;
  $('ecran').hidden = true;
  document.activeElement?.blur();
  message(reprise ? `Bon retour, Comte. Sceaux retrouvés : ${J.sceaux.size}/${ORDRE.length}.`
    : 'Cinq sceaux vous attendent dans le château. Derrière votre cercueil, une porte mène à la forêt. Le Livre des Défis (L) vous attend.', 7);
  if (!reprise) presentations.entrer(salle);
}
$('jouer').addEventListener('click', () => {
  if (J.fini) location.reload();
  else commencer(partieSauvee);
});
$('nouvelle').addEventListener('click', (e) => { // deux clics, pour ne pas effacer par mégarde
  const b = e.currentTarget;
  if (b.dataset.sur) commencer(null);
  else { b.dataset.sur = 1; b.textContent = 'Effacer ma partie et recommencer ?'; }
});

// ------------------------------------------------------------------ boucle
function deplacer(dt) {
  const k = (...c) => c.some((x) => touches.has(x));
  // e.code désigne la position physique : ZQSD sur AZERTY = WASD.
  let h = (k('KeyD', 'ArrowRight') ? 1 : 0) - (k('KeyA', 'ArrowLeft') ? 1 : 0) + manette.x;
  let v = (k('KeyS', 'ArrowDown') ? 1 : 0) - (k('KeyW', 'ArrowUp') ? 1 : 0) + manette.y;
  if (J.chauve) { // altitude
    const monte = (k('Space') ? 1 : 0) - (k('KeyC') ? 1 : 0);
    const bas = surface(J.x, J.z) + 1.6;
    let alt = Math.min(45, Math.max(bas, J.alt + monte * 8 * dt));
    const dalle = appui(J.x, J.z, J.alt) + 1.1; // au-dessus d'un plancher, elle se redresse en douceur
    if (alt < dalle) alt = Math.min(dalle, J.alt + 5 * dt);
    if (!bloque(J.x, J.z, 0.45, alt) || bloque(J.x, J.z, 0.45, J.alt)) J.alt = alt;
  }
  const n = J.gel ? 0 : Math.hypot(h, v);
  J.reelle = 0;
  if (J.saut > 0) { // bond : élan droit devant, par-dessus le vide s'il y a où retomber
    J.saut -= dt;
    const pas = 11 * Math.min(dt, dt + J.saut), x = J.x + Math.sin(J.capSaut) * pas, z = J.z + Math.cos(J.capSaut) * pas, pied = J.franchit ? J.y + 0.3 : J.y;
    if (!bloque(x, z, 0.4, undefined, pied) && !horsLimites(x, z) && (J.franchit || !vide(x, z, J.y))) { J.x = x; J.z = z; }
    if (J.saut <= 0) J.franchit = false;
    J.reelle = 6;
    return 6;
  }
  if (J.derive && !J.gel) { const x = J.x + J.derive[0] * dt, z = J.z + J.derive[1] * dt; if (!bloque(x, z, 0.45, undefined, J.y)) { J.x = x; J.z = z; } }
  if (n < 0.15) { J.lance = J.vite = 0; return 0; }
  if (n > 1) { h /= n; v /= n; }
  // à pied : il part au pas, presse l'allure au bout d'une seconde, file avec Maj ; X garde la marche
  const court = k('ShiftLeft', 'ShiftRight') || n > 0.95 && manette.id !== null;
  J.lance = (J.lance || 0) + dt;
  const voulue = J.auPas || (manette.id !== null && n < 0.7) ? 1.8 : court ? 7.5 : J.lance < 0.9 ? 2.4 : 5;
  J.vite = Math.min(voulue, Math.max(J.vite || 1.4, 1.4) + dt * (court ? 12 : 5));
  const vite = J.chauve ? (J.dehors ? 13 : 8.5) : J.vite * (J.frein ?? 1), x0 = J.x, z0 = J.z;
  const dx = (h * Math.cos(yaw) + v * Math.sin(yaw)) * vite * dt;
  const dz = (-h * Math.sin(yaw) + v * Math.cos(yaw)) * vite * dt;
  const vol = J.chauve ? J.alt : undefined;
  const libre = (x, z) => !bloque(x, z, 0.45, vol, J.y) && !horsLimites(x, z) && (J.chauve || !vide(x, z, J.y));
  if (libre(J.x + dx, J.z)) J.x += dx;
  if (libre(J.x, J.z + dz)) J.z += dz;
  if (horsLimites(J.x + dx * 3, J.z + dz * 3) && tMessage <= 0) message('Au-delà, l’aube vous surprendrait. Votre domaine s’arrête ici.', 2);
  if (!J.chauve && vide(J.x + dx * 3, J.z + dz * 3, J.y) && tMessage <= 0) message('Le vide. Envolez-vous (F) pour descendre.', 2);
  if (!J.chauve && J.y < 3 && eau(J.x + dx * 4, J.z + dz * 4) && tMessage <= 0) message('Un vampire ne traverse pas l’eau à pied. Survolez le loch (F).', 3);
  J.angle = Math.atan2(dx, dz);
  J.reelle = Math.hypot(J.x - x0, J.z - z0) / dt; // contre un mur, il ne marche pas sur place
  return vite;
}

function animerPersonnage(vitesse, dt) {
  vampire.visible = !J.chauve && !(J.brume > 0);
  chauve.visible = J.chauve;
  const sol = appui(J.x, J.z, J.y);
  if (J.chauve) J.y = J.alt + Math.sin(J.temps * 9) * 0.15;
  else if (J.saut > 0 && J.franchit) { // en l'air entre deux toits
    if (J.ySaut === undefined) J.ySaut = J.y;
    J.y = Math.max(sol, J.ySaut + Math.sin(Math.PI * (1 - J.saut / J.sautTotal)) * 1.1);
    J.vy = 0;
  } else if (J.y > sol + 0.3 || J.vy) { // chute après le vol
    J.vy -= 24 * dt;
    J.y += J.vy * dt;
    if (J.y <= sol) { J.y = sol; J.vy = 0; if (sol < 1 && dans(J, niveau.gouffre)) chuter(); }
  } else {
    J.y = sol;
    if (sol < 1 && dans(J, niveau.gouffre)) chuter();
  }
  const o = J.chauve ? chauve : vampire;
  o.position.set(J.x, J.y, J.z);
  const cap = J.chauve ? J.angle + Math.PI : J.angle;
  o.rotation.y += Math.atan2(Math.sin(cap - o.rotation.y), Math.cos(cap - o.rotation.y)) * Math.min(1, dt * (J.chauve ? 14 : 10));
  if (J.chauve) {
    const b = Math.sin(J.temps * 18) * 0.75;
    partie(chauve, 'aile_g').rotation.z = -b;
    partie(chauve, 'aile_d').rotation.z = b;
    return;
  }
  if (!(J.saut > 0)) J.ySaut = undefined;
  J.morsure = Math.max(0, (J.morsure || 0) - dt);
  J.chute = J.y - sol;
}

const cible = new THREE.Vector3(0, 1.6, 15);
let tFeux = 0, dFeu = 99, recul = 4.6, envol = 1;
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
    if (plein(cible.x + sx * h * d, cible.z + sz * h * d, 0.3, y, 0.25)) { libre = Math.max(0.9, d - 0.35); break; }
  }
  recul += (libre - recul) * Math.min(1, dt * (libre < recul ? 25 : 4));
  // à bout de bras trop court, la caméra s'élève au lieu d'entrer dans le personnage
  const monte = Math.max(0, voulu - recul) * 0.42;
  camera.position.set(cible.x + sx * h * recul, cible.y + Math.sin(pitch) * recul + monte,
    cible.z + sz * h * recul);
  const { x: cx, z: cz } = camera.position, base = Math.max(solY(cx, cz), appui(cx, cz, J.y));
  camera.position.y = Math.max(Math.min(camera.position.y, plafond(cx, cz, Math.max(J.y, base) + 0.5) - 0.62), base + 0.5);
  camera.lookAt(cible.x - sx * 1.2, cible.y + 0.25 - monte * 0.3, cible.z - sz * 1.2);
  defi?.cadrer(camera, dt);
  presentations?.cadrer(camera);
  const sol = appui(J.x, J.z, J.y);
  halo.position.set(J.x, sol + (J.dehors ? 0.2 : 0.07), J.z);
  vis.maj(salle);
  for (const c of coupes) c.o.visible = c.t <= 0 && vis.vues.has(c.piece);
  for (const l of lustres) l.visible = vis.vues.has(l.userData.piece) && camera.position.distanceTo(l.position) > 2.5;
  for (const g of gardes.liste) {
    g.o.visible = !defi?.E && dist(g.o.position, J) < 40 && vis.vues.has('gardes');
    if (!g.mort || defi?.E) g.cone.visible = g.o.visible;
  }
  if (presentations?.actif) { aura.position.set(camera.position.x * 0.6 + J.x * 0.4, 0, camera.position.z * 0.6 + J.z * 0.4); aura.position.y = J.y + 2.5; aura.intensity = 4.5; }
  else { aura.position.set(J.x, J.y + 3, J.z + 0.5); aura.intensity = 6; }
  tFeux -= dt;
  if (tFeux <= 0) {
    tFeux = 0.25;
    const L = defi?.foyer || J;
    // les plus proches, sans se marcher dessus : deux feux voisins n'éclairent qu'un coin
    const tous = [...niveau.torches].sort((a, b) =>
      Math.hypot(a[0] - L.x, (a[1] - 1.6 - L.y) * 1.6, a[2] - L.z) - Math.hypot(b[0] - L.x, (b[1] - 1.6 - L.y) * 1.6, b[2] - L.z));
    const proches = [], ecart = salle === 'hall' ? 4 : 2.2;
    for (const t of tous) if (proches.length < 8 && proches.every((q) => Math.hypot(q[0] - t[0], q[1] - t[1], q[2] - t[2]) > ecart)) proches.push(t);
    feux.forEach((f, i) => f.position.set(...proches[i]));
    dFeu = Math.hypot(proches[0][0] - L.x, proches[0][1] - 1.6 - L.y, proches[0][2] - L.z);
  }
  for (const f of feux) f.userData.porte = 1;
  // en forêt, les torches des chasseurs prennent quelques-unes de ces lumières
  if (defi?.E) figurants.liste.filter((c) => c.flambeau && !c.mort && !c.eteint && Math.hypot(c.x - J.x, c.z - J.z) < 22).sort((a, c) => dist(a, J) - dist(c, J)).slice(0, 4).forEach((c, i) => { // lumière adoucie et un peu en avant : la torche ne brûle pas le visage de son porteur
    const f = feux[7 - i]; f.position.set(c.feu.x + Math.sin(c.o.rotation.y) * 0.55, c.feu.y + 0.9, c.feu.z + Math.cos(c.o.rotation.y) * 0.55); f.userData.porte = 0.35;
  });
  else if (J.dehors) chasseurs.liste.forEach((c, i) => { if (!c.mort && Math.hypot(c.x - J.x, c.z - J.z) < 60) feux[7 - i].position.copy(c.feu); });
  const air = ambiance3d.volumes.u;
  feux.forEach((f, i) => {
    f.intensity = (22 + Math.sin(J.temps * 11 + i * 2.1) * 3 + rand(-1.5, 1.5)) * f.userData.porte;
    // halo dans l'air : seulement pour les torches en vue, car il traverserait les murs
    const p = air.feux.value[i], porteur = J.dehors && !defi?.E && f.position.equals(chasseurs?.liste[7 - i]?.feu || p) && chasseurs.liste[7 - i];
    const flamme = porteur ? porteur.flamme.position : f.position, saut = p.distanceTo(flamme) > 1.5;
    if (saut) { air.forces.value[i] = 0; f.userData.vu = undefined; }
    p.copy(flamme);
    if (porteur) p.y += 0.25;
    if (f.userData.vu === undefined || (f.userData.t -= dt) <= 0) {
      f.userData.t = 0.3;
      f.userData.vu = vue(cible, { x: p.x + (cible.x - p.x) * 0.08, z: p.z + (cible.z - p.z) * 0.08 }, J.y);
    }
    const voulu = (f.userData.vu ? 0.05 : 0) * f.intensity / 22 / f.userData.porte * ambiance3d.etalonnage.u.force.value;
    air.forces.value[i] += (voulu - air.forces.value[i]) * Math.min(1, dt * 5);
  });
}

const carte = $('carte').getContext('2d');
function carteFigurants(X, Y, s) { // qui est là pendant un défi, et où il regarde
  for (const f of figurants.liste) if (!f.mort && Math.abs(f.y - J.y) < 3) {
    const x = X(f.x), y = Y(f.z), a = Math.PI / 2 - f.cap;
    if (f.cone?.visible) { carte.fillStyle = f.soupcon > 0.3 ? 'rgba(255,60,40,.4)' : 'rgba(255,190,60,.3)'; carte.beginPath(); carte.moveTo(x, y); carte.arc(x, y, f.vue * s, a - (f.demi || 0.6), a + (f.demi || 0.6)); carte.fill(); }
    carte.fillStyle = f.marque ? `#${new THREE.Color(f.marque).getHexString()}` : f.cone ? '#ffb040' : '#9a9aa8';
    carte.fillRect(x - 2, y - 2, 4, 4);
  }
}
function carteForet() { // carte centrée sur le vampire
  const s = 1.3, X = (x) => 93 + (x - J.x) * s, Y = (z) => 75 + (z - J.z) * s;
  carte.fillStyle = '#121a14';
  carte.fillRect(0, 0, 186, 150);
  carte.fillStyle = '#4a3a50';
  carte.fillRect(X(-19), Y(-57), 38 * s, 7 * s);
  carte.fillRect(X(-7), Y(-86), 14 * s, 30 * s);
  carte.fillStyle = '#a89c90';
  for (const m of niveau.murs) if (m.bloque && !m.y) {
    const [x0, z0, x1, z1] = m.rect;
    carte.fillRect(X(x0), Y(z0), Math.max(1.5, (x1 - x0) * s), Math.max(1.5, (z1 - z0) * s));
  }
  if (!defi.E) for (const a of faune.liste) if (!a.mort) {
    carte.fillStyle = a.meute?.etat === 'chasse' ? '#ff4030' : a.meute ? '#b9a6ff' : a.fuite > 0 ? '#ffd060' : '#7fe08a';
    carte.beginPath(); carte.arc(X(a.x), Y(a.z), 2.4, 0, 7); carte.fill();
  }
  if (!defi.E) for (const c of chasseurs.liste) if (!c.mort) {
    const a = Math.PI / 2 - c.cap, x = X(c.x), y = Y(c.z), chasse = c.etat === 'poursuite';
    carte.fillStyle = chasse ? 'rgba(255,60,40,.4)' : 'rgba(255,190,60,.35)';
    carte.beginPath(); carte.moveTo(x, y); carte.arc(x, y, VUE * s, a - DEMI, a + DEMI); carte.fill();
    carte.fillStyle = chasse ? '#ff4030' : '#ffb040';
    carte.fillRect(x - 2.5, y - 2.5, 5, 5);
  }
  carte.fillStyle = '#8a7a6a';
  for (const l of lieux.sites) for (const o of l.rects) if (o.h > 2.6 && !o.b) carte.fillRect(X(o.r[0]), Y(o.r[1]), Math.max(1.2, (o.r[2] - o.r[0]) * s), Math.max(1.2, (o.r[3] - o.r[1]) * s));
  carteFigurants(X, Y, s);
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
  const haut = J.y > 3.4, niv = haut ? 6 : 1;
  for (const [id, sa] of Object.entries(SALLES)) {
    if (niv < sa.y[0] || niv > sa.y[1]) continue;
    const [x0, z0, x1, z1] = sa.r;
    carte.fillStyle = J.sceaux.has(id) ? '#5a4a18' : id === salle ? '#4a2030' : '#1c1a28';
    carte.fillRect(X(x0), Y(z0), (x1 - x0) * s, (z1 - z0) * s);
  }
  carte.fillStyle = '#a89c90';
  for (const m of niveau.murs) if (m.bloque && m.y > 0 === haut) {
    const [x0, z0, x1, z1] = m.rect;
    carte.fillRect(X(x0), Y(z0), Math.max(1, (x1 - x0) * s), Math.max(1, (z1 - z0) * s));
  }
  carte.fillStyle = 'rgba(200,170,120,.55)'; // les marches des deux escaliers
  for (const [x0, z0, x1, z1] of niveau.escaliers) for (let z = z0; z < z1; z += 1.1) carte.fillRect(X(x0), Y(z), (x1 - x0) * s, 1.4);
  carte.fillStyle = haut ? 'rgba(120,60,50,.45)' : 'rgba(120,60,50,.9)'; // la table du banquet, vue du balcon
  carte.fillRect(X(-0.9), Y(-3.1), 1.8 * s, 8.2 * s);
  carte.fillStyle = '#c9b48a';
  carte.fillText(haut ? 'Étage' : 'Rez-de-chaussée', 6, 144);
  carte.fillStyle = '#ff2a3c';
  carte.beginPath();
  carte.arc(X(J.x), Y(J.z), 3.5, 0, 7);
  carte.fill();
  carteFigurants(X, Y, s);
  if (!defi.E) for (const g of gardes.liste) if (!g.mort && !haut) {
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
  if (++palier === 1) ambiance3d.sansLissage();
  if (palier < 3) rendu.setPixelRatio(Math.min(rendu.getPixelRatio(), [0, 1, 0.7][palier]));
  else { ambiance3d.sansOmbres(); ambiance3d.sansReflets(); }
  redim();
}

let dernier = performance.now(), tSauve = 5;
/** Rappelle l'épreuve d'une pièce dont le sceau n'est pas encore pris. */
function annoncer(s) {
  const d = ORDRE.find((id) => DEFIS[id].salle === s);
  if (d && !J.sceaux.has(d)) message(`${DEFIS[d].nom} — ${DEFIS[d].texte}`, 5);
}
function simuler(dt) {
  if (presentations?.actif) { // la nuit retient son souffle : seuls le Comte et le décor bougent
    J.temps += dt;
    presentations.maj(dt);
    animerPersonnage(0, dt);
    decors.maj(dt);
    sons.maj(dt, J, { vitesse: J.reelle, pas: comte.demarche.pas, yaw, feu: dFeu, poursuite: false });
    return;
  }
  if (J.actif && !J.pause) {
    J.temps += dt;
    const vitesse = deplacer(dt);
    const s = pieceDe(J.x, J.y, J.z) || (J.y > 6.2 ? 'ciel' : 'foret'), plein_air = s in DEHORS || s === 'terrasse';
    if (s !== salle) {
      salle = s;
      if (J.dehors !== plein_air && !J.chauve) sons.jouer('grille');
      J.dehors = plein_air;
      majSceaux();
      $('lieu').textContent = (SALLES[s] || DEHORS[s]).nom;
      if (!defi.E && s === 'foret' && !J.foretVue) { J.foretVue = true; message(DEHORS.foret.texte, 7); }
      // le défi parle déjà ; en vol ou poursuivi, pas de cinéma
      if (!defi.E && (J.chauve || J.peril || J.saut > 0 || J.chute > 0.3 || !presentations.entrer(s))) annoncer(s);
    }
    if (!defi.E) for (const d of defis) d.maj(dt);
    defi.maj(dt, vitesse);
    decors.maj(dt);
    for (const c of coupes) {
      c.t -= dt;
      c.o.rotation.y += dt;
    }
    if (J.chauve) {
      J.sang -= (J.dehors ? 1.5 : 4.5) * dt;
      if (J.sang < 1 && posable(J.x, J.z, J.alt)) transformer();
    } else if (J.sang < 35 && !defi.E) J.sang += dt; // lente régénération quand on est faible
    if (J.sang <= 0 && !defi.mort()) torpeur();
    animerPersonnage(vitesse, dt);
    if (!defi.E) { faune.maj(dt, J, vitesse); chasseurs.maj(dt, J, vitesse); }
    const traque = !defi.E && chasseurs.poursuite, meute = !defi.E && faune.chasse;
    J.peril = traque || meute;
    sons.maj(dt, J, { vitesse, pas: comte.demarche.pas, yaw, feu: Math.min(dFeu, ...(J.dehors ? chasseurs.liste.map((c) => (c.mort ? 99 : dist(c, J) + 1)) : [])), poursuite: traque || meute });
    tSauve -= dt;
    if (tSauve <= 0) { tSauve = 5; sauver(); }
    document.body.classList.toggle('envol', J.chauve);
    tMessage -= dt;
    if (tMessage <= 0) $('message').classList.remove('visible');
    $('jauge').style.width = `${Math.max(0, J.sang)}%`;
    $('pv').textContent = Math.max(0, Math.round(J.sang));
    $('compte').textContent = `${J.sceaux.size}/${ORDRE.length}`;
    $('info').textContent = defi.E ? '' : defis.map((d) => d.info()).find(Boolean) || 
      (J.dehors ? (traque ? 'Un chasseur vous traque !' : meute ? 'La meute vous encercle !' : `Proies mordues : ${J.proies}`) : '');
    dessinerCarte();
  }
  for (let i = effets.length - 1; i >= 0; i--) {
    const p = effets[i];
    p.userData.vie -= dt;
    p.userData.v.y -= 9 * dt;
    p.position.addScaledVector(p.userData.v, dt);
    if (p.userData.vie <= 0) { scene.remove(p); effets.splice(i, 1); }
  }
}
function boucle(maintenant) {
  const reel = Math.min(0.05, (maintenant - dernier) / 1000), dt = J.pause ? 0 : reel * (defi?.ralenti ?? 1);
  dernier = maintenant;
  simuler(dt);
  defi?.horloge(reel);
  placerCamera(dt);
  halo.visible = J.actif && !J.chauve;
  if (foret) foret.maj(dt, J.actif || J.fini, camera.position, J.dehors);
  adapter(maintenant);
  comte?.animer(dt);
  figurants?.maj(dt, camera);
  lieux?.maj(camera, J.dehors && J.actif);
  animerFlammes(dt);
  ambiance3d.rendre(dt, J, salle);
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
  vis.decor(chateau.scene);
  creerToitures(scene, chateau.scene, vis, texturer);
  chateau.scene.traverse((o) => { if (/^z_dalles/.test(o.parent?.name || o.name) || /^z_dalles/.test(o.name)) o.castShadow = true; }); // les toits arrêtent la lune
  const feuxFixes = {};
  for (const f of niveau.flammes) (feuxFixes[pieceDe(f[0], f[1], f[2]) || 'terrasse'] ||= []).push(f);
  for (const [piece, l] of Object.entries(feuxFixes)) { const f = creerFlammes(l); scene.add(f); vis.ajouter(piece, f); }
  chateau.scene.updateMatrixWorld(true);
  for (const o of persos.scene.children) modeles[o.name] = o;
  persos.scene.traverse((o) => { if (o.isMesh) o.castShadow = true; });
  relieferParNom(persos.scene);
  relieferPerso(modelesReels.comte.scene);
  relieferPerso(modelesReels.chasseur.scene);
  const poses = poserObjets(scene, modelesReels, niveau.objets, pieceDe, vis);
  lustres.push(...poses.lustres);
  ambiance3d.autresPieces = () => vis.ailleurs;
  const persosCrees = [];
  const nouveau = (gltf) => { const p = creerPerso(gltf); persosCrees.push(p); scene.add(p.o); return p; };
  // le Comte : démarche calculée, cape simulée, mèches et agrafes construites par le code
  const habiller = (p) => { p.demarche = creerDemarche(p); p.cape = creerCape(scene, p); p.meches = creerMeches(p); return p; };
  const vivre = (p, dt, etat, sol, dehors) => { p.demarche.maj(dt, etat); p.meches.maj(dt, dehors); p.cape.maj(dt, sol, dehors); };
  comte = {
    animer(dt) {
      for (const p of persosCrees) if (!p.demarche) p.mixer.update(dt);
      if (!J.actif && !J.fini) { comte.perso.cape.tissu.visible = false; return vivre(heros, dt, { vitesse: 0 }, 0, 0.6); }
      heros.cape.tissu.visible = false;
      vivre(comte.perso, dt, { vitesse: J.actif ? J.reelle || 0 : 0, capVoulu: J.angle, morsure: J.morsure > 0.12 ? 1 : 0, chute: J.chute || 0 }, J.y - Math.max(0, J.chute || 0), J.dehors ? 1 : 0);
    },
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
  comte.demarche = comte.perso.demarche;
  vampire = comte.perso.o;
  chauve = cloner('chauve_souris');
  chauve.scale.setScalar(1.3);
  const heros = habiller(nouveau(modelesReels.comte));
  ambiance3d.installer(cath, chateau.scene, heros.o);
  decors = creerDecors(scene, vis, niveau);
  const image = new Image();
  image.onload = () => { $('portrait').getContext('2d').drawImage(image, 0, 0, 256, 256); decors.peindre(image); };
  image.src = portrait;
  foret = creerForet(scene, modelesReels, niveau.gouffre, matchMedia('(pointer: coarse)').matches, ambiance3d);
  faune = creerFaune(scene, modelesReels, (x, z) => bloque(x, z, 0.6) || horsLimites(x, z) ||
    (x > -34 && x < 34 && z > -31 && z < 25) || (x > 44 && x < 96 && z > 32 && z < 76) || (x < -58 && x > -90 && z > 48 && z < 78), matchMedia('(pointer: coarse)').matches,
  { sons, blesser, message, sorties: [[0, 21], [-30, 0]] });
  chasseurs = creerChasseurs(scene, modelesReels.chasseur, modelesReels.comte.animations, {
    interdit: (x, z) => bloque(x, z, 0.4) || horsLimites(x, z) || (x > -33 && x < 33 && z > -30 && z < 10) || (x > -22 && x < 22 && z < 24 && z > 5),
    vue: (a, b) => { // les arbres cachent aussi le Comte
      const d = dist(a, b), n = Math.ceil(d / 0.5);
      for (let i = 2; i < n - 1; i++) if (bloque(a.x + (b.x - a.x) * i / n, a.z + (b.z - a.z) * i / n, 0.02)) return false;
      return true;
    },
    bloque, sons, blesser, message,
  });
  figurants = creerFigurants(scene, chasseurs.modele, { dame: modelesReels.dame, noble: modelesReels.noble, corvin: modelesReels.corvin });
  lieux = creerLieux(scene, niveau);
  defi = creerDefis({
    scene, camera, J, figurants, sons, SONS, message, eclat, vue, touches, chasseurs, faune, blesser, transformer, sauver, recadrer, passage, solY, pieceDe, niveau, rat: () => comte.rat(),
    absents(oui) { faune.calme = chasseurs.calme = chasseurs.absent = oui; faune.oublier(); chasseurs.oublier(); faune.groupe.visible = chasseurs.groupe.visible = !oui; chapelle.rayons.forEach((r) => { r.g.visible = false; }); chapelle.relique.visible = false; ambiance3d.etalonnage.lieu = null; if (oui) cave.vider(); else { biblio.manche = 0; } user(J.usure || 0); },
  });
  presentations = creerPresentations({
    J, carton: (...a) => defi.livre.carton(...a),
    avant: () => { touches.clear(); recadrer(); },
    apres: (piece) => { touches.clear(); recadrer(); annoncer(piece); },
  });
  ambiance3d.caches.sol.push(foret.groupe, faune.groupe, chasseurs.groupe);
  biblio.init();
  gardes.init();
  chapelle.init();
  cour.init();
  poserCoupes();
  majSceaux();
  animerPersonnage(0, 1);
  $('jouer').disabled = false;
  if (partieSauvee) {
    $('jouer').textContent = `Continuer (${partieSauvee.sceaux.length}/${ORDRE.length} sceaux, ${Math.floor(partieSauvee.temps / 60)} min)`;
    $('nouvelle').hidden = false;
  } else $('jouer').textContent = 'Entrer dans le château';
  // accès pour les tests automatiques
  window.__jeu = { THREE, presentations, SALLE: (n) => { const [a, b, c, d] = SALLES[n].r; return { x: (a + c) / 2 + (n === "cour" ? 0 : 0.4), z: n === "cour" ? d - 1.5 : (b + d) / 2 + 1, y: SALLES[n].y[0] > 4 ? ETAGE : 0 }; }, get defi() { return defi; }, get yaw() { return yaw; }, figurants, lieux, animer: comte.animer, scene, camera, rendu, ambiance3d, J, agir, transformer, gardes, cave, biblio, cour, niveau, bloque, appui, plafond, plein, vide, posable, pieceDe, vis, SALLES, lieu: () => salle, faune, chasseurs, sons, sauver, blesser, solY, avancer: (t) => { for (let i = 0; i < t * 30; i++) { simuler(1 / 30); defi.horloge(1 / 30); figurants.maj(1 / 30, camera); } }, tourner: (a, p) => { yaw = a; pitch = p ?? pitch; }, touches };
  requestAnimationFrame(boucle);
  // le pelage se prépare pendant que l'écran titre est affiché
  setTimeout(() => { for (const g of [faune.groupe, chasseurs.groupe]) rendu.compileAsync(g, camera, scene).catch(() => {}); }, 400);
}
demarrer().catch((e) => {
  console.error(e);
  $('texte-ecran').textContent = `Chargement impossible : ${e.message}`;
});
