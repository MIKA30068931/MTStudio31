// Test de bout en bout : node tests/jouer.js [dossier_captures]
const http = require('http'), fs = require('fs'), path = require('path'), assert = require('assert');
const { chromium } = require('playwright');
const racine = path.resolve(__dirname, '..'), captures = process.argv[2];
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.glb': 'model/gltf-binary', '.jpg': 'image/jpeg', '.hdr': 'application/octet-stream' };

(async () => {
  const serveur = http.createServer((q, r) => {
    const f = path.join(racine, q.url.split('?')[0].replace(/^\/$/, 'index.html'));
    if (!f.startsWith(racine) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
    r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' });
    fs.createReadStream(f).pipe(r);
  });
  await new Promise((ok) => serveur.listen(0, ok));
  const nav = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await nav.newPage({ viewport: { width: 1280, height: 720 } });
  const erreurs = [];
  page.on('pageerror', (e) => erreurs.push(e.message));
  page.on('console', (m) => m.type() === 'error' && erreurs.push(m.text()));
  page.on('response', (r) => r.status() >= 400 && !r.url().endsWith('favicon.ico') && erreurs.push(`${r.status()} ${r.url()}`));
  const vue = (n) => captures && page.screenshot({ path: path.join(captures, `${n}.png`) });
  const attendre = (f) => page.waitForFunction(f, null, { timeout: 90000 });
  const tenir = async (touche, f) => { await page.keyboard.down(touche); await attendre(f); await page.keyboard.up(touche); };

  await page.goto(`http://localhost:${serveur.address().port}/?leger`);
  await page.waitForSelector('[data-pilote=ines]', { timeout: 90000 });
  await vue('1-menu');
  await page.click('[data-pilote=ines]');
  assert.equal(await page.evaluate(() => __jeu.pietons.length), 40);
  await vue('2-rue');
  await tenir('KeyW', () => __jeu.joueur.modele.position.z < 6);
  console.log('ok marche');
  await page.keyboard.press('KeyE');
  await attendre(() => __jeu.joueur.voiture);
  console.log('ok monte dans', await page.evaluate(() => __jeu.joueur.voiture.type));
  await page.keyboard.press('KeyC');
  await attendre(() => __jeu.course);
  await tenir('KeyW', () => __jeu.joueur.modele.position.z > 20);
  await vue('3-volant');
  console.log('ok conduite, course lancée');
  await tenir('Space', () => Math.hypot(__jeu.joueur.voiture.vx, __jeu.joueur.voiture.vz) < 3.5);
  await page.keyboard.press('KeyE');
  await attendre(() => !__jeu.joueur.voiture);
  console.log('ok descendu');
  // toutes les portes de la course, voiture déplacée de porte en porte
  await page.evaluate(() => { const c = __jeu.voitures[1]; __jeu.joueur.modele.position.copy(c.modele.position).x += 2; });
  await page.keyboard.press('KeyE');
  await attendre(() => __jeu.joueur.voiture);
  await page.keyboard.press('KeyC');
  await attendre(() => __jeu.course);
  const n = await page.evaluate(() => __jeu.course.points.length);
  for (let i = 0; i < n; i++) {
    await page.evaluate(() => {
      const [x, z] = __jeu.course.points[__jeu.course.i], c = __jeu.joueur.voiture;
      c.modele.position.set(x, 0, z); c.vx = c.vz = 0;
    });
    await page.waitForFunction((i) => !__jeu.course || __jeu.course.i > i, i, { timeout: 90000 });
  }
  assert.match(await page.textContent('#info'), /Record/);
  console.log('ok course terminée');
  console.log(await page.evaluate(() => `appels de dessin ${__jeu.rendu.info.render.calls}, triangles ${__jeu.rendu.info.render.triangles}`));
  await vue('4-fin');
  assert.deepEqual(erreurs, []);
  console.log('TOUT OK');
  await nav.close();
  serveur.close();
})().catch((e) => { console.error(e); process.exit(1); });
