import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { creerDecor } from './decor.js';
import { creerEffets } from './effets.js';
import { creerSons } from './sons.js';
import { PRIX, gain, montant, ouvrirBanque } from './banque.js';
import { creerCinematique } from './cinematique.js';
import { creerAnnonce } from './annonce.js';
import { creerEnseigne } from './enseigne.js';
import { auVolant, charger as chargerPersonne, Personne } from './personnages.js';
import { creerTrafic, etatFeu } from './trafic.js';
import { DEFIS, MEDAILLES, creerRival, grille, medaille, seuilsChrono, situer, tracer } from './defis.js';

const PILOTES = {
  rafa: { nom: 'Rafa', role: 'Le mécano' },
  ines: { nom: 'Inès', role: 'La pilote de nuit' },
  tao: { nom: 'Tao', role: 'Le roi du drift' },
  jo: { nom: 'Jo', role: 'La stratège' },
};
// joints de carrosserie : capot, porte avant, porte arrière, coffre, bas de caisse, ceinture (mètres)
const JOINTS = {
  buffle: [0.85, 0.62, -0.72, -1.95, 0.42, 1.0], comete: [1.02, 0.72, -0.55, -1.86, 0.36, 0.86], mistral: [1.1, 0.72, -0.5, -1.82, 0.34, 0.8],
  ponant: [0.55, 0.36, -0.9, -1.78, 0.34, 0.86], orage: [1.25, 0.72, -0.55, -1.75, 0.3, 0.74], zenith: [1.5, 0.85, -0.65, -2.08, 0.32, 0.88],
  bison: [1.08, 0.72, -0.62, -2.2, 0.62, 1.22], berline: [1.08, 0.7, -0.42, -1.9, 0.36, 0.95], citadine: [1.12, 0.66, -0.55, -1.8, 0.36, 0.98],
  familiale: [1.18, 0.72, -0.45, -2.15, 0.46, 1.1],
};
const PEINTURES = [0xe9e9e6, 0x1b1d20, 0x8d9399, 0x9c1f1f, 0x1f3d6b, 0xd8d2c0, 0x4b5a4a, 0xc7742c, 0x5fa3b0, 0xf2c230];
const PASSANTS = [...Object.keys(PILOTES), 'passant1', 'passant2', 'passant3', 'passant4'];
// vmax en m/s, accel en m/s², virage en rad/s
const VOITURES = {
  buffle: { nom: 'Buffle V8', rayon: 0.45, vmax: 58, accel: 19, virage: 1.9, adherence: 5 },
  comete: { nom: 'Comète', rayon: 0.39, vmax: 54, accel: 22, virage: 2.4, adherence: 4 },
  mistral: { nom: 'Mistral GT', rayon: 0.41, vmax: 64, accel: 17, virage: 2.2, adherence: 7 },
  bison: { nom: 'Bison 4x4', rayon: 0.52, vmax: 45, accel: 15, virage: 1.9, adherence: 8 },
  ponant: { nom: 'Ponant', rayon: 0.41, vmax: 61, accel: 21, virage: 2.3, adherence: 7 },
  orage: { nom: 'Orage', rayon: 0.43, vmax: 67, accel: 24, virage: 2.4, adherence: 8 },
  zenith: { nom: 'Zénith', rayon: 0.45, vmax: 73, accel: 28, virage: 2.5, adherence: 9 },
  berline: { nom: 'Berline', rayon: 0.35, vmax: 42, accel: 10, virage: 1.9, adherence: 8 },
  citadine: { nom: 'Citadine', rayon: 0.32, vmax: 36, accel: 9, virage: 2.2, adherence: 8 },
  familiale: { nom: 'Familiale', rayon: 0.39, vmax: 39, accel: 9, virage: 1.8, adherence: 8 },
};

const $ = (s) => document.querySelector(s);
const touches = new Set();
const neuves = new Set(); // appuis pas encore traités

const decor = creerDecor();
const { rendu, scene, camera } = decor;
const effets = creerEffets(scene, decor.horsReflets);
let grands = [], trafic, temps = 0;
let voitureReflet = null;
let ville, joueur, course = null, pause = false, message = '', finMessage = 0;
const pietons = [], voitures = [], modeles = {}, personnes = {};
const balise = new THREE.Mesh(
  new THREE.CylinderGeometry(4, 4, 14, 24, 1, true),
  new THREE.MeshBasicMaterial({ color: 0x22e5ff, transparent: true, opacity: 0.35, side: THREE.DoubleSide, depthWrite: false }));
balise.visible = false;
scene.add(balise);

