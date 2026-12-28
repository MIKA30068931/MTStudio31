// Logo 3D au néon : tubes qui s'allument en grésillant, lettres laquées, lueur au sol comme sous une voiture de tuning.
import * as THREE from 'three';

const CYAN = 0x19d9ff, ORANGE = 0xff7a14, ROSE = 0xff1f8f;
// lueur douce posée au sol, de part et d'autre d'un tube
let halo;
export function lueurSol(largeur, profondeur, couleur, force = 1) {
  if (!halo) {
    const c = document.createElement('canvas'), g = c.getContext('2d');
    c.width = c.height = 128;
    const im = g.createImageData(128, 128);
    for (let y = 0; y < 128; y++) for (let x = 0; x < 128; x++) {
      const u = Math.max(0, Math.abs(x - 63.5) / 63.5 - 0.55) / 0.45, v = Math.abs(y - 63.5) / 63.5, d = Math.min(1, Math.hypot(u, v));
      im.data.set([255, 255, 255, 255 * (1 - d) ** 2.2], (y * 128 + x) * 4);
    }
    g.putImageData(im, 0, 0);
    halo = new THREE.CanvasTexture(c);
  }
  const m = new THREE.Mesh(new THREE.PlaneGeometry(largeur, profondeur).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({
    map: halo, color: new THREE.Color(couleur).multiplyScalar(force), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }));
  m.position.y = 0.03;
  m.renderOrder = 2;
  return m;
}

export function creerEnseigne(gabarit) {
  const objet = new THREE.Group(), logo = gabarit.clone(true), tubes = [];
  // laque presque noire, liseré par la lumière de son propre tube
  const laque = (couleur, z) => {
    const m = new THREE.MeshPhysicalMaterial({ color: 0x0b0a14, metalness: 0.7, roughness: 0.24, clearcoat: 1, clearcoatRoughness: 0.04 });
    m.onBeforeCompile = (s) => {
      s.uniforms.uTube = { value: new THREE.Color(couleur) };
      s.uniforms.uFeu = m.userData.feu;
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vLogo, vFace;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvLogo = position; vFace = normal;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vLogo, vFace; uniform vec3 uTube; uniform float uFeu;')
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
          float avant_ = smoothstep(-.16, .16, vLogo.z);
          totalEmissiveRadiance += uTube * uFeu * (vFace.z > .7 ? .10 : .55 * avant_ * avant_);`);
    };
    m.userData.feu = { value: 0 };
    return m;
  };
  logo.traverse((o) => {
    if (!o.isMesh) return;
    const nom = o.name, teinte = nom.startsWith('NITRO') ? CYAN : nom.startsWith('QUARTIER') ? ORANGE : ROSE;
    if (nom.includes('lettres')) {
      o.material = laque(teinte);
      tubes.push({ regler: (v) => { o.material.userData.feu.value = v; }, retard: teinte === CYAN ? 0 : 0.35 });
    } else {
      const plein = new THREE.Color(teinte).lerp(new THREE.Color(0xffffff), 0.12);
      o.material = new THREE.MeshBasicMaterial();
      tubes.push({ regler: (v) => { o.material.color.copy(plein).multiplyScalar(0.06 + v * 4.2); }, retard: teinte === CYAN ? 0 : teinte === ORANGE ? 0.35 : 0.75 });
    }
    o.castShadow = nom.includes('lettres');
  });
  objet.add(logo);
  const sols = [lueurSol(8.4, 5.2, ROSE, 0.9), lueurSol(6.6, 2.6, CYAN, 0.45)];
  objet.add(...sols);
  const pleins = sols.map((m) => m.material.color.clone());
  const alea = (n) => { const x = Math.sin(n * 91.7) * 43758.5; return x - Math.floor(x); };
  return {
    objet,
    sol(oui) { sols.forEach((m) => { m.visible = oui; }); },
    // t : secondes depuis l'allumage ; le tube hésite, tient, puis palpite à peine
    animer(t) {
      const feu = (r) => {
        const x = t - r;
        if (x < 0) return 0;
        if (x < 0.7) return alea(Math.floor(x * 22) + r * 10) < 0.35 + x * 0.6 ? 1 : 0.08;
        return (0.95 + 0.05 * Math.sin(t * 7 + r * 9)) * (alea(Math.floor(t * 14) + r * 50) > 0.994 ? 0.55 : 1);
      };
      for (const k of tubes) k.regler(feu(k.retard));
      sols.forEach((m, i) => { m.material.color.copy(pleins[i]).multiplyScalar(feu(i ? 0 : 0.75)); });
    },
    // cale le logo devant la caméra, à la place exacte d'un élément de la page
    caler(camera, element, temps) {
      const r = element.getBoundingClientRect(), D = 9, haut = 2 * D * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)), px = haut / innerHeight;
      const e = Math.min((r.width * px) / 7.8, (r.height * px) / 3.3);
      camera.updateMatrixWorld();
      objet.position.set((r.left + r.width / 2 - innerWidth / 2) * px, (innerHeight / 2 - r.top - r.height / 2) * px - 1.5 * e, -D).applyMatrix4(camera.matrixWorld);
      objet.quaternion.copy(camera.quaternion).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(-0.05 + Math.sin(temps * 0.5) * 0.04, Math.sin(temps * 0.7) * 0.22, 0)));
      objet.scale.setScalar(e);
    },
  };
}
