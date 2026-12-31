import * as THREE from 'three';
import { fabriquer, gloup } from './modeles.js';
import { NIVEAUX, PALIERS, RAYON_FINAL, formaterTaille } from './niveaux.js';
import { creerCinema } from './cinema.js';
import { habiller, halosprite, creerEclats } from './decor.js';

const DEMI = 75; // demi-largeur du terrain
const $ = (id) => document.getElementById(id);

const rendu = new THREE.WebGLRenderer({ antialias: true });
document.body.prepend(rendu.domElement);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(50, 1, 0.5, 2000);
const cinema = creerCinema(rendu, scene, camera);
rendu.shadowMap.enabled = true;
rendu.shadowMap.type = THREE.PCFSoftShadowMap;
const ambiance = new THREE.HemisphereLight(0xdfe6ff, 0x3a2a4a, 1.7);
const soleil = new THREE.DirectionalLight(0xfff1d6, 1.6);
soleil.castShadow = true;
soleil.shadow.mapSize.set(1024, 1024);
soleil.shadow.bias = -0.002;
soleil.shadow.camera.far = 400;
scene.add(ambiance, soleil, soleil.target);
const eclats = creerEclats(scene);

// Qualité : 2 = tout, 1 = sans reflets, 0 = image simple.
let qualite = matchMedia('(pointer: coarse)').matches ? 1 : 2;
let qualiteChoisie = false;
function redimensionner() {
  const ratio = Math.min(devicePixelRatio, qualite === 2 ? 1.75 : 1.25);
  rendu.setPixelRatio(ratio);
  rendu.setSize(innerWidth, innerHeight, false);
  cinema.taille(innerWidth, innerHeight, ratio);
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
}
function appliquerQualite(q) {
  qualite = q;
  cinema.qualite(q > 0);
  habillage?.reflets(q === 2);
  redimensionner();
  $('qualite').textContent = `Image : ${['simple', 'belle', 'cinéma'][q]}`;
}
addEventListener('resize', redimensionner);

const heros = gloup();
heros.traverse((n) => { if (n.isMesh) n.castShadow = !n.material.isMeshBasicMaterial; });
scene.add(heros);

// Bouloche : suit Gloup et repousse ceux qui veulent le mordre.
const bouloche = fabriquer('bouloche');
scene.add(bouloche);
function defendre(dt) {
  const ami = etat.ami, R = etat.rayon, r = R * 0.75;
  const fatigue = etat.temps < ami.repos;
  // La menace la plus proche de Gloup, si elle entre dans la zone de garde.
  let menace = null, mieux = 10 + R * 3;
  for (const o of etat.objets) {
    if (fatigue || !o.vivant || !o.ennemi || mangeable(o) || etat.temps < o.pause) continue;
    const d = Math.hypot(o.x - etat.x, o.z - etat.z) - o.r;
    if (d < mieux) { menace = o; mieux = d; }
  }
  const cible = menace ?? { x: etat.x - (R + r) * 1.05, z: etat.z + R * 0.6 };
  const dx = cible.x - ami.x, dz = cible.z - ami.z, d = Math.hypot(dx, dz);
  const pas = Math.min(d, (9 + R * 1.25) * (menace ? 1.3 : 1.1) * dt);
  if (d > 0.01) { ami.x += (dx / d) * pas; ami.z += (dz / d) * pas; }
  ami.cap = menace || d > 1 ? Math.atan2(dx, dz) : 0;
  if (menace && d < r + menace.r * 0.8) {
    // Coup de tête : l'ennemi est projeté au loin et reste sonné.
    const vx = menace.x - etat.x, vz = menace.z - etat.z, n = Math.hypot(vx, vz) || 1;
    menace.x = THREE.MathUtils.clamp(menace.x + (vx / n) * (10 + R), -DEMI + 1, DEMI - 1);
    menace.z = THREE.MathUtils.clamp(menace.z + (vz / n) * (10 + R), -DEMI + 1, DEMI - 1);
    menace.mesh.position.set(menace.x, 0, menace.z);
    menace.pause = etat.temps + 3;
    ami.repos = etat.temps + 8;
    secousse = 0.8;
    eclats.lancer(ami.x, ami.z, r, [0x3fa3b2, 0xffffff, 0xd9483b]);
    son(220, 0.2, 'triangle');
    message(`Bouloche repousse ${menace.traqueur ? 'le diablotin' : 'un seigneur vampire'} !`, 1.8);
  }
}

