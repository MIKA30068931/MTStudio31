// Calcule les 17 présentations de pièces de l'ancien jeu (mêmes plans de caméra) en coordonnées Unreal.
// node outils/unreal/presentations.mjs  →  unreal/export/presentations.json
import { readFileSync, writeFileSync } from 'node:fs';
import { build } from 'esbuild';

const source = readFileSync('src/presentations.js', 'utf8');
const plans = source.slice(source.indexOf('const PLANS = {'), source.indexOf('const DUREE'));
const paquet = await build({
  stdin: { contents: `export { SALLES, plein } from './etages.js';`, resolveDir: 'src' },
  bundle: true, write: false, format: 'esm', platform: 'node', loader: { '.json': 'json', '.jpg': 'empty', '.png': 'empty' },
});
const { SALLES, plein } = await import('data:text/javascript;base64,' + Buffer.from(paquet.outputFiles[0].text).toString('base64'));
const PLANS = new Function(plans + 'return PLANS;')();

const cm = (v) => Math.round(v * 100);
const u = ([x, y, z]) => [cm(x), cm(z), cm(y)]; // jeu (x est, y haut, z sud) → Unreal (X, Y, Z)
const pieces = Object.keys(PLANS).map((cle) => {
  const d = PLANS[cle], s = SALLES[cle], sx = Math.sin(d.yaw), sz = Math.cos(d.yaw), y = s.y[0] > 4 ? 5.4 : 0, c = d.cote || 1;
  const [x0, z0, x1, z1] = s.r, m = 0.6;
  const poser = ([px, py, pz]) => {
    if (d.libre) return [px, y + py, pz];
    const x = Math.min(x1 - m, Math.max(x0 + m, px)), z = Math.min(z1 - m, Math.max(z0 + m, pz));
    let k = 1;
    for (let i = 4; i <= 20; i++) if (plein(d.x + (x - d.x) * i / 20, d.z + (z - d.z) * i / 20, 0.25, y + 1.5 + (py - 1.5) * i / 20, 0.2)) { k = Math.max(0.2, (i - 2) / 20); break; }
    return [d.x + (x - d.x) * k, y + py, d.z + (z - d.z) * k];
  };
  const point = (av, dr, h) => [d.x - sx * av - sz * dr * c, h, d.z - sz * av + sx * dr * c];
  const face = d.face || [point(1.9, 1.5, 1.35), point(2.5, 0.7, 1.5)];
  const large = d.large || [point(-2.2, 1.9, 2.5), point(-3.2, 1.15, 1.75)];
  const vise = d.vise || [point(3, 1.2, 1), point(3, 0.75, 1.45)];
  const cap = d.yaw + Math.PI; // sens de la marche
  return {
    cle, nom: s.nom, sous: d.sous, texte: d.texte || s.texte || '',
    // la pièce, avec 60 cm de marge pour ne pas se déclencher dans l'embrasure d'une porte
    min: [cm(x0 + m), cm(z0 + m), cm(s.y[0])], max: [cm(x1 - m), cm(z1 - m), cm(s.y[1])],
    depart: u([d.x + sx * 2.6, y, d.z + sz * 2.6]), arret: u([d.x, y, d.z]),
    cap: Math.round((Math.atan2(Math.cos(cap), Math.sin(cap)) * 180) / Math.PI),
    faceA: u(poser(face[0])), faceB: u(poser(face[1])), largeA: u(poser(large[0])), largeB: u(poser(large[1])),
    viseA: u([vise[0][0], y + vise[0][1], vise[0][2]]), viseB: u([vise[1][0], y + vise[1][1], vise[1][2]]),
  };
});
writeFileSync('unreal/export/presentations.json', JSON.stringify(pieces, null, 1));
console.log(pieces.length, 'pièces');
for (const p of pieces) console.log(p.cle, p.depart, p.arret, p.cap, p.faceA);
