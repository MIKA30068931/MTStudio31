// Décor d'atmosphère : ciel, lune, cathédrale, parvis du titre, textures et halo lumineux.
import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { Etalonnage } from './etalonnage.js';
import { Volumetrie } from './volumetrie.js';
import { Miroir } from './miroir.js';
import { motif, reliefImage } from './relief.js';
import mur from '../assets/textures/mur.jpg';
import murN from '../assets/textures/mur_normal.jpg';
import sol from '../assets/textures/sol.jpg';
import solN from '../assets/textures/sol_normal.jpg';
import taille from '../assets/textures/taille.jpg';
import tailleN from '../assets/textures/taille_normal.jpg';
import bois from '../assets/textures/bois.jpg';
import boisN from '../assets/textures/bois_normal.jpg';
import { texturesArdoise } from './toitures.js';
import { ETAGE } from './etages.js';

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
  ardoise: ['tuile', 3.2, 0xb4b2cc], taille0: ['taille', 2.4, 0xbab2b4], taille1: ['taille', 2.4, 0xcfc4bc],
  taille2: ['taille', 2.4, 0xa9a7b4], dalle0: ['sol', 3], dalle1: ['sol', 3], dalle2: ['sol', 3],
  bois: ['bois', 3], bois_fonce: ['bois', 3], verre_rouge: ['verre', 1.1], verre_vitrail: ['verre', 1.1],
  // relief seul, la couleur reste celle du modèle
  tartan_bleu: ['toile', 0.22], tartan_vert: ['toile', 0.22], tartan_or: ['toile', 0.22], velours: ['velours', 0.7],
  tapis: ['velours', 0.35], tenture: ['velours', 0.5], bronze: ['metal', 0.3], galon: ['toile', 0.12],
  bois_parquet: ['bois', 2.2], drap: ['velours', 0.8], cuivre: ['metal', 0.4], paille: ['poil', 0.5], marbre_noir: ['velours', 0.5],
  chaume: ['poil', 0.6], platre: ['velours', 1.4], toile_r: ['toile', 0.3], toile_e: ['toile', 0.3], toile_t: ['toile', 0.4], etal: ['toile', 0.3],
  fourrure: ['poil', 0.4], fer: ['metal', 0.35], or: ['metal', 0.14], reseau: ['metal', 0.6],
};

export function texturer(o) {
  const m = o.material;
  m.flatShading = true;
  if (m.name === 'abime') { m.roughness = 1; m.metalness = 0; m.color.set(0x05040a); }
  if (m.name === 'soie') Object.assign(m, { side: THREE.DoubleSide, transparent: true, opacity: 0.35, depthWrite: false });
  const matiere = MATIERES[m.name];
  if (!matiere) return;
  const [type, echelle, teinte] = matiere;
  if (type !== 'verre') o.receiveShadow = true;
  if (type === 'mur' || type === 'taille' || type === 'tuile') o.castShadow = true;
  // coordonnées de texture par projection sur la face dominante
  const geo = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry;
  o.updateWorldMatrix(true, false);
  const p = geo.attributes.position, uv = new Float32Array(p.count * 2);
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), n = new THREE.Vector3(), rang = new THREE.Vector3(), chute = new THREE.Vector3();
  for (let i = 0; i < p.count; i += 3) {
    a.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld);
    b.fromBufferAttribute(p, i + 1).applyMatrix4(o.matrixWorld);
    c.fromBufferAttribute(p, i + 2).applyMatrix4(o.matrixWorld);
    n.subVectors(c, b).cross(a.clone().sub(b));
    if (type === 'tuile') { // les rangs suivent l'égout, quelle que soit l'orientation du pan
      n.normalize(); rang.set(n.z, 0, -n.x); if (rang.lengthSq() < 1e-6) rang.set(1, 0, 0); rang.normalize(); chute.crossVectors(n, rang); if (chute.y < 0) chute.negate();
      [a, b, c].forEach((v, k) => { uv[(i + k) * 2] = v.dot(rang) / echelle; uv[(i + k) * 2 + 1] = v.dot(chute) / echelle; });
      continue;
    }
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
    m.normalMap = (m.map.userData.relief ||= reliefImage(m.map, 4)); // le plomb ressort entre les losanges
    m.side = THREE.DoubleSide;
  } else if (['toile', 'velours', 'poil', 'metal'].includes(type)) {
    m.normalMap = motif(type);
  } else {
    [m.map, m.normalMap] = type === 'tuile' ? texturesArdoise() : textures()[type];
    m.normalScale.set(1.5, 1.5);
    if (teinte) m.color.set(teinte); else m.color.multiplyScalar(1.8);
    m.roughness = type === 'tuile' ? 0.6 : 0.9;
  }
  m.needsUpdate = true;
}

