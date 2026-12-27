import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { creerDecor } from './decor.js';

const PILOTES = {
  rafa: { nom: 'Rafa', role: 'Le mécano' },
  ines: { nom: 'Inès', role: 'La pilote de nuit' },
  tao: { nom: 'Tao', role: 'Le roi du drift' },
  jo: { nom: 'Jo', role: 'La stratège' },
};
// vmax en m/s, accel en m/s², virage en rad/s
const VOITURES = {
  buffle: { nom: 'Buffle V8', rayon: 0.45, vmax: 58, accel: 19, virage: 1.9, adherence: 5 },
  comete: { nom: 'Comète', rayon: 0.39, vmax: 54, accel: 22, virage: 2.4, adherence: 4 },
  mistral: { nom: 'Mistral GT', rayon: 0.41, vmax: 64, accel: 17, virage: 2.2, adherence: 7 },
  bison: { nom: 'Bison 4x4', rayon: 0.52, vmax: 45, accel: 15, virage: 1.9, adherence: 8 },
};

const $ = (s) => document.querySelector(s);
const touches = new Set();
const neuves = new Set(); // appuis pas encore traités

const decor = creerDecor();
const { rendu, scene, camera } = decor;
let ville, joueur, course = null, record = null, message = '', finMessage = 0;
const pietons = [], voitures = [], modeles = {};
const balise = new THREE.Mesh(
  new THREE.CylinderGeometry(4, 4, 14, 24, 1, true),
  new THREE.MeshBasicMaterial({ color: 0x22e5ff, transparent: true, opacity: 0.35, side: THREE.DoubleSide, depthWrite: false }));
balise.visible = false;
scene.add(balise);

// ------------------------------------------------------------ chargement
async function charger() {
  const gltf = new GLTFLoader();
  const noms = ['ville', ...Object.keys(VOITURES).map((n) => `voiture_${n}`), ...Object.keys(PILOTES).map((n) => `pilote_${n}`)];
  const [donnees] = await Promise.all([
    fetch('assets/ville.json').then((r) => r.json()),
    ...noms.map(async (n) => { modeles[n] = (await gltf.loadAsync(`assets/${n}.glb`)).scene; }),
  ]);
  ville = donnees;
  decor.habillerVille(modeles.ville, ville);
  Object.keys(VOITURES).forEach((n) => decor.habillerVoiture(modeles[`voiture_${n}`]));

  const r = ville.rues;
  [['buffle', -6, 3], ['comete', 0, 3], ['mistral', 6, 3], ['bison', r[1] + 4 , -20]].forEach(([t, x, z]) => ajouterVoiture(t, x, z, 0));
  [['mistral', r[0] + 4, 40], ['buffle', 30, r[4] - 4], ['comete', r[5] - 4, -50]].forEach(([t, x, z], i) => ajouterVoiture(t, x, z, i === 1 ? Math.PI / 2 : 0));

  $('#etat').textContent = 'Choisis ton pilote';
  for (const [id, p] of Object.entries(PILOTES)) {
    const b = document.createElement('button');
    b.dataset.pilote = id;
    b.innerHTML = `<b>${p.nom}</b>${p.role}`;
    b.onclick = () => commencer(id);
    $('#choix').append(b);
  }
}

function ajouterVoiture(type, x, z, cap) {
  const modele = modeles[`voiture_${type}`].clone(true);
  const roues = ['av_g', 'av_d', 'ar_g', 'ar_d'].map((n) => modele.getObjectByName(`roue_${n}`));
  roues.forEach((o) => o && (o.rotation.order = 'YXZ'));
  modele.position.set(x, 0, z);
  modele.rotation.y = cap;
  decor.ombres(modele);
  scene.add(modele);
  voitures.push({ type, ...VOITURES[type], modele, roues, cap, vx: 0, vz: 0, braquage: 0, nitro: 1 });
}

function creerPersonnage(id, x, z) {
  const modele = modeles[`pilote_${id}`].clone(true);
  modele.position.set(x, 0, z);
  decor.ombres(modele);
  scene.add(modele);
  const membres = ['bras_g', 'bras_d', 'jambe_g', 'jambe_d'].map((n) => modele.getObjectByName(n));
  return { id, modele, membres, cap: 0, pas: 0, voiture: null };
}

