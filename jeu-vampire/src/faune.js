// Les animaux de la forêt : ils broutent, errent, fuient le vampire et le nourrissent.
// Les loups, eux, chassent en meute : ils encerclent le Comte et bondissent tour à tour.
import * as THREE from 'three';
import { creerPerso } from './modeles.js';
import { solY } from './foret.js';
import { preparerPelage, poserPoils } from './pelage.js';

const ecart = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const rand = (a, b) => a + Math.random() * (b - a);
const ESPECES = {
  cerf: { nom: 'Un cerf', nb: 4, echelle: 0.38, sang: 45, fuite: 6.9, pas: 1.3, foulee: 6.5 },
  biche: { nom: 'Une biche', nb: 6, echelle: 0.36, sang: 35, fuite: 7.1, pas: 1.2, foulee: 6.5 },
  renard: { nom: 'Un renard', nb: 4, echelle: 0.21, sang: 20, fuite: 6.6, pas: 1.1, foulee: 5 },
  loup: { nom: 'Un loup', nb: 5, echelle: 0.33, sang: 30, fuite: 6.4, pas: 1.4, foulee: 6 },
};

export function creerFaune(scene, modeles, interdit, leger, { sons, blesser, message, sorties }) {
  const anneau = new THREE.RingGeometry(0.8, 0.9, 28).rotateX(-Math.PI / 2);
  const liste = [], groupe = new THREE.Group();
  groupe.visible = false;
  const meutes = [0, 1].map(() => ({ loups: [], etat: 'calme', t: 0, delai: 0 }));
  let treve = 6, prevenu = false;
  scene.add(groupe);

  for (const [type, e] of Object.entries(ESPECES)) {
    const gltf = modeles[type];
    const poils = preparerPelage(gltf);
    for (let i = 0; i < e.nb; i++) {
      const perso = creerPerso(gltf);
      const corps = perso.o.children[0];
      const densite = poserPoils(corps, poils, leger ? 10 : 18);
      corps.scale.multiplyScalar(e.echelle * rand(0.93, 1.06));
      corps.traverse((o) => { if (o.isMesh && o.material !== poils) o.castShadow = true; });
      const signe = new THREE.Mesh(anneau, new THREE.MeshBasicMaterial({ color: 0xff3040, transparent: true, opacity: 0, depthWrite: false }));
      signe.position.y = 0.2;
      perso.o.add(signe);
      groupe.add(perso.o);
      densite(99);
      const a = { ...e, type, perso, densite, signe, x: 0, y: 0, z: 0, cap: rand(0, 6.28), fuite: 0, course: e.fuite, souffle: 5, t: 0, etat: 'Idle', mort: false, vu: true };
      if (type === 'loup') { a.meute = meutes[i < 3 ? 0 : 1]; a.meute.loups.push(a); }
      liste.push(a);
      placer(a, 0, 0, 0);
    }
  }

  function placer(a, jx, jz, loin) {
    for (let k = 0; k < 300; k++) {
      let x = rand(-100, 100), z = rand(-108, 94);
      const chef = a.meute?.loups.find((l) => l !== a && !l.mort);
      if (chef && k < 150) { x = chef.x + rand(-7, 7); z = chef.z + rand(-7, 7); }
      if (interdit(x, z) || Math.hypot(x - jx, z - jz) < loin) continue;
      if (a.meute && sorties.some(([sx, sz]) => Math.hypot(x - sx, z - sz) < 38)) continue; // jamais devant les portes
      Object.assign(a, { x, z, mort: false, fuite: 0, souffle: 5, t: 0, bond: '' });
      a.perso.o.scale.setScalar(1);
      return;
    }
  }

  function rompre(m, duree) { // la meute se disperse et se fait oublier
    m.etat = 'calme';
    m.t = duree + 8;
    for (const l of m.loups) { l.bond = ''; if (!l.mort) l.fuite = duree; }
  }
  function majMeute(m, dt, J, vitesse, haut, calme) {
    const vivants = m.loups.filter((l) => !l.mort);
    const d = (l) => Math.hypot(l.x - J.x, l.z - J.z);
    m.t -= dt;
    if (m.etat === 'calme') {
      const flair = vitesse > 6 ? 17 : vitesse ? 11 : 6;
      if (calme || treve > 0 || m.t > 0 || !J.dehors || haut > 3 || !vivants.some((l) => d(l) < flair)) return;
      m.etat = 'chasse';
      m.t = 28; m.delai = 2.4;
      for (const l of vivants) { l.fuite = 0; l.bond = ''; }
      sons.jouer('loup', { ...pos(vivants[0]), vol: 1.6 });
      sons.jouer('grogne', { ...pos(vivants[0]), delai: 0.6 });
      message(prevenu ? 'La meute vous a flairé !' : 'Une meute vous encercle ! Mordez (E) le loup qui bondit, ou envolez-vous (F).', 4);
      prevenu = true;
      return;
    }
    if (!vivants.length || !J.dehors || haut > 4 || m.t <= 0 || vivants.every((l) => d(l) > 34)) { rompre(m, 2); return; }
    m.delai -= dt;
    if (m.delai <= 0 && !vivants.some((l) => l.bond)) {
      const prets = vivants.filter((l) => d(l) < 10);
      if (!prets.length) return;
      const l = prets[Math.floor(Math.random() * prets.length)];
      l.bond = 'charge';
      l.tBond = 2.6;
      sons.jouer('grogne', { ...pos(l), vol: 1.3 });
    }
  }
  const pos = ({ x, z }) => ({ x, z });
  /** Un loup en chasse : il tourne autour de sa proie, bondit, mord, se dérobe. Renvoie sa vitesse. */
  function majLoup(a, dt, J, d, haut) {
    const vers = Math.atan2(J.x - a.x, J.z - a.z), m = a.meute;
    const tourner = (cap, r) => { if (!(a.detour > 0)) { const e = ecart(cap - a.cap); a.cap += Math.sign(e) * Math.min(Math.abs(e), r * dt); } };
    let v;
    if (a.bond === 'charge') {
      a.tBond -= dt;
      tourner(vers, 9);
      v = 8.8;
      if (d < 1.5 && haut < 1.6) {
        blesser(8, 'Un loup vous mord !');
        sons.jouer('morsure', pos(a));
        sons.jouer('aboie', pos(a));
      }
      if (d < 1.5 || a.tBond <= 0) { a.bond = 'retrait'; a.tBond = 1.1; m.delai = rand(1.9, 3.4); }
    } else if (a.bond === 'retrait') {
      a.tBond -= dt;
      tourner(vers + 2.4, 7);
      v = 6.5;
      if (a.tBond <= 0) a.bond = '';
    } else if (d > 8) { tourner(vers + (m.loups.indexOf(a) - 1) * 0.4, 6); v = 7.8; } else {
      a.ronde ||= m.loups.indexOf(a) % 2 ? 1 : -1;
      tourner(vers + a.ronde * (d < 5 ? 1.9 : 1.35), 5); // cercle à cinq ou six mètres
      v = 2.6;
    }
    a.etat = v > 4 ? 'Gallop' : 'Walk';
    a.perso.jouer(a.etat, v > 4 ? v / a.foulee : 1.8);
    return v;
  }

  return {
    liste, groupe, meutes,
    get chasse() { return meutes.some((m) => m.etat === 'chasse'); },
    oublier() { treve = 6; for (const m of meutes) if (m.etat === 'chasse') rompre(m, 3); },
    mordre(J) {
      let proche = null, d0 = 2.4;
      for (const a of liste) {
        const d = Math.hypot(a.x - J.x, a.z - J.z);
        if (!a.mort && d < d0) { proche = a; d0 = d; }
      }
      if (!proche) return null;
      proche.mort = true;
      proche.t = 14;
      proche.perso.jouer('Death', 1.2, true);
      proche.bond = '';
      if (proche.meute) { // la meute recule ; décimée, elle s'enfuit
        const reste = proche.meute.loups.filter((l) => !l.mort);
        if (reste.length < 2) rompre(proche.meute, 6);
        else { proche.meute.delai = 3; for (const l of reste) l.fuite = 0.9; }
      }
      return proche;
    },
    maj(dt, J, vitesse) {
      groupe.visible = true;
      const haut = J.y - solY(J.x, J.z);
      const portee = J.chauve ? (haut > 4 ? 0 : 5) : vitesse > 6 ? 15 : vitesse ? 8 : 3;
      treve -= dt;
      for (const m of meutes) majMeute(m, dt, J, vitesse, haut, this.calme);
      for (const a of liste) {
        const dx = a.x - J.x, dz = a.z - J.z, d = Math.hypot(dx, dz);
        a.t -= dt;
        if (a.mort) {
          a.signe.material.opacity = 0;
          if (a.t < 2) a.perso.o.scale.setScalar(Math.max(0.01, a.t / 2));
          if (a.t <= 0) placer(a, J.x, J.z, 45); // un autre animal arrive plus loin
        } else {
          let v = 0;
          if (d < portee && !this.calme && !a.meute) a.fuite = 3;
          if (a.fuite > 0) {
            a.fuite -= dt;
            a.souffle = Math.max(0, a.souffle - dt);
            const vise = Math.atan2(dx, dz) + Math.sin(a.x * 0.3 + a.z * 0.2) * 0.5;
            const e = Math.atan2(Math.sin(vise - a.cap), Math.cos(vise - a.cap));
            if (!(a.detour > 0)) a.cap += Math.sign(e) * Math.min(Math.abs(e), 5 * dt);
            v = a.course * (a.souffle > 0 ? 1 : 0.62);
            a.perso.jouer('Gallop', v / a.foulee);
            a.etat = 'Gallop';
          } else if (a.meute?.etat === 'chasse') v = majLoup(a, dt, J, d, haut);
          else {
            a.souffle = Math.min(5, a.souffle + dt * 0.6);
            if (a.t <= 0 || a.etat === 'Gallop') {
              a.etat = ['Eating', 'Eating', 'Idle', 'Walk', 'Walk'][Math.floor(rand(0, 5))];
              a.t = rand(3, 8);
              if (a.etat === 'Walk') a.cap += rand(-1.6, 1.6);
              const chef = a.meute?.loups.find((l) => !l.mort);
              if (chef && chef !== a && Math.hypot(chef.x - a.x, chef.z - a.z) > 7) { a.etat = 'Walk'; a.cap = Math.atan2(chef.x - a.x, chef.z - a.z); }
            }
            if (a.etat === 'Walk') v = a.pas;
            a.perso.jouer(a.etat);
          }
          a.detour = (a.detour || 0) - dt;
          if (v) {
            const nx = a.x + Math.sin(a.cap) * v * dt, nz = a.z + Math.cos(a.cap) * v * dt;
            if (interdit(nx, nz)) { a.cap += rand(0.5, 1.2) * (a.sens ||= Math.random() < 0.5 ? -1 : 1); a.detour = 0.5; }
            else { a.x = nx; a.z = nz; if (a.detour <= 0) a.sens = 0; }
          }
          a.signe.material.color.set(a.bond === 'charge' ? 0xffffff : a.meute?.etat === 'chasse' ? 0xff7020 : 0xff3040);
          a.signe.material.opacity = a.bond === 'charge' ? 0.9 : d < 22 && haut < 12 ? 0.35 + 0.2 * Math.sin(J.temps * 4) : 0;
        }
        const o = a.perso.o;
        a.y = solY(a.x, a.z);
        o.position.set(a.x, a.y, a.z);
        o.rotation.y += Math.atan2(Math.sin(a.cap - o.rotation.y), Math.cos(a.cap - o.rotation.y)) * Math.min(1, dt * 9);
        o.visible = d < 95;
        a.densite(J.dehors ? Math.hypot(d, Math.max(0, haut)) : 99);
        if (d < 70) a.perso.mixer.update(dt);
      }
    },
  };
}
