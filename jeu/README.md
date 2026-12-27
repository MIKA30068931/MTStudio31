# Nitro Quartier

Jeu original de course de rue nocturne, jouable dans le navigateur.
Quatre pilotes, quatre voitures, une ville de 5 × 5 pâtés et une course chronométrée.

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
| C | lancer ou annuler la course |
| R | replacer la voiture au carrefour |
| M | son |
| P | qualité graphique (si le jeu rame) |

## Fichiers

- `blender/construire.py` : modélise ville, voitures et pilotes et exporte `assets/`.
  Lancer avec `blender -b -P blender/construire.py` ou `pip install bpy && python blender/construire.py`.
- `game.js` : déplacements, conduite, course, son, interface.
- `decor.js` : éclairage, reflets, textures, halo.
- `tests/jouer.js` : test de bout en bout (`node tests/jouer.js`, Playwright requis).
- `assets/textures/` : bitume, brique et dallage de Poly Haven (licence CC0).
- `vendor/` : three.js (licence MIT).

## Limites

Jeu solo : les autres pilotes sont des piétons automatiques. Pas de trafic ni de police.
La course et le record ne sont pas sauvegardés d'une partie à l'autre.