function commencer(id) {
  $('#menu').hidden = true;
  $('#hud').hidden = false;
  joueur = creerPersonnage(id, 0, 9);
  joueur.cap = Math.PI;
  // les autres pilotes se promènent sur les trottoirs autour de leur pâté
  Object.keys(PILOTES).filter((n) => n !== id).forEach((n, i) => {
    for (let k = 0; k < 3; k++) {
      const cx = ville.rues[(i + k) % 5] + ville.route / 2 + ville.bloc / 2;
      const cz = ville.rues[(i * 2 + k + 1) % 5] + ville.route / 2 + ville.bloc / 2;
      const d = ville.bloc / 2 - 0.6;
      const p = creerPersonnage(n, cx - d, cz - d);
      p.trajet = [[cx + d, cz - d], [cx + d, cz + d], [cx - d, cz + d], [cx - d, cz - d]];
      p.etape = 0;
      pietons.push(p);
    }
  });
  dire(`Salut ${PILOTES[id].nom} ! Les voitures sont devant le garage.`, 5);
}

// ------------------------------------------------------------ physique
// repousse un cercle hors des rectangles ; renvoie la normale du choc
function collision(pos, rayon) {
  let choc = null;
  for (const [x, z, dx, dz] of ville.obstacles) {
    const px = Math.max(x - dx, Math.min(pos.x, x + dx));
    const pz = Math.max(z - dz, Math.min(pos.z, z + dz));
    let nx = pos.x - px, nz = pos.z - pz;
    const d = Math.hypot(nx, nz);
    if (d >= rayon) continue;
    if (d > 1e-4) { nx /= d; nz /= d; }
    else if (dx - Math.abs(pos.x - x) < dz - Math.abs(pos.z - z)) { nx = Math.sign(pos.x - x) || 1; nz = 0; }
    else { nx = 0; nz = Math.sign(pos.z - z) || 1; }
    const sortie = d > 1e-4 ? rayon - d : rayon + Math.min(dx - Math.abs(pos.x - x), dz - Math.abs(pos.z - z));
    pos.x += nx * sortie;
    pos.z += nz * sortie;
    choc = [nx, nz];
  }
  return choc;
}

const axe = (plus, moins) => (plus.some((k) => touches.has(k)) ? 1 : 0) - (moins.some((k) => touches.has(k)) ? 1 : 0);
const avance = () => axe(['KeyW', 'ArrowUp'], ['KeyS', 'ArrowDown']);
const tourne = () => axe(['KeyA', 'ArrowLeft'], ['KeyD', 'ArrowRight']);
const nitroDemandee = () => touches.has('ShiftLeft') || touches.has('ShiftRight');

function animer(p, vitesse, dt) {
  p.pas += vitesse * dt * 2.2;
  const a = vitesse ? Math.sin(p.pas) * Math.min(0.9, vitesse / 7) : 0;
  p.membres.forEach((m, i) => m && (m.rotation.x = i === 0 || i === 3 ? a : -a));
  p.modele.rotation.y = p.cap;
}

function marcher(dt) {
  const f = avance();
  const v = f * (nitroDemandee() ? 9 : 4.5) * (f < 0 ? 0.5 : 1);
  joueur.cap += tourne() * 2.8 * dt;
  const pos = joueur.modele.position;
  pos.x += Math.sin(joueur.cap) * v * dt;
  pos.z += Math.cos(joueur.cap) * v * dt;
  collision(pos, 0.45);
  for (const c of voitures) {
    const dx = pos.x - c.modele.position.x, dz = pos.z - c.modele.position.z, d = Math.hypot(dx, dz);
    if (d < 1.6 && d > 0) { pos.x += (dx / d) * (1.6 - d); pos.z += (dz / d) * (1.6 - d); }
  }
  animer(joueur, Math.abs(v), dt);
}

