// Assemble le jeu en un seul fichier HTML autonome : jeu/index.html
import { build } from 'esbuild';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';

const r = await build({
  entryPoints: ['src/jeu.js'], bundle: true, minify: true, format: 'iife',
  loader: { '.glb': 'binary', '.jpg': 'dataurl' }, write: false, legalComments: 'inline',
});
const js = r.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
const page = readFileSync('src/page.html', 'utf8').replace('/*JEU*/', () => js);
mkdirSync('jeu', { recursive: true });
writeFileSync('jeu/index.html', page);
console.log(`jeu/index.html : ${(page.length / 1e6).toFixed(1)} Mo`);
