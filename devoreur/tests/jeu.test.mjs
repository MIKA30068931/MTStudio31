// Test Playwright : clavier réel, puis un robot qui finit les 7 niveaux.
import assert from 'node:assert/strict';
import { mkdirSync } from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
let playwright;
try { playwright = require('playwright'); } catch { playwright = require('/opt/node22/lib/node_modules/playwright'); }

mkdirSync('captures', { recursive: true });
const url = new URL('../index.html', import.meta.url).href;
const navigateur = await playwright.chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await navigateur.newPage({ viewport: { width: 1000, height: 640 } });
const erreurs = [];
page.on('pageerror', (e) => erreurs.push(e.message));
page.on('console', (m) => m.type() === 'error' && erreurs.push(m.text()));

await page.goto(url);
await page.screenshot({ path: 'captures/0-titre.png' });
await page.click('#jouer');
const x0 = await page.evaluate(() => window.__jeu.etat.x);
await page.keyboard.down('ArrowRight');
await page.waitForTimeout(800);
await page.keyboard.up('ArrowRight');
assert.ok((await page.evaluate(() => window.__jeu.etat.x)) > x0 + 1, 'la flèche droite déplace Gloup');

for (let n = 0; n < 7; n++) {
  await page.evaluate(() => { window.__jeu.manuel = true; });
  await page.waitForTimeout(600);
  await page.screenshot({ path: `captures/${n + 1}-debut.png` });
  // Le robot vise l'objet mangeable le plus proche (le mets final dès que possible).
  const jouer = (limite) => page.evaluate((limite) => {
    const { etat, avancer, mangeable } = window.__jeu;
    let pas = 0, cible = null, depuis = 0;
    const ignores = new Map();
    while (etat.mode === 'jeu' && pas < limite) {
      if (!cible || !cible.vivant || pas - depuis > 240) {
        if (cible?.vivant && pas - depuis > 240) ignores.set(cible, pas + 900);
        const libres = etat.objets.filter((o) => o.vivant && mangeable(o) && !(ignores.get(o) > pas));
        const d = (o) => Math.hypot(o.x - etat.x, o.z - etat.z);
        cible = libres.find((o) => o.palier === 4) ?? libres.sort((a, b) => d(a) - d(b))[0] ?? null;
        depuis = pas;
      }
      let dx = cible ? cible.x - etat.x : -etat.x, dz = cible ? cible.z - etat.z : -etat.z;
      const l = Math.hypot(dx, dz) || 1;
      avancer(1 / 30, [dx / l, dz / l]);
      pas++;
    }
    return { pas, mode: etat.mode, rayon: etat.rayon };
  }, limite);
  const milieu = await jouer(450);
  await page.waitForTimeout(600);
  if (milieu.mode === 'jeu') await page.screenshot({ path: `captures/${n + 1}-milieu.png` });
  const fin = milieu.mode === 'jeu' ? await jouer(30000) : milieu;
  const secondes = Math.round((milieu.pas + (fin === milieu ? 0 : fin.pas)) / 30);
  console.log(`niveau ${n + 1} : ${fin.mode}, ${secondes} s de jeu simulées`);
  assert.equal(fin.mode, n === 6 ? 'fin' : 'palier', `niveau ${n + 1} terminé`);
  await page.screenshot({ path: `captures/${n + 1}-victoire.png` });
  if (n < 6) await page.click('#jouer');
}

// Le diablotin se rapproche d'un Gloup immobile et finit par le mordre.
const chasse = await page.evaluate(() => {
  const { etat, avancer, charger } = window.__jeu;
  charger(0);
  etat.mode = 'jeu';
  etat.rayon = 3;
  const d = etat.objets.find((o) => o.traqueur);
  etat.objets = [d];
  etat.ami.repos = Infinity; // sans son garde du corps
  const avant = Math.hypot(d.x - etat.x, d.z - etat.z);
  for (let i = 0; i < 600 && etat.rayon === 3; i++) avancer(1 / 30, [0, 0]);
  return { avant, apres: Math.hypot(d.x - etat.x, d.z - etat.z), rayon: etat.rayon };
});
assert.ok(chasse.apres < chasse.avant && chasse.rayon < 3, 'le diablotin rattrape et mord');

// Avec Bouloche, le diablotin est repoussé avant d'atteindre Gloup.
const garde = await page.evaluate(() => {
  const { etat, avancer, charger } = window.__jeu;
  charger(0);
  etat.mode = 'jeu';
  etat.rayon = 3;
  const d = etat.objets.find((o) => o.traqueur);
  etat.objets = [d];
  for (let i = 0; i < 600 && !etat.ami.repos; i++) avancer(1 / 30, [0, 0]);
  return { intervenu: etat.ami.repos > 0, rayon: etat.rayon, distance: Math.hypot(d.x - etat.x, d.z - etat.z) };
});
assert.ok(garde.intervenu && garde.rayon === 3 && garde.distance > 10, 'Bouloche protège Gloup');

// Écran de téléphone : toucher et glisser.
const tel = await navigateur.newPage({ ...playwright.devices['iPhone 13'] });
tel.on('pageerror', (e) => erreurs.push(e.message));
await tel.goto(url);
await tel.tap('#jouer');
await tel.mouse.move(190, 500);
await tel.mouse.down();
await tel.mouse.move(190, 400);
await tel.waitForTimeout(800);
assert.ok((await tel.evaluate(() => window.__jeu.etat.z)) < -1, 'glisser vers le haut fait avancer');
await tel.screenshot({ path: 'captures/telephone.png' });
await tel.mouse.up();

assert.deepEqual(erreurs, []);
console.log('Tous les tests passent.');
await navigateur.close();
