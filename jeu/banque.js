// Monnaie du jeu : des ₿ fictifs, sans valeur réelle, gardés dans le navigateur. Montants en centièmes, donc entiers.
export const PRIX = { ponant: 300, orage: 700, zenith: 1400 };
const GAINS = [0, 30, 60, 100];                       // rien, bronze, argent, or
const COEF = { duel: 1, boucle: 1.5, express: 1.2, derive: 1.2, radar: 1, nuit: 2.5 };
const PRIME_RECORD = 10, CLE = 'nitro-quartier-banque';

export const montant = (c) => `${(c / 100).toFixed(2).replace('.', ',')} ₿`;
export const gain = (defi, medaille, record) => (medaille ? Math.round(GAINS[medaille] * COEF[defi]) + (record ? PRIME_RECORD : 0) : 0);

export function ouvrirBanque(stockage) {
  let solde = 0, garage = [];
  try {
    const lu = JSON.parse(stockage.getItem(CLE)) ?? {};
    if (Number.isSafeInteger(lu.solde) && lu.solde >= 0) solde = lu.solde;
    if (Array.isArray(lu.garage)) garage = lu.garage.filter((v) => Object.hasOwn(PRIX, v));
  } catch { /* stockage indisponible : partie sans sauvegarde */ }
  const garder = () => { try { stockage.setItem(CLE, JSON.stringify({ solde, garage })); } catch { /* idem */ } };
  return {
    get solde() { return solde; },
    possede: (v) => garage.includes(v),
    crediter(c) { solde += c; garder(); },
    acheter(v) {
      if (garage.includes(v) || !(PRIX[v] <= solde)) return false;
      solde -= PRIX[v];
      garage.push(v);
      garder();
      return true;
    },
  };
}