// Anneaux verts sous tout ce que Gloup peut avaler.
const anneaux = new THREE.InstancedMesh(
  new THREE.RingGeometry(0.86, 1.08, 28).rotateX(-Math.PI / 2),
  new THREE.MeshBasicMaterial({ color: 0x6dffb0, transparent: true, opacity: 0.6, depthWrite: false }), 200);
anneaux.frustumCulled = false;
scene.add(anneaux);
const pose = new THREE.Object3D();
function marquer() {
  let n = 0;
  for (const o of etat.objets) {
    if (!o.vivant || !mangeable(o) || n >= 200) continue;
    pose.position.set(o.x, 0.12, o.z);
    pose.scale.setScalar(o.r * (1 + Math.sin(etat.temps * 4) * 0.06));
    pose.updateMatrix();
    anneaux.setMatrixAt(n++, pose.matrix);
  }
  anneaux.count = n;
  anneaux.instanceMatrix.needsUpdate = true;
}

let zoom = 1;
let secousse = 0;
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
  // Halo autour de ce qui brille.
  const eclat = { etoile: 0xffc870, galaxie: 0x9fb8ff, nebuleuse: 0xb05cff, univers: 0x6affff, amas: 0x8a9cff, lampadaire: 0xffd070, chandelle: 0xffa030 }[nom];
  if (eclat) {
    const h = halosprite(eclat, 3, 0.5);
    h.position.y = nom === 'lampadaire' ? 1.9 : nom === 'chandelle' ? 1.6 : 1;
    mesh.add(h);
  }
  decor.add(mesh);
  const o = { nom, r, palier, x, z, mesh, vivant: true, retour: 0, cap: Math.random() * 6.28, ...extra };
  etat.objets.push(o);
  return o;
}

