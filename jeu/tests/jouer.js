// Parcours de base au clavier : node tests/jouer.js
const assert = require('assert');
const { ouvrir } = require('./commun');
(async () => {
  const { page, erreurs, fermer } = await ouvrir();
  const lire = (f) => page.evaluate(f);
  const tenir = async (touche, pas) => {
    await page.keyboard.down(touche);
    await page.evaluate((n) => __jeu.simuler(n), pas);
    await page.keyboard.up(touche);
  };
  const presser = (t) => tenir(t, 2);
  assert.equal(await lire(() => __jeu.pietons.length), 40);
  const z0 = await lire(() => __jeu.joueur.modele.position.z);
  await tenir('KeyW', 45);
  assert(await lire(() => __jeu.joueur.modele.position.z) < z0 - 2);
  console.log('ok marche');
  await presser('KeyE');
  assert(await lire(() => !!__jeu.joueur.voiture));
  await tenir('KeyW', 75);
  assert(await lire(() => __jeu.joueur.modele.position.z) > 12);
  console.log('ok conduite');
  await tenir('Space', 400);
  await presser('KeyE');
  assert(await lire(() => !__jeu.joueur.voiture));
  console.log('ok descendu');
  await presser('KeyC');
  assert.equal(await page.locator('#cartes button').count(), 6);
  await page.keyboard.press('Escape');
  assert(await page.locator('#panneau').isHidden());
  console.log('ok menu des défis');
  await presser('KeyN');
  assert(await lire(() => __jeu.decor.estNuit()));
  assert.deepEqual(erreurs, []);
  console.log('JEU OK');
  await fermer();
})().catch((e) => { console.error(e); process.exit(1); });