// ------------------------------------------------------------ chargement
async function charger() {
  const gltf = new GLTFLoader();
  ville = null;
  const donnees = await fetch('assets/ville.json').then((r) => r.json());
  const noms = ['ville', 'titre', 'feu_tricolore', 'palmier_royal_loin', 'palmier_penche_loin', ...Object.keys(donnees.objets),
    ...new Set(donnees.batiments.map(([n]) => `bat_${n}`)),
    ...Object.keys(VOITURES).map((n) => `voiture_${n}`)];
  const gens = PASSANTS.map(async (n) => { personnes[n] = await chargerPersonne(n); });
  let faits = 0;
  await Promise.all([decor.cielCharge, ...gens, ...noms.map(async (n) => {
    modeles[n] = (await gltf.loadAsync(`assets/${n}.glb`)).scene;
    $('#etat').textContent = `Chargement… ${Math.round((++faits / noms.length) * 100)} %`;
  })]);
  ville = donnees;
  grands = ville.obstacles.filter(([, , dx, dz]) => dx > 2 || dz > 2);
  decor.monter(modeles, ville, hauteurSol);
  preparerDefis();
  Object.keys(VOITURES).forEach((n) => decor.habillerVoiture(modeles[`voiture_${n}`], JOINTS[n]));

  [['buffle', -6], ['comete', 0], ['mistral', 6]].forEach(([t, x]) => ajouterVoiture(t, x, 3, 0));
  ajouterVoiture('bison', -14, 18, Math.PI / 2);
  const ordinaires = ['berline', 'citadine', 'familiale'], tirage = (l) => l[Math.floor(Math.random() * l.length)];
  for (const [x, z, cap] of ville.garees) {
    if (Math.random() < 0.12) ajouterVoiture(tirage(['buffle', 'comete', 'mistral', 'bison']), x, z, cap);
    else ajouterVoiture(tirage(ordinaires), x, z, cap, tirage(PEINTURES));
  }
  trafic = creerTrafic(ville.rues);
  for (let i = 0; i < 30; i++) trafic.engager(ajouterVoiture(tirage(ordinaires), 0, 0, 0, tirage(PEINTURES)), i);

  $('#etat').textContent = 'Choisis ton pilote';
  for (const [id, p] of Object.entries(PILOTES)) {
    const b = document.createElement('button');
    b.dataset.pilote = id;
    b.innerHTML = `<b>${p.nom}</b>${p.role}`;
    b.onclick = () => commencer(id);
    $('#choix').append(b);
  }
  // le menu se passe de nuit, sous le logo au néon
  enseigne = creerEnseigne(modeles.titre);
  enseigne.sol(false);
  enseigne.depuis = temps;
  scene.add(enseigne.objet);
  if (!joueur) decor.mettreNuit(true);
  document.body.classList.add('logo3d');
  $('#revoir').hidden = false;
  if (!annonce && !joueur) $('#accueil').hidden = false;
}

// ------------------------------------------------------------ bande-annonce d'ouverture
let annonce = null, enseigne = null;
function lancerAnnonce(sonore = true) {
  $('#accueil').hidden = true;
  if (!ville || joueur || annonce) return;
  annonce = creerAnnonce({ scene, decor, effets, camera, creerVoiture: ajouterVoiture, modeles, personnes, traces, hauteurSol,
    circulation: () => voitures.filter((v) => v.ia),
    oterVoiture: (v) => { scene.remove(v.modele); voitures.splice(voitures.indexOf(v), 1); } });
  if (sonore) annonce.sonoriser();
}
function finirAnnonce() {
  $('#accueil').hidden = true;
  annonce?.arreter();
  annonce = null;
}
$('#lire').onclick = $('#revoir').onclick = () => lancerAnnonce();
$('#passer').onclick = finirAnnonce;
$('#annonce').onclick = finirAnnonce;

// hauteur du sol : trottoirs et promenade dépassent de la chaussée
function hauteurSol(x, z) {
  const { rues, demi, bloc } = ville;
  if (x > demi) return 0.06;
  const pas = rues[1] - rues[0], dans = (v) => Math.abs((((v - rues[0]) % pas) + pas) % pas - pas / 2) < bloc / 2;
  return dans(x) && dans(z) ? 0.145 : 0;
}

function ajouterVoiture(type, x, z, cap, couleur) {
  const modele = modeles[`voiture_${type}`].clone(true);
  const roues = ['av_g', 'av_d', 'ar_g', 'ar_d'].map((n) => modele.getObjectByName(`roue_${n}`));
  roues.forEach((o) => o && (o.rotation.order = 'YXZ'));
  if (couleur !== undefined) decor.peindre(modele, couleur);
  modele.position.set(x, hauteurSol(x, z), z);
  modele.rotation.y = cap;
  decor.ombres(modele);
  scene.add(modele);
  const v = { type, ...VOITURES[type], modele, conducteur: modele.getObjectByName('conducteur'), roues, cap, vx: 0, vz: 0, braquage: 0, nitro: 1, ia: null };
  decor.suivreVoiture(modele, roues, v.rayon);
  voitures.push(v);
  return v;
}

function creerPersonnage(id, x, z, tenue = 0) {
  const corps = new Personne(personnes[id], tenue), modele = corps.modele;
  modele.position.set(x, hauteurSol(x, z), z);
  scene.add(modele);
  return { id, modele, corps, cap: 0, pas: 0, voiture: null };
}

