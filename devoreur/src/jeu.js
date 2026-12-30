import * as THREE from 'three';
import { fabriquer, gloup } from './modeles.js';
import { NIVEAUX, PALIERS, RAYON_FINAL, formaterTaille } from './niveaux.js';

const DEMI = 75; // demi-largeur du terrain
const $ = (id) => document.getElementById(id);

const rendu = new THREE.WebGLRenderer({ antialias: true });
rendu.setPixelRatio(Math.min(devicePixelRatio, 2));
document.body.prepend(rendu.domElement);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(50, 1, 0.5, 2000);
scene.add(new THREE.HemisphereLight(0xdfe6ff, 0x3a2a4a, 1.7));
const soleil = new THREE.DirectionalLight(0xfff1d6, 1.6);
soleil.position.set(30, 60, 20);
scene.add(soleil);

function redimensionner() {
  rendu.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
}
addEventListener('resize', redimensionner);
redimensionner();

const heros = gloup();
scene.add(heros);

const etat = { mode: 'titre', niveau: 0, rayon: 1, x: 0, z: 0, avales: 0, objets: [], invincible: 0, temps: 0 };
let decor = null;

// ---------- son ----------
let audio = null;
function son(freq, duree = 0.12, type = 'square') {
  if (!audio) return;
  const o = audio.createOscillator(), g = audio.createGain(), t = audio.currentTime;
  o.type = type;
  o.frequency.setValueAtTime(freq, t);
  o.frequency.exponentialRampToValueAtTime(freq * 2, t + duree);
  g.gain.setValueAtTime(0.06, t);
  g.gain.exponentialRampToValueAtTime(0.001, t + duree);
  o.connect(g).connect(audio.destination);
  o.start(t);
  o.stop(t + duree);
}

let finMessage = 0;
function message(texte, duree = 2.5) {
  $('msg').textContent = texte;
  $('msg').style.opacity = 1;
  finMessage = etat.temps + duree;
}

// ---------- construction d'un niveau ----------
function placeLibre(r, loin) {
  let x = 0, z = 0;
  for (let essai = 0; essai < 60; essai++) {
    x = (Math.random() * 2 - 1) * (DEMI - r);
    z = (Math.random() * 2 - 1) * (DEMI - r);
    const assezLoin = Math.hypot(x - etat.x, z - etat.z) > loin + r;
    const libre = etat.objets.every((o) => !o.vivant || Math.hypot(x - o.x, z - o.z) > (o.r + r) * 0.9);
    if (assezLoin && libre) break;
  }
  return { x, z };
}

function ajouter(nom, r, palier, extra = {}, position) {
  const mesh = fabriquer(nom);
  const { x, z } = position ?? placeLibre(r, 8);
  mesh.scale.setScalar(r);
  mesh.position.set(x, 0, z);
  mesh.rotation.y = Math.random() * Math.PI * 2;
  decor.add(mesh);
  const o = { nom, r, palier, x, z, mesh, vivant: true, retour: 0, cap: Math.random() * 6.28, ...extra };
  etat.objets.push(o);
  return o;
}

function fondEtoile() {
  const pts = [];
  for (let i = 0; i < 900; i++) pts.push((Math.random() - 0.5) * 500, -20 - Math.random() * 80, (Math.random() - 0.5) * 500);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
  return new THREE.Points(g, new THREE.PointsMaterial({ color: 0xffffff, size: 0.9 }));
}

function charger(i) {
  if (decor) {
    scene.remove(decor);
    decor.traverse((n) => { if (n.userData.jetable) { n.geometry.dispose(); n.material.dispose(); } });
  }
  decor = new THREE.Group();
  scene.add(decor);
  const niv = NIVEAUX[i];
  Object.assign(etat, { niveau: i, rayon: 1, x: 0, z: 0, objets: [], invincible: 0 });
  scene.background = new THREE.Color(niv.ciel);
  scene.fog = new THREE.Fog(niv.ciel, 120, 420);
  const jetable = (m) => { m.userData.jetable = true; decor.add(m); return m; };
  if (niv.sol === null) {
    jetable(fondEtoile());
  } else {
    const sol = jetable(new THREE.Mesh(new THREE.PlaneGeometry(DEMI * 2, DEMI * 2), new THREE.MeshLambertMaterial({ color: niv.sol })));
    sol.rotation.x = -Math.PI / 2;
    const grille = jetable(new THREE.GridHelper(DEMI * 2, 30, 0x000000, 0x000000));
    grille.material.opacity = 0.18;
    grille.material.transparent = true;
    grille.position.y = 0.02;
  }
  if (niv.murs) {
    for (const [x, z, l, p] of [[0, -DEMI, DEMI * 2, 2], [0, DEMI, DEMI * 2, 2], [-DEMI, 0, 2, DEMI * 2], [DEMI, 0, 2, DEMI * 2]]) {
      const mur = jetable(new THREE.Mesh(new THREE.BoxGeometry(l, 5, p), new THREE.MeshLambertMaterial({ color: 0x4d4560 })));
      mur.position.set(x, 2.5, z);
    }
  }
  // Le mets final d'abord (au fond), puis du plus gros au plus petit.
  ajouter(niv.final[0], RAYON_FINAL, 4, {}, { x: 0, z: -DEMI + RAYON_FINAL + 3 });
  for (let p = PALIERS.length - 1; p >= 0; p--) {
    const { r, n } = PALIERS[p];
    for (let k = 0; k < n; k++) {
      const nom = niv.paliers[p][k % niv.paliers[p].length];
      ajouter(nom, r, p, { mobile: nom === 'vampire' || nom === 'voiture' });
    }
  }
  for (let k = 0; k < 3; k++) {
    ajouter(niv.ennemi, 2.2 + k * 1.6, -1, { ennemi: true }, placeLibre(5, 30));
  }
  $('niveau').textContent = `Niveau ${i + 1}/${NIVEAUX.length}`;
  $('lieu').textContent = niv.nom;
  message(`${niv.nom} : grossis jusqu'à avaler ${niv.final[1]} !`, 3.5);
}

