// Rendu de la ville : ciel photographié, matériaux, vitres habitées, océan,
// végétation, ombres et étalonnage. Jour doré et nuit.
import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';

const TEINTES = [0xf6ead8, 0xf0b9a2, 0xaed4cf, 0xf1d795, 0xfaf6ee, 0xdca58c, 0xc6d5df, 0xe8c6c9];
const TOILES = [0xc8452f, 0x1f6f78, 0xe9e2d2, 0xe0a030, 0x2f4a6d, 0x7a9a5a, 0xe77e5c, 0xf4f0e6];
const NEONS = [0xff4fa8, 0x35d6ff, 0xffa53a, 0x7dffb2, 0xff6a4d, 0xb58cff, 0xfff0c9, 0x4fa8ff];
const BRIQUES = [0xffffff, 0xf0dcc8, 0xd8c4b8, 0xffe8d8, 0xe0d0c0, 0xc8b0a0, 0xffffff, 0xd0c8c0];
import { creerSalon } from './salon.js';

export const NIVEAUX = ['légère', 'haute', 'ultra', 'cinéma'];
const NOMS_URL = ['legere', 'haute', 'ultra', 'cinema'];

// bruit sur plusieurs échelles, raccordable bord à bord
function bruit(taille, graine) {
  let a = graine;
  const alea = () => ((a = (a * 16807) % 2147483647) / 2147483647);
  const out = new Float32Array(taille * taille);
  const l = (t) => t * t * (3 - 2 * t);
  for (const [cases, poids] of [[4, 0.4], [16, 0.3], [64, 0.2], [128, 0.1]]) {
    const g = Array.from({ length: cases * cases }, alea);
    for (let y = 0; y < taille; y++) for (let x = 0; x < taille; x++) {
      const fx = (x / taille) * cases, fy = (y / taille) * cases, x0 = fx | 0, y0 = fy | 0;
      const tx = l(fx - x0), ty = l(fy - y0), v = (i, j) => g[((y0 + j) % cases) * cases + ((x0 + i) % cases)];
      out[y * taille + x] += poids * ((v(0, 0) * (1 - tx) + v(1, 0) * tx) * (1 - ty) + (v(0, 1) * (1 - tx) + v(1, 1) * tx) * ty);
    }
  }
  return out;
}

function texture(taille, pixel) { // pixel(i) → [r, v, b] entre 0 et 255
  const d = new Uint8Array(taille * taille * 4);
  for (let i = 0; i < taille * taille; i++) d.set([...pixel(i).map((v) => Math.max(0, Math.min(255, v))), 255], i * 4);
  const t = new THREE.DataTexture(d, taille, taille);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 8;
  t.needsUpdate = true;
  return t;
}

// coordonnées de texture en mètres, selon l'orientation de chaque face
function uvMonde(geo, echelle) {
  const p = geo.attributes.position, n = geo.attributes.normal, uv = new Float32Array(p.count * 2);
  for (let i = 0; i < p.count; i++) {
    const ax = Math.abs(n.getX(i)), ay = Math.abs(n.getY(i)), az = Math.abs(n.getZ(i));
    const [u, v] = ay > ax && ay > az ? [p.getX(i), p.getZ(i)] : ax > az ? [p.getZ(i), p.getY(i)] : [p.getX(i), p.getY(i)];
    uv.set([u / echelle, v / echelle], i * 2);
  }
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
}

// Pièces en trompe-l'œil : le rayon de vue est poursuivi derrière la vitre
const PIECES_SOMMET = `
  vPiece = position; vNPiece = normal;
  vOeil = (inverse(modelMatrix) * vec4(cameraPosition, 1.)).xyz;
  vGraine = fract(modelMatrix[3].x * .137 + modelMatrix[3].z * .071);`;
const PIECES_FONCTIONS = `
  varying vec3 vPiece, vNPiece, vOeil; varying float vGraine;
  uniform float uNuit;
  float h1(vec3 p){ p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
  vec3 piece(out float voile){
    vec3 n = normalize(vNPiece), t = vec3(n.z, 0., -n.x), d = normalize(vPiece - vOeil);
    vec3 r = vec3(dot(d, t), d.y, max(-dot(d, n), .02));
    #ifdef BOUTIQUE
      vec3 T = vec3(7., 4.2, 7.); vec2 c = vec2(dot(vPiece, t) / T.x, vPiece.y / T.y);
    #else
      vec3 T = vec3(3.5, 3.4, 4.5); vec2 c = vec2(dot(vPiece, t) / T.x, (vPiece.y - 4.2) / T.y);
    #endif
    vec2 id = floor(c); vec3 o = vec3(fract(c) * T.xy, 0.);
    vec3 g = vec3(id, dot(n.xz, vec2(3., 7.)) + vGraine * 97.);
    float a = h1(g), b = h1(g + 5.3), e = h1(g + 11.7);
    vec3 k = (step(0., r) * T - o) / (r + sign(r) * 1e-4);
    float m = min(k.x, min(k.y, k.z)); vec3 h = o + r * m;
    vec3 mur = mix(vec3(.62,.56,.48), mix(vec3(.45,.55,.58), vec3(.66,.5,.42), b), a);
    vec3 col = mur;
    if (m == k.y) col = r.y > 0. ? vec3(.72) : mix(vec3(.3,.2,.13), vec3(.45,.43,.4), step(.5, e));
    #ifdef BOUTIQUE
      if (m == k.x) {
        vec2 q = vec2(h.z * 1.6, h.y * 1.7); float p = h1(vec3(floor(q * vec2(2., 1.)), b * 50.));
        col = mur * .8;
        if (h.y < 2.6 && h.z > .8 && fract(q.y) < .78) col = mix(vec3(.22,.17,.12), .6 * (.55 + .45 * cos(6.28 * (p + vec3(0., .2, .45)))), .7) * (.65 + .35 * step(.14, fract(q.x * 2.)));
      }
    #endif
    if (m == k.z) {
      #ifdef BOUTIQUE
        vec2 q = vec2(h.x * 2.2, h.y * 2.); float p = h1(vec3(floor(q * vec2(2., 1.)), a * 50.));
        if (h.y < 2.9 && fract(q.y) < .8) col = mix(vec3(.24,.2,.16), .55 * (.62 + .38 * cos(6.28 * (p + vec3(0., .16, .34)))), .8) * (.6 + .4 * step(.12, fract(q.x * 2.)));
      #else
        vec2 q = abs(h.xy - vec2(1. + b * 1.4, 1.75)) - vec2(.45, .32);
        if (max(q.x, q.y) < 0.) col = .5 * (.6 + .4 * cos(6.28 * (e + vec3(0., .3, .6))));
        if (h.y < .95 && abs(h.x - 1.7) < 1.05) col = mix(vec3(.25,.22,.2), vec3(.5,.25,.2), a);
      #endif
    }
    // meuble à mi-profondeur
    float zm = T.z * .5; vec3 w = o + r * (zm / r.z);
    if (zm / r.z < m && w.y < .8 + b * .5 && abs(w.x - T.x * (.3 + .4 * e)) < .55) { col = mix(vec3(.16,.12,.1), vec3(.5,.45,.38), e); h = w; }
    float prof = h.z / T.z;
    #ifdef BOUTIQUE
      float allume = 1.;
      vec3 lum = vec3(1., .93, .82) * mix(.62, .85, uNuit);
    #else
      float allume = step(mix(.9, .52, uNuit), h1(g + 23.1));
      vec3 lum = mix(vec3(1., .72, .42), vec3(.85, .93, 1.), step(.8, b)) * mix(.55, 1.05, uNuit);
    #endif
    vec3 jour = vec3(.62, .68, .78) * mix(.62, .1, prof) * (1. - uNuit * .97);
    vec2 pl = (h.xz - T.xz * .5) / T.xz;
    col *= jour + allume * lum * (1.15 - 1.1 * dot(pl, pl)) * mix(.65, 1., h.y / T.y);
    voile = 0.;
    #ifndef BOUTIQUE
      // rideaux et stores juste derrière la vitre
      vec2 v = o.xy + r.xy * (.18 / r.z);
      float pli = .85 + .15 * sin(v.x * 42.);
      float bord = mix(.25, 1.5, h1(g + 3.9));
      if (e < .55 && (v.x < bord || v.x > T.x - bord * b)) { voile = 1.; }
      else if (e > .8 && v.y > mix(1., 2.6, a)) { voile = 1.; pli = .8 + .2 * step(.25, fract(v.y * 9.)); }
      if (voile > 0.) col = mix(vec3(.8,.76,.68), vec3(.62,.66,.68), b) * pli * (vec3(.42) * (1. - uNuit * .97) + allume * lum * .55);
    #endif
    return col;
  }`;