function commencer(id) {
  finirAnnonce();
  enseigne?.objet.removeFromParent();
  decor.flouter(true);
  decor.mettreNuit(new URLSearchParams(location.search).has('nuit'));
  $('#menu').hidden = true;
  $('#hud').hidden = false;
  joueur = creerPersonnage(id, 0, 9);
  if (decor.niveau()) chargerPersonne(`${id}_pres`).then((s) => joueur.corps.habiller(s)); // version détaillée, dès qu'elle est prête
  joueur.cap = Math.PI;
  // les autres pilotes se promènent sur les trottoirs autour de leur pâté
  const autres = PASSANTS.filter((n) => n !== id);
  for (let k = 0; k < 40; k++) {
    // les premiers marchent près du garage, les autres dans toute la ville
    const i = k < 6 ? 2 : Math.floor(Math.random() * 5), j = k < 6 ? 2 + (k % 2) : Math.floor(Math.random() * 5);
    const cx = ville.rues[i] + ville.route / 2 + ville.bloc / 2, cz = ville.rues[j] + ville.route / 2 + ville.bloc / 2;
    const d = ville.bloc / 2 - 2.6 - Math.random() * 0.9, sens = Math.random() < 0.5;
    const coins = [[cx + d, cz - d], [cx + d, cz + d], [cx - d, cz + d], [cx - d, cz - d]];
    if (sens) coins.reverse();
    const e = Math.floor(Math.random() * 4), a = coins[e], b = coins[(e + 1) % 4], u = Math.random();
    const p = creerPersonnage(autres[k % autres.length], a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, Math.floor(k / autres.length));
    p.trajet = coins;
    p.etape = (e + 1) % 4;
    p.allure = 1.15 + Math.random() * 0.5;
    p.modele.scale.setScalar(0.95 + Math.random() * 0.1);
    pietons.push(p);
  }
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

function animer(p, vitesse, dt, pas = 0, repos = undefined) {
  p.corps.avancer(dt, vitesse, pas, repos);
  const sol = hauteurSol(p.modele.position.x, p.modele.position.z);
  p.sol = (p.sol ?? sol) + (sol - (p.sol ?? sol)) * Math.min(1, dt * 14);
  p.modele.position.y = p.sol;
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
  animer(joueur, v, dt);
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
  c.glisse = lat;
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
      if (vn < -3) c.choc = true;
      if (vn < 0) { c.vx -= 1.3 * vn * choc[0]; c.vz -= 1.3 * vn * choc[1]; }
    }
  }
  // caisse : hauteur du sol, tangage et roulis
  pos.y += (hauteurSol(pos.x, pos.z) - pos.y) * Math.min(1, dt * 12);
  c.tangage = (c.tangage ?? 0) + (-gaz * 0.018 - (c.tangage ?? 0)) * Math.min(1, dt * 5);
  c.roulis = (c.roulis ?? 0) + (c.braquage * prise * 0.035 - (c.roulis ?? 0)) * Math.min(1, dt * 5);
  c.modele.rotation.set(c.tangage, c.cap, c.roulis, 'YXZ');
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
    proche.ia = null;                        // le trafic laisse la place au joueur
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
  if (course) finCourse('Défi abandonné.');
}

// ------------------------------------------------------------ défis
const CLE = 'nitro-quartier-defis';
let palmares = {};
try { palmares = JSON.parse(localStorage.getItem(CLE)) || {}; } catch { /* stockage indisponible */ }
const RIVAUX = { rafa: ['buffle', 0x20242b], ines: ['mistral', 0xd8dde2], tao: ['comete', 0xf2c230], jo: ['bison', 0x9c3a1f] };
const banque = ouvrirBanque(localStorage);
const traces = {};
let circulation = [];

function preparerDefis() {
  for (const d of DEFIS) {
    const t = tracer(ville.rues, d);
    traces[d.id] = { ...t, seuils: d.type === 'chrono' ? seuilsChrono(t) : d.seuils };
    // anneau au sol à l'endroit du départ
    const anneau = new THREE.Mesh(new THREE.TorusGeometry(3.4, 0.16, 8, 48).rotateX(Math.PI / 2),
      new THREE.MeshBasicMaterial({ color: 0xff8a1e }));
    const p = situer(t, grille(d.rivaux ?? 0).s);
    anneau.position.set(p.x, 0.25, p.z);
    anneau.visible = false;
    scene.add(anneau);
    traces[d.id].anneau = anneau;
  }
}
const format = (d, v) => (d.type === 'derive' ? `${v} pts` : d.type === 'radar' ? `${v} km/h` : chrono(v));
function objectifs(d) {
  if (d.type === 'course') return d.rivaux === 1 ? '🥇 victoire' : '🥇 1er · 🥈 2e · 🥉 3e';
  return traces[d.id].seuils.map((v, i) => `${MEDAILLES[i + 1]} ${format(d, v)}`).reverse().join(' · ');
}
const defiProche = () => !course && joueur?.voiture && DEFIS.find((d) => traces[d.id].anneau.position.distanceTo(joueur.modele.position) < 9);

