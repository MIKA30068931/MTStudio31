# Le Sang de Glencairn

Jeu 3D dans le navigateur : le Comte Alasdair parcourt un château écossais et relève
cinq défis de vampire avant de regagner son cercueil.

## Jouer

Ouvrir `jeu/index.html` dans un navigateur récent (double-clic). Aucun serveur ni connexion requis.

| Commande | Action |
|---|---|
| ZQSD / flèches, Maj | se déplacer, courir |
| E / Espace | mordre, agir |
| F | chauve-souris (consomme du sang) |
| Espace / C en vol (▲ / ▼ au toucher) | monter, descendre |
| R / T, glisser la souris (haut/bas, gauche/droite), molette | caméra à l'épaule |
| M | couper le son |
| Tactile | pouce gauche pour bouger, boutons à droite |

La partie est gardée automatiquement dans le navigateur (toutes les 5 secondes, à chaque sceau et en quittant la page) :
« Continuer » la reprend. Elle ne suit pas d'un appareil à l'autre et s'efface à la victoire ou par « Nouvelle partie ».

## Les défis

| Défi | Lieu | But |
|---|---|---|
| La Soif | Cave (nord-ouest) | 8 rats en 45 s |
| Le Grimoire maudit | Bibliothèque (ouest) | répéter l'ordre des flammes, 3 manches |
| La Chasse | Salle des gardes (nord) | mordre 3 chasseurs par derrière |
| Les Rayons de l'aube | Chapelle (est) | atteindre la relique sans toucher la lumière |
| Les Ailes de la nuit | Cour (nord-est) | 7 anneaux en vol au-dessus du gouffre |

## La forêt et le ciel

Deux portes mènent dehors : au sud de la crypte (derrière le cercueil) et à l'ouest de la bibliothèque.
Cerfs, biches et renards y vivent ; ils fuient au bruit de la course. Mordre un animal rend du sang,
que le vol consomme.

- **Loups** : deux meutes (trois et deux loups). Elles encerclent le Comte, puis bondissent un loup après l'autre (8 points).
  L'anneau du loup qui charge devient blanc : c'est le moment de le mordre (+30). Une meute décimée s'enfuit.
- **Chasseurs** : quatre hommes patrouillent sur les sentiers, torche et arbalète en main. Repéré, le Comte essuie un carreau
  (12 points) puis une charge au pieu (13 points), et le cor alerte les voisins. On les sème derrière les arbres, en volant
  haut ou en rentrant au château. Mordus par derrière, ils rendent 40 points de sang.

Sur la carte : animaux en vert, loups en mauve, chasseurs en orange ; tout ce qui vous poursuit passe au rouge.

En chauve-souris, on survole librement les murs, la forêt et la cathédrale.

## Sources des modèles

| Élément | Source | Licence |
|---|---|---|
| Comte et chasseurs (visage, vêtements, squelette) | [ara3d](https://www.npmjs.com/package/ara3d), d'après MakeHuman | code MIT, données CC0 |
| Animations (marche, course, coup, chute) | ara3d et CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu, financée par NSF EIA-0196217) | libres d'usage, revente des mouvements seuls interdite |
| Cerf, biche, renard, loup | [Quaternius](https://quaternius.com) (Ultimate Animated Animals), via `@netforge/asset-library-files` | CC0 |
| Mobilier, statues, rats, fougères, rochers, souches | [Poly Haven](https://polyhaven.com) | CC0 |

| Bruitages (pas, vent, feu, loups, chouettes…) | [Kenney](https://kenney.nl), auteurs d'OpenGameArt et de Freesound (FSD50K), via [`game-sound-effects`](https://www.npmjs.com/package/game-sound-effects) | CC0 |
| Musique, cor et notes du grimoire | composition originale, `outils/composer_musique.py`, jouée avec les instruments enregistrés [VSCO 2 CE](https://github.com/sgossner/VSCO-2-CE) | échantillons CC0 |

- `personnages/*.json` : apparence du comte et du chasseur (`npm run persos` pour les reconstruire).
- `outils/telecharger_polyhaven.py <dossier> <noms…>` puis `outils/optimiser.mjs` : ajouter un meuble.

## Modifier le jeu

- `blender/construire_chateau.py` : tout le château et les personnages sont modélisés par ce script.
- `assets/chateau.blend` : la scène, à ouvrir dans Blender (le script la régénère et écrase les retouches manuelles).
- `src/jeu.js` : règles, défis, commandes. `src/page.html` : interface.
- `src/foret.js` : relief, arbres, sentiers, cimetière. `src/faune.js` : comportement des animaux.
- `src/chasseurs.js` : patrouilles, vision, poursuite et tirs des chasseurs en forêt.
- `src/sons.js` : bruitages placés dans l'espace, ambiances et musiques. `src/sauvegarde.js` : partie gardée dans le navigateur.
- `outils/composer_musique.py <échantillons> assets/sons` et `outils/preparer_sons.sh <paquet>/public/sounds assets/sons` : refaire les sons (ffmpeg et numpy requis).
- `src/pelage.js` : poils des animaux, en couches orientées. `blender/affiner_animaux.py` : corps lissé, robe et sens du poil, à partir de `blender/animaux_source/` (`npm run animaux`, avec le `python` où `bpy` est installé).
- `src/flammes.js` : flammes animées des torches, bougies et de la cheminée.
- `src/modeles.js` : chargement des modèles réalistes et animations.
- `src/ambiance.js` : ciel, lune, cathédrale, écran titre, textures et halos.

Textures de pierre, de dalles et de bois : [Poly Haven](https://polyhaven.com) (licence CC0) —
`castle_wall_slates`, `medieval_blocks_03`, `monastery_stone_floor`, `dark_wood`, `leaves_forest_ground`, écorce de `fir_tree_01`.

```sh
pip install bpy==5.3.1          # Python 3.13, ou Blender installé
python blender/construire_chateau.py --rendu
npm install && npm run build    # recrée jeu/index.html
```
