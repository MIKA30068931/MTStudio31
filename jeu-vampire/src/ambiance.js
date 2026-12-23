// Décor d'atmosphère : ciel, lune, cathédrale, parvis du titre, textures et halo lumineux.
import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';

const PARVIS = 200; // le parvis de l'écran titre est loin au sud du château
const LUNE = new THREE.Vector3(-0.14, 0.42, -1).normalize();

// ---------- textures peintes par le code (répétées tous les 4 m)
function toile(dessin, taille = 512) {
  const c = document.createElement('canvas');
  c.width = c.height = taille;
  dessin(c.getContext('2d'), taille);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 8;
  return t;
}
function grain(g, n, taches, force) {
  for (let i = 0; i < taches; i++) {
    const v = Math.random() < 0.5 ? 0 : 255;
    g.fillStyle = `rgba(${v},${v},${v},${Math.random() * force})`;
    const r = Math.random() ** 3 * 14 + 1;
    g.beginPath();
    g.arc(Math.random() * n, Math.random() * n, r, 0, 7);
    g.fill();
  }
}
const pierre = () => toile((g, n) => {
  g.fillStyle = '#d8d4d0'; g.fillRect(0, 0, n, n);
  grain(g, n, 5000, 0.16);
  g.strokeStyle = 'rgba(30,22,26,.5)';
  for (let i = 0; i < 26; i++) { // fissures
    let x = Math.random() * n, y = Math.random() * n;
    g.lineWidth = Math.random() * 1.6 + 0.4;
    g.beginPath(); g.moveTo(x, y);
    for (let j = 0; j < 6; j++) g.lineTo(x += Math.random() * 26 - 13, y += Math.random() * 18 - 4);
    g.stroke();
  }
});
const bois = () => toile((g, n) => {
  g.fillStyle = '#cfc4b8'; g.fillRect(0, 0, n, n);
  for (let x = 0; x < n; x += 3) {
    g.fillStyle = `rgba(40,20,10,${Math.random() * 0.35})`;
    g.fillRect(x, 0, Math.random() * 3 + 1, n);
  }
  for (let x = 0; x < n; x += 64) { g.fillStyle = '#4a3a30'; g.fillRect(x, 0, 3, n); }
});

