// Assemble le jeu en un seul fichier HTML autonome : jeu/index.html
import { build } from 'esbuild';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { gzipSync } from 'node:zlib';

// modèles 3D compressés dans la page, dépliés au chargement
const gz = { name: 'gz', setup(b) {
  b.onLoad({ filter: /\.glb$/ }, ({ path }) => ({
    contents: `import { gunzipSync } from 'three/examples/jsm/libs/fflate.module.js';
export default () => gunzipSync(Uint8Array.from(atob('${gzipSync(readFileSync(path), { level: 9 }).toString('base64')}'), (c) => c.charCodeAt(0)));`,
    loader: 'js', resolveDir: process.cwd() }));
} };

const r = await build({
  entryPoints: ['src/jeu.js'], bundle: true, minify: true, format: 'iife',
  plugins: [gz], loader: { '.jpg': 'dataurl', '.mp3': 'binary' }, write: false, legalComments: 'inline',
});
const js = r.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
const page = readFileSync('src/page.html', 'utf8')
  .replace('/*TITRE*/', () => `data:image/jpeg;base64,${readFileSync('assets/images/titre.jpg').toString('base64')}`).replace('/*JEU*/', () => js);
mkdirSync('jeu', { recursive: true });
writeFileSync('jeu/index.html', page);
if (page.length > 16 * 1024 * 1024) throw new Error('page trop lourde pour un artifact (16 Mio)');
console.log(`jeu/index.html : ${(page.length / 1e6).toFixed(1)} Mo`);
