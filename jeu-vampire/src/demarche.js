// Démarche du Comte, entièrement calculée : aucune animation enregistrée ne tourne en boucle.
//  - jambes : le pied porteur reste planté au sol (cinématique inverse), la foulée suit la vitesse réelle ;
//  - corps : port droit, tête stabilisée qui regarde où il va avant que le corps ne tourne, bras retenus ;
//  - vampire : pas étroits sur une seule ligne, presque pas de rebond, aucune respiration, inclinaisons de tête, doigts en griffes.
// Repère du personnage : x à sa gauche, y en haut, z devant.
import * as THREE from 'three';

const X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1);
const lerp = THREE.MathUtils.lerp, borne = THREE.MathUtils.clamp;
const lisse = (t) => { t = borne(t, 0, 1); return t * t * (3 - 2 * t); };

// réglages selon la vitesse (m/s) : durée du cycle, part d'appui, levée du pied, abaissement et rebond du bassin, inclinaison, balancement des bras, bras en arrière
const ALLURES = [
  { v: 0, T: 1.2, appui: 0.72, levee: 0.02, bas: 0.004, rebond: 0, penche: -0.02, bras: 0.0, traine: 0.0 },
  { v: 1.4, T: 1.1, appui: 0.63, levee: 0.035, bas: 0.022, rebond: 0.012, penche: 0.0, bras: 0.26, traine: 0.02 },
  { v: 2.4, T: 0.9, appui: 0.55, levee: 0.06, bas: 0.045, rebond: 0.01, penche: 0.05, bras: 0.36, traine: 0.06 },
  { v: 5, T: 0.7, appui: 0.31, levee: 0.24, bas: 0.06, rebond: -0.022, penche: 0.17, bras: 0.42, traine: 0.3 },
  { v: 7.5, T: 0.6, appui: 0.215, levee: 0.34, bas: 0.07, rebond: -0.03, penche: 0.3, bras: 0.22, traine: 0.72 },
];
function allure(v) {
  let i = 1;
  while (i < ALLURES.length - 1 && v > ALLURES[i].v) i++;
  const a = ALLURES[i - 1], b = ALLURES[i], t = borne((v - a.v) / (b.v - a.v), 0, 1), r = {};
  for (const k in a) r[k] = lerp(a[k], b[k], t);
  return r;
}

