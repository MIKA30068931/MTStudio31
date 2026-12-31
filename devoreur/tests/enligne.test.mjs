// La page en ligne fournit window.claude.hot, qui répond en différé (ou jamais) :
// le jeu doit s'afficher dans tous les cas.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
let pw;
try { pw = require('playwright'); } catch { pw = require('/opt/node22/lib/node_modules/playwright'); }
const navigateur = await pw.chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
const cas = {
  'réponse différée': 'ready: (f) => setTimeout(() => f(undefined), 800)',
  'aucune réponse': 'ready: () => {}',
  'reprise au niveau 3': 'ready: (f) => setTimeout(() => f({ niveau: 2, avales: 12 }), 800)',
};
for (const [nom, ready] of Object.entries(cas)) {
  const page = await navigateur.newPage({ viewport: { width: 900, height: 600 } });
  const erreurs = [];
  page.on('pageerror', (e) => erreurs.push(e.message));
  await page.addInitScript(`window.claude = { hot: { snapshot() {}, ${ready} } };`);
  await page.goto(new URL('../index.html', import.meta.url).href);
  await page.waitForTimeout(2000);
  if (await page.isVisible('#jouer')) await page.click('#jouer');
  await page.waitForTimeout(3000);
  const e = await page.evaluate(() => ({ temps: window.__jeu.etat.temps, niveau: window.__jeu.etat.niveau, cible: document.getElementById('cible').textContent }));
  console.log(nom, JSON.stringify(e), erreurs.slice(0, 2));
  assert.deepEqual(erreurs, [], nom);
  assert.ok(e.temps > 0.3 && e.cible, `${nom} : la boucle d'image tourne`);
  assert.equal(e.niveau, nom === 'reprise au niveau 3' ? 2 : 0, nom);
  await page.close();
}
await navigateur.close();
console.log('En ligne : tout s\'affiche.');
