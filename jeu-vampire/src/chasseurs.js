// Chasseurs de vampires en forêt : ils patrouillent sur les sentiers à la torche, donnent l'alerte,
// poursuivent le Comte et tirent à l'arbalète. On les sème, on les évite, ou on les mord par derrière.
import * as THREE from 'three';
import { creerPerso } from './modeles.js';
import { creerFlamme } from './flammes.js';
import { solY } from './foret.js';

export const VUE = 14, DEMI = 0.6;
const RONDES = [
  [[-44, 30], [-46, 6], [-46, -34], [-24, -42]],
  [[22, 48], [30, 78], [14, 98]],
  [[34, -42], [52, -20], [50, 14]],
  [[-62, -5], [-70, -8], [-98, 4]],
];
const ecart = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const COULEURS = { ronde: 0xffc040, recherche: 0xffa020, poursuite: 0xff2020 };

export function creerChasseurs(scene, gltf, mouvements, { interdit, bloque, vue, sons, blesser, message }) {
  // la course et le coup du Comte servent aussi aux chasseurs : même squelette, bassin un peu plus haut
  const emprunts = mouvements.filter((a) => /Run|Punch/.test(a.name)).map((a) => {
    const c = a.clone();
    for (const p of c.tracks) if (p.name.endsWith('.position')) p.values = p.values.map((v) => v * 1.093);
    return c;
  });
  const modele = { scene: gltf.scene, animations: [...gltf.animations, ...emprunts] };
  const groupe = new THREE.Group();
  groupe.visible = false;
  scene.add(groupe);
  const bois = new THREE.MeshStandardMaterial({ color: 0x3a2716, roughness: 0.9 });
  const fer = new THREE.MeshStandardMaterial({ color: 0x8a8d94, roughness: 0.35, metalness: 0.8 });
  const manche = new THREE.CylinderGeometry(0.022, 0.03, 0.75, 7).translate(0, 0.28, 0);
  const tete = new THREE.CylinderGeometry(0.05, 0.035, 0.16, 8).translate(0, 0.66, 0);
  const pointe = new THREE.OctahedronGeometry(0.13);
  const liste = [], traits = [];
  let treve = 6;

  function arbalete() {
    const g = new THREE.Group();
    const fut = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.07, 0.62).translate(0, 0, 0.18), bois);
    const arc = new THREE.Mesh(new THREE.TorusGeometry(0.34, 0.014, 6, 16, 2).rotateX(Math.PI / 2).rotateY(1 - Math.PI / 2 + Math.PI), fer);
    arc.position.set(0, 0.03, 0.12);
    g.add(fut, arc);
    return g;
  }
  /** Le champ de vision, posé sur le relief. */
  function eventail() {
    const n = 12, r = 5, geo = new THREE.BufferGeometry(), index = [];
    geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array((n + 1) * (r + 1) * 3), 3));
    for (let i = 0; i < n; i++) for (let j = 0; j < r; j++) {
      const a = i * (r + 1) + j, b = a + r + 1;
      index.push(a, a + 1, b, b, a + 1, b + 1);
    }
    geo.setIndex(index);
    const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.065, depthWrite: false, side: THREE.DoubleSide }));
    m.frustumCulled = false;
    m.suivre = (x, z, cap) => {
      const p = geo.attributes.position;
      for (let i = 0; i <= n; i++) for (let j = 0; j <= r; j++) {
        const a = cap + (i / n * 2 - 1) * DEMI, d = 0.5 + j / r * (VUE - 0.5);
        const X = x + Math.sin(a) * d, Z = z + Math.cos(a) * d;
        p.setXYZ(i * (r + 1) + j, X, solY(X, Z) + 0.22, Z);
      }
      p.needsUpdate = true;
    };
    return m;
  }

  for (const ronde of RONDES) {
    const perso = creerPerso(modele);
    const torche = new THREE.Group(), flamme = creerFlamme(0.42, undefined, true), arme = arbalete(), cone = eventail();
    torche.add(new THREE.Mesh(manche, bois), new THREE.Mesh(tete, fer));
    const signe = new THREE.Mesh(pointe, new THREE.MeshBasicMaterial({ color: 0xffc040 }));
    groupe.add(perso.o, torche, flamme, arme, cone, signe);
    const c = { ronde, perso, torche, flamme, arme, cone, signe, x: 0, z: 0, y: 0, cap: 0, feu: new THREE.Vector3() };
    perso.o.traverse((o) => {
      if (o.name === 'LeftHand') c.gauche = o;
      if (o.name === 'RightHand') c.droite = o;
    });
    liste.push(c);
    placer(c, 0);
  }

  function placer(c, i) {
    let [x, z] = c.ronde[i];
    for (let k = 0; interdit(x, z) && k < 60; k++) { x += Math.random() * 3 - 1.5; z += Math.random() * 3 - 1.5; }
    const suite = i ? i - 1 : 1;
    Object.assign(c, { x, z, i: suite, sens: i ? -1 : 1, etat: 'ronde', soupcon: 0, pause: 0, perdu: 0, mort: false, recharge: 2, visee: 0, coup: 0, detour: 0, cote: 0,
      cap: Math.atan2(c.ronde[suite][0] - x, c.ronde[suite][1] - z) });
    c.perso.o.scale.setScalar(1);
  }
  function donnerAlerte(c, J) {
    if (c.etat === 'poursuite') return;
    c.etat = 'poursuite';
    c.perdu = 0; c.recharge = 0.4; // d'abord un carreau, puis il charge
    c.but = { x: J.x, z: J.z };
    sons.jouer('cor', { x: c.x, z: c.z });
    message('Un chasseur vous a repéré ! Semez-le entre les arbres, envolez-vous, ou regagnez le château.', 4);
    for (const a of liste) { // les autres accourent au son du cor
      if (a !== c && !a.mort && a.etat !== 'poursuite' && Math.hypot(a.x - c.x, a.z - c.z) < 45) Object.assign(a, { etat: 'recherche', but: { x: J.x, z: J.z }, perdu: 0 });
    }
  }
  /** Avance vers un point en contournant les arbres. Renvoie la distance restante. */
  function aller(c, x, z, v, dt) {
    const dx = x - c.x, dz = z - c.z, d = Math.hypot(dx, dz);
    c.detour -= dt;
    if (c.detour <= 0) { const e = ecart(Math.atan2(dx, dz) - c.cap); c.cap += Math.sign(e) * Math.min(Math.abs(e), 5 * dt); }
    const pas = Math.min(v * dt, d), nx = c.x + Math.sin(c.cap) * pas, nz = c.z + Math.cos(c.cap) * pas;
    if (interdit(nx, nz)) { c.cap += (c.cote ||= Math.random() < 0.5 ? -1 : 1) * 0.5; c.detour = 0.45; } else {
      c.x = nx; c.z = nz;
      if (c.detour < -1.5) c.cote = 0;
    }
    return d;
  }
  function tirer(c, J) {
    const m = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.55, 5).rotateX(Math.PI / 2), fer);
    m.position.set(c.x + Math.sin(c.cap) * 0.6, c.y + 1.35, c.z + Math.cos(c.cap) * 0.6);
    const v = new THREE.Vector3(J.x, J.y + (J.chauve ? 0 : 1.1), J.z).sub(m.position).setLength(21);
    m.lookAt(m.position.clone().add(v));
    scene.add(m);
    traits.push({ m, v, vie: 1.5 });
    sons.jouer('bois', { x: c.x, z: c.z });
    sons.jouer('siffle', { x: c.x, z: c.z, delai: 0.05 });
  }

  return {
    liste, groupe, traits, modele,
    get poursuite() { return liste.some((c) => !c.mort && c.etat === 'poursuite'); },
    /** Repli général : après une torpeur ou une reprise de partie. */
    oublier() {
      treve = 6;
      for (const c of liste) if (!c.mort) Object.assign(c, { etat: 'ronde', soupcon: 0, visee: 0, coup: 0 });
      while (traits.length) scene.remove(traits.pop().m);
    },
    /** Morsure : renvoie la victime, true si l'attaque échoue, null s'il n'y a personne. */
    mordre(J) {
      const c = liste.find((h) => !h.mort && Math.hypot(h.x - J.x, h.z - J.z) < 2.2);
      if (!c) return null;
      const face = Math.abs(ecart(Math.atan2(J.x - c.x, J.z - c.z) - c.cap)) < 1.5;
      if (face && c.etat !== 'ronde' || face && c.soupcon > 0.2) {
        message('Il vous fait face : semez-le, puis surprenez-le par derrière.');
        return true;
      }
      c.mort = true;
      c.t = 50;
      c.perso.jouer('Death', 1.3, true);
      sons.jouer('souffle', c);
      return c;
    },
    maj(dt, J, vitesse) {
      groupe.visible = J.dehors && !this.absent;
      treve -= dt;
      const haut = J.y - solY(J.x, J.z);
      for (const c of liste) {
        const dx = J.x - c.x, dz = J.z - c.z, d = Math.hypot(dx, dz);
        if (c.mort) {
          c.t -= dt;
          if (c.t < 2) c.perso.o.scale.setScalar(Math.max(0.01, c.t / 2));
          if (c.t <= 0) { // un remplaçant arrive par le bout du sentier le plus éloigné
            const loin = c.ronde.map(([x, z]) => Math.hypot(x - J.x, z - J.z));
            const i = loin.indexOf(Math.max(...loin));
            if (loin[i] > 35) placer(c, i); else c.t = 5;
          }
        } else {
          const e = Math.abs(ecart(Math.atan2(dx, dz) - c.cap));
          const cache = !J.dehors || treve > 0 || this.calme || haut > 7 || J.brume > 0 || c.sommeil > 0;
          const libre = !cache && d < 28 && vue(c, J);
          const voit = libre && (c.etat === 'poursuite' ? d < 28 : (d < VUE && e < DEMI) || d < (vitesse > 6 ? 6 : 1.6));
          c.sommeil = Math.max(0, (c.sommeil || 0) - dt);
          let v = 0, anime = 'Idle', cadence = 1;
          if (c.etat === 'poursuite') {
            if (voit) { c.but = { x: J.x, z: J.z }; c.perdu = 0; } else c.perdu += dt;
            c.recharge -= dt;
            c.coup -= dt;
            if (!J.dehors || c.perdu > 3.5) {
              c.etat = 'recherche'; c.perdu = 0;
              if (!J.dehors) { c.etat = 'ronde'; c.soupcon = 0; } else if (!this.poursuite) message('Il a perdu votre trace…', 2.5);
            } else if (c.visee > 0) { // immobile, il ajuste son tir
              c.visee -= dt;
              c.cap += ecart(Math.atan2(dx, dz) - c.cap) * Math.min(1, dt * 8);
              if (c.visee <= 0 && voit) { tirer(c, J); c.recharge = 3.4; }
            } else if (voit && d < 1.7 && haut < 2) {
              c.cap += ecart(Math.atan2(dx, dz) - c.cap) * Math.min(1, dt * 10);
              if (c.coup <= 0) {
                c.coup = 2;
                sons.jouer('lame', c);
                blesser(13, 'Le chasseur vous frappe de son pieu !');
              }
            } else if (voit && c.recharge <= 0 && d > 5 && d < 20) { c.visee = 0.75; sons.jouer('lame', c); } else {
              v = 5.8;
              if (aller(c, c.but.x, c.but.z, v, dt) < 0.6) v = 0;
            }
            if (c.coup > 1.3) { anime = 'Punch'; cadence = 1.4; } else if (v) { anime = 'Run'; cadence = v / 5.5; }
          } else {
            c.soupcon = Math.max(0, Math.min(1, c.soupcon + (voit ? (d < 6 ? 2.6 : 1.3) : -0.5) * dt));
            if (c.soupcon >= 1) donnerAlerte(c, J);
            else if (c.soupcon > 0.3 && voit) c.cap += ecart(Math.atan2(dx, dz) - c.cap) * Math.min(1, dt * 3); // « Qui va là ? »
            else if (c.etat === 'recherche') {
              if (c.perdu === 0) { if (aller(c, c.but.x, c.but.z, 3.6, dt) < 1.2 || (c.lassitude = (c.lassitude || 0) + dt) > 14) c.perdu = 0.01; else v = 3.6; } else {
                c.perdu += dt;
                c.cap += Math.sin(c.perdu * 1.3) * 1.5 * dt; // il fouille du regard
                if (c.perdu > 7) { c.etat = 'ronde'; c.soupcon = 0; }
              }
              if (c.perdu) c.lassitude = 0;
            } else if (c.pause > 0) { c.pause -= dt; c.cap += Math.sin(c.pause * 1.8) * 0.8 * dt; } else {
              v = 1.7;
              const [x, z] = c.ronde[c.i];
              if (aller(c, x, z, v, dt) < 1.5) {
                if (!c.ronde[c.i + c.sens]) c.sens *= -1;
                c.i += c.sens;
                c.pause = 2.5;
              }
            }
            if (v) { anime = v > 3 ? 'Run' : 'Walk'; cadence = v > 3 ? 0.75 : 1.12; }
          }
          c.perso.jouer(anime, cadence);
        }
        c.y = solY(c.x, c.z);
        const o = c.perso.o, pres = d < 90;
        for (const x of [o, c.torche, c.flamme, c.arme, c.cone, c.signe]) x.visible = pres;
        if (!pres) continue;
        o.position.set(c.x, c.y, c.z);
        o.rotation.y += ecart(c.cap - o.rotation.y) * Math.min(1, dt * 10);
        c.perso.mixer.update(dt);
        if (c.mort) { c.torche.visible = c.flamme.visible = c.arme.visible = c.cone.visible = c.signe.visible = false; continue; }
        o.updateMatrixWorld(true);
        c.gauche.getWorldPosition(c.torche.position);
        c.torche.rotation.set(0.3, o.rotation.y, -0.55, 'YXZ'); // penchée vers l'avant et l'extérieur
        c.torche.updateMatrixWorld();
        c.flamme.position.set(0, 0.7, 0).applyMatrix4(c.torche.matrixWorld);
        c.feu.set(0.1, 1.5, 0).applyMatrix4(c.torche.matrixWorld); // lumière un peu au-delà, pour ne pas brûler le visage
        c.droite.getWorldPosition(c.arme.position);
        c.arme.rotation.y = o.rotation.y;
        const teinte = COULEURS[c.etat];
        c.cone.visible = d < 45 && c.etat !== 'poursuite';
        if (c.cone.visible) c.cone.suivre(c.x, c.z, o.rotation.y);
        c.cone.material.color.set(c.soupcon > 0.3 ? 0xff5020 : teinte);
        c.signe.visible = c.etat !== 'ronde' || c.soupcon > 0.05;
        c.signe.position.set(c.x, c.y + 2.25 + Math.sin(J.temps * 5) * 0.05, c.z);
        c.signe.rotation.y = J.temps * 3;
        c.signe.scale.setScalar(c.etat === 'ronde' ? 0.4 + c.soupcon * 0.8 : 1);
        c.signe.material.color.set(teinte);
      }
      for (let i = traits.length - 1; i >= 0; i--) {
        const t = traits[i], p = t.m.position;
        const n = Math.ceil(21 * dt / 0.3);
        t.vie -= dt;
        for (let k = 0; k < n && t.vie > 0; k++) {
          p.addScaledVector(t.v, dt / n);
          const cy = J.y + (J.chauve ? 0 : 1);
          if (Math.hypot(p.x - J.x, p.z - J.z) < 0.5 && Math.abs(p.y - cy) < (J.chauve ? 0.6 : 1)) {
            t.vie = 0;
            blesser(12, 'Un carreau d’arbalète vous transperce !');
          } else if (p.y < solY(p.x, p.z) || bloque(p.x, p.z, 0.05, Math.max(0.1, p.y))) { t.vie = 0; sons.jouer('bois', { x: p.x, z: p.z, vol: 0.6 }); }
        }
        if (t.vie <= 0) { scene.remove(t.m); t.m.geometry.dispose(); traits.splice(i, 1); }
      }
    },
  };
}