function conduire(c, dt) {
  const fx = Math.sin(c.cap), fz = Math.cos(c.cap);
  let long = c.vx * fx + c.vz * fz;          // vitesse dans l'axe
  let lat = c.vx * fz - c.vz * fx;           // glissade latérale
  const gaz = avance(), frein = touches.has('Space');
  const boost = nitroDemandee() && gaz > 0 && c.nitro > 0;
  c.nitro = Math.max(0, Math.min(1, c.nitro + (boost ? -0.3 : 0.07) * dt));
  const vmax = c.vmax * (boost ? 1.3 : 1);
  if (gaz > 0) long += c.accel * (boost ? 1.8 : 1) * Math.max(0, 1 - long / vmax) * dt;
  if (gaz < 0) long -= (long > 0.5 ? 34 : c.accel * 0.6 * Math.max(0, 1 + long / 14)) * dt;
  long -= long * (gaz ? 0.08 : 0.5) * dt;
  if (frein) long -= long * 0.9 * dt;
  lat *= Math.exp(-(frein ? 1.1 : c.adherence) * dt);
  c.braquage += (tourne() - c.braquage) * Math.min(1, 8 * dt);
  const prise = Math.min(1, Math.abs(long) / 9) * Math.sign(long);
  c.cap += c.braquage * c.virage * prise * (frein ? 1.35 : 1) * (1 - Math.min(0.45, Math.abs(long) / 130)) * dt;
  // recomposée avec l'ancien cap : l'inertie fait le dérapage
  c.vx = fx * long + fz * lat;
  c.vz = fz * long - fx * lat;

  const pos = c.modele.position;
  const n = Math.max(1, Math.ceil((Math.hypot(c.vx, c.vz) * dt) / 0.8)); // anti-traversée
  for (let i = 0; i < n; i++) {
    pos.x += (c.vx * dt) / n;
    pos.z += (c.vz * dt) / n;
    for (const bout of [1.35, -1.35]) {      // deux cercles : avant et arrière
      const p = { x: pos.x + Math.sin(c.cap) * bout, z: pos.z + Math.cos(c.cap) * bout };
      const ax = p.x, az = p.z;
      let choc = collision(p, 1.15);
      for (const o of voitures) {
        if (o === c) continue;
        const dx = p.x - o.modele.position.x, dz = p.z - o.modele.position.z, d = Math.hypot(dx, dz);
        if (d < 2.4 && d > 0) { p.x += (dx / d) * (2.4 - d); p.z += (dz / d) * (2.4 - d); choc = [dx / d, dz / d]; }
      }
      if (!choc) continue;
      pos.x += p.x - ax;
      pos.z += p.z - az;
      const vn = c.vx * choc[0] + c.vz * choc[1];
      if (vn < 0) { c.vx -= 1.3 * vn * choc[0]; c.vz -= 1.3 * vn * choc[1]; }
    }
  }
  c.modele.rotation.y = c.cap;
  c.roues.forEach((r, i) => {
    if (!r) return;
    r.rotation.x += (long / c.rayon) * dt;
    r.rotation.y = i < 2 ? c.braquage * 0.45 : 0;
  });
  return long;
}

// ------------------------------------------------------------ actions
const voitureProche = () => voitures.find((c) => c.modele.position.distanceTo(joueur.modele.position) < 3.6);

function monterOuDescendre() {
  const c = joueur.voiture;
  if (!c) {
    const proche = voitureProche();
    if (!proche) return;
    joueur.voiture = proche;
    joueur.modele.visible = false;
    dire(proche.nom, 2);
    return;
  }
  if (Math.hypot(c.vx, c.vz) > 4) return dire('Ralentis avant de descendre !', 2);
  const pos = joueur.modele.position;
  for (const cote of [1, -1]) {
    pos.set(c.modele.position.x + Math.cos(c.cap) * 2.1 * cote, 0, c.modele.position.z - Math.sin(c.cap) * 2.1 * cote);
    if (!collision({ x: pos.x, z: pos.z }, 0.45)) break;
  }
  collision(pos, 0.45);
  c.vx = c.vz = 0;
  joueur.cap = c.cap;
  joueur.voiture = null;
  joueur.modele.visible = true;
  if (course) finCourse('Course abandonnée.');
}

function lancerCourse() {
  if (course) return finCourse('Course annulée.');
  if (!joueur.voiture) return dire('Monte d’abord dans une voiture.', 2);
  // chaque porte est un carrefour relié au précédent par une rue droite
  const r = ville.rues;
  const points = [[2, 1], [4, 1], [4, 4], [1, 4], [1, 2], [0, 2], [0, 0], [3, 0], [3, 3], [2, 3]].map(([i, j]) => [r[i], r[j]]);
  course = { points, i: 0, t: 0 };
  dire('C’est parti ! Suis les colonnes bleues.', 3);
}

function finCourse(texte) {
  course = null;
  balise.visible = false;
  dire(texte, 5);
}

const dire = (texte, duree) => { message = texte; finMessage = duree; };
const chrono = (t) => `${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, '0')}`;

