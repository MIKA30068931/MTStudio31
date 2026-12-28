// Serveur local et navigateur partagés par les tests
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const racine = path.resolve(__dirname, '..');
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.glb': 'model/gltf-binary', '.jpg': 'image/jpeg' };

exports.ouvrir = async (requete = 'leger', viewport = { width: 480, height: 270 }, choisir = true) => {
  const serveur = http.createServer((q, r) => {
    const f = path.join(racine, q.url.split('?')[0].replace(/^\/$/, 'index.html'));
    if (!f.startsWith(racine) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
    r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' });
    fs.createReadStream(f).pipe(r);
  });
  await new Promise((ok) => serveur.listen(0, ok));
  const nav = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await nav.newPage({ viewport });
  page.setDefaultTimeout(120000);
  const erreurs = [];
  page.on('pageerror', (e) => erreurs.push(e.message));
  page.on('console', (m) => m.type() === 'error' && !/favicon|404/.test(m.text()) && erreurs.push(m.text()));
  page.on('response', (r) => r.status() >= 400 && !r.url().endsWith('favicon.ico') && erreurs.push(`${r.status()} ${r.url()}`));
  await page.goto(`http://localhost:${serveur.address().port}/?${requete}`);
  await page.waitForSelector('[data-pilote=ines]');
  if (choisir) await page.evaluate(() => document.querySelector('[data-pilote=ines]').click());
  return { page, erreurs, fermer: async () => { await nav.close(); serveur.close(); } };
};
