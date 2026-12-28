import { build } from '/home/user/MTStudio31/jeu-vampire/node_modules/esbuild/lib/main.js'; import { createRequire } from 'module'; import fs from 'fs'; const rq = createRequire('/home/user/MTStudio31/jeu-vampire/package.json'); const { chromium } = createRequire(import.meta.url)('playwright');
const { NodeIO } = rq('@gltf-transform/core'), { ALL_EXTENSIONS } = rq('@gltf-transform/extensions');
const [mode, glb, sortie] = process.argv.slice(2); const D = process.env.S + '/visage/';
const r = await build({ entryPoints: [D + 'nav.js'], bundle: true, write: false, format: 'iife', nodePaths: ['/home/user/MTStudio31/jeu-vampire/node_modules'] });
const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); const p = await b.newPage(); p.on('pageerror', (e) => console.log(e.message)); p.on('console', (m) => m.type() === 'error' && console.log(m.text())); await p.setContent('<p>'); await p.addScriptTag({ content: r.outputFiles[0].text });
const x = await p.evaluate(([d, R, m]) => window.go(d, R, m), [fs.readFileSync(glb).toString('base64'), JSON.parse(fs.readFileSync(D + 'reperes.json')), mode]);
if (mode === 'forme') {
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS), doc = await io.read(glb); let k = 0;
  for (const mesh of doc.getRoot().listMeshes()) for (const q of mesh.listPrimitives()) { k++; const nom = Object.keys(x.sortie).find((n) => n === mesh.getName() + '_' + k); if (!nom) continue;
    const d = new Float32Array(Uint8Array.from(Buffer.from(x.sortie[nom], 'base64')).buffer), a = q.getAttribute('POSITION'), arr = a.getArray(), e = []; const f = a.getNormalized() ? 1 / 32767 : 1; let max = 0;
    const n = new Float32Array(a.getCount() * 3); for (let i = 0; i < a.getCount(); i++) { a.getElement(i, e); for (let j = 0; j < 3; j++) { n[i * 3 + j] = e[j] + d[i * 3 + j]; max = Math.max(max, Math.abs(d[i * 3 + j])); } }
    a.setNormalized(false).setArray(n); console.log(nom, a.getCount(), 'max', max.toFixed(4)); }
  await io.write(sortie, doc);
} else { const o = (n, u) => fs.writeFileSync(D + n, Buffer.from(u.split(',')[1], 'base64')); o('face2.png', x.image); fs.writeFileSync(D + 'calage.json', JSON.stringify(x.calage)); for (const [n, v] of Object.entries(x.out)) { const f = n.replace(' ', '_'); o('t_' + f + '.png', v.tex); fs.writeFileSync(D + 'u_' + f + '.bin', Buffer.from(await p.evaluate((n) => window.uvs[n], n), 'base64')); console.log(n, v.bornes.map((q) => q.toFixed(2)).join()); } }
await b.close();
