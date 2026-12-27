// Rendu « nuit après la pluie » : textures photo CC0, reflets, ombres, halo.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

// bruit sur plusieurs échelles, raccordable bord à bord
function bruit(taille, graine) {
  let a = graine;
  const alea = () => ((a = (a * 16807) % 2147483647) / 2147483647);
  const out = new Float32Array(taille * taille);
  for (const [cases, poids] of [[4, 0.4], [16, 0.3], [64, 0.2], [256, 0.1]]) {
    const g = Array.from({ length: cases * cases }, alea);
    for (let y = 0; y < taille; y++) for (let x = 0; x < taille; x++) {
      const fx = (x / taille) * cases, fy = (y / taille) * cases, x0 = fx | 0, y0 = fy | 0;
      const tx = fx - x0, ty = fy - y0, v = (i, j) => g[((y0 + j) % cases) * cases + ((x0 + i) % cases)];
      out[y * taille + x] += poids * ((v(0, 0) * (1 - tx) + v(1, 0) * tx) * (1 - ty) + (v(0, 1) * (1 - tx) + v(1, 1) * tx) * ty);
    }
  }
  return out;
}

function texture(taille, pixel, couleur = false) {
  const c = document.createElement('canvas');
  c.width = c.height = taille;
  const x = c.getContext('2d'), img = x.createImageData(taille, taille);
  for (let i = 0; i < taille * taille; i++) {
    const v = Math.max(0, Math.min(255, pixel(i, i % taille, (i / taille) | 0)));
    img.data.set([v, v, v, 255], i * 4);
  }
  x.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 8;
  if (couleur) t.colorSpace = THREE.SRGBColorSpace;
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

export function creerDecor() {
  const rendu = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  rendu.setPixelRatio(Math.min(devicePixelRatio, 1.5));
  rendu.toneMapping = THREE.ACESFilmicToneMapping;
  rendu.toneMappingExposure = 1.35;
  rendu.shadowMap.enabled = true;
  rendu.shadowMap.type = THREE.PCFSoftShadowMap;
  document.body.prepend(rendu.domElement);

  const scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0x151a2c, 0.0055);
  const camera = new THREE.PerspectiveCamera(65, 1, 0.1, 900);

  // ciel : dégradé, lueur de ville et étoiles
  const ciel = new THREE.Mesh(new THREE.SphereGeometry(600, 32, 16), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    vertexShader: 'varying vec3 d; void main(){ d = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec3 d;
      void main(){ float h = max(d.y, 0.);
        vec3 c = mix(vec3(.09,.05,.12), vec3(.006,.01,.03), pow(h, .35));
        c += vec3(.12,.045,.02) * exp(-h*9.);
        float e = fract(sin(dot(floor(d*260.), vec3(12.9898,78.233,37.719))) * 43758.5453);
        c += step(.9985, e) * step(.12, h) * .6;
        gl_FragColor = vec4(c, 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  }));
  scene.add(ciel);

  // environnement réfléchi par la peinture, les vitres et la route mouillée
  const studio = new THREE.Scene();
  studio.background = new THREE.Color(0x0a0d1a);
  const panneau = (couleur, force, x, y, z, l, h) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(l, h),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(couleur).multiplyScalar(force), side: THREE.DoubleSide }));
    m.position.set(x, y, z);
    m.lookAt(0, 0, 0);
    studio.add(m);
  };
  panneau(0xbfd4ff, 2.5, 0, 12, 0, 14, 5);
  panneau(0xff2bd6, 3, -12, 2, -4, 6, 1.5);
  panneau(0x22e5ff, 3, 12, 3, 5, 7, 1.5);
  panneau(0xff8a1e, 2.5, 3, 1.5, -12, 9, 1);
  panneau(0xffe3a3, 4, -5, 5, 11, 2, 2);
  panneau(0xffe3a3, 4, 9, 5, -9, 2, 2);
  const pmrem = new THREE.PMREMGenerator(rendu);
  scene.environment = pmrem.fromScene(studio, 0.02).texture;
  scene.environmentIntensity = 0.9;

  scene.add(new THREE.HemisphereLight(0x8aa0e0, 0x3a2620, 1.4));
  const lune = new THREE.DirectionalLight(0xa9c1ff, 1.7);
  lune.castShadow = true;
  lune.shadow.mapSize.set(2048, 2048);
  Object.assign(lune.shadow.camera, { left: -35, right: 35, top: 35, bottom: -35, far: 160 });
  lune.shadow.bias = -0.0004;
  lune.shadow.normalBias = 0.03;
  scene.add(lune, lune.target);

  // phares de la voiture pilotée
  const phare = new THREE.SpotLight(0xdfeaff, 0, 70, 0.55, 0.6, 1.2);
  scene.add(phare, phare.target);

  const composeur = new EffectComposer(rendu);
  composeur.addPass(new RenderPass(scene, camera));
  const halo = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.45, 0.45, 0.9);
  composeur.addPass(halo);
  composeur.addPass(new OutputPass());
  let haute = !new URLSearchParams(location.search).has('leger');

  const redimensionner = () => {
    rendu.setSize(innerWidth, innerHeight);
    composeur.setSize(innerWidth, innerHeight);
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
  };
  addEventListener('resize', redimensionner);
  redimensionner();

  function ombres(objet) {
    objet.traverse((o) => { if (o.isMesh) o.castShadow = o.receiveShadow = true; });
  }

  // textures photographiques Poly Haven (CC0)
  const chargeur = new THREE.TextureLoader();
  function photo(nom, couleur) {
    const t = chargeur.load(`assets/textures/${nom}.jpg`);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.anisotropy = 8;
    if (couleur) t.colorSpace = THREE.SRGBColorSpace;
    return t;
  }
  const matiere = (nom) => ({ map: photo(`${nom}_couleur`, true), normalMap: photo(`${nom}_relief`) });

  function habillerVille(modele, donnees) {
    // rugosité faible dans les flaques : elles reflètent les lumières
    const flaques = bruit(512, 1234);
    const humidite = texture(512, (i) => (flaques[i] - 0.44) * 900 + 25);
    const route = matiere('bitume'), dalles = matiere('trottoir'), brique = matiere('brique');

    modele.traverse((o) => {
      if (!o.isMesh) return;
      const m = o.material, nom = m.name;
      o.receiveShadow = true;
      o.castShadow = /facade|trottoir|tronc|feuille|metal|muret|garage/.test(nom);
      if (nom === 'bitume') {
        uvMonde(o.geometry, 7);
        humidite.repeat.set(0.5, 0.5);
        Object.assign(m, route, { roughnessMap: humidite, roughness: 1, metalness: 0.15, envMapIntensity: 1.4 });
        m.normalScale.set(0.6, 0.6);
        m.color.set(0xd5dcea);
      } else if (nom === 'trottoir' || nom === 'muret') {
        uvMonde(o.geometry, 3);
        Object.assign(m, dalles, { roughness: 0.55 });
      } else if (nom.startsWith('facade')) {
        uvMonde(o.geometry, 3.2);
        Object.assign(m, brique);
      } else if (nom.startsWith('ligne')) {
        Object.assign(m, { roughness: 0.3 });
      } else if (nom.startsWith('fenetre') && !nom.includes('allumee')) {
        Object.assign(m, { roughness: 0.05, metalness: 0.9 });
      }
      m.needsUpdate = true;
    });
    scene.add(modele);

    // taches de lumière au pied des lampadaires
    const c = document.createElement('canvas');
    c.width = c.height = 128;
    const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
    g.addColorStop(0, '#ffffff');
    g.addColorStop(1, '#000000');
    x.fillStyle = g;
    x.fillRect(0, 0, 128, 128);
    const tache = new THREE.MeshBasicMaterial({
      map: new THREE.CanvasTexture(c), color: 0xffb45a, transparent: true, opacity: 0.28,
      blending: THREE.AdditiveBlending, depthWrite: false,
    });
    const flaque = new THREE.InstancedMesh(new THREE.PlaneGeometry(13, 13).rotateX(-Math.PI / 2), tache, donnees.lampes.length);
    const mx = new THREE.Matrix4();
    donnees.lampes.forEach(([lx, lz], i) => flaque.setMatrixAt(i, mx.makeTranslation(lx, 0.15, lz)));
    scene.add(flaque);
  }

  function habillerVoiture(modele) {
    const vus = new Map();
    modele.traverse((o) => {
      if (!o.isMesh) return;
      const m = o.material;
      if (m.name !== 'peinture' && m.name !== 'vitre') return;
      if (!vus.has(m)) {
        vus.set(m, m.name === 'peinture'
          ? new THREE.MeshPhysicalMaterial({ name: m.name, color: m.color, metalness: 0.7, roughness: 0.32, clearcoat: 1, clearcoatRoughness: 0.03, envMapIntensity: 1.5 })
          : new THREE.MeshPhysicalMaterial({ name: m.name, color: m.color, metalness: 0.9, roughness: 0.03, envMapIntensity: 1.8 }));
      }
      o.material = vus.get(m);
    });
  }

  function suivre(pos, voiture) {
    ciel.position.copy(camera.position);
    lune.position.set(pos.x - 30, 55, pos.z + 20);
    lune.target.position.set(pos.x, 0, pos.z);
    phare.intensity = voiture ? 260 : 0;
    if (!voiture) return;
    const fx = Math.sin(voiture.cap), fz = Math.cos(voiture.cap);
    phare.position.set(pos.x + fx * 2.4, 1, pos.z + fz * 2.4);
    phare.target.position.set(pos.x + fx * 22, 0, pos.z + fz * 22);
  }

  function basculerQualite() {
    haute = !haute;
    lune.castShadow = haute;
    rendu.setPixelRatio(haute ? Math.min(devicePixelRatio, 1.5) : 1);
    redimensionner();
  }

  const dessiner = () => (haute ? composeur.render() : rendu.render(scene, camera));
  return { rendu, scene, camera, ombres, habillerVille, habillerVoiture, suivre, basculerQualite, dessiner };
}