export function creerDemarche(perso) {
  const racine = perso.o, os = {}, repos = [];
  // pose de départ : celle de l'animation de repos, relevée une fois
  perso.jouer('Idle'); perso.mixer.update(0.01); 
  racine.traverse((o) => { if (o.isBone) { os[o.name] = o; repos.push([o, o.quaternion.clone(), o.position.clone()]); } });
  perso.mixer.stopAllAction();
  const remettre = () => { for (const [o, q, p] of repos) { o.quaternion.copy(q); o.position.copy(p); } };
  remettre();

  // orientation d'un os (ou de son parent) dans le repère du personnage
  const qa = new THREE.Quaternion(), qb = new THREE.Quaternion(), qc = new THREE.Quaternion();
  const orient = (o, cible) => { cible.identity(); for (let p = o; p && p !== racine; p = p.parent) cible.premultiply(p.quaternion); return cible; };
  const tourner = (o, q) => { orient(o.parent, qb); o.quaternion.premultiply(qc.copy(qb).invert().multiply(q).multiply(qb)); };
  const pivoter = (nom, axe, angle) => { if (angle) tourner(os[nom], qa.setFromAxisAngle(axe, angle)); };
  const fixer = (o, q) => { orient(o.parent, qb); o.quaternion.copy(qb.invert().multiply(q)); };
  const inverse = new THREE.Matrix4();
  const lieu = (o, v) => o.getWorldPosition(v).applyMatrix4(inverse);

  racine.updateMatrixWorld(true);
  inverse.copy(racine.matrixWorld).invert();
  const v0 = () => new THREE.Vector3(), jambes = {};
  const echelleHanche = v0(); os.Hips.parent.getWorldScale(echelleHanche);
  const ech = echelleHanche.x / racine.getWorldScale(v0()).x;
  for (const [c, s] of [['Left', 1], ['Right', -1]]) {
    const h = lieu(os[c + 'UpLeg'], v0()), k = lieu(os[c + 'Leg'], v0()), a = lieu(os[c + 'Foot'], v0()), b = lieu(os[c + 'ToeBase'], v0());
    jambes[c] = { s, haut: os[c + 'UpLeg'], bas: os[c + 'Leg'], pied: os[c + 'Foot'], orteil: os[c + 'ToeBase'], l1: h.distanceTo(k), l2: k.distanceTo(a),
      cheville: a.y, pivot: b.clone().sub(a), qPied: orient(os[c + 'Foot'], new THREE.Quaternion()), qOrteil: orient(os[c + 'ToeBase'], new THREE.Quaternion()), hx: h.x };
  }
  const qHanche = orient(os.Hips.parent, new THREE.Quaternion()).invert();

  const H = v0(), K = v0(), A = v0(), C = v0(), D = v0(), P = v0(), U = v0(), W = v0(), q1 = new THREE.Quaternion(), q2 = new THREE.Quaternion();
  /** Pose un pied : cible de la cheville, tangage du pied (+ : talon levé). */
  function jambe(j, cible, tangage) {
    j.haut.updateWorldMatrix(true, true);
    lieu(j.haut, H); lieu(j.bas, K); lieu(j.pied, A);
    D.subVectors(cible, H);
    const max = (j.l1 + j.l2) * 0.998, d = borne(D.length(), 0.3, max);
    D.normalize();
    // le genou plie vers l'avant, à peine vers l'extérieur
    P.set(j.s * 0.1, 0, 1).addScaledVector(D, -P.dot(D)).normalize();
    const cos = borne((j.l1 * j.l1 + d * d - j.l2 * j.l2) / (2 * j.l1 * d), -1, 1), sin = Math.sqrt(1 - cos * cos);
    U.copy(D).multiplyScalar(cos).addScaledVector(P, sin);                    // direction voulue de la cuisse
    W.copy(D).multiplyScalar(d).addScaledVector(U, -j.l1).normalize();         // puis du tibia
    q1.setFromUnitVectors(C.subVectors(K, H).normalize(), U);
    C.subVectors(A, K).normalize().applyQuaternion(q1);
    tourner(j.haut, q1);
    tourner(j.bas, q2.setFromUnitVectors(C, W));
    fixer(j.pied, q2.setFromAxisAngle(X, tangage).multiply(j.qPied));
    if (tangage > 0) fixer(j.orteil, q2.setFromAxisAngle(X, tangage * 0.25).multiply(j.qOrteil)); // les orteils restent au sol
  }

  let phase = 0, vit = 0, acc = 0, t = Math.random() * 20, tete = 0, virage = 0, dernierCap = racine.rotation.y, inclin = 0, mords = 0, haut = 0, attente = 0;
  const cible = v0(), piedV = { Left: v0(), Right: v0() };
  return {
    get phase() { return phase; }, get allure() { return vit; },
    periode: () => allure(vit).T,
    /** vitesse réelle au sol ; cap voulu (pour la tête) ; morsure 0..1 ; chute : hauteur au-dessus du sol */
    maj(dt, { vitesse, capVoulu = racine.rotation.y, morsure = 0, chute = 0 }) {
      dt = Math.min(dt, 0.1);
      t += dt;
      const avant = vit;
      vit += (vitesse - vit) * Math.min(1, dt * 9);
      if (vit < 0.04) vit = 0;
      acc += ((dt ? (vit - avant) / dt : 0) - acc) * Math.min(1, dt * 7);
      const a = allure(vit), marche = lisse(vit / 0.9), rapide = lisse((vit - 2.4) / 2.4);
      const pose0 = Math.floor(phase * 2);
      phase = (phase + dt / a.T * (vit ? 1 : 0)) % 1;
      this.pas = vit > 0 && Math.floor(phase * 2) !== pose0; // un pied vient de toucher le sol
      attente = vit ? 0 : attente + dt;
      // rotation du corps, et tête qui précède le virage
      let dc = racine.rotation.y - dernierCap; dernierCap = racine.rotation.y; dc = Math.atan2(Math.sin(dc), Math.cos(dc));
      virage += ((dt ? borne(dc / dt, -5, 5) : 0) - virage) * Math.min(1, dt * 6);
      const vers = capVoulu - racine.rotation.y;
      tete += (borne(Math.atan2(Math.sin(vers), Math.cos(vers)) * 0.8, -0.9, 0.9) - tete) * Math.min(1, dt * 10);
      mords += (morsure - mords) * Math.min(1, dt * 16);
      haut += ((chute > 0.3 ? 1 : 0) - haut) * Math.min(1, dt * 8);

      remettre();
      racine.updateMatrixWorld(true);
      inverse.copy(racine.matrixWorld).invert();
      const cyc = phase * Math.PI * 2, s1 = Math.sin(cyc), c1 = Math.cos(cyc), deux = Math.cos((phase - a.appui / 2) * Math.PI * 4); // 1 au milieu de l'appui
      // très léger transfert de poids à l'arrêt : il ne respire pas, il veille
      const veille = 1 - marche, lent = Math.sin(t * 0.42) * veille, lent2 = Math.sin(t * 0.27 + 1.3) * veille;

      // ---- bassin
      const bx = (s1 * 0.018 * marche * (1 - rapide * 0.5)) + lent * 0.012;
      const by = -a.bas * marche + deux * a.rebond * marche - 0.05 * mords + haut * 0.02;
      const bz = -a.penche * 0.12 + 0.1 * mords;
      os.Hips.position.add(P.set(bx, by, bz).applyQuaternion(qHanche).divideScalar(ech));
      pivoter('Hips', Y, c1 * lerp(0.09, 0.14, rapide) * marche * -1);
      pivoter('Hips', Z, s1 * 0.035 * marche + lent * 0.012);
      pivoter('Hips', X, a.penche * 0.45 + 0.1 * mords);

      // ---- jambes
      for (const c of ['Left', 'Right']) {
        const j = jambes[c], p = (phase + (c === 'Left' ? 0 : 0.5)) % 1, course = vit * a.T * a.appui, demi = course / 2;
        const rail = lerp(j.hx * 1.05, j.hx * 0.38, marche); // les pas se resserrent sur une ligne
        let z, y = 0, tang = 0;
        if (p < a.appui) { // appui : recule exactement à la vitesse du corps
          const u = p / a.appui;
          z = demi - course * u;
          tang = u < 0.16 ? -lerp(0.3, 0.05, rapide) * (1 - u / 0.16) : lerp(0.62, 0.8, rapide) * lisse((u - 0.56) / 0.44);
        } else {
          const u = (p - a.appui) / (1 - a.appui), e = u * u * u * (u * (6 * u - 15) + 10);
          z = -demi + course * lerp(e, u, 0.2) - 0.16 * rapide * Math.sin(Math.PI * u) * (1 - u);
          const m = u ** lerp(1, 0.75, rapide); // en course, le talon remonte tôt
          y = a.levee * Math.sin(Math.PI * m) ** 1.3;
          tang = u < 0.5 ? lerp(lerp(0.62, 0.8, rapide), lerp(0.25, 1.15, rapide), lisse(u / 0.5)) : lerp(lerp(0.25, 1.15, rapide), -lerp(0.3, 0.05, rapide), lisse((u - 0.5) / 0.5));
        }
        tang *= marche;
        // le pied roule sur l'avant (talon levé) ou sur le talon (pointe levée)
        const r = tang > 0 ? j.pivot : P.set(0, -j.cheville, -0.06), sn = Math.sin(tang), cs = Math.cos(tang);
        const ry = -r.y, rz = -r.z;
        cible.set(rail, j.cheville + y + (ry * cs - rz * sn) - ry, z * marche + (rz * cs + ry * sn) - rz - 0.01);
        if (haut > 0.01) { cible.y = lerp(cible.y, j.cheville + (c === 'Left' ? 0.22 : 0.1), haut); cible.z = lerp(cible.z, c === 'Left' ? 0.1 : -0.12, haut); tang = lerp(tang, 0.6, haut); }
        if (mords > 0.01) { cible.z += (c === 'Left' ? 0.24 : -0.18) * mords; }
        piedV[c].copy(cible);
        jambe(j, cible, tang);
      }

      // ---- buste : droit, épaules qui répondent au bassin avec un temps de retard
      const contre = Math.cos(cyc - 0.35) * lerp(0.1, 0.13, rapide) * marche, elan = borne(acc * 0.018, -0.16, 0.16);
      const roulis = borne(-virage * 0.035 * (0.3 + vit * 0.14), -0.2, 0.2);
      pivoter('Spine', X, a.penche * 0.3 + elan + 0.16 * mords); pivoter('Spine', Y, contre * 0.7); pivoter('Spine', Z, roulis * 0.5 - s1 * 0.02 * marche);
      pivoter('Spine1', X, -0.02 + a.penche * 0.15 + 0.1 * mords); pivoter('Spine1', Y, contre * 0.7);
      pivoter('Spine2', X, -0.05 * (1 - rapide) + 0.1 * mords); pivoter('Spine2', Y, contre * 0.6 + tete * 0.18); pivoter('Spine2', Z, roulis * 0.4);

      // ---- tête : reste de niveau quoi que fasse le corps, menton baissé, regard par en dessous
      const buste = a.penche * 0.9 + elan + 0.46 * mords - 0.07;
      // de temps en temps, à l'arrêt, il penche la tête comme un rapace qui écoute
      const ecoute = attente > 2.5 ? lisse(Math.sin(t * 0.55) * 3 - 1.6) : 0;
      inclin += (ecoute * 0.3 - inclin) * Math.min(1, dt * 5);
      const regarde = veille * Math.sin(t * 0.33) ** 5 * 0.45;
      pivoter('Neck', X, 0.1 - buste * 0.4 + 0.2 * mords); pivoter('Neck', Y, tete * 0.4 + regarde * 0.4 - contre * 0.6);
      pivoter('Head', X, 0.04 - buste * 0.45 + 0.14 * mords); pivoter('Head', Y, tete * 0.42 + regarde * 0.6 - contre * 0.6);
      pivoter('Head', Z, inclin - roulis * 0.8 + 0.42 * mords);

      // ---- bras : retenus, ils traînent derrière lui quand il file
      for (const [c, s] of [['Left', 1], ['Right', -1]]) {
        const bal = Math.cos(cyc + (s > 0 ? 0 : Math.PI) - 0.3) * a.bras * marche * (s > 0 ? 1 : 0.86); // un bras balance un peu moins que l'autre
        const saisir = mords;
        pivoter(c + 'Shoulder', Z, s * (0.03 * rapide)); 
        pivoter(c + 'Arm', Z, s * (-0.1 + 0.16 * a.traine + 0.1 * haut + 0.22 * saisir) + lent2 * 0.01);
        pivoter(c + 'Arm', X, bal + a.traine - a.penche * 0.6 - 1.35 * saisir + 0.06 + 0.14 * veille);
        pivoter(c + 'ForeArm', Y, -s * (0.4 - 0.1 * saisir)); // la paume regarde la cuisse
        pivoter(c + 'ForeArm', X, -(0.12 + Math.max(0, -bal) * lerp(0.9, 1.6, rapide) + 0.35 * rapide) - 0.45 * saisir);
        pivoter(c + 'Hand', X, 0.1 * rapide - bal * 0.35);
        // doigts : ouverts en griffes, qui se referment l'un après l'autre à l'arrêt
        const doigts = ['Index', 'Middle', 'Ring', 'Pinky'];
        for (let i = 0; i < 4; i++) {
          const onde = veille * Math.max(0, Math.sin(t * 1.1 - i * 0.55 + (s > 0 ? 0 : 2.2))) ** 6 * 0.4, plie = 0.12 + i * 0.05 + onde + 0.3 * saisir + 0.1 * rapide;
          for (let k = 1; k <= 3; k++) { const o = os[`${c}Hand${doigts[i]}${k}`]; if (o) o.rotateX(plie * (k === 1 ? 0.35 : 1)); }
        }
      }
      return piedV;
    },
  };
}
