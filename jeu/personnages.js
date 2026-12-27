// Personnages animés : un seul maillage par personne, textures empilées, matériau peau / cheveux / yeux / tissu.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { clone } from 'three/addons/utils/SkeletonUtils.js';

const gltf = new GLTFLoader();
const CLIPS = { Walk: 'marche', Run: 'course', Idle: 'attente', 'Talk with gestures': 'parle', 'Look around': 'regarde', Cheer: 'ovation', Clap: 'mains', Wave: 'salut', 'Dance (groove)': 'danse', 'Drive modern sports car': 'volant' };
const NATUREL = { marche: 1.35, course: 3.9 }; // vitesse au sol des animations (m/s)

// bande verticale de N carrés → texture à N couches
async function empiler(url, couleur) {
  const im = await createImageBitmap(await (await fetch(url)).blob(), { colorSpaceConversion: 'none' });
  const t = im.width, n = im.height / t, toile = new OffscreenCanvas(t, im.height), g = toile.getContext('2d', { willReadFrequently: true });
  g.drawImage(im, 0, 0);
  const tex = new THREE.DataArrayTexture(new Uint8Array(g.getImageData(0, 0, t, im.height).data.buffer), t, t, n);
  im.close();
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.magFilter = THREE.LinearFilter;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.generateMipmaps = true;
  tex.anisotropy = 4;
  if (couleur) tex.colorSpace = THREE.SRGBColorSpace;
  tex.onUpdate = () => { tex.image.data = null; }; // la copie en mémoire vive ne sert plus
  tex.needsUpdate = true;
  return tex;
}

// teintes appliquées aux seuls vêtements, pour que deux passants ne se ressemblent pas
const TEINTES = [[1, 1, 1], [0.55, 0.75, 1.15], [1.15, 0.7, 0.55], [0.6, 1, 0.7], [0.42, 0.42, 0.46]];

