# Nitro Quartier

Jeu original de course de rue dans une ville côtière tropicale, jouable dans le navigateur.
Quatre pilotes, dix voitures dont trois à gagner, une ville animée de 5 × 5 pâtés avec plage, et six défis de course.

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
| L | ambiance des couleurs : Riviera, Naturel, Orage électrique, Pellicule (`?ambiance=0` à `3`) |

Le jeu démarre en « cinéma » (« haute » sur téléphone) et baisse seul la qualité si la machine ne suit pas.
Pour l'imposer : `?qualite=cinema`, `ultra`, `haute` ou `?leger` dans l'adresse ; `?nuit` démarre de nuit.

## Défis

Duel, course à quatre, contre-la-montre, dérapage, radar de vitesse et Grand Prix de nuit.
On les lance avec C, puis 1 à 6, ou en roulant sur un anneau orange (points jaunes sur la carte).
Médailles et records sont gardés dans le navigateur. Pour créer un défi, ajouter une ligne à `DEFIS` dans `defis.js` :
`portes` liste les carrefours `[colonne, ligne]` de 0 à 5, chacun aligné avec le précédent.

## Fichiers

- `blender/construire.py` : modélise les voitures (`python construire.py`).
- `blender/personnages.py` et `blender/fusionner.py` : fiches des huit personnages, puis fusion en un seul maillage léger. Le mode d'emploi est en tête de chaque fichier.
- `personnages.js` : personnes animées (marche, course, volant, foule), matériau peau / cheveux / tissu.
- `annonce.js` : bande-annonce d'ouverture (43 s), jouée par le moteur du jeu et montée sur une musique synthétisée. Entrée, Espace ou un clic la passe.
- `enseigne.js` et `blender/titre.py` : logo 3D au néon (menu et bande-annonce), police Inter (licence OFL).
- `cinematique.js` : scène d'avant-course (foule, burn-out, pilotes, départ donné par Le Phare).
- `etalonnage.js` : étalonnage des couleurs, une version jour et une version nuit par ambiance.
- `flou.js` : flou de mouvement par pixel (route, voitures) et jantes qui se fondent avec la vitesse.
- `salon.js` : salon du garage, plateau tournant et éclairage de studio.
- `banque.js` : gains, prix et garage. Les ₿ sont une monnaie fictive du jeu, sans valeur réelle ni lien avec un vrai portefeuille.
- `sons.js` : bruitages entièrement synthétisés (foule, moteurs, pneus, corne).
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
- `tests/garage.js` : gains, achat, livraison et sauvegarde (`node tests/garage.js`).
- `tests/cinematique.js` : la scène de départ se joue, se passe et se nettoie (`node tests/cinematique.js`).
- `tests/annonce.js` : la bande-annonce se joue, se passe et rend la ville intacte (`node tests/annonce.js`).
- `tests/jouer.js` : test de bout en bout (`node tests/jouer.js`, Playwright requis).
- `assets/ciel_dore.hdr`, `assets/textures/`, `assets/scan_*.glb` : ciel, textures et objets de Poly Haven (licence CC0).
- `vendor/` : three.js (licence MIT).

## Limites

Jeu solo : les autres pilotes sont automatiques. Pas de police. On n'entre pas dans les immeubles : les pièces derrière les vitres sont un trompe-l'œil.

## Crédits des personnages

Noms, visages et tenues composés pour ce jeu avec l'outil libre ara3d (MIT). Corps, vêtements, cheveux et textures : MakeHuman et sa communauté (CC0).
Animations : *The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.*
