// Les animaux de la forêt : ils broutent, errent, fuient le vampire et le nourrissent.
import * as THREE from 'three';
import { creerPerso } from './modeles.js';
import { solY } from './foret.js';
import { preparerPelage, poserPoils } from './pelage.js';

const rand = (a, b) => a + Math.random() * (b - a);
const ESPECES = {
  cerf: { nom: 'Un cerf', nb: 4, echelle: 0.38, sang: 45, fuite: 6.9, pas: 1.3, foulee: 6.5 },
  biche: { nom: 'Une biche', nb: 6, echelle: 0.36, sang: 35, fuite: 7.1, pas: 1.2, foulee: 6.5 },
  renard: { nom: 'Un renard', nb: 4, echelle: 0.21, sang: 20, fuite: 6.6, pas: 1.1, foulee: 5 },
  loup: { nom: 'Un loup', nb: 4, echelle: 0.33, sang: 30, fuite: 6.4, pas: 1.4, foulee: 6 },
};

export function creerFaune(scene, modeles, interdit, leger) {
  const anneau = new THREE.RingGeometry(0.8, 0.9, 28).rotateX(-Math.PI / 2);
  const liste = [], groupe = new THREE.Group();
  groupe.visible = false;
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
      liste.push(a);
      placer(a, 0, 0, 0);
    }
  }

  function placer(a, jx, jz, loin) {
    for (let k = 0; k < 300; k++) {
      const x = rand(-100, 100), z = rand(-108, 94);
      if (interdit(x, z) || Math.hypot(x - jx, z - jz) < loin) continue;
      Object.assign(a, { x, z, mort: false, fuite: 0, souffle: 5, t: 0 });
      a.perso.o.scale.setScalar(1);
      return;
    }
  }

  return {
    liste, groupe,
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
      return proche;
    },
    maj(dt, J, vitesse) {
      groupe.visible = true;
      const haut = J.y - solY(J.x, J.z);
      const portee = J.chauve ? (haut > 4 ? 0 : 5) : vitesse > 6 ? 15 : vitesse ? 8 : 3;
      for (const a of liste) {
        const dx = a.x - J.x, dz = a.z - J.z, d = Math.hypot(dx, dz);
        a.t -= dt;
        if (a.mort) {
          a.signe.material.opacity = 0;
          if (a.t < 2) a.perso.o.scale.setScalar(Math.max(0.01, a.t / 2));
          if (a.t <= 0) placer(a, J.x, J.z, 45); // un autre animal arrive plus loin
        } else {
          let v = 0;
          if (d < portee && !this.calme) a.fuite = 3;
          if (a.fuite > 0) {
            a.fuite -= dt;
            a.souffle = Math.max(0, a.souffle - dt);
            const vise = Math.atan2(dx, dz) + Math.sin(a.x * 0.3 + a.z * 0.2) * 0.5;
            const e = Math.atan2(Math.sin(vise - a.cap), Math.cos(vise - a.cap));
            if (!(a.detour > 0)) a.cap += Math.sign(e) * Math.min(Math.abs(e), 5 * dt);
            v = a.course * (a.souffle > 0 ? 1 : 0.62);
            a.perso.jouer('Gallop', v / a.foulee);
            a.etat = 'Gallop';
          } else {
            a.souffle = Math.min(5, a.souffle + dt * 0.6);
            if (a.t <= 0 || a.etat === 'Gallop') {
              a.etat = ['Eating', 'Eating', 'Idle', 'Walk', 'Walk'][Math.floor(rand(0, 5))];
              a.t = rand(3, 8);
              if (a.etat === 'Walk') a.cap += rand(-1.6, 1.6);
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
          a.signe.material.opacity = d < 22 && haut < 12 ? 0.35 + 0.2 * Math.sin(J.temps * 4) : 0;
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
