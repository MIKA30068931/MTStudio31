// Gains, achat, livraison, sauvegarde.
const assert = require('assert');
const { ouvrir } = require('./commun');
(async () => {
  const { page, erreurs, fermer } = await ouvrir();
  const lire = (f, a) => page.evaluate(f, a), cliquer = (i) => lire((n) => document.querySelectorAll('#cartes button')[n].click(), i);
  const regles = await lire(async () => { const b = await import('./banque.js'); return [b.gain('nuit', 3, false), b.gain('duel', 0, true), b.gain('duel', 1, true), b.montant(1405)]; });
  assert.deepEqual(regles, [250, 0, 40, '14,05 ₿']);
  // sans argent, pas d'achat
  await page.keyboard.down('KeyG');
  await lire(() => __jeu.simuler(1));
  await page.keyboard.up('KeyG');
  assert.equal(await page.locator('#cartes button').count(), 3);
  await cliquer(0);
  assert(await lire(() => __jeu.pause && !__jeu.banque.possede('ponant') && __jeu.banque.solde === 0));
  console.log('ok refus sans argent');
  // une vraie manche : 60 s de dérapage, le gain affiché est celui versé
  await page.keyboard.press('Escape');
  await lire(() => __jeu.menu());
  await cliquer(3);
  const g = await lire(() => {
    const j = __jeu;
    j.simuler(60 * 120, 1 / 60, () => { const c = j.joueur.voiture, T = j.touches; T.clear(); T.add('KeyW'); T.add('KeyA'); if (Math.hypot(c.vx, c.vz) > 11) T.add('Space'); });
    j.touches.clear();
    return { solde: j.banque.solde, texte: document.querySelector('#panneau p').textContent };
  });
  console.log(JSON.stringify(g));
  assert(g.solde > 0 && g.texte.includes(`+${(g.solde / 100).toFixed(2).replace('.', ',')} ₿`));
  // achat avec assez d'argent, puis livraison et conduite
  await lire(() => { __jeu.banque.crediter(800 - __jeu.banque.solde); __jeu.garage(); });
  const nb = await lire(() => __jeu.voitures.length);
  await cliquer(1);
  assert(await lire(() => __jeu.banque.possede('orage') && __jeu.banque.solde === 100 && __jeu.joueur.voiture.type === 'orage'));
  assert.equal(await lire(() => __jeu.voitures.length), nb + 1);
  await lire(() => { __jeu.touches.add('KeyW'); __jeu.simuler(60); __jeu.touches.clear(); });
  assert(await lire(() => Math.hypot(__jeu.joueur.voiture.vx, __jeu.joueur.voiture.vz) > 8));
  // nouvelle livraison : gratuite, et sans doublon
  await lire(() => __jeu.garage());
  await cliquer(1);
  assert(await lire(() => __jeu.banque.solde === 100 && __jeu.voitures.filter((v) => v.type === 'orage').length === 1));
  console.log('ok achat et livraison');
  await page.reload();
  await page.waitForSelector('[data-pilote=ines]');
  assert(await lire(() => __jeu.banque.solde === 100 && __jeu.banque.possede('orage')));
  assert.deepEqual(erreurs, []);
  console.log('GARAGE OK');
  await fermer();
})().catch((e) => { console.error(e); process.exit(1); });
