// Un pilote automatique joue les défis avec les vraies touches et la vraie physique.
const assert = require('assert');
const { ouvrir } = require('./commun');
const choix = process.argv.slice(2);
(async () => {
  const { page, erreurs, fermer } = await ouvrir();
  const avant = await page.evaluate(() => __jeu.voitures.length);
  const ids = ['duel', 'boucle', 'express', 'derive', 'radar', 'nuit'];
  for (const id of choix.length ? choix : ids) {
    await page.evaluate(() => { if (!__jeu.pause) { __jeu.touches.clear(); __jeu.menu(); } else if (document.querySelectorAll('#cartes button').length === 4) document.querySelectorAll('#cartes button')[1].click(); });
    await page.keyboard.press(`Digit${ids.indexOf(id) + 1}`);
    const r = await page.evaluate((nom) => {
      const j = __jeu, defi = j.course.defi, depart = { ...j.joueur.modele.position }, places = new Set();
      let vmax = 0, bougeAvantDepart = false, coince = 0, replaces = 0;
      j.simuler(60 * 240, 1 / 60, () => {
        const c = j.joueur.voiture, k = j.course, p = c.modele.position, T = j.touches;
        T.clear();
        if (k.decompte > 0) {
          T.add('KeyW');
          if (Math.hypot(p.x - depart.x, p.z - depart.z) > 0.5) bougeAvantDepart = true;
          return;
        }
        const v = Math.hypot(c.vx, c.vz);
        vmax = Math.max(vmax, v);
        if (defi.type === 'derive') { // grands ronds au carrefour, frein à main
          T.add('KeyW'); T.add('KeyA');
          if (v > 11) T.add('Space');
          return;
        }
        // vise un point de la trajectoire devant soi
        const pts = k.trace.pts, but = Math.min(12 + v * 0.45, 30), de = k.trace.portes[k.i - 1] - 15, a = k.trace.portes[k.i] + 25;
        let m = null, dm = 1e9;
        for (const q of pts) if (q.s > de && q.s < a) { const d = Math.hypot(q.x - p.x, q.z - p.z); if (d < dm) { dm = d; m = q; } }
        const cible = pts.find((q) => q.s >= m.s + but) ?? pts[pts.length - 1];
        const e = Math.atan2(cible.x - p.x, cible.z - p.z) - c.cap, ecart = Math.atan2(Math.sin(e), Math.cos(e));
        if (ecart > 0.05) T.add('KeyA'); else if (ecart < -0.05) T.add('KeyD');
        let vise = 60;
        for (const q of pts) if (q.s > m.s && q.s < m.s + 70 && q.courbure > 0.02) vise = Math.min(vise, Math.sqrt(17 ** 2 + 2 * 24 * (q.s - m.s)));
        if (v < vise) T.add('KeyW'); else if (v > vise + 1) T.add('KeyS');
        if (vise >= 60) T.add('ShiftLeft');
        coince = v < 1 ? coince + 1 : 0;
        if (coince > 90) { coince = 0; replaces++; dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyR' })); }
      });
      j.touches.clear();
      return { fini: j.pause, titre: document.querySelector('#panneau h2').textContent, detail: document.querySelector('#panneau p').textContent,
        vmax: Math.round(vmax * 3.6), bougeAvantDepart, replaces, seuils: j.traces[nom].seuils, voitures: j.voitures.length };
    }, id);
    console.log(id, JSON.stringify(r));
    assert(r.fini, `${id} : défi non terminé en 4 minutes`);
    assert(!r.bougeAvantDepart, 'départ anticipé possible');
    assert.equal(r.voitures, avant, 'voitures mal nettoyées après le défi');
    assert(await page.evaluate((n) => JSON.parse(localStorage.getItem('nitro-quartier-defis'))[n].record > 0, id), 'record non sauvegardé');
  }
  assert.deepEqual(erreurs, []);
  console.log('DEFIS OK');
  await fermer();
})().catch((e) => { console.error(e); process.exit(1); });