function fermerPanneau() {
  decor.exposer(null);
  $('#panneau').classList.remove('salon');
  document.body.classList.remove('au-salon');
  $('#panneau').hidden = true;
  pause = false;
  touches.clear();
}
function ouvrirPanneau(titre, sousTitre, boutons) {
  decor.exposer(null);
  $('#panneau').classList.remove('salon');
  document.body.classList.remove('au-salon');
  pause = true;
  touches.clear();
  son(0, true);
  $('#panneau h2').textContent = titre;
  $('#panneau p').textContent = sousTitre;
  $('#cartes').replaceChildren(...boutons.map(({ titre: t, lignes = [], action }, i) => {
    const b = document.createElement('button');
    b.append(Object.assign(document.createElement('b'), { textContent: `${i + 1}. ${t}` }),
      ...lignes.map((l) => Object.assign(document.createElement('span'), { textContent: l })));
    b.onclick = action;
    return b;
  }));
  $('#panneau').hidden = false;
}
// ------------------------------------------------------------ garage : achats et livraisons
const jauge = (v, max) => { const n = Math.round((v / max) * 8); return '▮'.repeat(n) + '▯'.repeat(8 - n); };
function menuGarage(mot = '') {
  ouvrirPanneau('Garage', `${mot ? `${mot} · ` : ''}Tu as ${montant(banque.solde)} · monnaie fictive du jeu, à gagner dans les défis · Échap pour fermer`, Object.keys(PRIX).map((id) => {
    const v = VOITURES[id], a = banque.possede(id), manque = PRIX[id] - banque.solde;
    return {
      titre: v.nom,
      lignes: [`Vitesse ${jauge(v.vmax, 73)} ${Math.round(v.vmax * 3.6)} km/h`, `Accélération ${jauge(v.accel, 28)}`, `Tenue de route ${jauge(v.adherence, 9)}`,
        a ? '✔ À toi : la faire livrer' : manque > 0 ? `🔒 ${montant(PRIX[id])} · il te manque ${montant(manque)}` : `Acheter pour ${montant(PRIX[id])}`],
      action: () => {
        if (!a && !banque.acheter(id)) return menuGarage(`Pas assez pour la ${v.nom}`);
        fermerPanneau();
        livrer(id);
        dire(a ? `${v.nom} livrée !` : `La ${v.nom} est à toi !`, 5);
      },
    };
  }));
  // survoler ou parcourir une carte expose la voiture sur le plateau
  const ids = Object.keys(PRIX), cartes = [...$('#cartes').children];
  const voir = (i) => {
    cartes.forEach((b, k) => b.classList.toggle('vue', k === i));
    decor.exposer(modeles[`voiture_${ids[i]}`]);
  };
  cartes.forEach((b, i) => { b.onpointerenter = b.onfocus = () => { if (!b.classList.contains('vue')) voir(i); }; });
  $('#panneau').classList.add('salon');
  document.body.classList.add('au-salon');
  voir(Math.max(0, ids.findIndex((id) => !banque.possede(id))));
}
// la voiture arrive sous le joueur, ou sur la rue la plus proche s'il est à pied
function livrer(id) {
  const avant = joueur.voiture, p = joueur.modele.position;
  let x = p.x, z = p.z, cap = avant?.cap ?? 0;
  if (!avant) {
    const ecart = (v) => ville.rues.reduce((a, b) => (Math.abs(b - v) < Math.abs(a - v) ? b : a)), rx = ecart(x), rz = ecart(z);
    if (Math.abs(rx - x) < Math.abs(rz - z)) x = rx - 3.5; else { z = rz + 3.5; cap = Math.PI / 2; }
  }
  const vieille = voitures.find((v) => v.achetee === id);
  if (vieille) { scene.remove(vieille.modele); voitures.splice(voitures.indexOf(vieille), 1); }
  if (avant && avant !== vieille) {
    const [gx, gy, gz] = placeLibre();
    avant.modele.position.set(gx, gy, gz);
    avant.vx = avant.vz = 0;
  }
  for (const v of voitures) if (Math.hypot(v.modele.position.x - x, v.modele.position.z - z) < 4.5) v.modele.position.set(...placeLibre());
  const c = ajouterVoiture(id, x, z, cap);
  c.achetee = id;
  joueur.voiture = c;
  joueur.modele.visible = false;
  joueur.modele.position.copy(c.modele.position);
  placee = false;
}
function menuDefis() {
  const ors = DEFIS.filter((d) => palmares[d.id]?.medaille === 3).length, proche = defiProche();
  ouvrirPanneau('Défis', `${ors}/${DEFIS.length} médailles d’or · touches 1 à ${DEFIS.length} pour choisir, Échap pour fermer`, DEFIS.map((d) => {
    const p = palmares[d.id];
    return {
      titre: `${d.nom} ${MEDAILLES[p?.medaille ?? 0]}`,
      lignes: [d.texte, objectifs(d), `Médaille d’or : ${montant(gain(d.id, 3))}`, p ? `Record : ${format(d, p.record)}` : 'Jamais terminé'],
      action: () => lancerDefi(d.id),
    };
  }));
  if (proche) $('#cartes').children[DEFIS.indexOf(proche)].focus();
}

// à pied, le pilote prend la voiture libre la plus proche
function voitureDuJoueur() {
  if (joueur.voiture) return joueur.voiture;
  const d = (v) => v.modele.position.distanceToSquared(joueur.modele.position);
  const libre = voitures.filter((v) => !v.ia).reduce((a, b) => (d(b) < d(a) ? b : a));
  joueur.voiture = libre;
  joueur.modele.visible = false;
  return libre;
}

