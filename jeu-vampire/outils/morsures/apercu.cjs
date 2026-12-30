// Aperçu des morsures : node apercu.cjs <dossier des .glb> <morsures.json> <dossier de sortie> [instant] [scènes...]
// (Playwright et three du projet ; NODE_PATH doit permettre de trouver Playwright.)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const R = path.resolve(__dirname, '../..');
const [dossier, donnees, sortie, instant = '3', ...seules] = process.argv.slice(2);
const page_html = `<!doctype html><body style="margin:0"><script type="importmap">{"imports":{"three":"http://local/node_modules/three/build/three.module.js","three/addons/":"http://local/node_modules/three/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
r.toneMapping = THREE.ACESFilmicToneMapping; r.shadowMap.enabled = true;
document.body.appendChild(r.domElement);
const env = new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(), 0.04).texture;
const data = await (await fetch('http://local/donnees.json')).json();
const cache = {};
window.rendre = async (nom, t, w, h) => {
  r.setSize(w, h);
  const s = data.scenes[nom], i = Math.round(t * data.ips);
  const sc = new THREE.Scene(); sc.background = new THREE.Color(0x3a3430); sc.environment = env; sc.environmentIntensity = 0.35;
  for (const [a, os_] of Object.entries(s.acteurs)) {
    const g = cache[a] ||= await new GLTFLoader().loadAsync('http://local/glb/' + a + '.glb');
    const o = g.scene; sc.add(o);
    for (const [n, piste] of Object.entries(os_)) {
      const b = o.getObjectByName(THREE.PropertyBinding.sanitizeNodeName(n)); if (!b) continue;
      const q = piste.q[Math.min(i, piste.q.length - 1)], p = piste.p[Math.min(i, piste.p.length - 1)];
      b.quaternion.fromArray(q); b.position.fromArray(p);
    }
    o.traverse(m => { if (m.isMesh) { m.frustumCulled = false; m.castShadow = true; m.receiveShadow = true; } });
  }
  const v = new THREE.Vector3(...s.camera.vise);
  const cle = new THREE.DirectionalLight(0xffc690, 2.6); cle.position.set(v.x + 1.5, v.y + 1.2, v.z + 1.0); cle.target.position.copy(v);
  cle.castShadow = true; cle.shadow.mapSize.set(2048, 2048); const c = cle.shadow.camera; c.left = c.bottom = -1.5; c.right = c.top = 1.5; cle.shadow.bias = -0.0004; cle.shadow.normalBias = 0.02;
  const contre = new THREE.DirectionalLight(0x8fa8ff, 2.0); contre.position.set(v.x - 1.5, v.y + 1.0, v.z - 1.2);
  const face = new THREE.DirectionalLight(0xfff0e0, 0.7); face.position.set(v.x - 0.5, v.y + 0.3, v.z + 2);
  sc.add(cle, cle.target, contre, face);
  const k = Math.min(1, t / data.duree);
  const cam = new THREE.PerspectiveCamera(s.camera.fov, w / h, 0.05, 50);
  cam.position.fromArray(s.camera.debut).lerp(new THREE.Vector3(...s.camera.fin), k * k * (3 - 2 * k)); cam.lookAt(v);
  if (window.ANGLE) { cam.position.sub(v).applyAxisAngle(new THREE.Vector3(0, 1, 0), window.ANGLE).add(v); cam.lookAt(v); }
  r.render(sc, cam);
  return r.domElement.toDataURL('image/png');
};
window.pret = true;
</script>`;
(async () => {
  fs.mkdirSync(sortie, { recursive: true });
  const nav = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await nav.newPage();
  p.on('pageerror', e => console.log('erreur', e.message)); p.on('console', m => { if (m.type() === 'error') console.log('console', m.text()); });
  await p.route('http://local/**', route => {
    const u = decodeURIComponent(new URL(route.request().url()).pathname);
    if (u === '/page') return route.fulfill({ contentType: 'text/html', body: page_html });
    const f = u === '/donnees.json' ? donnees : u.startsWith('/glb/') ? path.join(dossier, u.slice(5)) : path.join(R, u);
    route.fulfill({ contentType: f.endsWith('.js') ? 'text/javascript' : 'application/octet-stream', body: fs.readFileSync(f), headers: { 'Access-Control-Allow-Origin': '*' } });
  });
  await p.goto('http://local/page'); await p.waitForFunction('window.pret', null, { timeout: 60000 });
  if (process.env.ANGLE) await p.evaluate(a => { window.ANGLE = a; }, +process.env.ANGLE);
  const noms = seules.length ? seules : ['corvin', 'chasseur', 'dame', 'noble'];
  for (const n of noms) {
    const url = await p.evaluate(([n, t]) => window.rendre(n, t, 1000, 562), [n, +instant]);
    fs.writeFileSync(path.join(sortie, n + '.png'), Buffer.from(url.split(',')[1], 'base64'));
    console.log(n);
  }
  await nav.close();
})();
