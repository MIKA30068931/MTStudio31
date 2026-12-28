// Touche L : les quatre ambiances défilent, le choix est enregistré ; pas d'effet en qualité légère.
const assert = require('assert');
const { ouvrir } = require('./commun');
(async () => {
  const essai = async (requete) => {
    const { page, erreurs, fermer } = await ouvrir(requete);
    const r = await page.evaluate(() => {
      const noms = [];
      for (let i = 0; i < 4; i++) noms.push(__jeu.decor.changerAmbiance());
      __jeu.decor.changerAmbiance();
      return { noms, garde: localStorage.getItem('nitro-quartier-ambiance') };
    });
    assert.deepEqual(erreurs, []);
    await fermer();
    return r;
  };
  const [haute, legere] = await Promise.all([essai('qualite=haute'), essai('leger')]);
  assert.equal(new Set(haute.noms).size, 4);
  assert.equal(haute.garde, '1');
  assert(legere.noms.every((n) => n === null) && legere.garde === null);
  console.log(haute.noms.join(' → '));
  console.log('AMBIANCES OK');
})().catch((e) => { console.error(e); process.exit(1); });