export function creerDecor() {
  const params = new URLSearchParams(location.search);
  const rendu = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  rendu.toneMapping = THREE.ACESFilmicToneMapping;
  rendu.shadowMap.enabled = true;
  rendu.shadowMap.type = THREE.PCFSoftShadowMap;
  document.body.prepend(rendu.domElement);

  const scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0xcdbfb4, 0.0022);
  const camera = new THREE.PerspectiveCamera(65, 1, 0.3, 1500);
  const uNuit = { value: 0 }, uTemps = { value: 0 };
  let nuit = false;

  // ---------------------------------------------------------- ciels
  const ciel = new THREE.Mesh(new THREE.SphereGeometry(1200, 32, 16), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    vertexShader: 'varying vec3 d; void main(){ d = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec3 d;
      void main(){ float h = max(d.y, 0.);
        vec3 c = mix(vec3(.045,.045,.085), vec3(.006,.011,.03), pow(h, .35));
        c += vec3(.10,.06,.045) * exp(-h*9.);
        vec3 q = floor(normalize(d)*230.);
        float e = fract(sin(dot(q, vec3(12.9898,78.233,37.719))) * 43758.5453);
        c += step(.9988, e) * smoothstep(.1,.4,h) * .5;
        gl_FragColor = vec4(c, 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  }));
  ciel.visible = false;
  scene.add(ciel);
  const pmrem = new THREE.PMREMGenerator(rendu);
  const studio = new THREE.Scene();
  studio.background = new THREE.Color(0x0b0f1d);
  for (const [couleur, force, x, y, z, l, h] of [
    [0xbfd4ff, 1.5, 0, 12, 0, 14, 5], [0xff2bd6, 2.5, -12, 2, -4, 6, 1.5], [0x22e5ff, 2.5, 12, 3, 5, 7, 1.5],
    [0xff8a1e, 2.5, 3, 1.5, -12, 9, 1], [0xffe3a3, 4, -5, 5, 11, 2, 2], [0xffe3a3, 4, 9, 5, -9, 2, 2]]) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(l, h),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(couleur).multiplyScalar(force), side: THREE.DoubleSide }));
    m.position.set(x, y, z);
    m.lookAt(0, 0, 0);
    studio.add(m);
  }
  const envNuit = pmrem.fromScene(studio, 0.02).texture;
  let envJour = null, fondJour = null;
  const cielCharge = new HDRLoader().loadAsync('assets/ciel_dore.hdr').then((t) => {
    t.mapping = THREE.EquirectangularReflectionMapping;
    fondJour = t;
    envJour = pmrem.fromEquirectangular(t).texture;
    reglerHeure(params.has('nuit'));
  });

  // ---------------------------------------------------------- lumières
  const hemi = new THREE.HemisphereLight(0x8aa0e0, 0x3a2620, 0);
  const soleil = new THREE.DirectionalLight(0xffc48a, 4);
  soleil.castShadow = true;
  Object.assign(soleil.shadow.camera, { left: -80, right: 80, top: 80, bottom: -80, near: 10, far: 420 });
  soleil.shadow.camera.updateProjectionMatrix();
  soleil.shadow.bias = -0.0003;
  soleil.shadow.normalBias = 0.06;
  scene.add(hemi, soleil, soleil.target);
  const dirSoleil = new THREE.Vector3(0.7, 0.46, 0.6).normalize(); // même azimut que le soleil de la photo
  const phare = new THREE.SpotLight(0xe6efff, 0, 70, 0.55, 0.6, 1.2);
  scene.add(phare, phare.target);
  const lampesProches = [0, 1, 2, 3].map(() => new THREE.PointLight(0xffc27a, 0, 26, 1.6));
  scene.add(...lampesProches);

  // ---------------------------------------------------------- reflets
  // 1. sol mouillé : la scène est rendue une seconde fois, vue de sous la chaussée
  const uReflet = { value: 0 }, uMatReflet = { value: new THREE.Matrix4() };
  const miroir = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  const camMiroir = new THREE.PerspectiveCamera(), sousSol = [];
  const plan = new THREE.Plane(), clip = new THREE.Vector4(), qClip = new THREE.Vector4(), but = new THREE.Vector3();
  function rendreMiroir() {
    camera.updateMatrixWorld();
    camMiroir.position.setFromMatrixPosition(camera.matrixWorld);
    camera.getWorldDirection(but).add(camMiroir.position);
    camMiroir.position.y *= -1;
    but.y *= -1;
    camMiroir.up.set(0, 1, 0);
    camMiroir.lookAt(but);
    camMiroir.far = 500;
    camMiroir.updateMatrixWorld();
    camMiroir.projectionMatrix.copy(camera.projectionMatrix);
    uMatReflet.value.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1)
      .multiply(camMiroir.projectionMatrix).multiply(camMiroir.matrixWorldInverse);
    // plan de coupe oblique : rien de ce qui est sous la route n'apparaît
    plan.set(Y, 0.0).applyMatrix4(camMiroir.matrixWorldInverse);
    clip.set(plan.normal.x, plan.normal.y, plan.normal.z, plan.constant);
    const P = camMiroir.projectionMatrix.elements;
    qClip.set((Math.sign(clip.x) + P[8]) / P[0], (Math.sign(clip.y) + P[9]) / P[5], -1, (1 + P[10]) / P[14]);
    clip.multiplyScalar(2 / clip.dot(qClip));
    P[2] = clip.x; P[6] = clip.y; P[10] = clip.z + 1; P[14] = clip.w;
    camMiroir.projectionMatrixInverse.copy(camMiroir.projectionMatrix).invert();
    rendreAnnexe(sousSol, () => { rendu.setRenderTarget(miroir); rendu.clear(); rendu.render(scene, camMiroir); });
  }
  // 2. carrosserie : une face de cube par image autour de la voiture pilotée
  const cube = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType });
  const camCube = new THREE.CubeCamera(0.4, 160, cube);
  scene.add(camCube);
  let voitureRefl = null, face = -1;
  function rendreCube() {
    if (!voitureRefl) return;
    if (face < 0 || face === 5) camCube.position.copy(voitureRefl.position).setY(1.1);
    rendreAnnexe([voitureRefl], () => {
      if (face < 0) camCube.update(rendu, scene);
      else { rendu.setRenderTarget(cube, (face + 1) % 6); rendu.clear(); rendu.render(scene, camCube.children[(face + 1) % 6]); }
    });
    face = (face + 1) % 6;
    if (face === 5) cube.texture.needsPMREMUpdate = true;
  }
  function rendreAnnexe(caches, f) {
    const vus = caches.filter((o) => o.visible), cible = rendu.getRenderTarget();
    vus.forEach((o) => { o.visible = false; });
    rendu.shadowMap.autoUpdate = false;
    f();
    rendu.shadowMap.autoUpdate = true;
    rendu.setRenderTarget(cible);
    vus.forEach((o) => { o.visible = true; });
  }
  const cloner = (m) => Object.assign(m.clone(), { onBeforeCompile: m.onBeforeCompile, customProgramCacheKey: m.customProgramCacheKey });
  function refleter(modele) { // null quand le joueur descend
    const brillant = /^(peinture|vitre|lentille|chrome|jante|optique)$/;
    if (voitureRefl) voitureRefl.traverse((o) => { if (o.isMesh && o.material.envMap === cube.texture) { o.material.envMap = null; o.material.needsUpdate = true; } });
    voitureRefl = niveau >= 1 ? modele : null;
    face = -1;
    if (!voitureRefl) return;
    const copies = new Map();
    modele.traverse((o) => {
      if (!o.isMesh || !brillant.test(o.material.name)) return;
      if (!copies.has(o.material)) copies.set(o.material, o.material.userData.perso ? o.material : cloner(o.material));
      o.material = copies.get(o.material);
      o.material.userData = { perso: true };
      o.material.envMap = cube.texture;
      o.material.envMapIntensity = 1;
      o.material.needsUpdate = true;
    });
  }

  // ---------------------------------------------------------- chaîne d'effets
  const composeur = new EffectComposer(rendu, new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 }));
  const passe = new RenderPass(scene, camera);
  composeur.addPass(passe);
  const ao = new GTAOPass(scene, camera, 4, 4);
  ao.updateGtaoMaterial({ radius: 1.6, distanceExponent: 1.4, thickness: 1, scale: 1.15, samples: 12 });
  ao.blendIntensity = 0.9;
  composeur.addPass(ao);
  // rayons du soleil et flou de vitesse, calculés avant la compression des lumières
  const optique = new ShaderPass({
    uniforms: { tDiffuse: { value: null }, uSoleil: { value: new THREE.Vector3() }, uVitesse: { value: 0 } },
    vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `uniform sampler2D tDiffuse; uniform vec3 uSoleil; uniform float uVitesse; varying vec2 v;
      float alea(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233))) * 43758.5453); }
      void main(){
        vec2 q = v - vec2(.5, .46); float j = alea(gl_FragCoord.xy);
        vec3 c = texture2D(tDiffuse, v).rgb;
        float force = uVitesse * smoothstep(.12, .7, length(q));
        if (force > .001) { c = vec3(0.); for (int i = 0; i < 10; i++) c += min(texture2D(tDiffuse, v - q * force * (float(i) + j) / 10.).rgb, 12.); c /= 10.; }
        if (uSoleil.z > .001) {
          vec2 pas = (uSoleil.xy - v) / 28.; vec2 p = v + pas * j; vec3 r = vec3(0.); float w = 1.;
          for (int i = 0; i < 28; i++) { vec3 e = min(texture2D(tDiffuse, clamp(p, .001, .999)).rgb, 6.); r += e * smoothstep(1.4, 3.2, dot(e, vec3(.333))) * w; w *= .95; p += pas; }
          c += r / 28. * uSoleil.z * vec3(1., .82, .6);
        }
        gl_FragColor = vec4(c, 1.); }`,
  });
  composeur.addPass(optique);
  const halo = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.18, 0.6, 1);
  composeur.addPass(halo);
  composeur.addPass(new OutputPass());
  const etalonnage = new ShaderPass({
    uniforms: { tDiffuse: { value: null }, uNuit },
    vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `uniform sampler2D tDiffuse; uniform float uNuit; varying vec2 v;
      void main(){ vec3 c = texture2D(tDiffuse, v).rgb;
        float l = dot(c, vec3(.2126,.7152,.0722));
        c = mix(vec3(l), c, 1.03);
        c = mix(c, c * c * (3. - 2. * c), .28);
        c *= mix(mix(vec3(.97,.99,1.03), vec3(1.02,1.,.97), smoothstep(.15,.8,l)), vec3(.97,1.,1.06), uNuit);
        vec2 q = v - .5; c *= 1. - dot(q, q) * .42;
        c += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898,78.233))) * 43758.5453) - .5) / 170.;
        gl_FragColor = vec4(c, 1.); }`,
  });
  composeur.addPass(etalonnage);

  let niveau = params.has('leger') ? 0 : NOMS_URL.indexOf(params.get('qualite'));
  if (niveau < 0) niveau = matchMedia('(pointer:coarse)').matches ? 1 : 3;
  function appliquerQualite() {
    rendu.setPixelRatio(Math.min(devicePixelRatio, [1, 1.25, 1.5, 2][niveau]));
    soleil.castShadow = niveau > 0;
    soleil.shadow.mapSize.setScalar(niveau >= 2 ? 4096 : 2048);
    soleil.shadow.map?.dispose();
    soleil.shadow.map = null;
    ao.enabled = niveau >= 2;
    uReflet.value = niveau >= 2 ? 1 : 0;
    cube.setSize([128, 256, 384, 512][niveau], [128, 256, 384, 512][niveau]);
    face = -1;
    composeur.setPixelRatio(rendu.getPixelRatio());
    redimensionner();
  }
  function redimensionner() {
    rendu.setSize(innerWidth, innerHeight);
    composeur.setSize(innerWidth, innerHeight);
    const e = niveau === 3 ? 0.75 : 0.5, r = rendu.getPixelRatio();
    miroir.setSize(Math.ceil(innerWidth * r * e), Math.ceil(innerHeight * r * e));
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
  }
  addEventListener('resize', redimensionner);
  appliquerQualite();

  // ---------------------------------------------------------- matériaux
  const chargeur = new THREE.TextureLoader();
  const photo = (nom, couleur) => {
    const t = chargeur.load(`assets/textures/${nom}.jpg`);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.anisotropy = 8;
    if (couleur) t.colorSpace = THREE.SRGBColorSpace;
    return t;
  };
  const photos = {};
  const matiere = (nom) => (photos[nom] ??= { map: photo(`${nom}_couleur`, true), normalMap: photo(`${nom}_relief`) });
  const rugueux = (nom) => (photos[`r_${nom}`] ??= photo(`${nom}_rugosite`));
  const taches = bruit(256, 41), flaques = bruit(512, 1234), vagues = bruit(256, 77);
  const texTaches = texture(256, (i) => { const v = 128 + (taches[i] - 0.5) * 420; return [v, v, v]; });
  const texHumide = texture(512, (i) => { const v = 60 + (flaques[i] - 0.335) * 1500; return [v, Math.min(v, 225), v]; });
  const texVagues = texture(256, (i) => {
    const x = i % 256, y = (i / 256) | 0, h = (a, b) => vagues[((b + 256) % 256) * 256 + ((a + 256) % 256)];
    return [128 + (h(x - 1, y) - h(x + 1, y)) * 900, 128 + (h(x, y - 1) - h(x, y + 1)) * 900, 255];
  });

  // casse la répétition : grandes taches, et salissures au pied des murs
  function patiner(m, force, pied = 0, mouille = false) {
    m.onBeforeCompile = (s) => {
      s.uniforms.uTaches = { value: texTaches };
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vMonde; varying vec3 vNMonde;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvMonde = (modelMatrix * vec4(position, 1.)).xyz; vNMonde = mat3(modelMatrix) * normal;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vMonde; varying vec3 vNMonde; uniform sampler2D uTaches;')
        .replace('#include <map_fragment>', `#include <map_fragment>
          vec3 an = abs(vNMonde);
          vec2 pt = an.y > .6 ? vMonde.xz : vec2(vMonde.x + vMonde.z, vMonde.y * .45);
          float tc = texture2D(uTaches, pt / 47.).r * .6 + texture2D(uTaches, pt / 9.3).r * .4;
          diffuseColor.rgb *= 1. + (tc - .5) * ${force.toFixed(2)};
          diffuseColor.rgb *= 1. - ${pied.toFixed(2)} * exp(-max(vMonde.y, 0.) * .55) * step(an.y, .6);`);
      if (!mouille) return;
      Object.assign(s.uniforms, { tReflet: { value: miroir.texture }, uReflet, uMatReflet, uNuit });
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D tReflet; uniform mat4 uMatReflet; uniform float uReflet, uNuit;')
        .replace('#include <opaque_fragment>', `
          if (uReflet > 0.) {
            float eau = 1. - smoothstep(.22, .62, roughnessFactor);
            float humide = max(eau, uNuit * .22);
            vec4 pr = uMatReflet * vec4(vMonde, 1.);
            vec3 nm = inverseTransformDirection(normal, viewMatrix);
            vec2 ur = pr.xy / pr.w + nm.xz * mix(.10, .018, eau);
            float flou = mix(4.2, .6, eau);
            vec3 rf = textureLod(tReflet, ur, flou).rgb * .4 + (textureLod(tReflet, ur + vec2(0., .012) * flou, flou).rgb + textureLod(tReflet, ur - vec2(0., .012) * flou, flou).rgb) * .3;
            float fr = .05 + .95 * pow(1. - saturate(dot(normalize(vViewPosition), normalize((viewMatrix * vec4(0., 1., 0., 0.)).xyz))), 4.);
            outgoingLight = mix(outgoingLight, min(rf, 8.), clamp(fr * humide * mix(.95, 1.25, uNuit), 0., .92));
          }
          #include <opaque_fragment>`);
    };
    m.customProgramCacheKey = () => `patine${force}|${pied}|${mouille}`;
    return m;
  }

  const reglables = []; // [matériau, intensité jour, intensité nuit]
  const emettre = (m, jour, noct) => { reglables.push([m, jour, noct]); m.emissiveIntensity = nuit ? noct : jour; return m; };
  const std = (o) => new THREE.MeshStandardMaterial(o);

  function verre(boutique) {
    const m = new THREE.MeshPhysicalMaterial({ color: 0x05080a, roughness: 0.05, metalness: 0, ior: boutique ? 1.45 : 1.75, envMapIntensity: 1.1 });
    if (boutique) m.defines = { ...m.defines, BOUTIQUE: 1 };
    m.onBeforeCompile = (s) => {
      s.uniforms.uNuit = uNuit;
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vPiece, vNPiece, vOeil; varying float vGraine;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>\n${PIECES_SOMMET}`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${PIECES_FONCTIONS}`)
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
          float voile; vec3 interieur = piece(voile);
          float fr = pow(1. - clamp(dot(normalize(vNPiece), normalize(vOeil - vPiece)), 0., 1.), 4.);
          totalEmissiveRadiance += interieur * (1. - fr) * .85;`);
    };
    m.customProgramCacheKey = () => `verre${boutique}`;
    return m;
  }

  const cache = {};
  const partage = (cle, creer) => (cache[cle] ??= creer());
  const UV = { bitume: 6, trottoir: 1.9, bordure: 4, mur: 3, beton: 4, toit: 5, herbe: 4, sable: 7, lointain: 12, garage: 4 };

  function materiau(nom, src, bat, variante) {
    const brique = bat === 'briques' || bat === 'atelier';
    switch (nom) {
      case 'mur': {
        const c = brique ? BRIQUES[variante] : TEINTES[variante];
        return partage(`mur|${brique}|${variante}`, () => {
          const m = patiner(std({ color: c, roughness: 0.88, ...(brique ? { ...matiere('brique'), roughnessMap: rugueux('brique') } : matiere('enduit')) }), brique ? 0.35 : 0.22, 0.3);
          m.normalScale.setScalar(brique ? 1 : 0.7);
          return m;
        });
      }
      case 'beton': return partage(nom, () => patiner(std({ color: 0xf4efe4, roughness: 0.85, ...matiere('beton') }), 0.25, 0.25));
      case 'vitrage': return partage(nom, () => verre(false));
      case 'vitrine': return partage(nom, () => verre(true));
      case 'garde_corps': return partage(nom, () => new THREE.MeshPhysicalMaterial({ color: 0xa8ccd2, roughness: 0.04, metalness: 0, ior: 1.7, transparent: true, opacity: 0.32, side: THREE.DoubleSide, depthWrite: false }));
      case 'toit': return partage(nom, () => patiner(std({ color: 0xb5afa4, roughness: 0.95, ...matiere('beton') }), 0.5));
      case 'auvent': return partage(`auvent${variante}`, () => std({ color: TOILES[variante], roughness: 0.9 }));
      case 'enseigne': return partage(`enseigne${variante}`, () => emettre(std({ color: 0xfafafa, emissive: NEONS[variante ?? 2], roughness: 0.5 }), 0.55, 3));
      case 'neon': return partage(nom, () => emettre(std({ color: 0xffffff, emissive: 0xe9f1ff }), 2, 2.4));
      case 'lumiere': return partage(nom, () => emettre(std({ color: 0xf5efe2, emissive: 0xffd79a }), 0, 6));
      case 'bitume': return partage(nom, () => {
        const m = patiner(std({ color: 0xbcbfc4, roughness: 1, metalness: 0, ...matiere('bitume'), roughnessMap: texHumide }), 0.55, 0, true);
        texHumide.repeat.setScalar(0.17);
        return m;
      });
      case 'trottoir': return partage(nom, () => patiner(std({ color: 0xf0e8dc, roughness: 0.95, ...matiere('trottoir'), roughnessMap: rugueux('trottoir') }), 0.35));
      case 'bordure': return partage(nom, () => patiner(std({ color: 0xe6dfd2, roughness: 0.85, ...matiere('beton') }), 0.3));
      case 'herbe': return partage(nom, () => patiner(std({ color: 0x9cc070, roughness: 1, ...matiere('herbe') }), 0.5));
      case 'sable': return partage(nom, () => patiner(std({ color: 0xffffff, roughness: 1, ...matiere('sable') }), 0.25));
      case 'lointain': return partage(nom, () => patiner(std({ color: 0xa8a294, roughness: 1, ...matiere('beton') }), 0.6));
      case 'garage': return partage(nom, () => patiner(std({ color: 0x59646b, roughness: 0.55, metalness: 0.4 }), 0.3));
      case 'ligne_jaune': case 'ligne_blanche': return partage(nom, () => patiner(std({
        color: nom === 'ligne_jaune' ? 0xd99a1c : 0xd8d5cc, roughness: 0.7, normalMap: matiere('bitume').normalMap,
        polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 }), 0.8));
      case 'feuille': case 'feuille_seche': return partage(nom, () => onduler(std({
        color: nom === 'feuille' ? 0x4f7230 : 0x94784c, roughness: 0.5, side: THREE.DoubleSide,
        emissive: nom === 'feuille' ? 0x16220a : 0x1a1308 }), true));
      case 'tronc': return partage(nom, () => onduler(std({ color: 0x9a8a78, roughness: 0.95 }), false));
      default: return src;
    }
  }

  // balancement des palmes au vent
  function onduler(m) {
    if (m.emissive.getHex()) emettre(m, 0.7, 0.03);
    m.onBeforeCompile = (s) => {
      s.uniforms.uTemps = uTemps;
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uTemps;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          #ifdef USE_INSTANCING
            float ph = instanceMatrix[3].x * .3 + instanceMatrix[3].z * .2;
          #else
            float ph = 0.;
          #endif
          float hv = max(position.y - 1., 0.);
          transformed.x += sin(uTemps * .9 + ph) * hv * hv * .0022;
          transformed.y += sin(uTemps * 2.3 + ph + position.x * 1.7 + position.z) * .05 * smoothstep(.4, 2.5, length(position.xz)) * step(4., position.y);`);
    };
    m.customProgramCacheKey = () => 'vent';
    return m;
  }

  function preparer(modele, bat, variante) {
    modele.traverse((o) => {
      if (!o.isMesh) return;
      const nom = o.material.name;
      if (UV[nom] && !o.geometry.userData.uv) {
        const e = nom === 'mur' && (bat === 'briques' || bat === 'atelier') ? 2.4 : UV[nom];
        uvMonde(o.geometry, e);
        o.geometry.userData.uv = true;
      }
      o.userData.nom = nom;
      o.material = materiau(nom, o.material, bat, variante);
      const plat = /^(bitume|trottoir|ligne|herbe|sable|lointain|enseigne|neon|garde)/.test(nom);
      o.castShadow = !plat && nom !== 'vitrage' && nom !== 'vitrine';
      o.receiveShadow = true;
    });
    return modele;
  }

  // ---------------------------------------------------------- objets répétés
  const semis = [], couleurT = new THREE.Color();
  const M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), V = new THREE.Vector3(), E = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0);
  function semer(modele, liste, hauteur, portee, loin) {
    const lots = (m) => {
      const out = [];
      m.updateMatrixWorld(true);
      m.traverse((o) => {
        if (!o.isMesh) return;
        const im = new THREE.InstancedMesh(o.geometry.clone().applyMatrix4(o.matrixWorld), o.material, liste.length);
        im.castShadow = o.castShadow && m === modele;
        im.receiveShadow = true;
        im.frustumCulled = false;
        im.count = 0;
        im.userData.teinte = o.userData.nom === 'toile';
        if (im.userData.teinte) im.setColorAt(0, couleurT.set(0xffffff));
        scene.add(im);
        out.push(im);
      });
      return out;
    };
    const items = liste.map(([x, z, rot, ech], i) => ({
      x, z, c: TOILES[(i * 5) % 8], m: new THREE.Matrix4().compose(V.set(x, hauteur(x, z), z), Q.setFromAxisAngle(Y, rot), E.setScalar(ech ?? 1)),
    }));
    semis.push({ items, pres: lots(modele), loin: loin ? lots(loin) : null, portee });
  }
  let dernierTri = -1;
  const avantCam = new THREE.Vector3();
  function trier(temps) { // ne garde que ce qui est proche et devant la caméra
    if (Math.abs(temps - dernierTri) < 0.12) return;
    dernierTri = temps;
    camera.getWorldDirection(avantCam);
    const c = camera.position, k = niveau === 0 ? 0.55 : 1;
    for (const s of semis) {
      let a = 0, b = 0;
      for (const it of s.items) {
        const dx = it.x - c.x, dz = it.z - c.z, d = Math.hypot(dx, dz);
        if (d > 32 && dx * avantCam.x + dz * avantCam.z < d * 0.25) continue;
        if (d < s.portee * k) { for (const im of s.pres) { im.setMatrixAt(a, it.m); if (im.userData.teinte) im.setColorAt(a, couleurT.set(it.c)); } a++; }
        else if (s.loin && d < 420) { for (const im of s.loin) im.setMatrixAt(b, it.m); b++; }
      }
      for (const im of s.pres) { im.count = a; im.instanceMatrix.needsUpdate = true; if (im.instanceColor) im.instanceColor.needsUpdate = true; }
      for (const im of s.loin ?? []) { im.count = b; im.instanceMatrix.needsUpdate = true; }
    }
  }

  // touffes d'herbe des parcs
  function semerHerbe(d) {
    const pos = [], nor = [], col = [];
    for (let k = 0; k < 20; k++) {
      const a = k * 2.4, r = 0.02 + 0.011 * k, h = 0.07 + ((k * 37) % 10) * 0.012, x = Math.cos(a) * r, z = Math.sin(a) * r;
      const ux = -Math.sin(a) * 0.0055, uz = Math.cos(a) * 0.0055, px = x + Math.cos(a) * h * 0.45, pz = z + Math.sin(a) * h * 0.45;
      pos.push(x - ux, 0, z - uz, x + ux, 0, z + uz, px, h, pz);
      for (let i = 0; i < 3; i++) { nor.push(Math.cos(a) * 0.3, 1, Math.sin(a) * 0.3); const c = i === 2 ? 1 : 0.45; col.push(c, c, c); }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    const mesh = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: 0x6f9440, roughness: 0.8, side: THREE.DoubleSide, vertexColors: true }));
    const liste = [];
    for (const [px, pz] of d.parcs) for (let k = 0; k < 9000; k++) {
      const sx = k & 1 ? 1 : -1, sz = k & 2 ? 1 : -1;
      liste.push([px + sx * 9.5 + (Math.random() - 0.5) * 15, pz + sz * 9.5 + (Math.random() - 0.5) * 15, Math.random() * 6, 0.7 + Math.random() * 0.9]);
    }
    semer(mesh, liste, () => 0.2, 42);
  }

  // ---------------------------------------------------------- montage de la ville
  const feux = {};
  let taches2D, mer, donnees;
  function monter(modeles, d, hauteur) {
    donnees = d;
    scene.add(preparer(modeles.ville, null, 2));
    sousSol.push(modeles.ville);
    semerHerbe(d);
    for (const [nom, x, z, tourne, variante] of d.batiments) {
      const m = modeles[`bat_${nom}`].clone(true);
      // chaque copie part des noms d'origine pour recevoir sa propre teinte
      preparer(m, nom, variante);
      m.position.set(x, 0.05, z);
      m.rotation.y = (tourne * Math.PI) / 2;
      m.updateMatrixWorld(true);
      m.traverse((o) => { o.matrixAutoUpdate = false; });
      if (Math.max(Math.abs(x), Math.abs(z)) > d.demi) m.traverse((o) => { o.castShadow = false; });
      scene.add(m);
    }
    const portees = { palmier_royal: 60, palmier_penche: 60, lampadaire: 260, parasol: 170, poste_plage: 400, scan_concrete_road_barrier_02: 170, banc: 110 };
    for (const [nom, liste] of Object.entries(d.objets)) {
      preparer(modeles[nom]);
      const loin = modeles[`${nom}_loin`];
      semer(modeles[nom], liste, nom === 'scan_water_manhole_cover' ? () => -0.055 : hauteur, portees[nom] ?? 65, loin && preparer(loin));
    }
    // feux tricolores : un jeu de matériaux par axe
    const c = new THREE.Color();
    for (const axe of [0, 1]) {
      const m = modeles.feu_tricolore.clone(true);
      feux[axe] = {};
      m.traverse((o) => {
        if (!o.isMesh) return;
        o.castShadow = true;
        const n = o.material.name;
        if (n === 'acier') return;
        o.material = std({ color: c.copy(o.material.color).multiplyScalar(0.12), emissive: o.material.emissive, emissiveIntensity: 0, side: THREE.DoubleSide });
        feux[axe][n] = o.material;
      });
      semer(m, d.feux.filter((f) => f[3] === axe).map(([x, z, rot]) => [x, z, rot]), hauteur, 230);
    }
    // halos au sol des lampadaires, la nuit
    const cv = document.createElement('canvas');
    cv.width = cv.height = 128;
    const x = cv.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
    g.addColorStop(0, '#fff');
    g.addColorStop(0.5, '#555');
    g.addColorStop(1, '#000');
    x.fillStyle = g;
    x.fillRect(0, 0, 128, 128);
    taches2D = new THREE.InstancedMesh(new THREE.PlaneGeometry(17, 17).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({
      map: new THREE.CanvasTexture(cv), color: 0xffb45a, transparent: true, opacity: 0.22, blending: THREE.AdditiveBlending,
      depthWrite: false, polygonOffset: true, polygonOffsetFactor: -8, polygonOffsetUnits: -8 }), d.lampes.length);
    d.lampes.forEach(([lx, lz], i) => taches2D.setMatrixAt(i, M4.makeTranslation(lx, 0.16, lz)));
    taches2D.visible = false;
    scene.add(taches2D);

    // océan : deux trains de vagues, hauts-fonds turquoise et écume au rivage
    const rive = d.demi + 9 + (d.plage + 25) * 0.65;
    const geo = new THREE.PlaneGeometry(1400, 2400).rotateX(-Math.PI / 2);
    const matMer = new THREE.MeshPhysicalMaterial({ color: 0x0a4654, roughness: 0.09, ior: 1.34, normalMap: texVagues, envMapIntensity: 1.1, transparent: true });
    matMer.onBeforeCompile = (s) => {
      s.uniforms.uTemps = uTemps;
      s.uniforms.uRive = { value: rive };
      s.uniforms.uTaches = { value: texTaches };
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vMonde;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvMonde = (modelMatrix * vec4(position, 1.)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vMonde; uniform float uTemps, uRive; uniform sampler2D uTaches;')
        .replace('#include <map_fragment>', `
          float large = vMonde.x - uRive - (texture2D(uTaches, vMonde.zz * vec2(.011, 0.)).r - .5) * 7.;
          float houle = sin(uTemps * .55) * 1.6;
          diffuseColor.rgb = mix(vec3(.10,.47,.46), diffuseColor.rgb, smoothstep(0., 60., large));
          float br = texture2D(uTaches, vMonde.xz * .09 + uTemps * .012).r;
          float ecume = smoothstep(2.6, .2, abs(large - 2. + houle)) + smoothstep(1.4, 0., abs(large - 11. - fract(uTemps * .07) * -9.)) * .7;
          ecume *= smoothstep(.35, .62, br + .12);
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.95), clamp(ecume, 0., 1.));
          diffuseColor.a = max(smoothstep(-2., 9., large + houle) * .97, ecume * .9);`)
        .replace('#include <normal_fragment_maps>', `
          vec2 w = vMonde.xz;
          vec3 n1 = texture2D(normalMap, w * .035 + uTemps * vec2(-.010, .006)).xyz * 2. - 1.;
          vec3 n2 = texture2D(normalMap, w * .13 + uTemps * vec2(-.022, -.012)).xyz * 2. - 1.;
          float loin = exp(-length(vViewPosition) * .004);
          normal = normalize((viewMatrix * vec4((n1.x + n2.x * .7) * .32 * loin, 1., (n1.y + n2.y * .7) * .32 * loin, 0.)).xyz);`);
    };
    mer = new THREE.Mesh(geo, matMer);
    mer.position.set(rive + 690, 0.02, 0);
    scene.add(mer);
    sousSol.push(mer, taches2D);
    reglerHeure(nuit);
  }

  // joints de portes, capot et coffre tracés dans la peinture
  function carrosser(m, [capot, porteAv, porteAr, coffre, bas, ceinture]) {
    m.onBeforeCompile = (s) => {
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vCaisse, vNCaisse;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvCaisse = position; vNCaisse = normal;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
          varying vec3 vCaisse, vNCaisse;
          float joint(float d){ float l = max(fwidth(d), 1e-4); return 1. - smoothstep(.0035, .0035 + l * 1.3, abs(d)); }`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
          float cote = step(.45, abs(vNCaisse.x)), h = vCaisse.y, lg = vCaisse.z, trait = 0.;
          if (h > ${bas.toFixed(3)} && h < ${ceinture.toFixed(3)}) trait = cote * max(joint(lg - ${porteAv.toFixed(3)} + (h - ${bas.toFixed(3)}) * .08), joint(lg - ${porteAr.toFixed(3)} - (h - ${bas.toFixed(3)}) * .12));
          if (lg < ${porteAv.toFixed(3)} && lg > ${porteAr.toFixed(3)}) trait = max(trait, cote * joint(h - ${bas.toFixed(3)}));
          trait = max(trait, step(.6, vNCaisse.y) * max(joint(lg - ${capot.toFixed(3)}), joint(lg - ${coffre.toFixed(3)})) * step(h, ${(ceinture + 0.3).toFixed(3)}));
          diffuseColor.rgb *= 1. - .9 * trait; roughnessFactor = mix(roughnessFactor, 1., trait);`)
        // couche 1 : base métallisée, plus claire de face et plus dense en biais ; couche 2 : paillettes orientées au hasard
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
          float face_ = saturate(dot(normal, normalize(vViewPosition)));
          diffuseColor.rgb = mix(pow(diffuseColor.rgb, vec3(1.35)) * .62, diffuseColor.rgb * 1.16, smoothstep(.1, .95, face_));
          // le bas de caisse voit la route plutôt que le ciel
          diffuseColor.rgb *= mix(.42, 1., smoothstep(.12, .62, vCaisse.y));
          vec3 cel = vCaisse * 620.; float pres = smoothstep(1.1, .25, length(fwidth(cel)));
          if (pres > 0.) {
            vec3 ic = floor(cel);
            vec3 al = fract(sin(vec3(dot(ic, vec3(127.1,311.7,74.7)), dot(ic, vec3(269.5,183.3,246.1)), dot(ic, vec3(113.5,271.9,124.6)))) * 43758.5453) - .5;
            normal = normalize(normal + al * .34 * pres);
          }`)
        // couche 3 : le vernis, tendu mais pas parfait (très légère peau d'orange)
        .replace('#include <clearcoat_normal_fragment_maps>', `#include <clearcoat_normal_fragment_maps>
          vec3 po = vCaisse * 95.;
          clearcoatNormal = normalize(clearcoatNormal + vec3(sin(po.x + 2. * sin(po.z)), sin(po.y + 1.7 * sin(po.x)), sin(po.z + 2.3 * sin(po.y))) * .0028);`);
    };
    m.customProgramCacheKey = () => `caisse${[capot, porteAv, porteAr, coffre, bas, ceinture]}`;
    return m;
  }

  // plus la vitre reflète, plus elle est opaque : on voit l'habitacle de face, le ciel en biais
  function vitrer(m) {
    m.onBeforeCompile = (s) => {
      s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', `
        float rasant = pow(1. - saturate(abs(dot(normalize(vViewPosition), normal))), 2.5);
        diffuseColor.a = clamp(opacity + rasant * .5 + dot(outgoingLight, vec3(.333)) * .25, 0., 1.);
        #include <opaque_fragment>`);
    };
    m.customProgramCacheKey = () => 'vitre';
    return m;
  }

  // ombre de contact : la voiture pèse sur la route même quand le soleil est voilé
  const toileOmbre = document.createElement('canvas'), pinceau = toileOmbre.getContext('2d');
  toileOmbre.width = 128;
  toileOmbre.height = 256;
  for (const [flou, marge, a] of [[14, 24, 0.75], [6, 32, 0.6]]) {
    pinceau.filter = `blur(${flou}px)`;
    pinceau.fillStyle = `rgba(0,0,0,${a})`;
    pinceau.fillRect(marge, marge, 128 - 2 * marge, 256 - 2 * marge);
  }
  const matContact = new THREE.MeshBasicMaterial({ name: 'contact', map: new THREE.CanvasTexture(toileOmbre), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  const planContact = new THREE.PlaneGeometry(2.7, 5.7).rotateX(-Math.PI / 2);

  function habillerVoiture(modele, joints) {
    const vus = new Map();
    modele.traverse((o) => {
      if (!o.isMesh) return;
      const m = o.material;
      if (!vus.has(m)) {
        const base = { name: m.name, color: m.color };
        vus.set(m, m.name === 'peinture' ? carrosser(new THREE.MeshPhysicalMaterial({ ...base, metalness: 0.62, roughness: 0.34, clearcoat: 1, clearcoatRoughness: 0.012 }), joints)
          : m.name === 'vitre' ? vitrer(new THREE.MeshPhysicalMaterial({ ...base, metalness: 0, roughness: 0.02, ior: 1.8, envMapIntensity: 1.6, transparent: true, opacity: 0.6, depthWrite: false }))
            : m.name === 'lentille' ? vitrer(new THREE.MeshPhysicalMaterial({ ...base, metalness: 0, roughness: 0.02, ior: 1.6, transparent: true, opacity: 0.08, depthWrite: false }))
            : m.name === 'phare' ? emettre(m, 0.5, 4) : m.name === 'feu' ? emettre(m, 0.7, 3) : m);
      }
      o.material = vus.get(m);
    });
    const contact = new THREE.Mesh(planContact, matContact);
    contact.name = 'contact';
    contact.position.y = 0.025;
    contact.renderOrder = -1;
    modele.add(contact);
  }
  function peindre(modele, couleur) {
    let p;
    modele.traverse((o) => {
      if (o.isMesh && o.material.name === 'peinture') o.material = (p ??= Object.assign(cloner(o.material), { color: new THREE.Color(couleur) }));
    });
  }
  function ombres(objet) {
    objet.traverse((o) => { if (o.isMesh) o.castShadow = o.receiveShadow = true; });
  }

  function reglerHeure(estNuit) {
    nuit = estNuit;
    uNuit.value = nuit ? 1 : 0;
    ciel.visible = nuit;
    scene.background = nuit ? null : fondJour;
    scene.backgroundIntensity = 0.85;
    scene.environment = nuit ? envNuit : envJour;
    scene.environmentIntensity = nuit ? 0.55 : 0.95;
    scene.fog.color.set(nuit ? 0x1a1722 : 0xcfc3ba);
    scene.fog.density = nuit ? 0.0035 : 0.0021;
    hemi.intensity = nuit ? 0.75 : 0;
    soleil.color.set(nuit ? 0x9db6ff : 0xffd2a6);
    soleil.intensity = nuit ? 0.7 : 5;
    rendu.toneMappingExposure = nuit ? 1.25 : 0.78;
    halo.strength = nuit ? 0.38 : 0.12;
    halo.threshold = nuit ? 0.85 : 1;
    if (taches2D) taches2D.visible = nuit;
    for (const [m, j, n] of reglables) m.emissiveIntensity = nuit ? n : j;
  }

  const pas = new THREE.Vector3(), droiteL = new THREE.Vector3(), hautL = new THREE.Vector3();
  function suivre(pos, voiture) {
    // la zone d'ombre avance par texels entiers pour ne pas scintiller
    const texel = 160 / soleil.shadow.mapSize.x;
    droiteL.crossVectors(Y, dirSoleil).normalize();
    hautL.crossVectors(dirSoleil, droiteL);
    camera.getWorldDirection(avantCam).setY(0).normalize();
    pas.copy(pos).addScaledVector(avantCam, 38);
    const r = Math.round(pas.dot(droiteL) / texel) * texel - pas.dot(droiteL), h = Math.round(pas.dot(hautL) / texel) * texel - pas.dot(hautL);
    pas.addScaledVector(droiteL, r).addScaledVector(hautL, h);
    soleil.target.position.copy(pas);
    soleil.position.copy(pas).addScaledVector(dirSoleil, 220);
    phare.intensity = voiture && nuit ? 320 : 0;
    if (nuit && donnees) {
      const proches = donnees.lampes.map(([x, z]) => [Math.hypot(x - pas.x, z - pas.z), x, z]).sort((a, b) => a[0] - b[0]);
      lampesProches.forEach((l, i) => { l.intensity = 95; l.position.set(proches[i][1], 7.1, proches[i][2]); });
    } else for (const l of lampesProches) l.intensity = 0;
    if (!voiture) return;
    const fx = Math.sin(voiture.cap), fz = Math.cos(voiture.cap);
    phare.position.set(pos.x + fx * 2.4, 1, pos.z + fz * 2.4);
    phare.target.position.set(pos.x + fx * 22, 0, pos.z + fz * 22);
  }

  function reglerFeux(etat) { // etat(axe) → 'vert' | 'orange' | 'rouge'
    for (const axe of [0, 1]) for (const n of ['rouge', 'orange', 'vert']) if (feux[axe]) feux[axe][n].emissiveIntensity = etat(axe) === n ? 5 : 0;
  }

  // baisse la qualité si la machine ne suit pas (sauf réglage imposé dans l'adresse)
  let cumul = 0, images = 0;
  let impose = params.has('qualite') || params.has('leger');
  const astre = new THREE.Vector3(Math.cos(0.709), 0.085, Math.sin(0.709)), ecran = new THREE.Vector3();
  function surveiller(dt) {
    if (impose || niveau === 0) return null;
    cumul += dt;
    if (++images < 60) return null;
    const ips = images / cumul;
    cumul = images = 0;
    if (ips > 24) return null;
    niveau--;
    appliquerQualite();
    return NIVEAUX[niveau];
  }

  // salon du garage : même chaîne d'effets, autre scène
  let salon = null;
  function dessinerSalon(temps) {
    const expo = rendu.toneMappingExposure, force = halo.strength, seuil = halo.threshold, occ = ao.enabled, n = uNuit.value;
    salon.animer(temps, innerWidth / innerHeight);
    Object.assign(passe, { scene: salon.scene, camera: salon.camera });
    ao.enabled = false;
    rendu.toneMappingExposure = 0.95;
    Object.assign(halo, { strength: 0.16, threshold: 1 });
    uNuit.value = 0;
    optique.uniforms.uSoleil.value.z = 0;
    optique.uniforms.uVitesse.value = 0;
    if (niveau) composeur.render();
    else rendu.render(salon.scene, salon.camera);
    Object.assign(passe, { scene, camera });
    ao.enabled = occ;
    rendu.toneMappingExposure = expo;
    Object.assign(halo, { strength: force, threshold: seuil });
    uNuit.value = n;
  }

  function dessiner(temps, vitesse = 0) {
    uTemps.value = temps;
    if (salon?.actif) return dessinerSalon(temps);
    ciel.position.copy(camera.position);
    trier(temps);
    if (niveau >= 1) rendreCube();
    if (niveau >= 2) rendreMiroir();
    // soleil à l'écran : z porte l'intensité des rayons
    camera.getWorldDirection(avantCam);
    const vue = Math.max(0, avantCam.dot(astre));
    ecran.copy(camera.position).addScaledVector(astre, 500).project(camera);
    optique.uniforms.uSoleil.value.set(ecran.x / 2 + 0.5, ecran.y / 2 + 0.5, niveau >= 2 && !nuit ? Math.pow(vue, 3) * 0.5 : 0);
    optique.uniforms.uVitesse.value = Math.max(0, Math.min(0.09, (Math.abs(vitesse) - 14) * 0.0021));
    if (niveau) composeur.render();
    else rendu.render(scene, camera);
  }
  return {
    rendu, scene, camera, cielCharge, monter, habillerVoiture, peindre, ombres, suivre, reglerFeux, surveiller, dessiner,
    estNuit: () => nuit,
    mettreNuit: reglerHeure,
    basculerHeure() { reglerHeure(!nuit); return nuit; },
    basculerQualite() { niveau = (niveau + 1) % 4; impose = true; appliquerQualite(); return NIVEAUX[niveau]; },
    // expose une voiture au salon ; null pour revenir en ville
    exposer(modele) { if (modele) salon ??= creerSalon(pmrem); salon?.montrer(modele); },
    // feux stop : la voiture reçoit sa propre matière de feux
    freiner(modele, oui) {
      const u = modele.userData;
      if (!u.stop) {
        u.stop = [];
        modele.traverse((o) => { if (o.isMesh && o.material.name === 'feu') { const m = o.material.clone(); u.stop.push([o, o.material, m]); o.material = m; } });
      }
      for (const [, partage, m] of u.stop) m.emissiveIntensity = partage.emissiveIntensity * (oui ? 3.4 : 1);
    },
    // éclairage d'appoint des gros plans : emprunte un lampadaire le temps du plan
    eclairer: (q, force) => { lampesProches[3].position.copy(q); lampesProches[3].intensity = force * (nuit ? 1 : 2); },
    niveau: () => niveau, refleter, horsReflets: (o) => sousSol.push(o),
  };
}