function lancerDefi(id) {
  if (course) nettoyerCourse();
  fermerPanneau();
  const defi = DEFIS.find((d) => d.id === id), trace = traces[id], c = voitureDuJoueur();
  if (defi.type !== 'chrono') { // rues fermées à la circulation
    circulation = voitures.filter((v) => v.ia);
    for (const v of circulation) { v.modele.visible = false; voitures.splice(voitures.indexOf(v), 1); }
  }
  // dégage la piste des voitures abandonnées sur le tracé
  for (const v of voitures) {
    if (v === c || v.ia) continue;
    const q = v.modele.position;
    if (!trace.pts.some((p) => Math.abs(p.x - q.x) < 5.2 && Math.abs(p.z - q.z) < 5.2)) continue;
    q.set(...placeLibre());
    v.vx = v.vz = 0;
  }
  const rivaux = Object.keys(RIVAUX).filter((n) => n !== joueur.id).slice(0, defi.rivaux ?? 0).map((pilote, k) => {
    const [type, teinte] = RIVAUX[pilote];
    const r = creerRival(trace, defi.force * (1 - k * 0.035), k);
    const v = ajouterVoiture(type, r.x, r.z, r.cap, teinte);
    v.rival = pilote;
    return { pilote, r, v };
  });
  const place = grille(rivaux.length), p = situer(trace, place.s, rivaux.length ? place.decalage : 0);
  c.modele.position.set(p.x, 0, p.z);
  c.modele.rotation.set(0, p.cap, 0);
  Object.assign(c, { cap: p.cap, vx: 0, vz: 0, braquage: 0, nitro: 1, choc: false });
  joueur.modele.position.copy(c.modele.position);
  course = { defi, trace, rivaux, points: trace.noeuds, i: 1, t: 0, decompte: 3.6, score: 0, serie: 0, calme: 0, nuitAvant: decor.estNuit() };
  if (defi.nuit) decor.mettreNuit(true);
  placee = false;
  demarrerSon();
  course.cine = creerCinematique({ scene, trace, joueur, rivaux, personnes, ville, hauteurSol, collision, niveau: decor.niveau(), sons, effets, eclairer: decor.eclairer });
  $('#cinema b').textContent = defi.nom;
  $('#cinema span').textContent = [joueur.id, ...rivaux.map((r) => r.pilote)].map((n) => PILOTES[n].nom).join('  ·  ');
  dire(defi.nom, 4);
}
const placeLibre = () => {
  for (const [x, z] of [...ville.garees, [-20, 12], [20, 12]]) {
    if (!voitures.some((v) => Math.hypot(v.modele.position.x - x, v.modele.position.z - z) < 5)) return [x, 0.05, z];
  }
  return [0, 0.145, -4];
};

function nettoyerCourse() {
  course.cine.retirer();
  for (const { v } of course.rivaux) {
    scene.remove(v.modele);
    voitures.splice(voitures.indexOf(v), 1);
  }
  voitures.push(...circulation);
  circulation = [];
  if (course.defi.nuit) decor.mettreNuit(course.nuitAvant);
  course = null;
  balise.visible = fleche.visible = false;
}
function finCourse(texte) {
  nettoyerCourse();
  dire(texte, 4);
}

// valeur : place (course), secondes, points ou km/h selon l'épreuve
function terminerDefi(valeur) {
  const { defi, trace, t, rivaux } = course, estCourse = defi.type === 'course';
  const m = medaille(defi, valeur, trace.seuils), mesure = estCourse ? t : valeur;
  const ancien = palmares[defi.id], mieux = defi.type === 'derive' || defi.type === 'radar' ? (a, b) => a > b : (a, b) => a < b;
  const record = !ancien || mieux(mesure, ancien.record);
  palmares[defi.id] = { medaille: Math.max(m, ancien?.medaille ?? 0), record: record ? mesure : ancien.record };
  try { localStorage.setItem(CLE, JSON.stringify(palmares)); } catch { /* partie non sauvegardée */ }
  const prime = gain(defi.id, m, record);
  banque.crediter(prime);
  const titre = estCourse ? (valeur === 1 ? 'Victoire !' : `${valeur}e sur ${rivaux.length + 1}`) : format(defi, valeur);
  const premier = rivaux.filter((x) => x.r.temps !== null).sort((a, b) => a.r.temps - b.r.temps)[0];
  nettoyerCourse();
  joueur.voiture.vx *= 0.3;
  joueur.voiture.vz *= 0.3;
  const details = [m ? `${MEDAILLES[m]} Médaille ${['', 'de bronze', 'd’argent', 'd’or'][m]}` : 'Pas de médaille cette fois', prime ? `+${montant(prime)}` : '', estCourse ? `Temps ${chrono(t)}` : '',
    record ? 'Nouveau record !' : `Record ${format(defi, ancien.record)}`,
    premier && valeur > 1 ? `Vainqueur : ${PILOTES[premier.pilote].nom} en ${chrono(premier.r.temps)}` : ''].filter(Boolean).join(' · ');
  ouvrirPanneau(`${defi.nom} : ${titre}`, details, [
    { titre: 'Rejouer', action: () => lancerDefi(defi.id) },
    { titre: 'Autres défis', action: menuDefis },
    { titre: 'Garage', lignes: [`Tu as ${montant(banque.solde)}`], action: () => menuGarage() },
    { titre: 'Continuer en ville', action: fermerPanneau },
  ]);
}

const progres = () => {
  const [x, z] = course.points[Math.min(course.i, course.points.length - 1)], p = joueur.modele.position;
  return course.trace.portes[Math.min(course.i, course.points.length - 1)] - Math.hypot(p.x - x, p.z - z);
};
const placeJoueur = () => 1 + course.rivaux.filter(({ r }) => r.temps !== null || r.s > progres()).length;

