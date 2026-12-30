// Les 7 niveaux. Chaque niveau : 4 paliers d'objets (du plus petit au plus gros) puis le mets final.
// "metres" = taille réelle d'une unité du jeu, pour l'affichage.
export const PALIERS = [
  { r: 0.55, n: 46 },
  { r: 1.5, n: 30 },
  { r: 3.2, n: 18 },
  { r: 6, n: 9 },
];
export const RAYON_FINAL = 13;

export const NIVEAUX = [
  { nom: 'La crypte', metres: 0.5, sol: 0x2a2033, ciel: 0x0b0712, murs: true,
    paliers: [['vampire', 'chandelle'], ['chaise', 'cercueil', 'vampire'], ['table', 'gargouille'], ['bibliotheque']],
    final: ['trone', 'le trône du comte'], ennemi: 'seigneur' },
  { nom: 'Le château', metres: 3, sol: 0x2f4a2c, ciel: 0x140f2b,
    paliers: [['vampire', 'gargouille'], ['mur', 'arbre'], ['mur', 'tour'], ['tour']],
    final: ['donjon', 'le donjon'], ennemi: 'seigneur' },
  { nom: 'La ville', metres: 8, sol: 0x44464f, ciel: 0x6fa8dc,
    paliers: [['lampadaire', 'arbre'], ['voiture'], ['maison'], ['immeuble']],
    final: ['gratteciel', 'le plus grand gratte-ciel'], ennemi: 'seigneur' },
  { nom: 'Villes et pays', metres: 60000, sol: 0x1d5c8f, ciel: 0x0d2340,
    paliers: [['village'], ['grandeville', 'montagne'], ['pays'], ['pays']],
    final: ['terre', 'la Terre'], ennemi: 'seigneur' },
  { nom: 'Les planètes', metres: 4e6, sol: null, ciel: 0x05040f,
    paliers: [['meteorite'], ['lune'], ['planete'], ['anneaux', 'planete']],
    final: ['etoile', 'le Soleil'], ennemi: 'seigneur' },
  { nom: 'Les étoiles', metres: 4e14, sol: null, ciel: 0x070318,
    paliers: [['etoile'], ['etoile'], ['nebuleuse'], ['nebuleuse']],
    final: ['galaxie', 'la galaxie'], ennemi: 'seigneur' },
  { nom: "L'univers", metres: 3e25, sol: null, ciel: 0x02010a,
    paliers: [['etoile'], ['galaxie'], ['galaxie'], ['amas']],
    final: ['univers', "l'univers tout entier"], ennemi: 'seigneur' },
];

export function formaterTaille(m) {
  const nombre = (v) => v.toLocaleString('fr-FR', { maximumFractionDigits: v < 10 ? 1 : 0 });
  const AL = 9.46e15;
  if (m < 1000) return `${nombre(m)} m`;
  if (m < 1e9) return `${nombre(m / 1000)} km`;
  if (m < AL / 10) return `${nombre(m / 1e9)} millions de km`;
  const al = m / AL;
  if (al < 1e6) return `${nombre(al)} années-lumière`;
  if (al < 1e9) return `${nombre(al / 1e6)} millions d'al`;
  return `${nombre(al / 1e9)} milliards d'al`;
}
