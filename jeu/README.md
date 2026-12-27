# Nitro Quartier

Jeu original de course de rue dans une ville côtière tropicale, jouable dans le navigateur.
Quatre pilotes, sept voitures, une ville animée de 5 × 5 pâtés avec plage, et six défis de course.

## Jouer

Il faut un serveur web (l'ouverture directe de `index.html` ne fonctionne pas) :

    cd jeu
    python3 -m http.server 8000

puis ouvrir http://localhost:8000. Pour le mettre en ligne, copier le dossier `jeu/` sur l'hébergement.

| Touche | Action |
|---|---|
| ZQSD / WASD / flèches | marcher, conduire |
| E ou F | monter, descendre |
| Espace | frein à main (dérapage) |
| Maj | courir, nitro |
| C | ouvrir les défis, ou abandonner le défi en cours |
| R | replacer la voiture (en défi : à la dernière porte) |
| M | son |
| N | fin de journée / nuit |
| P | qualité graphique : légère, haute, ultra, cinéma |

Le jeu démarre en « cinéma » (« haute » sur téléphone) et baisse seul la qualité si la machine ne suit pas.
Pour l'imposer : `?qualite=cinema`, `ultra`, `haute` ou `?leger` dans l'adresse ; `?nuit` démarre de nuit.

## Défis

Duel, course à quatre, contre-la-montre, dérapage, radar de vitesse et Grand Prix de nuit.
On les lance avec C, puis 1 à 6, ou en roulant sur un anneau orange (points jaunes sur la carte).
Médailles et records sont gardés dans le navigateur. Pour créer un défi, ajouter une ligne à `DEFIS` dans `defis.js` :
`portes` liste les carrefours `[colonne, ligne]` de 0 à 5, chacun aligné avec le précédent.

## Fichiers

- `blender/construire.py` : modélise voitures et personnages (`python construire.py [voitures|pilotes]`).
- `blender/ville.py` : bâtiments, végétation, mobilier et plan (`python ville.py [batiments|nature]`).
  `python ville.py scans <dossier>` allège les objets scannés, à télécharger d'abord sur Poly Haven.
  Les deux scripts demandent le module Blender : `pip install bpy`.
- `game.js` : déplacements, conduite, course, son, interface.
- `effets.js` : fumée, traces de pneus, flammes de nitro.
- `defis.js` : épreuves, tracés, rivaux et médailles.
- `trafic.js` : voitures automatiques et feux tricolores.
- `decor.js` : ciel, éclairage, matériaux, vitres, océan, effets.
- `tests/trafic.mjs` : simulation de circulation (`node tests/trafic.mjs`).
- `tests/defis.js` : un pilote automatique joue les six défis (`node tests/defis.js`).
- `tests/jouer.js` : test de bout en bout (`node tests/jouer.js`, Playwright requis).
- `assets/ciel_dore.hdr`, `assets/textures/`, `assets/scan_*.glb` : ciel, textures et objets de Poly Haven (licence CC0).
- `vendor/` : three.js (licence MIT).

## Limites

Jeu solo : les autres pilotes sont des piétons automatiques. Pas de police. On n'entre pas dans les immeubles : les pièces derrière les vitres sont un trompe-l'œil.