const fleche = new THREE.Mesh(new THREE.ConeGeometry(0.32, 1.1, 4).rotateX(Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x22e5ff }));
fleche.visible = false;
scene.add(fleche);

function etapeDefi(dt, vitesse) {
  const { defi } = course, c = joueur.voiture, pos = joueur.modele.position;
  const intro = course.cine.active;
  course.cine.avancer(dt, course.decompte);
  if (intro) { c.choc = false; return; }
  if (course.decompte > 0) {
    const avantBip = Math.ceil(course.decompte);
    course.decompte -= dt;
    if (Math.ceil(course.decompte) !== avantBip) bip(course.decompte > 0 ? 440 : 880);
    c.choc = false;
    return;
  }
  course.t += dt;
  course.decompte -= dt;
  const s = progres();
  for (const { r, v } of course.rivaux) {
    const cap = v.cap;
    r.avancer(dt, course.t, s);
    v.modele.position.set(r.x, hauteurSol(r.x, r.z), r.z);
    v.cap = v.modele.rotation.y = r.cap;
    v.vx = Math.sin(r.cap) * r.v;
    v.vz = Math.cos(r.cap) * r.v;
    const braque = Math.max(-1, Math.min(1, Math.sin(r.cap - cap) * 14));
    v.roues.forEach((o, k) => { if (o) { o.rotation.x += (r.v / v.rayon) * dt; o.rotation.y = k < 2 ? braque * 0.4 : 0; } });
  }

  if (defi.type === 'derive') {
    const glisse = Math.abs(c.glisse ?? 0);
    if (c.choc) { if (course.serie > 50) dire('Choc : série perdue', 1.5); course.serie = 0; }
    else if (glisse > 3.5 && Math.abs(vitesse) > 5) { course.serie += glisse * 14 * dt * (1 + Math.min(2, course.serie / 800)); course.calme = 0; }
    else if (course.serie && (course.calme += dt) > 1) { course.score += Math.round(course.serie); dire(`+${Math.round(course.serie)}`, 1.5); course.serie = 0; }
    c.choc = false;
    if (course.t >= defi.duree) terminerDefi(course.score + Math.round(course.serie));
    return;
  }

  const [x, z] = course.points[course.i];
  balise.position.set(x, 7, z);
  balise.visible = fleche.visible = true;
  fleche.position.set(pos.x, 2.9, pos.z);
  fleche.rotation.y = Math.atan2(x - pos.x, z - pos.z);
  if (Math.hypot(pos.x - x, pos.z - z) >= 13) return;
  if (course.i < course.points.length - 1) { course.i++; bip(660); return; }
  if (defi.type === 'radar') terminerDefi(Math.round(Math.abs(vitesse) * 3.6));
  else if (defi.type === 'chrono') terminerDefi(course.t);
  else terminerDefi(1 + course.rivaux.filter(({ r }) => r.temps !== null).length);
}

