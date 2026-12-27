// Les animaux de la forêt : ils broutent, errent, fuient le vampire et le nourrissent.
import * as THREE from 'three';
import { creerPerso } from './modeles.js';
import { solY } from './foret.js';

const rand = (a, b) => a + Math.random() * (b - a);
const ESPECES = {
  cerf: { nom: 'Un cerf', nb: 4, echelle: 0.38, sang: 45, fuite: 6.9, pas: 1.3, foulee: 6.5 },
  biche: { nom: 'Une biche', nb: 6, echelle: 0.36, sang: 35, fuite: 7.1, pas: 1.2, foulee: 6.5 },
  renard: { nom: 'Un renard', nb: 4, echelle: 0.21, sang: 20, fuite: 6.6, pas: 1.1, foulee: 5 },
  loup: { nom: 'Un loup', nb: 4, echelle: 0.33, sang: 30, fuite: 6.4, pas: 1.4, foulee: 6 },
};

/** Pelage : variations de teinte fines, collées au corps de l'animal. */
function pelage(m) {
  m.metalness = 0;
  m.roughness = 1;
  m.onBeforeCompile = (sh) => {
    sh.vertexShader = 'varying vec3 vPoil;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvPoil = position;');
    sh.fragmentShader = `varying vec3 vPoil;
      float hp(vec3 p){ return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
      float bp(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
        return mix(mix(mix(hp(i), hp(i+vec3(1,0,0)), f.x), mix(hp(i+vec3(0,1,0)), hp(i+vec3(1,1,0)), f.x), f.y),
          mix(mix(hp(i+vec3(0,0,1)), hp(i+vec3(1,0,1)), f.x), mix(hp(i+vec3(0,1,1)), hp(i+vec3(1,1,1)), f.x), f.y), f.z); }
      ` + sh.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>
      vec3 q = vPoil * ECHELLE;
      float poil = bp(q * 95.) * .55 + bp(q * 48.) * .45;
      diffuseColor.rgb *= .62 + .6 * poil + .22 * (bp(q * 7.) - .5);`);
    sh.fragmentShader = sh.fragmentShader.replace('ECHELLE', m.userData.echelle);
  };
  m.customProgramCacheKey = () => `pelage${m.userData.echelle}`;
}

export function creerFaune(scene, modeles, interdit) {
  const anneau = new THREE.RingGeometry(0.8, 0.9, 28).rotateX(-Math.PI / 2);
  const liste = [];

  for (const [type, e] of Object.entries(ESPECES)) {
    const gltf = modeles[type];
    gltf.scene.traverse((o) => {
      if (!o.isMesh) return;
      if (!o.geometry.attributes.normal) o.geometry.computeVertexNormals();
      o.geometry.computeBoundingBox();
      const t = o.geometry.boundingBox.getSize(new THREE.Vector3());
      if (!o.material.userData.echelle) {
        o.material = o.material.clone();
        o.material.userData.echelle = (1 / Math.max(t.x, t.y, t.z)).toFixed(6);
        pelage(o.material);
      }
    });
    for (let i = 0; i < e.nb; i++) {
      const perso = creerPerso(gltf);
      const corps = perso.o.children[0];
      corps.scale.multiplyScalar(e.echelle);
      const signe = new THREE.Mesh(anneau, new THREE.MeshBasicMaterial({ color: 0xff3040, transparent: true, opacity: 0, depthWrite: false }));
      signe.position.y = 0.2;
      perso.o.add(signe);
      scene.add(perso.o);
      const a = { ...e, type, perso, signe, x: 0, y: 0, z: 0, cap: rand(0, 6.28), fuite: 0, course: e.fuite, souffle: 5, t: 0, etat: 'Idle', mort: false, vu: true };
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
    liste,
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
          if (d < portee) a.fuite = 3;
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
        if (d < 70) a.perso.mixer.update(dt);
      }
    },
  };
}
