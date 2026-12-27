// Décor d'atmosphère : ciel, lune, cathédrale, parvis du titre, textures et halo lumineux.
import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import mur from '../assets/textures/mur.jpg';
import murN from '../assets/textures/mur_normal.jpg';
import sol from '../assets/textures/sol.jpg';
import solN from '../assets/textures/sol_normal.jpg';
import taille from '../assets/textures/taille.jpg';
import tailleN from '../assets/textures/taille_normal.jpg';
import bois from '../assets/textures/bois.jpg';
import boisN from '../assets/textures/bois_normal.jpg';

const PARVIS = 200; // le parvis de l'écran titre est loin au sud du château
const LUNE = new THREE.Vector3(-0.14, 0.42, -1).normalize();

// ---------- textures photo (Poly Haven, CC0), répétées tous les 3 m
const chargeur = new THREE.TextureLoader();
export function photo(url, couleur) {
  const t = chargeur.load(url);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 8;
  if (couleur) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
let jeux;
const textures = () => (jeux ||= {
  mur: [photo(mur, true), photo(murN)],
  taille: [photo(taille, true), photo(tailleN)],
  sol: [photo(sol, true), photo(solN)],
  bois: [photo(bois, true), photo(boisN)],
});

// verre au plomb : losanges colorés dessinés puis répétés sur les vitres
function verre(teintes) {
  const t = document.createElement('canvas');
  t.width = t.height = 256;
  const g = t.getContext('2d');
  let graine = 7;
  const alea = () => (graine = (graine * 16807) % 2147483647) / 2147483647;
  const cases = Array.from({ length: 4 * 8 }, () => [teintes[Math.floor(alea() * teintes.length)], 0.7 + alea() * 0.6]);
  for (let r = -1; r <= 8; r++) {
    for (let c = -1; c <= 4; c++) {
      const [teinte, force] = cases[((r + 8) % 8) * 4 + ((c + 4) % 4)];
      const x = c * 64 + (r & 1) * 32, y = r * 32;
      const d = g.createRadialGradient(x - 6, y - 8, 2, x, y, 34);
      const rgb = (k) => `rgb(${teinte.map((v) => Math.min(255, v * force * k)).join(',')})`;
      d.addColorStop(0, rgb(1.35));
      d.addColorStop(1, rgb(0.6));
      g.beginPath();
      g.moveTo(x, y - 32); g.lineTo(x + 32, y); g.lineTo(x, y + 32); g.lineTo(x - 32, y);
      g.closePath();
      g.fillStyle = d;
      g.fill();
      g.strokeStyle = '#0a0608';
      g.lineWidth = 4.5;
      g.stroke();
    }
  }
  const tex = new THREE.CanvasTexture(t);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  return tex;
}
let verres;
const vitres = () => (verres ||= {
  verre_rouge: verre([[220, 30, 24], [190, 18, 30], [240, 80, 24], [150, 12, 40], [250, 140, 40]]),
  verre_vitrail: verre([[30, 46, 130], [22, 34, 100], [40, 62, 150], [92, 22, 104], [130, 16, 34], [150, 104, 30]]),
});

// teinte et échelle (en mètres) de chaque matière
const MATIERES = {
  pierre: ['mur', 2.6, 0xaaa4ae], facade: ['mur', 3, 0x8a7ca6], facade_taille: ['taille', 2.2, 0x8c7e9c],
  ardoise: ['mur', 2, 0x45406a], taille0: ['taille', 2.4, 0xbab2b4], taille1: ['taille', 2.4, 0xcfc4bc],
  taille2: ['taille', 2.4, 0xa9a7b4], dalle0: ['sol', 3], dalle1: ['sol', 3], dalle2: ['sol', 3],
  bois: ['bois', 3], bois_fonce: ['bois', 3], verre_rouge: ['verre', 1.1], verre_vitrail: ['verre', 1.1],
};

export function texturer(o) {
  const m = o.material;
  m.flatShading = true;
  if (m.name === 'abime') { m.roughness = 1; m.metalness = 0; m.color.set(0x05040a); }
  const matiere = MATIERES[m.name];
  if (!matiere) return;
  const [type, echelle, teinte] = matiere;
  if (type !== 'verre') o.receiveShadow = true;
  if (type === 'mur' || type === 'taille') o.castShadow = true;
  // coordonnées de texture par projection sur la face dominante
  const geo = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry;
  o.updateWorldMatrix(true, false);
  const p = geo.attributes.position, uv = new Float32Array(p.count * 2);
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), n = new THREE.Vector3();
  for (let i = 0; i < p.count; i += 3) {
    a.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld);
    b.fromBufferAttribute(p, i + 1).applyMatrix4(o.matrixWorld);
    c.fromBufferAttribute(p, i + 2).applyMatrix4(o.matrixWorld);
    n.subVectors(c, b).cross(a.clone().sub(b));
    const ax = Math.abs(n.x), ay = Math.abs(n.y), az = Math.abs(n.z);
    [a, b, c].forEach((v, k) => {
      uv[(i + k) * 2] = (ax > ay && ax > az ? v.z : v.x) / echelle;
      uv[(i + k) * 2 + 1] = (ay >= ax && ay >= az ? v.z : v.y) / echelle;
    });
  }
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  o.geometry = geo;
  if (m.userData.pret) return; // matériau partagé : ne le préparer qu'une fois
  m.userData.pret = true;
  if (type === 'verre') {
    m.map = m.emissiveMap = vitres()[m.name];
    m.color.set(0x333038);
    m.emissive.set(0xffffff);
    m.emissiveIntensity = m.name === 'verre_vitrail' ? 1 : 1.35;
    m.roughness = 0.2;
    m.side = THREE.DoubleSide;
  } else {
    [m.map, m.normalMap] = textures()[type];
    m.normalScale.set(1.5, 1.5);
    if (teinte) m.color.set(teinte); else m.color.multiplyScalar(1.8);
    m.roughness = 0.9;
  }
  m.needsUpdate = true;
}