// ------------------------------------------------------------ boîte de vitesses
const PALIERS = [0, 0.17, 0.33, 0.5, 0.68, 0.86, 1.35]; // part de vmax par rapport
function boiteVitesses(v, vmax) {
  const x = Math.abs(v) / vmax;
  let g = 1;
  while (g < 6 && x > PALIERS[g]) g++;
  const t = Math.min(1, (x - PALIERS[g - 1]) / (PALIERS[g] - PALIERS[g - 1]));
  const regime = g === 1 ? 0.12 + 0.88 * t : 0.45 + 0.55 * t; // 0..1
  return { rapport: v < -0.5 ? 'R' : g, regime };
}
const cadran = $('#cadran').getContext('2d');
function dessinerCadran(regime) {
  const A = Math.PI * 0.75, B = Math.PI * 2.25;
  cadran.clearRect(0, 0, 220, 220);
  cadran.lineWidth = 12;
  const arc = (de, a, couleur) => {
    cadran.strokeStyle = couleur;
    cadran.beginPath();
    cadran.arc(110, 110, 96, A + (B - A) * de, A + (B - A) * a);
    cadran.stroke();
  };
  arc(0, 1, '#ffffff22');
  arc(0.85, 1, '#ff2d4155');
  arc(0, regime, regime > 0.85 ? '#ff2d41' : '#22e5ff');
}

// ------------------------------------------------------------ son (synthétisé)
let audio, moteur, second, volume, muet = false;
function son(regime) {
  if (!audio) return;
  second.frequency.setTargetAtTime((45 + regime * 160) * 0.5, audio.currentTime, 0.05);
  if (!audio) return;
  moteur.frequency.setTargetAtTime(45 + regime * 160, audio.currentTime, 0.05);
  volume.gain.setTargetAtTime(muet || !joueur.voiture ? 0 : 0.03 + Math.min(regime, 1) * 0.04, audio.currentTime, 0.1);
}
function demarrerSon() {
  if (audio) return;
  audio = new AudioContext();
  moteur = audio.createOscillator();
  moteur.type = 'sawtooth';
  const filtre = audio.createBiquadFilter();
  filtre.frequency.value = 500;
  volume = audio.createGain();
  volume.gain.value = 0;
  moteur.connect(filtre).connect(volume).connect(audio.destination);
  second = audio.createOscillator();
  second.type = 'square';
  second.connect(filtre);
  moteur.start();
  second.start();
}

// ------------------------------------------------------------ entrées
function appuyer(code) {
  if (!touches.has(code)) neuves.add(code);
  touches.add(code);
}
addEventListener('keydown', (e) => {
  if (!joueur) return;
  if (e.code.startsWith('Arrow') || e.code === 'Space') e.preventDefault();
  demarrerSon();
  appuyer(e.code);
});
addEventListener('keyup', (e) => touches.delete(e.code));
addEventListener('blur', () => touches.clear());
document.querySelectorAll('#tactile button').forEach((b) => {
  b.onpointerdown = () => { demarrerSon(); appuyer(b.dataset.k); };
  b.onpointerup = b.onpointerleave = b.onpointercancel = () => touches.delete(b.dataset.k);
});

// ------------------------------------------------------------ mini-carte
const ctx = $('#carte').getContext('2d');
function carte(pos, cap) {
  const e = 0.9; // pixels par mètre
  ctx.clearRect(0, 0, 180, 180);
  ctx.save();
  ctx.translate(90, 90);
  ctx.rotate(cap - Math.PI);
  ctx.translate(-pos.x * e, -pos.z * e);
  ctx.fillStyle = '#5b527d';
  for (const [x, z, dx, dz] of ville.obstacles) ctx.fillRect((x - dx) * e, (z - dz) * e, 2 * dx * e, 2 * dz * e);
  const point = (p, couleur, r) => {
    ctx.fillStyle = couleur;
    ctx.beginPath();
    ctx.arc(p.x * e, p.z * e, r, 0, 7);
    ctx.fill();
  };
  voitures.forEach((c) => point(c.modele.position, '#ff8a1e', 4));
  pietons.forEach((p) => point(p.modele.position, '#7dff8a', 2));
  if (course) {
    // ramenée au bord de la carte si elle est hors champ
    const b = balise.position, d = Math.hypot(b.x - pos.x, b.z - pos.z), k = Math.min(1, 82 / e / d);
    point({ x: pos.x + (b.x - pos.x) * k, z: pos.z + (b.z - pos.z) * k }, '#22e5ff', 6);
  }
  ctx.restore();
  ctx.fillStyle = '#fff';
  ctx.beginPath();
  ctx.moveTo(90, 82); ctx.lineTo(96, 97); ctx.lineTo(84, 97);
  ctx.fill();
}