// ---------- ciel : dégradé violet, nuages, étoiles et pleine lune
function ciel() {
  return new THREE.Mesh(new THREE.SphereGeometry(400, 32, 20), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { temps: { value: 0 }, lune: { value: LUNE }, brume: { value: new THREE.Color() }, voile: { value: 0 } },
    vertexShader: 'varying vec3 d; void main(){ d = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `
      uniform float temps, voile; uniform vec3 lune, brume; varying vec3 d;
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
        c = mix(c, brume * 1.5 + vec3(.3,.34,.5) * .1 * pow(max(m,0.), 6.), exp(-y * 9.) * voile); // le ciel se fond dans la brume
        gl_FragColor = vec4(c, 1.);
      }`,
  }));
}

export function creerAmbiance(rendu, scene, camera, leger) {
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
  if (!leger) compo.renderTarget2.samples = 4; // contours lissés
  compo.renderTarget2.depthTexture = new THREE.DepthTexture(1, 1, THREE.UnsignedIntType);
  compo.addPass(new RenderPass(scene, camera));
  const volumes = new Volumetrie(camera, lune, leger ? 7 : 14);
  if (leger) volumes.finesse = 0.33;
  compo.addPass(volumes);
  const lueur = new UnrealBloomPass(new THREE.Vector2(512, 512), 0.55, 0.5, 0.82);
  // un pixel invalide ne doit jamais entrer dans la lueur
  lueur.materialHighPassFilter.fragmentShader = lueur.materialHighPassFilter.fragmentShader.replace(/vec4 texel = texture2D\( tDiffuse, vUv \);/, '$& if (!(dot(texel.rgb, vec3(1.)) < 1e4)) texel = vec4(0.);');
  compo.addPass(lueur);
  const etalonnage = new Etalonnage(rendu);
  compo.addPass(etalonnage);
  const miroir = new Miroir(rendu, scene, camera, leger);
  miroir.u.versLune.value.copy(LUNE);
  etalonnage.u.tVolume.value = volumes.cible.texture;
  etalonnage.u.projInv.value = camera.projectionMatrixInverse;
  const soleil = new THREE.Vector3(), JOUR = new THREE.Vector3(12, 26, 14), VERRIERES = new THREE.Vector3(6, 17, 20), NUIT = new THREE.Vector3(-9, 29, -21);
  const LEVANT = new THREE.Vector3(), DORE = new THREE.Color(0xffa860), CIELJOUR = new THREE.Color(0xffc9a0), HORIZON = new THREE.Color(0xc87848);
  const LUNES = [0xa9a4ff, 0xb4ccff].map((c) => new THREE.Color(c)), VOUTES = [0x7d78d0, 0x6f8fc8].map((c) => new THREE.Color(c));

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
    compo, etalonnage, volumes, miroir,
    eau: null, // surface du loch : { hauteur, sphere }, posée par la forêt
    autresPieces: () => [],
    caches: { sol: [], eau: [] }, // ce qui n'a pas besoin d'apparaître dans chaque reflet
    sansOmbres() { lune.castShadow = false; },
    sansLissage() { compo.renderTarget2.samples = 0; compo.renderTarget2.dispose(); volumes.alleger(); miroir.alleger(); },
    sansReflets() { miroir.actif = false; },
    redim(l, h) { compo.setPixelRatio(rendu.getPixelRatio()); compo.setSize(l, h); miroir.redim(l * rendu.getPixelRatio(), h * rendu.getPixelRatio()); etalonnage.u.tailleVolume.value.set(volumes.cible.width, volumes.cible.height); },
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
      miroir.mouiller(sol, 0.12);
      miroir.mouiller(allee, 0.1);
      chateau.traverse((o) => { if (o.isMesh && /^dalle/.test(o.material.name)) miroir.mouiller(o, 0); });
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
    rendre(dt, J, lieu) {
      dome.position.copy(camera.position);
      dome.material.uniforms.temps.value += dt;
      const titre = camera.position.z > 100;
      const x = titre ? 0 : J.x, z = titre ? PARVIS - 6 : J.z;
      const y = titre ? 0 : J.y, large = titre || !J.dehors ? 18 : 30;
      lune.target.position.set(x, y, z);
      if (lune.shadow.camera.right !== large) {
        Object.assign(lune.shadow.camera, { left: -large, right: large, top: large, bottom: -large });
        lune.shadow.camera.updateProjectionMatrix();
      }
      // dehors, le clair de lune domine ; transition douce au passage des portes
      clair += ((!titre && J.dehors ? 1 : 0) - clair) * Math.min(1, dt * 2);
      // en forêt la lumière vient de la lune que l'on voit, au nord : contre-jour et rayons entre les arbres
      // dans la Grande Salle elle entre plus bas, par les trois verrières du sud, et tombe sur la table
      soleil.lerpVectors(lieu === 'hall' && !titre ? VERRIERES : JOUR, NUIT, clair);
      if (J.aube > 0 && !titre) soleil.lerp(LEVANT.set(30, 5 + J.aube * 14, -2), Math.min(1, J.aube * 3));
      lune.position.set(x + soleil.x, y + soleil.y, z + soleil.z);
      voute.intensity = (titre ? 0.95 : 1.25) + clair * 1.2; // sous les plafonds, la lune ne donne plus que par les fenêtres
      const close = !titre && !J.dehors && lieu !== 'hall' && lieu !== 'cour'; // pièce fermée : ni lune ni ombres à calculer
      lune.intensity = close ? 0 : (lieu === 'hall' && !titre ? 4.2 : 1.3) + clair * 1.9;
      if (close) rendu.shadowMap.needsUpdate = false;
      // la vraie couleur de la nuit : lune argentée dehors, pour que les flammes ressortent
      const froid = clair * etalonnage.u.force.value;
      lune.color.lerpColors(LUNES[0], LUNES[1], froid);
      voute.color.lerpColors(VOUTES[0], VOUTES[1], froid);
      if (J.aube > 0 && !titre) { lune.color.lerp(DORE, Math.min(1, J.aube * 2.5)); lune.intensity += J.aube * 2.2; voute.color.lerp(CIELJOUR, J.aube * 0.8); voute.intensity += J.aube * 1.1; }
      if (J.foudre > 0) { J.foudre = Math.max(0, J.foudre - dt * 3.2); voute.intensity += J.foudre * (J.foudre > 0.7 || J.foudre < 0.4 ? 7 : 1.5); }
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
      J.eclair = Math.max(0, (J.eclair || 0) - dt * 2.2);
      etalonnage.maj(dt, titre ? { lieu: 'titre', danger: 0, faiblesse: 0, eclair: 0 }
        : { lieu: J.look || lieu, danger: J.peril ? 1 : 0, faiblesse: Math.min(1, Math.max(0, (32 - J.sang) / 26)), eclair: J.eclair }, scene.fog);
      if (J.aube > 0 && !titre) scene.fog.color.lerp(HORIZON, J.aube * 0.75);
      const f = etalonnage.u.force.value;
      if (titre) soleil.set(0, 9.5, PARVIS - 30); else soleil.copy(LUNE).multiplyScalar(300).add(camera.position);
      volumes.maj(dt, { lune: f * (titre ? 0.2 : 0.2 + clair * 0.15), brume: 0.02, sol: titre || J.chauve ? 0 : J.y, // vue du ciel, la brume reste au sol
       
        rayons: f * (titre ? 1.8 : 0.3 + clair * 0.4), source: soleil });
      dome.material.uniforms.brume.value.copy(scene.fog.color);
      dome.material.uniforms.voile.value = etalonnage.u.force.value * 0.75;
      miroir.u.eclatLune.value = clair;
      const loch = this.eau;
      if (titre) miroir.maj(dt, 0, 'sol', this.caches.sol);
      else if (!J.dehors) miroir.maj(dt, J.y > 4.9 && lieu !== 'hall' ? ETAGE : 0, 'sol', [...this.caches.sol, ...this.autresPieces()]);
      else miroir.maj(dt, loch?.hauteur ?? 0, loch && camera.position.distanceTo(loch.sphere.center) < 95 && miroir.voit(loch.sphere) ? 'eau' : null, this.caches.eau);
      compo.render();
    },
  };
}