// ---------- ciel : dégradé violet, nuages, étoiles et pleine lune
function ciel() {
  return new THREE.Mesh(new THREE.SphereGeometry(400, 32, 20), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { temps: { value: 0 }, lune: { value: LUNE } },
    vertexShader: 'varying vec3 d; void main(){ d = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `
      uniform float temps; uniform vec3 lune; varying vec3 d;
      float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233))) * 43758.5453); }
      float b(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
        return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
      float nuage(vec2 p){ float s = 0., a = .5; for(int i=0;i<5;i++){ s += a*b(p); p *= 2.1; a *= .5; } return s; }
      void main(){
        vec3 v = normalize(d);
        float y = max(v.y, 0.);
        vec3 c = mix(vec3(.16,.055,.17), vec3(.016,.016,.07), pow(y, .5));
        float m = dot(v, lune);
        float n = smoothstep(.45, .85, nuage(v.xz / (y + .18) * 1.6 + vec2(temps * .008, 0.)));
        c += step(.9975, h(floor(v.xz / (y + .3) * 260.))) * (1. - n) * y;
        c += vec3(.35,.28,.6) * pow(max(m,0.), 40.) * .7;
        c = mix(c, vec3(.11,.06,.17) + vec3(.4,.3,.55) * pow(max(m,0.), 12.), n * .8);
        float disque = smoothstep(.99925, .99945, m);
        c = mix(c, vec3(1.5,1.4,1.55) * (.8 + .3 * b(v.xy * 90.)), disque * (1. - n * .55));
        gl_FragColor = vec4(c, 1.);
      }`,
  }));
}

export function creerAmbiance(rendu, scene, camera) {
  rendu.shadowMap.enabled = true;
  rendu.shadowMap.autoUpdate = false;
  rendu.shadowMap.needsUpdate = true;
  rendu.debug.checkShaderErrors = false; // chaque vérification bloque le chargement
  rendu.shadowMap.type = THREE.PCFSoftShadowMap;
  rendu.toneMappingExposure = 0.98;
  scene.fog = new THREE.FogExp2(0x1a0c24, 0.011);
  const voute = new THREE.HemisphereLight(0x7d78d0, 0x1c0d18, 0.95);
  scene.add(voute);
  const lune = new THREE.DirectionalLight(0xa9a4ff, 1.3);
  lune.castShadow = true;
  lune.shadow.mapSize.set(1024, 1024);
  Object.assign(lune.shadow.camera, { left: -18, right: 18, top: 18, bottom: -18, near: 1, far: 70 });
  lune.shadow.bias = -0.002;
  scene.add(lune, lune.target);
  // contre-jour violet qui détache le personnage du décor
  const contre = new THREE.PointLight(0xb48cff, 9, 6, 1.4);
  const appoint = new THREE.PointLight(0xff8a70, 5, 5, 1.4);
  scene.add(contre, appoint);
  // reflets doux pour le laiton, le marbre et le cuir
  const pmrem = new THREE.PMREMGenerator(rendu);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.12;
  const dome = ciel();
  scene.add(dome);

  const compo = new EffectComposer(rendu);
  compo.addPass(new RenderPass(scene, camera));
  const lueur = new UnrealBloomPass(new THREE.Vector2(512, 512), 0.55, 0.5, 0.82);
  compo.addPass(lueur);
  compo.addPass(new OutputPass());

  let heros, parvis, clair = 0;
  const rond = document.createElement('canvas');
  rond.width = rond.height = 32;
  const gr = rond.getContext('2d'), dg = gr.createRadialGradient(16, 16, 0, 16, 16, 16);
  dg.addColorStop(0, '#fff'); dg.addColorStop(0.35, '#fffc'); dg.addColorStop(1, '#fff0');
  gr.fillStyle = dg; gr.fillRect(0, 0, 32, 32);
  const braises = new THREE.Points(new THREE.BufferGeometry(), new THREE.PointsMaterial({
    color: 0xff5a3c, size: 0.09, map: new THREE.CanvasTexture(rond), transparent: true, opacity: 0.8, depthWrite: false }));
  const pos = new Float32Array(250 * 3).map((_, i) => (Math.random() - 0.5) * (i % 3 === 1 ? 6 : 24));
  braises.geometry.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  braises.frustumCulled = false;
  scene.add(braises);

  return {
    sansOmbres() { lune.castShadow = false; },
    redim(l, h) { compo.setPixelRatio(rendu.getPixelRatio()); compo.setSize(l, h); },
    installer(cathedrale, chateau, vampireTitre) {
      cathedrale.traverse((o) => { if (o.isMesh) texturer(o); });
      const fond = cathedrale.clone(true); // silhouette derrière le château
      fond.position.set(0, 0, -52);
      const face = cathedrale;
      face.position.set(0, 0, PARVIS - 34);
      parvis = new THREE.Group(); // visible sur l'écran titre seulement
      scene.add(fond, parvis);
      parvis.add(face);
      // tours d'enceinte et collines des Highlands
      const colline = new THREE.MeshBasicMaterial({ color: 0x0d0716 });
      for (let i = 0; i < 26; i++) {
        const a = (i / 26) * Math.PI * 2, r = 170 + (i % 3) * 25;
        const m = new THREE.Mesh(new THREE.ConeGeometry(38 + (i % 5) * 9, 22 + (i % 4) * 11, 7), colline);
        m.position.set(Math.cos(a) * r, 0, Math.sin(a) * r + (i % 2 ? PARVIS / 2 : 0));
        if (Math.abs(m.position.x) > 90 || m.position.z < -90) scene.add(m);
      }
      // parvis : allée pavée, grille et lanternes
      const sol = new THREE.Mesh(new THREE.PlaneGeometry(90, 90),
        new THREE.MeshStandardMaterial({ color: 0x2b2230, roughness: 0.55, metalness: 0.25 }));
      sol.rotation.x = -Math.PI / 2;
      sol.position.set(0, -0.02, PARVIS - 10);
      sol.receiveShadow = true;
      const allee = new THREE.Mesh(new THREE.BoxGeometry(5, 0.06, 36),
        new THREE.MeshStandardMaterial({ color: 0x5c4a56, map: textures().sol[0], normalMap: textures().sol[1], roughness: 0.4, metalness: 0.2 }));
      allee.position.set(0, 0, PARVIS - 16);
      parvis.add(sol, allee);
      const fer = new THREE.MeshStandardMaterial({ color: 0x141018, metalness: 0.8, roughness: 0.4 });
      const feu = new THREE.MeshBasicMaterial({ color: 0xffa050 });
      for (const s of [-1, 1]) {
        for (let z = PARVIS - 28; z <= PARVIS - 8; z += 6.5) {
          const mat = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.1, 2.6, 6), fer);
          mat.position.set(s * 3.3, 1.3, z);
          const l = new THREE.Mesh(new THREE.OctahedronGeometry(0.2), feu);
          l.position.set(s * 3.3, 2.75, z);
          parvis.add(mat, l);
        }
        for (let z = PARVIS - 30; z <= PARVIS + 4; z += 0.45) {
          const b = new THREE.Mesh(new THREE.ConeGeometry(0.05, 1.5, 4), fer);
          b.position.set(s * 7.5, 0.75, z);
          parvis.add(b);
        }
        const chaud = new THREE.PointLight(0xff5530, 40, 24, 1.6);
        chaud.position.set(s * 3.5, 3, PARVIS - 9);
        scene.add(chaud);
      }
      heros = vampireTitre;
      heros.position.set(-1.15, 0, PARVIS - 1.6);
      heros.scale.setScalar(1.2);
      heros.rotation.y = Math.PI + 0.35;
    },
    cadrerTitre(cam, t) {
      const large = cam.aspect > 1;
      cam.position.set((large ? 0.5 : -0.2) + Math.sin(t * 0.15) * 0.3, 1.5, PARVIS + (large ? 1.8 : 2.8));
      cam.lookAt(large ? -0.1 : -0.8, large ? 2.0 : 1.1, PARVIS - 12);
    },
    portrait(perso, toile2d) { // le portrait du menu est un vrai rendu du personnage
      const s = new THREE.Scene(), v = perso.o;
      const l = new THREE.DirectionalLight(0xffe4e0, 2.4); l.position.set(1, 1, 3);
      const c = new THREE.DirectionalLight(0x9060ff, 3); c.position.set(-3, 2, -1);
      s.add(v, l, c, new THREE.AmbientLight(0x665060, 1.6));
      perso.jouer('Idle');
      perso.mixer.update(0.1);
      s.updateMatrixWorld(true);
      const tete = v.getObjectByName('Head').getWorldPosition(new THREE.Vector3());
      const cam = new THREE.PerspectiveCamera(24, 1, 0.05, 10);
      cam.position.set(tete.x + 0.2, tete.y + 0.1, tete.z + 0.95);
      cam.lookAt(tete.x, tete.y + 0.04, tete.z);
      const r = new THREE.WebGLRenderer({ antialias: true, alpha: true });
      r.setSize(160, 160);
      r.toneMapping = THREE.ACESFilmicToneMapping;
      r.compile(s, cam);
      const dessiner = () => { r.render(s, cam); toile2d.getContext('2d').clearRect(0, 0, 160, 160); toile2d.getContext('2d').drawImage(r.domElement, 0, 0, 160, 160); };
      dessiner();
      setTimeout(() => { dessiner(); r.dispose(); r.forceContextLoss(); }, 800); // textures décodées
    },
    rendre(dt, J) {
      dome.position.copy(camera.position);
      dome.material.uniforms.temps.value += dt;
      const titre = camera.position.z > 100;
      const x = titre ? 0 : J.x, z = titre ? PARVIS - 6 : J.z;
      const y = titre ? 0 : J.y, large = titre || !J.dehors ? 18 : 30;
      lune.target.position.set(x, y, z);
      lune.position.set(x + 12, y + 26, z + 14);
      if (lune.shadow.camera.right !== large) {
        Object.assign(lune.shadow.camera, { left: -large, right: large, top: large, bottom: -large });
        lune.shadow.camera.updateProjectionMatrix();
      }
      // dehors, le clair de lune domine ; transition douce au passage des portes
      clair += ((!titre && J.dehors ? 1 : 0) - clair) * Math.min(1, dt * 2);
      voute.intensity = 0.95 + clair * 1.5;
      lune.intensity = 1.3 + clair * 1.9;
      if (parvis) parvis.visible = titre;
      braises.material.color.set(J.dehors ? 0xb8ffa0 : 0xff5a3c); // lucioles dans la forêt
      if (heros) {
        heros.visible = titre;
      }
      if (titre) {
        contre.position.set(-2.4, 2.6, PARVIS - 3);
        appoint.position.set(0.2, 1.8, PARVIS);
      } else { // derrière et devant, par rapport à la caméra
        const dx = camera.position.x - J.x, dz = camera.position.z - J.z, n = Math.hypot(dx, dz) || 1;
        contre.position.set(J.x - dx / n * 1.2 - dz / n * 0.9, J.y + 2.5, J.z - dz / n * 1.2 + dx / n * 0.9);
        appoint.position.set(J.x + dx / n * 1.4 + dz / n * 0.6, J.y + 2.2, J.z + dz / n * 1.4 - dx / n * 0.6);
      }
      const p = braises.geometry.attributes.position;
      for (let i = 0; i < p.count; i++) {
        const y = p.getY(i) + dt * (0.15 + (i % 7) * 0.04);
        p.setY(i, y > 5 ? 0 : y);
      }
      p.needsUpdate = true;
      braises.position.set(x, titre ? 0 : J.y, z);
      compo.render();
    },
  };
}
