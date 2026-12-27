// Avant chaque défi : la foule, les voitures qui chauffent les pneus, les visages, puis Le Phare donne le départ.
import * as THREE from 'three';
import { situer } from './defis.js';
import { Personne } from './personnages.js';

const FOULE = [12, 22, 32, 40]; // par niveau de qualité
const doux = (t) => { const x = Math.max(0, Math.min(1, t)); return x * x * (3 - 2 * x); };
const PUBLIC = ['ovation', 'mains', 'salut', 'danse', 'ovation'];
const LIGNE = 37; // place du Phare sur le tracé, en mètres

export function creerCinematique({ scene, trace, joueur, rivaux, personnes, ville, hauteurSol, collision, niveau, sons, effets, eclairer }) {
  const groupe = new THREE.Group(), gens = [], noms = ['passant1', 'passant2', 'passant3', 'passant4', 'rafa', 'jo', 'tao', 'ines'].filter((n) => n !== joueur.id && !rivaux.some((r) => r.pilote === n) && n !== 'passant3');
  scene.add(groupe);
  const point = (s, lateral, y, v = new THREE.Vector3()) => { const p = situer(trace, s, lateral); return v.set(p.x, y, p.z); };
  const bord = ville.route / 2;

  // ------------------------------------------------ la foule, sur les deux trottoirs
  for (let k = 0; k < FOULE[niveau]; k++) {
    const cote = k % 2 ? 1 : -1, rang = Math.floor(k / 2) % 3 === 2 ? 1 : 0;
    const s = 15 + ((k * 0.618) % 1) * 27, p = point(s, cote * (bord + 0.7 + rang * 0.95 + Math.random() * 0.3), 0);
    collision(p, 0.35);
    if (gens.some((g) => g.modele.position.distanceTo(p.setY(g.modele.position.y)) < 0.55)) continue;
    const g = new Personne(personnes[noms[k % noms.length]], Math.floor(k / noms.length + k) % 5);
    g.modele.position.set(p.x, hauteurSol(p.x, p.z), p.z);
    g.modele.rotation.y = situer(trace, s).cap + (cote > 0 ? 1 : -1) * (Math.PI / 2 - 0.25 + Math.random() * 0.5);
    g.modele.scale.setScalar(0.93 + Math.random() * 0.12);
    g.envie = PUBLIC[Math.floor(Math.random() * PUBLIC.length)];
    g.jouer(g.envie, 0);
    g.actions[g.envie].timeScale = 0.85 + Math.random() * 0.35;
    g.mixeur.update(Math.random() * 4);
    g.change = 2 + Math.random() * 4;
    groupe.add(g.modele);
    gens.push(g);
  }

  // ------------------------------------------------ Le Phare et ses deux bâtons lumineux
  const phare = new Personne(personnes.passant3), lampe = new THREE.MeshBasicMaterial({ color: 0xff2a18 });
  lampe.color.multiplyScalar(5);
  const batons = ['Left', 'Right'].map((c) => {
    const b = new THREE.Mesh(new THREE.CapsuleGeometry(0.028, 0.5, 4, 10), lampe), main = phare.corps.getObjectByName(`${c}Hand`);
    b.position.set(0, 0.09, 0.04);
    b.rotation.x = Math.PI / 2;
    b.position.z += 0.24;
    main.add(b);
    return main;
  });
  groupe.add(phare.modele);
  const bras = ['Left', 'Right'].map((c) => ['Arm', 'ForeArm', 'Hand'].map((o) => phare.corps.getObjectByName(c + o)));
  const A = new THREE.Vector3(), B = new THREE.Vector3(), Q = new THREE.Quaternion(), R = new THREE.Quaternion(), but = new THREE.Vector3();
  function tendre(os, suivant, direction, part) { // oriente un os vers une direction du monde
    os.updateWorldMatrix(true, true);
    A.setFromMatrixPosition(os.matrixWorld);
    B.setFromMatrixPosition(suivant.matrixWorld).sub(A).normalize();
    R.setFromUnitVectors(B, direction);
    os.getWorldQuaternion(Q).premultiply(R);
    os.quaternion.slerp(os.parent.getWorldQuaternion(R).invert().multiply(Q), part);
  }
  let lateral = -bord, leve = 0, fini = 0;
  function animerPhare(dt, t, decompte, parti) {
    const cap = situer(trace, LIGNE).cap, vers = parti ? -bord - 1.5 : 0, reste = vers - lateral;
    const vitesse = parti ? 4.6 : t > duree - 4.8 ? 2.6 : 0, pas = Math.sign(reste) * Math.min(Math.abs(reste), vitesse * dt), bouge = Math.abs(pas) > 1e-4;
    lateral += pas;
    point(LIGNE, lateral, 0, phare.modele.position);
    phare.modele.position.y = hauteurSol(phare.modele.position.x, phare.modele.position.z);
    const face = bouge ? cap + (pas > 0 ? -1 : 1) * Math.PI / 2 : cap + Math.PI;
    phare.modele.rotation.y += Math.atan2(Math.sin(face - phare.modele.rotation.y), Math.cos(face - phare.modele.rotation.y)) * Math.min(1, dt * 9);
    phare.avancer(dt, bouge ? vitesse : 0);
    leve += ((!parti && !bouge && t > duree - 2.2 ? 1 : 0) - leve) * Math.min(1, dt * (parti ? 14 : 5));
    if (parti && lampe.color.r > 1) { lampe.color.set(0x18ff5a).multiplyScalar(4); }
    if (leve < 0.01) return;
    bras.forEach(([haut, avant, main], i) => {
      const s = (i ? -1 : 1), a = phare.modele.rotation.y;
      but.set(Math.cos(a) * s * 0.3, 1, -Math.sin(a) * s * 0.3).normalize();
      tendre(haut, avant, but, leve);
      tendre(avant, main, but, leve);
    });
  }

  // ------------------------------------------------ plans de caméra
  const moi = joueur.voiture, base = moi.modele.position.clone(), cap = moi.cap;
  const local = (x, y, z, v = new THREE.Vector3()) => v.set(base.x + Math.sin(cap) * z + Math.cos(cap) * x, y, base.z + Math.cos(cap) * z - Math.sin(cap) * x);
  const cote = rivaux.length % 2 ? 1 : -1; // côté libre : celui du trottoir le plus proche
  const plans = [
    { d: 3.4, fov: 42, titre: true, f: (u, p, c) => { point(46 - 6 * u, cote * (5.2 - 2 * u), 7.5 - 5.4 * doux(u), p); point(21, 0, 1, c); } },
    { d: 2.4, fov: 38, f: (u, p, c) => { point(16 + 9 * u, 4.4, 1.6, p); point(22 + 9 * u, bord + 1.2, 1.3, c); } },
    { d: 2.6, fov: 34, fume: true, f: (u, p, c) => { local(cote * (3.4 - 0.4 * u), 0.5, -4.4 + 2.2 * doux(u), p); local(cote * 0.5, 0.55, -1.2 + 0.5 * u, c); } },
    { d: 2.0, fov: 26, lampe: (q) => local(2.3, 1.35, 0.9, q), force: 5, f: (u, p, c) => { local(0.75 - 0.5 * u, 1.3, 3.5 - 0.4 * u, p); local(0.3, 1.0, -0.1, c); } },
    ...rivaux.slice(0, 1).map(({ v }) => ({ d: 1.6, fov: 30, f: (u, p, c) => {
      const a = v.cap, q = v.modele.position, sx = -cote * (2.4 - 0.6 * u);
      p.set(q.x + Math.sin(a) * 3.6 + Math.cos(a) * sx, 0.75 + 0.35 * u, q.z + Math.cos(a) * 3.6 - Math.sin(a) * sx); c.set(q.x, 0.75, q.z);
    } })),
    { d: 3.2, fov: 44, lampe: (q) => point(LIGNE - 4, 1.6, 2.6, q), force: 22, f: (u, p, c) => { point(28.5 + 2.6 * doux(u), 0.9, 0.55 + 0.4 * u, p); point(LIGNE, 0, 1.5 + 0.35 * u, c); } },
  ];
  const duree = plans.reduce((a, p) => a + p.d, 0), cible = new THREE.Vector3(), place = new THREE.Vector3();
  const lueur = new THREE.Vector3();
  let t = 0, plan = plans[0], u = 0, coupe = -1;

  if (sons) { // partition des bruitages
    const m = sons.maintenant() + 0.05, coups = plans.slice(0, 2).reduce((a, p) => a + p.d, 0);
    sons.foule(0.55, 0.8);
    sons.corne(m + 0.5);
    for (let k = 0; k * 0.6 < duree; k++) sons.tambour(m + k * 0.6, k % 4 ? 0.22 : 0.4);
    sons.moteur(m, [[1.2, 0.35, 0.5], [2, 0.5, 0.7], [coups, 2.3, 1], [duree - 3, 0.3, 0.6], [duree - 2.2, 0.6, 0.85]], 48, 0.25);
    rivaux.forEach((r, i) => sons.moteur(m, [[1.6 + i * 0.5, 0.4, 0.7], [coups - 1 + i * 0.3, 0.5, 0.8], [duree - 4.6 + i * 0.2, 0.9, 1]], 56 + i * 9, -0.6 + i * 0.4, 0.1));
  }

  const bandes = document.querySelector('#cinema');
  const montrer = (oui) => { document.body.classList.toggle('cinema', oui); bandes.hidden = !oui; };
  montrer(true);

  return {
    duree, gens, phare,
    get active() { return t < duree; },
    get t() { return t; },
    passer() { if (t < duree) { t = duree; lateral = 0; sons?.foule(0.4); montrer(false); } },
    avancer(dt, decompte) {
      const avant = t;
      t += dt;
      if (avant < duree) {
        let reste = t, i = 0;
        while (i < plans.length - 1 && reste >= plans[i].d) reste -= plans[i++].d;
        plan = plans[i]; u = Math.min(1, reste / plan.d);
        if (i !== coupe) { coupe = i; bandes.classList.toggle('titre', !!plan.titre); }
        sons?.pneus(plan.fume ? 0.5 : 0);
        for (const v of [moi, ...rivaux.map((r) => r.v)]) {
          if (plan.fume) { v.roues.forEach((r, k) => { if (r && k > 1) r.rotation.x += 60 * dt; }); effets.voiture(v, dt, { patine: true }); }
          // la caisse tremble au ralenti
          v.modele.rotation.set(plan.fume ? -0.012 + Math.sin(t * 60) * 0.002 : 0, v.cap, Math.sin(t * 47) * 0.0016);
        }
        if (t >= duree) { sons?.pneus(0); montrer(false); }
      }
      const parti = t >= duree && decompte <= 0;
      if (parti && !fini) { fini = 1; sons?.foule(0.95, 0.08); sons?.corne(sons.maintenant()); }
      if (fini && (fini += dt) > 5 && fini - dt <= 5) sons?.foule(0.0, 1.6);
      const loin = joueur.modele.position.distanceTo(base) > 130;
      groupe.visible = !loin;
      if (loin) return;
      for (const g of gens) {
        if ((g.change -= dt) < 0 || (parti && !g.vu)) { g.vu = parti; g.change = 2.5 + Math.random() * 4; g.jouer(parti ? 'ovation' : PUBLIC[Math.floor(Math.random() * PUBLIC.length)], 0.35); }
        g.mixeur.update(dt);
      }
      animerPhare(dt, t, decompte, parti);
    },
    cadrer(camera) {
      plan.f(u, place, cible);
      if (plan.lampe) eclairer(plan.lampe(lueur), plan.force);
      camera.position.copy(place);
      camera.position.y += Math.sin(t * 2.1) * 0.012;
      camera.position.x += Math.sin(t * 1.7) * 0.012;
      camera.lookAt(cible);
      camera.fov = plan.fov;
      camera.updateProjectionMatrix();
      return cible;
    },
    retirer() { montrer(false); sons?.foule(0, 0.3); sons?.pneus(0); groupe.removeFromParent(); gens.length = 0; lampe.dispose(); },
  };
}
