// Bande-annonce : elle se joue en entier, se passe avec Entrée, rend la ville intacte et laisse commencer la partie.
const assert = require('assert');
const { ouvrir } = require('./commun');
(async () => {
  const { page, erreurs, fermer } = await ouvrir('leger', undefined, false);
  const etat = () => page.evaluate(() => ({ voitures: __jeu.voitures.length, nuit: __jeu.decor.estNuit(), accueil: !document.querySelector('#accueil').hidden, cadre: !document.querySelector('#annonce').hidden,
    trafic: __jeu.voitures.filter((v) => v.ia && !v.modele.visible).length }));
  const avant = await etat();
  assert(avant.accueil && !avant.cadre);
  // lecture complète, sans attendre le temps réel
  const vus = await page.evaluate(() => {
    __jeu.lancerAnnonce(false);
    const textes = new Set(), a = __jeu.annonce;
    let tours = 0;
    while (a.avancer(1 / 30) && tours++ < 3000) { textes.add(document.querySelector('#annonce b').textContent); }
    __jeu.finirAnnonce();
    return { textes: [...textes], duree: a.duree };
  });
  assert(Math.abs(vus.duree - 43) < 0.01, `durée ${vus.duree}`);
  for (const t of ['Quatre pilotes', 'Rafa', 'Inès', 'Tao', 'Jo', 'Six défis', 'Remplis ton garage']) assert(vus.textes.includes(t), t);
  assert.deepEqual(await etat(), { ...avant, accueil: false });
  console.log('ok lecture complète et ville intacte');
  // depuis le menu, avec le son, puis passée au clavier
  await page.click('#revoir');
  await page.waitForFunction(() => __jeu.annonce?.t > 0.3);
  await page.keyboard.press('Enter');
  assert.deepEqual(await etat(), { ...avant, accueil: false });
  await page.click('[data-pilote=tao]');
  assert(await page.evaluate(() => __jeu.joueur.id === 'tao' && !__jeu.annonce));
  console.log('ok passée puis partie commencée');
  assert.deepEqual(erreurs, []);
  await fermer();
  console.log('ANNONCE OK');
})().catch((e) => { console.error(e); process.exit(1); });