function materiau(couleurs, details, teinte) {
  const m = new THREE.MeshPhysicalMaterial({ vertexColors: true, side: THREE.DoubleSide, sheen: 0.35, sheenRoughness: 0.6, sheenColor: 0x555555, alphaTest: 0.42, alphaToCoverage: true });
  m.onBeforeCompile = (s) => {
    s.uniforms.tCouleurs = { value: couleurs };
    s.uniforms.tDetails = { value: details };
    s.uniforms.uTissu = { value: new THREE.Vector3(...teinte) };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 _mat; varying vec2 vUvP; flat varying vec4 vMat;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvUvP = uv; vMat = _mat;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
        precision highp sampler2DArray;
        uniform sampler2DArray tCouleurs, tDetails; uniform vec3 uTissu; varying vec2 vUvP; flat varying vec4 vMat;
        vec4 detail; bool texture_, decoupe, peau, cheveux;`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        texture_ = vMat.x < 254.; peau = vMat.w > .5 && vMat.w < 1.5; cheveux = vMat.w > 3.5; decoupe = cheveux || (vMat.w > 1.5 && vMat.w < 2.5);
        // lecture hors condition : les dérivées restent valides aux bords des morceaux
        vec4 lue = texture(tCouleurs, vec3(vUvP, min(vMat.x, 200.))); detail = texture(tDetails, vec3(vUvP, min(vMat.x, 200.)));
        if (texture_) diffuseColor.rgb *= lue.rgb; else detail = vec4(.502, .502, 1., 1.);
        if (vMat.w < .5) diffuseColor.rgb *= uTissu;
        diffuseColor.a = texture_ && decoupe ? detail.r : 1.;`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vMat.y / 255. * (decoupe ? 1. : peau ? mix(.42, .78, detail.b) : detail.b);')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vMat.z / 255.;')
      .replace('#include <normal_fragment_maps>', `
        if (!decoupe) {
          vec2 nd = (detail.rg * 255. - 128.) / 127. * (peau ? .55 : 1.);
          vec3 q0 = dFdx(-vViewPosition), q1 = dFdy(-vViewPosition); vec2 s0 = dFdx(vUvP), s1 = dFdy(vUvP);
          vec3 q1p = cross(q1, normal), q0p = cross(normal, q0);
          vec3 T = q1p * s0.x + q0p * s1.x, B = q1p * s0.y + q0p * s1.y;
          float det = max(dot(T, T), dot(B, B)), ech = det == 0. ? 0. : inversesqrt(det);
          normal = normalize(T * nd.x * ech - B * nd.y * ech + normal * sqrt(max(.05, 1. - dot(nd, nd))));
        }`)
      // la peau laisse passer un peu de lumière rouge ; les cheveux accrochent un reflet
      .replace('#include <opaque_fragment>', `
        float bordP = pow(1. - saturate(abs(dot(normal, normalize(vViewPosition)))), 2.);
        if (peau) { float l = dot(reflectedLight.directDiffuse + reflectedLight.indirectDiffuse, vec3(.333)); outgoingLight += vec3(.42, .11, .06) * l * (.09 + bordP * .4); }
        else if (cheveux) outgoingLight += diffuseColor.rgb * dot(reflectedLight.directDiffuse, vec3(1.)) * bordP;
        #include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => 'personne';
  return m;
}

const enCours = new Map();
export function charger(nom) {
  if (!enCours.has(nom)) enCours.set(nom, (async () => {
    const u = `assets/personnages/${nom}`;
    const [g, c, d] = await Promise.all([gltf.loadAsync(`${u}.glb`), empiler(`${u}_c.webp`, true), empiler(`${u}_d.webp`, false)]);
    const tenues = TEINTES.map((t) => materiau(c, d, t));
    g.scene.traverse((o) => { if (o.isMesh) { o.material = tenues[0]; o.frustumCulled = true; o.geometry.computeBoundingSphere(); o.geometry.boundingSphere.radius *= 1.15; } });
    const clips = {};
    for (const a of g.animations) clips[CLIPS[a.name]] = a;
    return { scene: g.scene, clips, tenues };
  })());
  return enCours.get(nom);
}

// une personne : corps animé dans un groupe que le jeu déplace
export class Personne {
  constructor(source, tenue = 0) {
    this.modele = new THREE.Group();
    this.habiller(source);
    if (tenue) this.corps.traverse((o) => { if (o.isMesh) o.material = source.tenues[tenue % TEINTES.length]; });
  }
  habiller({ scene, clips }) {
    if (this.corps) { this.modele.remove(this.corps); this.mixeur.stopAllAction(); }
    this.corps = clone(scene);
    this.corps.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; if (o.isSkinnedMesh) o.boundingSphere = o.geometry.boundingSphere; } });
    this.modele.add(this.corps);
    this.mixeur = new THREE.AnimationMixer(this.corps);
    this.actions = Object.fromEntries(Object.entries(clips).map(([n, c]) => [n, this.mixeur.clipAction(c)]));
    this.nom = null;
    this.retard = Math.random() * 0.03;
    this.jouer('attente', 0);
    this.mixeur.update(Math.random() * 3);
  }
  jouer(nom, fondu = 0.25) {
    if (this.nom === nom || !this.actions[nom]) return;
    const avant = this.actions[this.nom], a = this.actions[nom];
    a.reset().play();
    if (avant && fondu) {
      if (NATUREL[nom] && NATUREL[this.nom]) a.time = (avant.time / avant.getClip().duration) * a.getClip().duration; // même pied
      a.crossFadeFrom(avant, fondu, false);
    } else avant?.stop();
    this.nom = nom;
  }
  // pas : intervalle minimal entre deux poses, pour alléger les personnes éloignées
  avancer(dt, vitesse, pas = 0, repos = 'attente') {
    const v = Math.abs(vitesse), nom = v < 0.15 ? repos : v < 2.4 ? 'marche' : 'course';
    this.jouer(nom);
    if (NATUREL[nom]) this.actions[nom].timeScale = Math.sign(vitesse) * Math.min(2.1, v / NATUREL[nom]);
    this.retard += dt;
    if (this.retard < pas) return;
    this.mixeur.update(this.retard);
    this.retard = 0;
  }
}

// quelqu'un au volant : la tête prend la place de celle du mannequin de la voiture
export function auVolant(source, mannequin) {
  const p = new Personne(source), boite = new THREE.Box3(), tete = new THREE.Vector3();
  p.jouer('volant', 0);
  p.mixeur.update(0.5);
  // le mannequin est fait de plusieurs morceaux : on mesure leur ensemble dans son propre repère
  mannequin.traverse((o) => { if (o.isMesh) { o.geometry.computeBoundingBox(); boite.union(o.geometry.boundingBox); } });
  for (const j of ['LeftLeg', 'RightLeg']) p.corps.getObjectByName(j).scale.setScalar(0.01); // jambes cachées par le plancher
  p.modele.updateMatrixWorld(true);
  p.corps.getObjectByName('Head').getWorldPosition(tete);
  const haut = boite.max.y - 0.27;
  p.corps.position.set((boite.min.x + boite.max.x) / 2 - tete.x, haut - tete.y, boite.min.z + 0.16 - tete.z);
  p.corps.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.frustumCulled = false; } });
  p.modele.position.copy(mannequin.position);
  p.modele.quaternion.copy(mannequin.quaternion);
  return p;
}
