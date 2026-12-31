// Captures des 7 niveaux avec la qualité maximale, et vérification qu'aucune erreur n'apparaît.
import { createRequire } from 'node:module';
import { mkdirSync } from 'node:fs';
const require = createRequire(import.meta.url);
let pw;
try { pw = require('playwright'); } catch { pw = require('/opt/node22/lib/node_modules/playwright'); }
mkdirSync('captures', { recursive: true });
const b = await pw.chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: 900, height: 560 } });
const erreurs = [];
p.on('pageerror', (e) => erreurs.push(e.message));
p.on('console', (m) => ['error', 'warning'].includes(m.type()) && !/GPU stall|Driver Message/.test(m.text()) && erreurs.push(m.text()));
await p.goto(new URL('../index.html', import.meta.url).href);
await p.click('#jouer');
const poses = [[-30, -48], [0, 10], [10, 0], [0, 0], [0, 0], [0, 0], [0, 0]];
for (let n = 0; n < 7; n++) {
  await p.evaluate(([n, x, z]) => {
    const j = window.__jeu;
    j.manuel = true;
    j.charger(n);
    Object.assign(j.etat, { mode: 'jeu', x, z, rayon: 3 });
  }, [n, ...poses[n]]);
  await p.waitForTimeout(4000);
  await p.screenshot({ path: `captures/look-${n + 1}.png` });
}
console.log('erreurs :', erreurs.slice(0, 8));
await b.close();
process.exit(erreurs.length ? 1 : 0);
