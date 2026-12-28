// Bande-annonce d'ouverture, jouée en direct par le moteur du jeu et montée sur sa musique (120 à la minute).
import * as THREE from 'three';
import { situer } from './defis.js';
import { creerSons } from './sons.js';
import { creerEnseigne, lueurSol } from './enseigne.js';
import { auVolant, charger, Personne } from './personnages.js';

const doux = (t) => { const x = Math.max(0, Math.min(1, t)); return x * x * (3 - 2 * x); };
const EQUIPE = [['rafa', -6, 'mains'], ['ines', -2, 'regarde'], ['tao', 2, 'attente'], ['jo', 6, 'parle']];
const DUREES = { ville: 4, garage: 2, pilote: 1, chauffe: 2, course: 2, derive: 3, foule: 2, noir: 2, nuit: 2, salon: 4 / 3, titre: 6 };

// ------------------------------------------------------------ musique et bruitages
// Tout est programmé d'avance sur l'horloge audio ; la même partition sert à un rendu hors ligne.
export function partition(audio) {
  const s = creerSons(audio), o = audio.currentTime + 0.08, T = 0.5;
  const re = 36.71, demi = (n) => re * 2 ** (n / 12);
  const basses = [0, 0, 5, 5, -4, -4, 7, 7], accords = { 0: [0, 3, 7], 5: [5, 8, 12], '-4': [-4, 0, 3], 7: [7, 10, 14] };
  const motif = [0, 2, 1, 0, 2, 1, 2, 0, 1, 2, 0, 1, 2, 2, 1, 0];
  const nappe = (t, d, n, f) => accords[n].forEach((k, i) => s.note(o + t, d, demi(k + 24), f, { type: 'sawtooth', coupe: 900, attaque: d * 0.4, cote: (i - 1) * 0.6 }));
  nappe(0, 4, 0, 0.035); nappe(4, 4, -4, 0.035); nappe(8, 4, 7, 0.04);
  for (let t = 0; t < 4; t += 1) { s.tambour(o + t, 0.5); s.tambour(o + t + 0.22, 0.25); }
  for (let t = 4; t < 10; t += T) s.tambour(o + t, 0.45);
  for (let t = 6; t < 10; t += T / 2) s.souffle(o + t, 0.05, 9000, 7000, 0.05, 0.3);
  s.souffle(o + 2, 2, 400, 5000, 0.06);
  s.souffle(o + 9.5, 2.4, 300, 7000, 0.13);
  const plein = (a, b, basse = true) => {
    for (let t = a, k = 0; t < b - 0.01; t += T / 4, k++) {
      const n = basses[Math.floor(t / 2) % 8];
      if (k % 4 === 0) s.tambour(o + t, 0.62);
      if (k % 8 === 4) s.claque(o + t, 0.32);
      if (k % 4 === 2) s.souffle(o + t, 0.07, 9500, 8000, 0.09, 0.25);
      if (basse && k % 4) s.note(o + t, 0.11, demi(n + (k % 16 === 14 ? 12 : 0)), 0.2, { type: 'sawtooth', coupe: 420 + 260 * ((k * 5) % 7) / 6 });
      s.note(o + t, 0.13, demi(accords[n][motif[k % 16]] + 36 + (k % 16 > 11 ? 12 : 0)), 0.04, { type: 'square', coupe: 2400, cote: Math.sin(k) * 0.6 });
    }
  };
  s.impact(o + 12); plein(12, 23);
  nappe(23, 2, -4, 0.03); s.tambour(o + 23, 0.5); s.tambour(o + 24, 0.5); s.souffle(o + 23.4, 1.6, 300, 8000, 0.15);
  s.impact(o + 25); plein(25, 33); plein(33, 37, false);
  s.souffle(o + 35.5, 1.5, 300, 8000, 0.13);
  s.impact(o + 37); nappe(37, 5, 0, 0.06);
  // voitures et public
  s.moteur(o + 4, [[0.2, 0.35, 0.4], [0.9, 0.5, 0.6]], 48, -0.3, 0.12);
  s.moteur(o + 10, [[0.1, 0.4, 0.7], [0.7, 1.2, 1]], 50, 0.2, 0.15);
  s.moteur(o + 12, [[0, 1.8, 0.75], [2.1, 1.8, 0.9], [4.2, 1.3, 1]], 52, 0, 0.1);
  s.moteur(o + 18, [[0, 0.8, 0.8], [1, 1.8, 0.95]], 58, -0.2, 0.09);
  s.moteur(o + 25, [[0, 1.8, 0.7], [2.1, 1.8, 0.85], [4.2, 1.8, 0.95], [6.2, 1.6, 1]], 60, 0.1, 0.1);
  s.moteur(o + 37.4, [[0, 0.5, 0.5], [0.9, 1.1, 0.9]], 44, 0, 0.13);
  for (const [t, v] of [[10.2, 0.45], [12, 0], [18, 0.4], [20.8, 0]]) s.pneus(v, o + t);
  for (const [t, v] of [[20.6, 0.75], [23, 0], [40, 0.35], [42, 0]]) s.foule(v, 0.25, o + t);
  s.corne(o + 21.2);
  return o;
}

