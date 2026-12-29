// Assemble le jeu dans jeu/ : une page légère (index.html), le moteur (jeu.<empreinte>.js)
// et les données rangées par paquets (paquets/<nom>.<empreinte>.js).
// Tout se charge par de simples balises <script> : la page marche aussi en double-clic, sans serveur.
import { build } from 'esbuild';
import { readFileSync, writeFileSync, mkdirSync, readdirSync, rmSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { gzipSync } from 'node:zlib';
import { relative, resolve } from 'node:path';

const ASSETS = resolve('assets');
const LIMITE_FICHIER = 32 * 1024 * 1024, LIMITE_TOTAL = 64 * 1024 * 1024; // limites d'un artifact
const empreinte = (contenu) => createHash('sha1').update(contenu).digest('hex').slice(0, 8);

/** Dans quel paquet va un fichier d'assets. */
function paquetDe(cle) {
  if (cle.endsWith('.mp3')) return 'sons';
  if (cle.endsWith('.jpg')) return 'images';
  const dossier = cle.includes('/') ? cle.split('/')[0] : 'chateau';
  return ['persos', 'foret', 'objets'].includes(dossier) ? dossier : 'chateau';
}

const paquets = {}; // nom -> { clé: base64 }
function ranger(chemin, octets) {
  const cle = relative(ASSETS, chemin).replace(/\\/g, '/');
  (paquets[paquetDe(cle)] ||= {})[cle] = octets.toString('base64');
  return JSON.stringify(cle);
}

// self.__P : les données en base64, posées par les paquets ; self.__O(clé) : les mêmes en octets
const donnees = { name: 'donnees', setup(b) {
  // modèles 3D compressés, dépliés au chargement
  b.onLoad({ filter: /\.glb$/ }, ({ path }) => ({
    contents: `import { gunzipSync } from 'three/examples/jsm/libs/fflate.module.js';
export default () => gunzipSync(self.__O(${ranger(path, gzipSync(readFileSync(path), { level: 9 }))}));`,
    loader: 'js', resolveDir: process.cwd() }));
  b.onLoad({ filter: /\.mp3$/ }, ({ path }) => ({ contents: `export default self.__O(${ranger(path, readFileSync(path))});`, loader: 'js' }));
  b.onLoad({ filter: /\.jpg$/ }, ({ path }) => ({ contents: `export default 'data:image/jpeg;base64,' + self.__P[${ranger(path, readFileSync(path))}];`, loader: 'js' }));
} };

const r = await build({
  entryPoints: ['src/jeu.js'], bundle: true, minify: true, format: 'iife',
  plugins: [donnees], write: false, legalComments: 'inline',
});

// on repart de zéro pour ce que ce script fabrique ; le reste de jeu/ (cinematiques/…) n'est pas touché
mkdirSync('jeu/paquets', { recursive: true });
for (const f of readdirSync('jeu/paquets')) if (/^[a-z]+\.[0-9a-f]{8}\.js$/.test(f)) rmSync(`jeu/paquets/${f}`);
for (const f of readdirSync('jeu')) if (/^(jeu\.[0-9a-f]{8}\.js|titre\.[0-9a-f]{8}\.jpg)$/.test(f)) rmSync(`jeu/${f}`);

const fichiers = []; // [chemin, taille] dans l'ordre d'exécution : les paquets, puis le moteur
function ecrire(dossier, nom, ext, contenu) {
  const chemin = `${dossier}${nom}.${empreinte(contenu)}.${ext}`;
  writeFileSync(`jeu/${chemin}`, contenu);
  if (contenu.length > LIMITE_FICHIER) throw new Error(`${chemin} : trop lourd pour un artifact (32 Mio par fichier)`);
  return [chemin, contenu.length];
}
for (const nom of Object.keys(paquets).sort((a, b) => taille(paquets[a]) - taille(paquets[b]))) {
  const lignes = Object.entries(paquets[nom]).sort(([a], [b]) => (a < b ? -1 : 1)).map(([cle, b64]) => `__P[${JSON.stringify(cle)}]="${b64}";`);
  fichiers.push(ecrire('paquets/', nom, 'js', `self.__P=self.__P||{};\n${lignes.join('\n')}\n`));
}
function taille(p) { return Object.values(p).reduce((s, v) => s + v.length, 0); }
fichiers.push(ecrire('', 'jeu', 'js', r.outputFiles[0].text));
const [titre] = ecrire('', 'titre', 'jpg', readFileSync('assets/images/titre.jpg'));

const page = readFileSync('src/page.html', 'utf8')
  .replace('/*TITRE*/', () => titre)
  .replace('/*FICHIERS*/', () => JSON.stringify(fichiers));
writeFileSync('jeu/index.html', page);

const total = fichiers.reduce((s, [, t]) => s + t, 0) + page.length;
if (total > LIMITE_TOTAL) throw new Error('jeu trop lourd pour un envoi d’artifact (64 Mio)');
for (const [c, t] of fichiers) console.log(`  ${(t / 1e6).toFixed(2).padStart(6)} Mo  ${c}`);
console.log(`jeu/ : ${(total / 1e6).toFixed(1)} Mo en ${fichiers.length + 2} fichiers (page ${(page.length / 1e3).toFixed(0)} Ko)`);