// ---------- entrées ----------
const touches = new Set();
addEventListener('keydown', (e) => { touches.add(e.code); if (e.code.startsWith('Arrow')) e.preventDefault(); });
addEventListener('keyup', (e) => touches.delete(e.code));
addEventListener('blur', () => touches.clear());
let glisse = null;
rendu.domElement.addEventListener('pointerdown', (e) => {
  glisse = { x0: e.clientX, y0: e.clientY, dx: 0, dz: 0 };
  Object.assign($('manche').style, { display: 'block', left: `${e.clientX}px`, top: `${e.clientY}px` });
});
addEventListener('pointermove', (e) => {
  if (!glisse) return;
  let dx = (e.clientX - glisse.x0) / 45, dz = (e.clientY - glisse.y0) / 45;
  const l = Math.hypot(dx, dz);
  if (l > 1) { dx /= l; dz /= l; }
  Object.assign(glisse, { dx, dz });
  $('manche').firstElementChild.style.transform = `translate(${dx * 35}px,${dz * 35}px)`;
});
const lacher = () => { glisse = null; $('manche').style.display = 'none'; $('manche').firstElementChild.style.transform = ''; };
addEventListener('pointerup', lacher);
addEventListener('pointercancel', lacher);

function direction() {
  const a = (...c) => c.some((k) => touches.has(k));
  // e.code désigne la position physique : KeyW/KeyA = Z/Q sur un clavier AZERTY.
  let x = (a('ArrowRight', 'KeyD') ? 1 : 0) - (a('ArrowLeft', 'KeyA') ? 1 : 0);
  let z = (a('ArrowDown', 'KeyS') ? 1 : 0) - (a('ArrowUp', 'KeyW') ? 1 : 0);
  if (glisse) { x += glisse.dx; z += glisse.dz; }
  const l = Math.hypot(x, z);
  return l > 1 ? [x / l, z / l] : [x, z];
}

// ---------- règles ----------
const mangeable = (o) => o.r <= etat.rayon * 0.95;

function avancer(dt, dir = direction()) {
  etat.temps += dt;
  if (etat.temps > finMessage) $('msg').style.opacity = 0;
  if (etat.mode !== 'jeu') return;
  etat.invincible = Math.max(0, etat.invincible - dt);
  const vitesse = 9 + etat.rayon * 1.25;
  etat.x = THREE.MathUtils.clamp(etat.x + dir[0] * vitesse * dt, -DEMI + 1, DEMI - 1);
  etat.z = THREE.MathUtils.clamp(etat.z + dir[1] * vitesse * dt, -DEMI + 1, DEMI - 1);
  if (dir[0] || dir[1]) heros.rotation.y = Math.atan2(dir[0], dir[1]);

  for (const o of etat.objets) {
    if (!o.vivant) {
      if (o.retour && etat.temps > o.retour) {
        Object.assign(o, placeLibre(o.r, etat.rayon * 2 + 10), { vivant: true, retour: 0 });
        o.mesh.visible = true;
        o.mesh.position.set(o.x, 0, o.z);
      }
      continue;
    }
    const dx = o.x - etat.x, dz = o.z - etat.z, d = Math.hypot(dx, dz);
    if (o.mobile || o.ennemi) {
      const proche = d < 14 + etat.rayon;
      // Les petits fuient ; les ennemis plus gros que Gloup le poursuivent.
      if (proche) o.cap = o.ennemi && !mangeable(o) ? Math.atan2(-dx, -dz) : Math.atan2(dx, dz);
      else o.cap += (Math.random() - 0.5) * dt * 3;
      const v = o.ennemi ? 6 : 4;
      o.x = THREE.MathUtils.clamp(o.x + Math.sin(o.cap) * v * dt, -DEMI + o.r, DEMI - o.r);
      o.z = THREE.MathUtils.clamp(o.z + Math.cos(o.cap) * v * dt, -DEMI + o.r, DEMI - o.r);
      o.mesh.position.set(o.x, 0, o.z);
      o.mesh.rotation.y = o.cap;
    }
    if (d > etat.rayon + o.r * 0.55) continue;
    if (mangeable(o)) avaler(o);
    else if (o.ennemi) mordu(dx, dz);
    else {
      // Trop gros : on bute dessus.
      const recul = etat.rayon + o.r * 0.55 - d, n = d || 1;
      etat.x -= (dx / n) * recul;
      etat.z -= (dz / n) * recul;
    }
    if (etat.mode !== 'jeu') break;
  }
}