function texteDefi() {
  const { defi, i, points, t } = course, porte = `Porte ${i}/${points.length - 1}`;
  if (defi.type === 'derive') return `💨 ${course.score} pts${course.serie > 1 ? ` + ${Math.round(course.serie)}` : ''} · reste ${Math.max(0, defi.duree - t).toFixed(0)} s`;
  if (defi.type === 'radar') return `📸 Fonce ! ${chrono(t)}`;
  if (defi.type === 'chrono') return `⏱ ${chrono(t)} · ${porte}`;
  const n = defi.portes.length, tour = defi.boucle ? ` · Tour ${Math.min(defi.tours, Math.floor((i - 1) / n) + 1)}/${defi.tours}` : '';
  return `🏁 ${placeJoueur()}${placeJoueur() === 1 ? 'er' : 'e'}/${course.rivaux.length + 1}${tour} · ${porte} · ${chrono(t)}`;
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
let audio, sons, moteur, second, volume, muet = false;
function bip(f) {
  if (!audio || muet) return;
  const o = audio.createOscillator(), g = audio.createGain(), t = audio.currentTime;
  o.frequency.value = f;
  g.gain.setValueAtTime(0.12, t);
  g.gain.exponentialRampToValueAtTime(0.001, t + 0.25);
  o.connect(g).connect(audio.destination);
  o.start(t);
  o.stop(t + 0.25);
}
function son(regime, coupe = false) {
  if (!audio) return;
  sons.regler(muet || pause);
  if (course?.cine.active) coupe = true;
  second.frequency.setTargetAtTime((45 + regime * 160) * 0.5, audio.currentTime, 0.05);
  moteur.frequency.setTargetAtTime(45 + regime * 160, audio.currentTime, 0.05);
  volume.gain.setTargetAtTime(coupe || muet || !joueur.voiture ? 0 : 0.03 + Math.min(regime, 1) * 0.04, audio.currentTime, 0.1);
}
function demarrerSon() {
  if (audio) return;
  audio = new AudioContext();
  sons = creerSons(audio);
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
  if (annonce && /^(Enter|Space|Escape)$/.test(e.code)) { e.preventDefault(); finirAnnonce(); return; }
  if (!joueur) return;
  if (pause) {
    const n = /^(Digit|Numpad)([1-9])$/.exec(e.code)?.[2];
    if (n) $('#cartes').children[n - 1]?.click();
    else if (e.code === 'Escape' || e.code === 'KeyC') fermerPanneau();
    return;
  }
  if (e.code.startsWith('Arrow') || e.code === 'Space') e.preventDefault();
  if (course?.cine.active) { if (/^(Enter|Space|Escape)$/.test(e.code)) course.cine.passer(); if (e.code !== 'KeyM') return; }
  demarrerSon();
  appuyer(e.code);
});
addEventListener('keyup', (e) => touches.delete(e.code));
$('#cinema').onclick = () => course?.cine.passer();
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
  for (const [x, z, dx, dz] of grands) if (Math.abs(x - pos.x) < 125 + dx && Math.abs(z - pos.z) < 125 + dz) ctx.fillRect((x - dx) * e, (z - dz) * e, 2 * dx * e, 2 * dz * e);
  const point = (p, couleur, r) => {
    ctx.fillStyle = couleur;
    ctx.beginPath();
    ctx.arc(p.x * e, p.z * e, r, 0, 7);
    ctx.fill();
  };
  voitures.forEach((c) => point(c.modele.position, c.rival ? '#ff2d55' : '#ff8a1e', c.rival ? 6 : 4));
  if (!course) DEFIS.forEach((d) => point(traces[d.id].anneau.position, '#ffe14d', 6));
  pietons.forEach((p) => point(p.modele.position, '#7dff8a', 2));
  if (course && balise.visible) {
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
  if (neuves.has('KeyC')) {
    neuves.clear();
    if (course) finCourse('Défi abandonné.');
    else return menuDefis();
  }
  if (neuves.has('KeyG')) {
    if (course) dire('Termine le défi avant de passer au garage', 2);
    else { menuGarage(); return neuves.clear(); }
  }
  if (neuves.has('KeyM')) muet = !muet;
  if (neuves.has('KeyP')) dire(`Qualité ${decor.basculerQualite()}`, 2);
  if (neuves.has('KeyL')) {
    const nom = decor.changerAmbiance();
    dire(nom ? `Ambiance ${nom}` : 'Ambiances : à partir de la qualité haute (touche P)', 2);
  }
  if (neuves.has('KeyN')) dire(decor.basculerHeure() ? 'Nuit' : 'Fin de journée', 2);
  const c = joueur.voiture;
  if (neuves.has('KeyR') && c && course && course.defi.type !== 'derive') {
    const p = situer(course.trace, Math.max(grille(0).s, course.trace.portes[course.i - 1] + 14));
    c.modele.position.set(p.x, 0, p.z);
    c.cap = p.cap;
    c.vx = c.vz = 0;
  } else if (neuves.has('KeyR') && c) { // retour au carrefour le plus proche
    const proche = (v) => ville.rues.reduce((a, b) => (Math.abs(b - v) < Math.abs(a - v) ? b : a));
    c.modele.position.set(proche(c.modele.position.x), 0, proche(c.modele.position.z));
    c.vx = c.vz = 0;
  }
  neuves.clear();

  let vitesse = 0;
  if (c) {
    if (course?.decompte > 0) c.modele.rotation.set(0, c.cap, 0);
    else vitesse = conduire(c, dt);
    joueur.modele.position.copy(c.modele.position);
  } else marcher(dt);

  const gens = [...voitures, ...pietons, joueur];
  for (const v of voitures) {
    if (v.ia) trafic.avancer(v, dt, temps, gens);
    v.modele.visible = v.modele.position.distanceToSquared(camera.position) < 170 ** 2;
    const pilote = v === c ? joueur.id : v.rival;
    if (v.conducteur) v.conducteur.visible = !!v.ia && !pilote;
    if (v.conducteur && v.auVolant?.id !== pilote) { // un vrai personnage tient le volant
      v.auVolant?.corps.modele.removeFromParent();
      v.auVolant = pilote ? { id: pilote, corps: auVolant(personnes[pilote], v.conducteur) } : null;
      if (pilote) v.conducteur.parent.add(v.auVolant.corps.modele);
    }
    if (v.auVolant && v.modele.visible) v.auVolant.corps.mixeur.update(dt);
  }
  decor.reglerFeux((axeFeu) => etatFeu(axeFeu, temps));

  for (const p of pietons) {
    const loin = p.modele.position.distanceTo(camera.position);
    p.modele.visible = loin < 110;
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
    pos.x += (dx / d) * p.allure * dt;
    pos.z += (dz / d) * p.allure * dt;
    // au loin, les poses sont calculées moins souvent
    if (p.modele.visible) animer(p, p.allure, dt, loin < 25 ? 0 : loin < 55 ? 0.05 : 0.12);
  }

  if (course) etapeDefi(dt, vitesse);
  if (pause) return; // le défi vient de se terminer
  const compte = $('#decompte'), d0 = course?.decompte ?? -9;
  compte.hidden = d0 < -0.9 || !!course?.cine.active;
  compte.textContent = d0 > 0 ? Math.min(3, Math.ceil(d0)) : 'PARTEZ !';
  for (const d of DEFIS) traces[d.id].anneau.visible = !course;

  // reflets, fumée, traces de pneus et flammes
  if (c !== voitureReflet) decor.refleter((voitureReflet = c)?.modele ?? null);
  if (c) {
    decor.freiner(c.modele, touches.has('Space') || (avance() < 0 && vitesse > 1) || course?.decompte > 0);
    const allure = Math.hypot(c.vx, c.vz), depart = avance() > 0 && allure < 7 && !(course?.decompte > 0);
    const patine = allure > 1 && (Math.abs(c.glisse ?? 0) > 3.2 || (touches.has('Space') && allure > 6) || depart);
    if (!course?.cine.active) {
      effets.voiture(c, dt, { patine, nitro: nitroDemandee() && avance() > 0 && c.nitro > 0.01 });
      sons?.pneus(patine ? 0.32 : 0);
    }
  }
  effets.avancer(dt, decor.estNuit(), innerHeight);

  // caméra de poursuite
  const cap = c ? c.cap : joueur.cap, recul = c ? 6.8 : 5, hauteur = c ? 2.5 : 2.8;
  const pos = joueur.modele.position;
  voulue.set(pos.x - Math.sin(cap) * recul, hauteur, pos.z - Math.cos(cap) * recul);
  // la caméra se rapproche plutôt que d'entrer dans un immeuble
  for (let k = 1; k <= 10; k++) {
    const x = pos.x + ((voulue.x - pos.x) * k) / 10, z = pos.z + ((voulue.z - pos.z) * k) / 10;
    if (!grands.some(([ox, oz, dx, dz]) => Math.abs(x - ox) < dx + 0.4 && Math.abs(z - oz) < dz + 0.4)) continue;
    voulue.lerpVectors(pos, voulue, Math.max(0.15, (k - 1) / 10)).setY(hauteur);
    break;
  }
  if (placee) camera.position.lerp(voulue, 1 - Math.exp(-7 * dt));
  else { camera.position.copy(voulue); placee = true; }
  const secousse = c ? Math.max(0, Math.abs(vitesse) - 35) * 0.0016 : 0;
  camera.position.x += (Math.random() - 0.5) * secousse;
  camera.position.y += (Math.random() - 0.5) * secousse;
  camera.lookAt(cible.set(pos.x, 1.5, pos.z));
  decor.suivre(pos, c);
  camera.fov = 65 + (c ? Math.min(20, Math.abs(vitesse) * 0.28) : 0);
  camera.updateProjectionMatrix();
  if (course?.cine.active) { decor.suivre(course.cine.cadrer(camera), c); course.cine.cadrer(camera); placee = false; }

  finMessage -= dt;
  $('#info').textContent = [`${PILOTES[joueur.id].nom} · ${montant(banque.solde)}`,
    course ? texteDefi() : 'C : défis · G : garage', finMessage > 0 ? message : ''].filter(Boolean).join('\n');
  const proche = !c && voitureProche();
  $('#invite').hidden = !proche;
  if (proche) $('#invite').textContent = `E : monter dans la ${proche.nom}`;
  const defiIci = defiProche();
  if (defiIci) {
    $('#invite').hidden = false;
    $('#invite').textContent = `C : relever le défi « ${defiIci.nom} »`;
  }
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

let avant = performance.now(), precedent = avant, vueLibre = null;
rendu.setAnimationLoop((maintenant) => {
  const dt = Math.max(0, Math.min(0.05, (maintenant - avant) / 1000));
  avant = maintenant;
  temps += dt;
  if (joueur) { if (!pause) etape(dt); }
  else if (annonce) { if (!annonce.avancer((maintenant - precedent) / 1000)) finirAnnonce(); }
  else if (enseigne) { // survol du front de mer derrière le menu
    const a = maintenant / 16000;
    camera.position.set(205 + Math.sin(a) * 12, 13, 60 + Math.cos(a * 0.7) * 50);
    camera.lookAt(120, 12, 0);
    decor.suivre(new THREE.Vector3(170, 0, 30), null);
    enseigne.animer(temps - enseigne.depuis);
    enseigne.caler(camera, $($('#accueil').hidden ? '#menu h1' : '#accueil h1'), temps);
  }
  // le logo du menu suit la caméra : sans déplacement à l'écran, pas de flou
  if (enseigne && !joueur) { enseigne.objet.visible = !annonce; decor.flouter(!!annonce); }
  if (vueLibre) { // cadrage imposé par les captures
    camera.position.fromArray(vueLibre[0]);
    camera.lookAt(...vueLibre[1]);
    decor.suivre(new THREE.Vector3(...vueLibre[0]), null);
  }
  if (!ville) return;
  const baisse = joueur && decor.surveiller((maintenant - precedent) / 1000);
  precedent = maintenant;
  if (baisse) dire(`Qualité ${baisse} pour rester fluide`, 3);
  decor.dessiner(temps);
});

// accès pour les tests automatiques
window.__jeu = { get joueur() { return joueur; }, get course() { return course; }, voitures, pietons, rendu, decor, touches, traces, banque, garage: () => menuGarage(), menu: () => menuDefis(), get pause() { return pause; },
  // avance la partie de n pas sans rien dessiner ; pilote(jeu) peut agir avant chaque pas
  simuler(n, dt = 1 / 60, pilote) {
    for (let k = 0; k < n && !pause; k++) { pilote?.(this); temps += dt; etape(dt); }
  },
  get annonce() { return annonce; }, lancerAnnonce, finirAnnonce,
  set vue(v) { vueLibre = v; } };

charger().catch((e) => { $('#etat').textContent = `Erreur de chargement : ${e.message}`; });