export function creerAnnonce({ scene, decor, effets, camera, creerVoiture, oterVoiture, modeles, personnes, traces, hauteurSol, circulation }) {
  const cadre = document.querySelector('#annonce'), titre = cadre.querySelector('b'), sous = cadre.querySelector('span'), rideau = cadre.querySelector('u');
  const groupe = new THREE.Group(), P = new THREE.Vector3(), C = new THREE.Vector3(), lueur = new THREE.Vector3();
  scene.add(groupe);
  const nuitAvant = decor.estNuit();

  // ------------------------------------------------ acteurs
  const auto = (type, pilote) => {
    const v = creerVoiture(type, 0, -400, 0);
    if (v.conducteur) {
      v.conducteur.visible = false;
      const p = auVolant(personnes[pilote], v.conducteur);
      v.conducteur.parent.add(p.modele);
    }
    v.modele.visible = false;
    return v;
  };
  const jour = [auto('comete', 'ines'), auto('mistral', 'tao'), auto('buffle', 'rafa')];
  const nuit = [auto('zenith', 'ines'), auto('orage', 'jo'), auto('ponant', 'tao')];
  const toutes = [...jour, ...nuit];
  const equipe = EQUIPE.map(([id, x, geste]) => {
    const p = new Personne(personnes[id]);
    p.modele.position.set(x, hauteurSol(x, 8), 8);
    p.geste = geste;
    if (decor.niveau()) charger(`${id}_pres`).then((s) => { p.habiller(s); p.jouer(geste, 0); p.mixeur.update(1); }).catch(() => { /* la version légère suffit */ });
    p.jouer(geste, 0);
    p.mixeur.update(1);
    groupe.add(p.modele);
    return p;
  });
  const bord = 8, foule = [];
  ['passant1', 'jo', 'passant2', 'rafa', 'passant4', 'tao', 'passant1', 'passant3', 'passant2', 'ines', 'passant4', 'passant3'].forEach((n, k) => {
    const p = new Personne(personnes[n], k % 5), q = situer(traces.boucle, 27 + k * 1.05, bord + 0.8 + (k % 3 === 1 ? 0.9 : 0));
    p.modele.position.set(q.x, hauteurSol(q.x, q.z), q.z);
    p.modele.rotation.y = q.cap + Math.PI / 2;
    p.jouer(['ovation', 'mains', 'danse', 'ovation', 'salut'][k % 5], 0);
    p.mixeur.update(k * 0.7);
    groupe.add(p.modele);
    foule.push(p);
  });

  // logo au néon posé derrière la voiture du dernier plan, et lueur de tuning sous la caisse
  const enseigne = creerEnseigne(modeles.titre), dessous = lueurSol(4.6, 7.4, 0xff1f8f, 1.6);
  enseigne.objet.visible = dessous.visible = false;
  groupe.add(enseigne.objet, dessous);

  // ------------------------------------------------ mise en scène
  const placer = (v, trace, s, lateral, allure, dt) => {
    const q = situer(trace, s, lateral);
    v.modele.position.set(q.x, 0, q.z);
    v.cap = q.cap;
    v.modele.rotation.set(0, q.cap, 0);
    v.vx = Math.sin(q.cap) * allure;
    v.vz = Math.cos(q.cap) * allure;
    v.roues.forEach((r) => { if (r) { r.rotation.x += (allure / v.rayon) * dt; r.rotation.y = 0; } });
    return q;
  };
  // point autour d'une voiture : x à gauche, z devant
  const pres = (v, x, y, z, but) => { const p = v.modele.position; return but.set(p.x + Math.sin(v.cap) * z + Math.cos(v.cap) * x, y, p.z + Math.cos(v.cap) * z - Math.sin(v.cap) * x); };
  const peloton = (liste, trace, s0, allure, ecarts) => (t, dt) => liste.forEach((v, i) => {
    const [recul, cote, gain] = ecarts[i];
    placer(v, trace, s0 - recul + (allure + gain) * t, cote + Math.sin(t * 1.3 + i) * 0.25, allure + gain, dt);
  });
  const diurne = (s0, allure = 38) => peloton(jour, traces.boucle, s0, allure, [[0, 2, 0], [6.5, -1.6, 2.5], [13, 2.4, 1.5]]);
  const nocturne = (s0, allure = 42) => peloton(nuit, traces.nuit, s0, allure, [[0, -2, 0], [6, 1.9, 2], [13, -2.2, 1.5]]);
  const carrefour = { x: 31, z: 31 };

  const plans = [];
  const plan = (type, options) => plans.push({ d: DUREES[type], voitures: [], fov: 45, ...options });
  plan('ville', { fov: 48, titre: 'Une ville au bord de l’eau', trafic: true, cam: (u) => { P.set(214 - 22 * doux(u), 27 - 15 * doux(u), 118 - 62 * u); C.set(140, 9, 10 - 40 * u); } });
  plan('garage', { fov: 36, titre: 'Quatre pilotes', cam: (u) => { P.set(-9.5 + 5 * u, 0.75, 9.6); C.set(-1.5 + 5 * u, 0.9, 2); }, gens: false });
  EQUIPE.forEach(([id, x], i) => plan('pilote', { fov: 28, nom: id, seul: i, cam: (u) => { // cadré sur le visage, quelle que soit la taille
    equipe[i].corps.getObjectByName('Head').getWorldPosition(lueur);
    P.set(x + (i % 2 ? 0.8 : -0.8) * (1 - 0.35 * u), lueur.y + 0.04, 10.6 - 0.2 * u); C.set(x + (i % 2 ? 0.16 : -0.16), lueur.y - 0.1, 8); } }));
  plan('chauffe', { fov: 34, voitures: [jour[0]], fume: true, tremble: 0.006,
    joue: (t, dt) => { placer(jour[0], traces.boucle, 20, 2, 0, dt); jour[0].roues.forEach((r, k) => { if (r && k > 1) r.rotation.x += 65 * dt; }); },
    cam: (u) => { pres(jour[0], 3.3 - 0.5 * u, 0.42, -4.3 + 1.7 * doux(u), P); pres(jour[0], 0.4, 0.55, -0.9, C); } });
  plan('course', { fov: 58, titre: 'Six défis', voitures: jour, joue: diurne(22), tremble: 0.02, cam: (u) => { pres(jour[2], -1.6, 1.5, -6.4 + 1.2 * u, P); pres(jour[2], 0.6, 1, 14, C); } });
  plan('course', { fov: 40, voitures: jour, joue: diurne(22, 40), tremble: 0.014, cam: (u) => { pres(jour[0], 5.4 - 0.8 * u, 0.62, 2.6 - 2.2 * u, P); pres(jour[0], 0, 0.7, -1.2, C); } });
  plan('course', { fov: 44, voitures: jour, joue: diurne(18, 42), cam: () => { const q = situer(traces.boucle, 74, 6.6); P.set(q.x, 0.55, q.z); C.copy(jour[1].modele.position).setY(0.7); } });
  plan('derive', { fov: 38, titre: 'Aucune limite', voitures: [jour[1]], fume: true,
    joue: (t, dt) => {
      const a = 0.6 + t * 1.75, v = jour[1], R = 5.4;
      v.modele.position.set(carrefour.x + Math.sin(a) * R, 0, carrefour.z + Math.cos(a) * R);
      v.cap = a + Math.PI / 2 + 0.7;
      v.modele.rotation.set(0, v.cap, -0.03);
      v.vx = Math.cos(a) * 9.5; v.vz = -Math.sin(a) * 9.5;
      v.roues.forEach((r, k) => { if (r) { r.rotation.x += (k > 1 ? 60 : 22) * dt; r.rotation.y = k < 2 ? -0.5 : 0; } });
    },
    cam: (u) => { P.set(carrefour.x - 10.4 + 0.8 * u, 0.7 + 1.1 * u, carrefour.z + 4 - 6 * u); C.lerpVectors(jour[1].modele.position, carrefour, 0.15).setY(0.7); } });
  plan('foule', { fov: 40, foule: true, cam: (u) => { const a = situer(traces.boucle, 24 + 7 * u, 3.4), b = situer(traces.boucle, 29.5 + 4 * u, bord + 1.2); P.set(a.x, 1.55, a.z); C.set(b.x, 1.3, b.z); } });
  plan('noir', { noir: true, titre: 'Et quand la nuit tombe…', nuit: true, voitures: nuit, joue: nocturne(20, 1), cam: () => { pres(nuit[0], 3, 1, 6, P); pres(nuit[0], 0, 0.6, 0, C); } });
  plan('nuit', { fov: 42, nuit: true, voitures: nuit, joue: nocturne(24), tremble: 0.016, cam: (u) => { pres(nuit[0], 4.6 - 0.8 * u, 0.55, 4.4 - 1.6 * u, P); pres(nuit[0], 0.2, 0.75, -2.5, C); }, lampe: 1 });
  plan('nuit', { fov: 60, nuit: true, titre: 'La ville est à toi', voitures: nuit, joue: nocturne(24, 44), nitro: true, tremble: 0.024, cam: (u) => { pres(nuit[1], 0.7, 1.75, -6.2 + 0.8 * u, P); pres(nuit[1], -0.6, 0.9, 12, C); } });
  plan('nuit', { fov: 34, nuit: true, voitures: nuit, joue: nocturne(20, 46), tremble: 0.014, cam: (u) => { pres(nuit[0], -4.9, 0.55, -2 + 3 * u, P); pres(nuit[0], 0, 0.68, 0.4, C); }, lampe: -1 });
  plan('nuit', { fov: 50, nuit: true, voitures: nuit, joue: nocturne(22, 46), nitro: true, cam: (u) => { pres(nuit[1], -7 + 2 * u, 7.5 - 3 * doux(u), -11 + 4 * u, P); pres(nuit[1], 0, 0.5, 5, C); } });
  ['ponant', 'orage', 'zenith'].forEach((n, i) => plan('salon', { salon: n, titre: i < 2 ? 'Gagne tes courses' : 'Remplis ton garage' }));
  plan('titre', { fov: 40, nuit: true, voitures: [nuit[0]], logo: true, lampe: 1,
    joue: (t, dt) => {
      const v = nuit[0], q = placer(v, traces.nuit, 40, 0, 0, dt);
      dessous.position.set(q.x, 0.03, q.z);
      dessous.rotation.y = q.cap;
      pres(v, -0.6, 1.5, -5, enseigne.objet.position);
      enseigne.objet.rotation.set(0, q.cap + 0.2, 0);
      enseigne.objet.scale.setScalar(1.15);
      enseigne.animer(t - 0.25);
    },
    cam: (u) => { pres(nuit[0], 2.7 - 1.1 * u, 0.62 + 0.25 * u, 8.6 - 1.1 * u, P); pres(nuit[0], -0.2, 1.75, -2, C); } });
  const duree = plans.reduce((a, p) => a + p.d, 0);

  let t = 0, coupe = -1, audio = null, depart = 0, arretee = false;
  const roles = { rafa: ['Rafa', 'Le mécano'], ines: ['Inès', 'La pilote de nuit'], tao: ['Tao', 'Le roi du drift'], jo: ['Jo', 'La stratège'] };
  const traficVu = circulation().map((v) => [v, v.modele.visible]);
  document.body.classList.add('annonce');
  cadre.hidden = false;

  function entrer(p) {
    decor.exposer(p.salon ? modeles[`voiture_${p.salon}`] : null);
    if (!p.salon && decor.estNuit() !== !!p.nuit) decor.mettreNuit(!!p.nuit);
    for (const v of toutes) v.modele.visible = p.voitures.includes(v);
    for (const [v] of traficVu) v.modele.visible = !!p.trafic;
    equipe.forEach((g, i) => { g.modele.visible = p.seul === i; });
    foule.forEach((g) => { g.modele.visible = !!p.foule; });
    decor.refleter(p.voitures[0]?.modele ?? null);
    const [a, b] = p.nom ? roles[p.nom] : [p.titre ?? '', ''];
    titre.textContent = a;
    sous.textContent = b;
    cadre.classList.toggle('centre', !!p.noir);
    enseigne.objet.visible = dessous.visible = !!p.logo;
  }

  return {
    duree,
    get t() { return t; },
    get active() { return !arretee && t < duree; },
    // le son démarre dans le geste du joueur, sinon le navigateur le refuse
    sonoriser() { audio = new AudioContext(); depart = partition(audio); },
    avancer(dt) {
      // l'image suit la musique, même si la machine peine
      const vrai = audio?.state === 'running' ? audio.currentTime - depart : t + dt;
      const pas = Math.max(0, Math.min(0.5, vrai - t));
      t += pas;
      let reste = t, i = 0;
      while (i < plans.length - 1 && reste >= plans[i].d) reste -= plans[i++].d;
      const p = plans[i], u = Math.min(1, reste / p.d);
      if (i !== coupe) { coupe = i; entrer(p); }
      p.joue?.(reste, pas);
      for (const v of p.voitures) if (p.fume || p.nitro) effets.voiture(v, pas, { patine: !!p.fume, nitro: !!p.nitro });
      effets.avancer(pas, decor.estNuit(), innerHeight);
      if (p.seul !== undefined) equipe[p.seul].mixeur.update(pas);
      if (p.foule) foule.forEach((g) => g.mixeur.update(pas));
      // textes et fondus suivent la même horloge que l'image
      const parait = p.logo ? doux((reste - 0.3) / 0.7) : doux(reste / 0.25) * (plans[i + 1]?.titre === p.titre ? 1 : doux((p.d - reste) / 0.2));
      titre.parentElement.style.opacity = p.logo ? 0 : parait;
      titre.parentElement.style.transform = `translateX(${(1 - parait) * -20 + u * 10}px)`;
      rideau.style.opacity = p.noir ? 1 : Math.max(1 - t / 0.8, 1 - (duree - t) / 0.9, i && reste < 0.12 && !p.salon ? 0.5 * (1 - reste / 0.12) : 0, 0);
      rideau.style.background = i && !p.noir && t < duree - 1 ? '#fff' : '#000';
      if (p.cam) {
        p.cam(u, reste);
        camera.position.copy(P);
        if (p.tremble) { camera.position.x += Math.sin(t * 71) * p.tremble; camera.position.y += Math.sin(t * 93 + 1) * p.tremble; }
        camera.lookAt(C);
        camera.fov = p.fov * (innerWidth < innerHeight ? 1.45 : 1);
        camera.updateProjectionMatrix();
        const v = p.voitures[0];
        decor.suivre(v ? v.modele.position : C, p.logo ? null : v ?? null); // phares éteints : le néon éclaire seul
        if (p.lampe) decor.eclairer(pres(v, 2.6 * p.lampe, 2.4, 3.2, lueur), 26);
      }
      return t < duree;
    },
    arreter() {
      if (arretee) return;
      arretee = true;
      audio?.close();
      cadre.hidden = true;
      document.body.classList.remove('annonce');
      decor.exposer(null);
      decor.refleter(null);
      if (decor.estNuit() !== nuitAvant) decor.mettreNuit(nuitAvant);
      for (const [v, vu] of traficVu) v.modele.visible = vu;
      toutes.forEach(oterVoiture);
      groupe.removeFromParent();
      camera.fov = 65;
      camera.updateProjectionMatrix();
    },
  };
}