// ------------------------------------------------------------ boucle
const cible = new THREE.Vector3(), voulue = new THREE.Vector3();
let placee = false;
function etape(dt) {
  if (neuves.has('KeyE') || neuves.has('KeyF')) monterOuDescendre();
  if (neuves.has('KeyC')) lancerCourse();
  if (neuves.has('KeyM')) muet = !muet;
  if (neuves.has('KeyP')) decor.basculerQualite();
  const c = joueur.voiture;
  if (neuves.has('KeyR') && c) { // retour au carrefour le plus proche
    const proche = (v) => ville.rues.reduce((a, b) => (Math.abs(b - v) < Math.abs(a - v) ? b : a));
    c.modele.position.set(proche(c.modele.position.x), 0, proche(c.modele.position.z));
    c.vx = c.vz = 0;
  }
  neuves.clear();

  let vitesse = 0;
  if (c) {
    vitesse = conduire(c, dt);
    joueur.modele.position.copy(c.modele.position);
  } else marcher(dt);

  for (const p of pietons) {
    const [x, z] = p.trajet[p.etape];
    const pos = p.modele.position, dx = x - pos.x, dz = z - pos.z, d = Math.hypot(dx, dz);
    const menace = c && pos.distanceTo(c.modele.position) < 4;
    if (menace) { // ils s'écartent : personne n'est écrasé
      const ex = pos.x - c.modele.position.x, ez = pos.z - c.modele.position.z, e = Math.hypot(ex, ez) || 1;
      pos.x += (ex / e) * (4 - e);
      pos.z += (ez / e) * (4 - e);
      collision(pos, 0.45);
    }
    if (d < 0.4) { p.etape = (p.etape + 1) % p.trajet.length; continue; }
    p.cap = Math.atan2(dx, dz);
    pos.x += (dx / d) * 1.8 * dt;
    pos.z += (dz / d) * 1.8 * dt;
    animer(p, 1.8, dt);
  }

  if (course) {
    course.t += dt;
    const [x, z] = course.points[course.i];
    balise.position.set(x, 7, z);
    balise.visible = true;
    if (Math.hypot(joueur.modele.position.x - x, joueur.modele.position.z - z) < 7 && ++course.i === course.points.length) {
      const t = course.t, mieux = record === null || t < record;
      if (mieux) record = t;
      finCourse(`Arrivée en ${chrono(t)}${mieux ? ' : record !' : ''}`);
    }
  }

  // caméra de poursuite
  const cap = c ? c.cap : joueur.cap, recul = c ? 6.8 : 5, hauteur = c ? 2.5 : 2.8;
  const pos = joueur.modele.position;
  voulue.set(pos.x - Math.sin(cap) * recul, hauteur, pos.z - Math.cos(cap) * recul);
  if (placee) camera.position.lerp(voulue, 1 - Math.exp(-7 * dt));
  else { camera.position.copy(voulue); placee = true; }
  const secousse = c ? Math.max(0, Math.abs(vitesse) - 35) * 0.0016 : 0;
  camera.position.x += (Math.random() - 0.5) * secousse;
  camera.position.y += (Math.random() - 0.5) * secousse;
  camera.lookAt(cible.set(pos.x, 1.5, pos.z));
  decor.suivre(pos, c);
  camera.fov = 65 + (c ? Math.min(20, Math.abs(vitesse) * 0.28) : 0);
  camera.updateProjectionMatrix();

  finMessage -= dt;
  $('#info').textContent = [PILOTES[joueur.id].nom,
    course ? `🏁 Porte ${course.i + 1}/${course.points.length} · ${chrono(course.t)}` : 'C : lancer la course',
    record !== null ? `Record ${chrono(record)}` : '', finMessage > 0 ? message : ''].filter(Boolean).join('\n');
  const proche = !c && voitureProche();
  $('#invite').hidden = !proche;
  if (proche) $('#invite').textContent = `E : monter dans la ${proche.nom}`;
  $('#compteur').hidden = !c;
  if (c) {
    $('#vitesse').textContent = Math.round(Math.abs(vitesse) * 3.6);
    $('#nitro i').style.width = `${c.nitro * 100}%`;
    const { rapport, regime } = boiteVitesses(vitesse, c.vmax);
    $('#rapport').textContent = rapport;
    dessinerCadran(regime);
    son(regime);
  } else son(0);
  carte(pos, cap);
}

let avant = performance.now();
rendu.setAnimationLoop((maintenant) => {
  const dt = Math.max(0, Math.min(0.05, (maintenant - avant) / 1000));
  avant = maintenant;
  if (joueur) etape(dt);
  else if (ville) { // vue tournante derrière le menu
    const a = maintenant / 14000;
    camera.position.set(Math.sin(a) * 70, 32, Math.cos(a) * 70);
    camera.lookAt(0, 4, 0);
  }
  decor.dessiner();
});

// accès pour les tests automatiques
window.__jeu = { get joueur() { return joueur; }, get course() { return course; }, voitures, pietons, rendu };

charger().catch((e) => { $('#etat').textContent = `Erreur de chargement : ${e.message}`; });