let habillage = null;
function charger(i) {
  if (decor) {
    scene.remove(decor, habillage.groupe);
    decor.traverse((n) => {
      if (n.isMesh) n.geometry.dispose();
      if (n.isSprite) n.material.dispose();
    });
    habillage.liberer();
  }
  decor = new THREE.Group();
  habillage = habiller(i, DEMI);
  scene.add(decor, habillage.groupe);
  const niv = NIVEAUX[i];
  Object.assign(etat, { niveau: i, rayon: 1, x: 0, z: 0, objets: [], invincible: 0 });
  zoom = 1;
  etat.ami = { x: -4, z: 2, cap: 0, repos: 0 };
  scene.background = habillage.fond;
  scene.fog = habillage.brume === null ? null : new THREE.Fog(habillage.brume, 100, 400);
  const l = habillage.lumiere;
  ambiance.color.set(l.ciel);
  ambiance.groundColor.set(l.sol);
  ambiance.intensity = l.amb;
  soleil.color.set(l.sun);
  soleil.intensity = l.fort;
  cinema.regler(i);
  habillage.reflets(qualite === 2);
  secousse = 0;
  // Fondu d'ouverture
  $('fondu').style.transition = 'none';
  $('fondu').style.opacity = 1;
  requestAnimationFrame(() => requestAnimationFrame(() => { $('fondu').style.transition = 'opacity 1.1s'; $('fondu').style.opacity = 0; }));
  // Le mets final d'abord (au fond), puis du plus gros au plus petit.
  ajouter(niv.final[0], RAYON_FINAL, 4, {}, { x: 0, z: -DEMI + RAYON_FINAL + 3 });
  for (let p = PALIERS.length - 1; p >= 0; p--) {
    const { r, n } = PALIERS[p];
    for (let k = 0; k < n; k++) {
      const nom = niv.paliers[p][k % niv.paliers[p].length];
      ajouter(nom, r, p, { mobile: nom === 'vampire' || nom === 'voiture' });
    }
  }
  // Le diablotin : il traque Gloup partout, et grandit avec lui.
  ajouter('diablotin', 1.15, -1, { ennemi: true, traqueur: true, pause: 0 }, { x: -22, z: 22 });
  etat.objets.at(-1).pause = etat.temps + 4;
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

  defendre(dt);

  for (const o of etat.objets) {
    if (!o.vivant) {
      if (o.retour && etat.temps > o.retour) {
        Object.assign(o, placeLibre(o.r, etat.rayon * 2 + 10), { vivant: true, retour: 0 });
        o.mesh.visible = true;
        o.mesh.position.set(o.x, 0, o.z);
      }
      continue;
    }
    if (o.traqueur) traquer(o, dt);
    const dx = o.x - etat.x, dz = o.z - etat.z, d = Math.hypot(dx, dz);
    if (o.mobile || (o.ennemi && !o.traqueur && !(etat.temps < o.pause))) {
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
    else if (o.ennemi) {
      if (etat.temps < o.pause) continue;
      mordu(dx, dz, o.traqueur ? 'Le diablotin' : 'Un seigneur vampire');
      if (o.traqueur) o.pause = etat.temps + 4; // il savoure avant de repartir
    }
    else {
      // Trop gros : on bute dessus.
      const recul = etat.rayon + o.r * 0.55 - d, n = d || 1;
      etat.x -= (dx / n) * recul;
      etat.z -= (dz / n) * recul;
    }
    if (etat.mode !== 'jeu') break;
  }
}

// Plus gros que Gloup tant que l'objectif n'est pas atteint, puis c'est lui la proie.
function traquer(o, dt) {
  const proie = etat.rayon >= RAYON_FINAL / 0.95;
  o.r = etat.rayon * (proie ? 0.75 : 1.12);
  o.mesh.scale.setScalar(o.r);
  const vers = Math.atan2(etat.x - o.x, etat.z - o.z);
  if (etat.temps >= o.pause) {
    const v = (9 + etat.rayon * 1.25) * (proie ? 0.45 : 0.55);
    const cap = proie ? vers + Math.PI : vers;
    o.x = THREE.MathUtils.clamp(o.x + Math.sin(cap) * v * dt, -DEMI + 1, DEMI - 1);
    o.z = THREE.MathUtils.clamp(o.z + Math.cos(cap) * v * dt, -DEMI + 1, DEMI - 1);
  }
  o.mesh.position.set(o.x, Math.abs(Math.sin(etat.temps * 6)) * o.r * 0.15, o.z);
  o.mesh.rotation.y = vers;
}

function avaler(o) {
  o.vivant = false;
  o.mesh.visible = false;
  etat.avales++;
  if (o.r > etat.rayon * 0.5) secousse = Math.min(1, o.r / etat.rayon);
  eclats.lancer(o.x, o.z, o.r, o.mesh.children.filter((c) => c.isMesh).map((c) => c.material.color.getHex()));
  // La surface de Gloup augmente avec celle de l'objet avalé.
  etat.rayon = Math.sqrt(etat.rayon ** 2 + o.r ** 2 * 0.8);
  son(Math.max(90, 500 - o.r * 40));
  if (o.palier === 4) return victoire();
  if (!o.ennemi || o.traqueur) o.retour = etat.temps + 25;
}

function mordu(dx, dz, qui) {
  if (etat.invincible > 0) return;
  etat.invincible = 2.5;
  secousse = 1.4;
  etat.rayon = Math.max(1, etat.rayon * 0.85);
  etat.x = THREE.MathUtils.clamp(etat.x - Math.sign(dx) * 5, -DEMI + 1, DEMI - 1);
  etat.z = THREE.MathUtils.clamp(etat.z - Math.sign(dz) * 5, -DEMI + 1, DEMI - 1);
  son(120, 0.3, 'sawtooth');
  message(`Aïe ! ${qui} t'a mordu, tu rétrécis.`, 1.8);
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
const calme = matchMedia('(prefers-reduced-motion: reduce)').matches;
const vue = new THREE.Vector3();
const bouchePos = new THREE.Vector3();
function dessiner(dt) {
  zoom += (etat.rayon - zoom) * Math.min(1, dt * 3);
  const recul = (camera.aspect < 1 ? 1.45 : 1) * (18 + zoom * 4.2);
  camera.position.lerp(vue.set(etat.x, recul, etat.z + recul * 0.72), Math.min(1, dt * 6));
  camera.lookAt(etat.x, zoom * 0.6, etat.z);
  secousse = Math.max(0, secousse - dt * 3);
  if (!calme) {
    camera.position.x += Math.sin(etat.temps * 61) * secousse * zoom * 0.14;
    camera.position.y += Math.cos(etat.temps * 53) * secousse * zoom * 0.14;
  }
  heros.position.set(etat.x, Math.abs(Math.sin(etat.temps * 7)) * etat.rayon * 0.12, etat.z);
  heros.scale.setScalar(etat.rayon);
  heros.visible = etat.invincible <= 0 || Math.floor(etat.temps * 10) % 2 === 0;
  const ami = etat.ami, ra = etat.rayon * 0.75, fatigue = etat.temps < ami.repos;
  bouloche.position.set(ami.x, fatigue ? 0 : Math.abs(Math.sin(etat.temps * 6 + 1.5)) * ra * 0.15, ami.z);
  bouloche.scale.setScalar(ra);
  bouloche.rotation.y = ami.cap;
  heros.userData.bouche.scale.y = 0.55 + Math.abs(Math.sin(etat.temps * 9)) * 0.7;

  const niv = NIVEAUX[etat.niveau];
  const besoin = RAYON_FINAL / 0.95;
  $('taille').textContent = formaterTaille(etat.rayon * 2 * niv.metres);
  $('score').textContent = `${etat.avales} avalés`;
  $('jauge').style.width = `${Math.min(100, ((etat.rayon - 1) / (besoin - 1)) * 100)}%`;
  $('cible').textContent = etat.rayon >= besoin ? `Avale ${niv.final[1]} !` : `Objectif : ${niv.final[1]}`;
  const d = camera.position.distanceTo(heros.position);
  if (scene.fog) { scene.fog.near = d * 1.15; scene.fog.far = d * 1.15 + 230; }
  // Les ombres suivent Gloup et s'élargissent avec la caméra.
  const cadre = 25 + zoom * 5;
  const oc = soleil.shadow.camera;
  oc.left = oc.bottom = -cadre;
  oc.right = oc.top = cadre;
  oc.updateProjectionMatrix();
  soleil.target.position.set(etat.x, 0, etat.z);
  soleil.position.set(etat.x + 45, 90, etat.z + 30);
  habillage.animer(etat.temps);
  marquer();
  bouchePos.set(etat.x, etat.rayon * 0.8, etat.z);
  eclats.avancer(dt, bouchePos);
  cinema.dessiner(etat.temps);
}

// Le premier niveau est prêt tout de suite ; la reprise, elle, peut répondre plus tard (ou jamais).
charger(0);
// Reprend au bon niveau si la page est rechargée par une mise à jour.
function reprendre(memoire) {
  const n = Math.min(NIVEAUX.length - 1, memoire?.niveau | 0);
  if (!n || etat.mode !== 'titre') return;
  charger(n);
  etat.avales = memoire.avales | 0;
  etat.mode = 'jeu';
  $('ecran').hidden = true;
}
window.claude?.hot?.snapshot?.(() => (etat.mode === 'titre' ? {} : { niveau: etat.niveau, avales: etat.avales }));
if (window.claude?.hot?.ready) window.claude.hot.ready(reprendre);
else reprendre(window.claude?.hot?.data);
appliquerQualite(qualite);
$('qualite').addEventListener('click', () => { qualiteChoisie = true; appliquerQualite((qualite + 2) % 3); $('qualite').blur(); });

// Si l'appareil peine, on baisse la qualité tout seul.
let images = 0, duree = 0;
function surveiller(dt) {
  if (qualiteChoisie || window.__jeu.manuel || etat.mode !== 'jeu' || document.hidden) return;
  images++;
  duree += dt;
  if (images < 120) return;
  if (duree / images > 0.031 && qualite > 0) appliquerQualite(qualite - 1);
  images = 0;
  duree = 0;
}
let signale = false;
function signaler(e) {
  if (signale) return;
  signale = true;
  console.error(e);
  message(`Problème d'affichage : ${e.message}`, 30);
  $('msg').style.opacity = 1;
}
let avant = performance.now();
rendu.setAnimationLoop((t) => {
  const dt = Math.min(0.05, Math.max(0, (t - avant) / 1000));
  avant = t;
  // Une erreur sur une image ne doit pas figer l'écran : la boucle continue.
  try {
    if (!window.__jeu.manuel) avancer(dt);
    dessiner(dt);
    surveiller(dt);
  } catch (e) {
    signaler(e);
  }
});

// Accès pour les tests automatiques.
window.__jeu = { etat, avancer, charger, mangeable, manuel: false };
