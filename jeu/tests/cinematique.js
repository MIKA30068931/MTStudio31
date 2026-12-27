// Cinématique de départ : joue en entier, se passe avec Entrée, et ne laisse rien derrière elle.
const assert = require('assert');
const { ouvrir } = require('./commun');
(async () => {
  const { page, erreurs, fermer } = await ouvrir();
  const lancer = () => page.evaluate(() => { __jeu.touches.clear(); __jeu.menu(); document.querySelectorAll('#cartes button')[1].click(); });
  await lancer();
  const r = await page.evaluate(() => {
    const j = __jeu, c = j.course.cine, d = c.duree, dep = { ...j.joueur.modele.position };
    j.touches.add('KeyW');
    j.simuler(Math.floor(d * 30));
    const milieu = { active: c.active, bandes: !document.querySelector('#cinema').hidden, decompte: j.course.decompte, foule: c.gens.length };
    j.simuler(Math.ceil(d * 30) + 5);
    const fin = { active: c.active, bandes: !document.querySelector('#cinema').hidden, bouge: j.joueur.modele.position.distanceTo(dep) };
    j.simuler(60 * 5);
    return { d, milieu, fin, apres: j.joueur.modele.position.distanceTo(dep), t: j.course.t };
  });
  console.log(JSON.stringify(r));
  assert(r.milieu.active && r.milieu.bandes && r.milieu.foule >= 8);
  assert.equal(r.milieu.decompte, 3.6);
  assert(!r.fin.active && !r.fin.bandes && r.fin.bouge < 0.1, 'la voiture ne doit pas partir avant le signal');
  assert(r.t > 1 && r.apres > 5, 'la course doit démarrer');
  await lancer();
  await page.keyboard.press('Enter');
  assert(await page.evaluate(() => !__jeu.course.cine.active && document.querySelector('#cinema').hidden), 'Entrée doit passer la scène');
  assert.deepEqual(erreurs, []);
  console.log('CINEMATIQUE OK');
  await fermer();
})().catch((e) => { console.error(e); process.exit(1); });