function avaler(o) {
  o.vivant = false;
  o.mesh.visible = false;
  etat.avales++;
  // La surface de Gloup augmente avec celle de l'objet avalé.
  etat.rayon = Math.sqrt(etat.rayon ** 2 + o.r ** 2 * 0.8);
  son(Math.max(90, 500 - o.r * 40));
  if (o.palier === 4) return victoire();
  if (!o.ennemi) o.retour = etat.temps + 25;
}

function mordu(dx, dz) {
  if (etat.invincible > 0) return;
  etat.invincible = 2.5;
  etat.rayon = Math.max(1, etat.rayon * 0.85);
  etat.x = THREE.MathUtils.clamp(etat.x - Math.sign(dx) * 5, -DEMI + 1, DEMI - 1);
  etat.z = THREE.MathUtils.clamp(etat.z - Math.sign(dz) * 5, -DEMI + 1, DEMI - 1);
  son(120, 0.3, 'sawtooth');
  message('Aïe ! Un seigneur vampire t\'a mordu, tu rétrécis.', 1.8);
}

function victoire() {
  const niv = NIVEAUX[etat.niveau];
  const fin = etat.niveau === NIVEAUX.length - 1;
  etat.mode = fin ? 'fin' : 'palier';
  touches.clear();
  lacher();
  [523, 659, 784].forEach((f, i) => setTimeout(() => son(f, 0.25, 'triangle'), i * 120));
  $('titre').textContent = fin ? "Tu as avalé l'univers !" : 'Miam !';
  $('texte').textContent = fin
    ? `${etat.avales} choses avalées, des vampires jusqu'aux galaxies. Burp.`
    : `Tu viens d'avaler ${niv.final[1]}. Prochaine étape : ${NIVEAUX[etat.niveau + 1].nom}.`;
  $('jouer').textContent = fin ? 'Rejouer' : 'Continuer';
  $('ecran').hidden = false;
}

function jouer() {
  if (!audio && window.AudioContext) audio = new AudioContext();
  if (etat.mode === 'palier') charger(etat.niveau + 1);
  else { etat.avales = 0; charger(0); }
  etat.mode = 'jeu';
  $('ecran').hidden = true;
  $('jouer').blur();
}
$('jouer').addEventListener('click', jouer);

// ---------- affichage ----------
const vue = new THREE.Vector3();
let zoom = 1;
function dessiner(dt) {
  zoom += (etat.rayon - zoom) * Math.min(1, dt * 3);
  const recul = (camera.aspect < 1 ? 1.45 : 1) * (18 + zoom * 4.2);
  camera.position.lerp(vue.set(etat.x, recul, etat.z + recul * 0.72), Math.min(1, dt * 6));
  camera.lookAt(etat.x, zoom * 0.6, etat.z);
  heros.position.set(etat.x, Math.abs(Math.sin(etat.temps * 7)) * etat.rayon * 0.12, etat.z);
  heros.scale.setScalar(etat.rayon);
  heros.visible = etat.invincible <= 0 || Math.floor(etat.temps * 10) % 2 === 0;
  heros.userData.bouche.scale.y = 0.55 + Math.abs(Math.sin(etat.temps * 9)) * 0.7;

  const niv = NIVEAUX[etat.niveau];
  const besoin = RAYON_FINAL / 0.95;
  $('taille').textContent = formaterTaille(etat.rayon * 2 * niv.metres);
  $('score').textContent = `${etat.avales} avalés`;
  $('jauge').style.width = `${Math.min(100, ((etat.rayon - 1) / (besoin - 1)) * 100)}%`;
  $('cible').textContent = etat.rayon >= besoin ? `Avale ${niv.final[1]} !` : `Objectif : ${niv.final[1]}`;
  rendu.render(scene, camera);
}

// Reprend au bon niveau si la page est rechargée par une mise à jour.
function demarrer(memoire) {
  const n = Math.min(NIVEAUX.length - 1, memoire?.niveau | 0);
  charger(n);
  if (!n) return;
  etat.avales = memoire.avales | 0;
  etat.mode = 'jeu';
  $('ecran').hidden = true;
}
window.claude?.hot?.snapshot?.(() => (etat.mode === 'titre' ? {} : { niveau: etat.niveau, avales: etat.avales }));
if (window.claude?.hot?.ready) window.claude.hot.ready(demarrer);
else demarrer(window.claude?.hot?.data);
let avant = performance.now();
rendu.setAnimationLoop((t) => {
  const dt = Math.min(0.05, Math.max(0, (t - avant) / 1000));
  avant = t;
  if (!window.__jeu.manuel) avancer(dt);
  dessiner(dt);
});

// Accès pour les tests automatiques.
window.__jeu = { etat, avancer, charger, mangeable, manuel: false };