let cartes;
export function texturer(o) {
  cartes ||= { pierre: pierre(), bois: bois() };
  const m = o.material;
  m.flatShading = true;
  if (m.name === 'abime') { m.roughness = 1; m.metalness = 0; m.color.set(0x05040a); }
  const type = /^(pierre|dalle|facade|ardoise)/.test(m.name) ? 'pierre' : /^bois/.test(m.name) ? 'bois' : null;
  if (!type) return;
  o.receiveShadow = true;
  if (/^(pierre|dalle)/.test(m.name)) o.castShadow = !/^dalle/.test(m.name);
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
      uv[(i + k) * 2] = (ax > ay && ax > az ? v.z : v.x) / 4;
      uv[(i + k) * 2 + 1] = (ay >= ax && ay >= az ? v.z : v.y) / 4;
    });
  }
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  o.geometry = geo;
  if (m.map) return; // matériau partagé : ne l'éclaircir qu'une fois
  m.map = cartes[type];
  m.bumpMap = cartes[type];
  m.bumpScale = 1.6;
  m.color.multiplyScalar(1.35);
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
  rendu.shadowMap.type = THREE.PCFSoftShadowMap;
  rendu.toneMappingExposure = 1.15;
  scene.fog = new THREE.FogExp2(0x1a0c24, 0.011);
  scene.add(new THREE.HemisphereLight(0x8f86d8, 0x2a1420, 1.2));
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
  const dome = ciel();
  scene.add(dome);

  const compo = new EffectComposer(rendu);
  compo.addPass(new RenderPass(scene, camera));
  const lueur = new UnrealBloomPass(new THREE.Vector2(512, 512), 0.55, 0.5, 0.82);
  compo.addPass(lueur);
  compo.addPass(new OutputPass());

  let heros;
  const braises = new THREE.Points(new THREE.BufferGeometry(), new THREE.PointsMaterial({
    color: 0xff5a3c, size: 0.06, transparent: true, opacity: 0.8, depthWrite: false }));
  const pos = new Float32Array(250 * 3).map((_, i) => (Math.random() - 0.5) * (i % 3 === 1 ? 6 : 24));
  braises.geometry.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  braises.frustumCulled = false;
  scene.add(braises);

  return {
    redim(l, h) { compo.setPixelRatio(rendu.getPixelRatio()); compo.setSize(l, h); },
    installer(cathedrale, chateau, vampireTitre) {
      cathedrale.traverse((o) => { if (o.isMesh) texturer(o); });
      const fond = cathedrale.clone(true); // silhouette derrière le château
      fond.position.set(0, -2, -52);
      const face = cathedrale;
      face.position.set(0, 0, PARVIS - 34);
      scene.add(fond, face);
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
        new THREE.MeshStandardMaterial({ color: 0x5c4a56, map: cartes.pierre, roughness: 0.4, metalness: 0.2 }));
      allee.position.set(0, 0, PARVIS - 16);
      scene.add(sol, allee);
      const fer = new THREE.MeshStandardMaterial({ color: 0x141018, metalness: 0.8, roughness: 0.4 });
      const feu = new THREE.MeshBasicMaterial({ color: 0xffa050 });
      for (const s of [-1, 1]) {
        for (let z = PARVIS - 28; z <= PARVIS - 8; z += 6.5) {
          const mat = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.1, 2.6, 6), fer);
          mat.position.set(s * 3.3, 1.3, z);
          const l = new THREE.Mesh(new THREE.OctahedronGeometry(0.2), feu);
          l.position.set(s * 3.3, 2.75, z);
          scene.add(mat, l);
        }
        for (let z = PARVIS - 30; z <= PARVIS + 4; z += 0.45) {
          const b = new THREE.Mesh(new THREE.ConeGeometry(0.05, 1.5, 4), fer);
          b.position.set(s * 7.5, 0.75, z);
          scene.add(b);
        }
        const chaud = new THREE.PointLight(0xff5530, 40, 24, 1.6);
        chaud.position.set(s * 3.5, 3, PARVIS - 9);
        scene.add(chaud);
      }
      heros = vampireTitre;
      heros.position.set(-1.15, 0, PARVIS - 1.6);
      heros.scale.setScalar(1.12);
      heros.rotation.y = 0.35;
    },
    cadrerTitre(cam, t) {
      const large = cam.aspect > 1;
      cam.position.set((large ? 0.5 : -0.2) + Math.sin(t * 0.15) * 0.3, 1.5, PARVIS + (large ? 1.8 : 2.8));
      cam.lookAt(large ? -0.1 : -0.8, large ? 2.0 : 1.1, PARVIS - 12);
    },
    portrait(modele, toile2d) { // le portrait du menu est un vrai rendu du personnage
      const s = new THREE.Scene(), v = modele.clone(true);
      v.position.set(0, 0, 0); v.rotation.set(0, 0, 0);
      const l = new THREE.DirectionalLight(0xffe4e0, 2.6); l.position.set(-1, 3, -3);
      const c = new THREE.DirectionalLight(0x9060ff, 3); c.position.set(3, 2, 1);
      s.add(v, l, c, new THREE.AmbientLight(0x665060, 1.4));
      const cam = new THREE.PerspectiveCamera(26, 1, 0.1, 10);
      cam.position.set(0.3, 1.8, -1.15); cam.lookAt(0, 1.76, 0);
      const r = new THREE.WebGLRenderer({ antialias: true, alpha: true });
      r.setSize(160, 160);
      r.toneMapping = THREE.ACESFilmicToneMapping;
      r.render(s, cam);
      toile2d.getContext('2d').drawImage(r.domElement, 0, 0, 160, 160);
      r.dispose();
      r.forceContextLoss();
    },
    rendre(dt, J) {
      dome.position.copy(camera.position);
      dome.material.uniforms.temps.value += dt;
      const titre = camera.position.z > 100;
      const x = titre ? 0 : J.x, z = titre ? PARVIS - 6 : J.z;
      lune.target.position.set(x, 0, z);
      lune.position.set(x + 12, 26, z + 14);
      if (heros) {
        heros.visible = titre;
        const cape = heros.children.find((c) => c.name.startsWith('cape'));
        cape.rotation.x = -0.12 - Math.sin(performance.now() / 700) * 0.05;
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
      braises.position.set(x, 0, z);
      compo.render();
    },
  };
}
