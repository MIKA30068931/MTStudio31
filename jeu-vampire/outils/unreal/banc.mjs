// Assemble une version d'export du jeu (données incluses) dans le dossier donné en argument.
import { build } from 'esbuild';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { gzipSync } from 'node:zlib';

const sortie = process.argv[2];
mkdirSync(sortie, { recursive: true });
const b64 = (o) => `Uint8Array.from(atob('${o.toString('base64')}'), (c) => c.charCodeAt(0))`;
const donnees = { name: 'donnees', setup(b) {
  b.onLoad({ filter: /\.glb$/ }, ({ path }) => ({ contents: `import { gunzipSync } from 'three/examples/jsm/libs/fflate.module.js';
export default () => gunzipSync(${b64(gzipSync(readFileSync(path)))});`, loader: 'js', resolveDir: process.cwd() }));
  b.onLoad({ filter: /\.mp3$/ }, ({ path }) => ({ contents: `export default ${b64(readFileSync(path))};`, loader: 'js' }));
  b.onLoad({ filter: /\.jpg$/ }, ({ path }) => ({ contents: `export default 'data:image/jpeg;base64,${readFileSync(path).toString('base64')}';`, loader: 'js' }));
} };
const r = await build({ entryPoints: ['outils/unreal/entree.js'], bundle: true, format: 'iife', plugins: [donnees], write: false });
writeFileSync(`${sortie}/jeu.js`, r.outputFiles[0].text);
writeFileSync(`${sortie}/index.html`, readFileSync('src/page.html', 'utf8')
  .replace('/*TITRE*/', 'data:,')
  .replace('/*FICHIERS*/', JSON.stringify([['jeu.js', r.outputFiles[0].text.length]])));
console.log('banc prêt', (r.outputFiles[0].text.length / 1e6).toFixed(1), 'Mo');
