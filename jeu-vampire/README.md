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
Cerfs, biches, renards et loups y vivent ; ils fuient au bruit de la course. Mordre un animal rend du sang,
que le vol consomme. En chauve-souris, on survole librement les murs, la forêt et la cathédrale.

## Sources des modèles

| Élément | Source | Licence |
|---|---|---|
| Comte et chasseurs (visage, vêtements, squelette) | [ara3d](https://www.npmjs.com/package/ara3d), d'après MakeHuman | code MIT, données CC0 |
| Animations (marche, course, coup, chute) | ara3d et CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu, financée par NSF EIA-0196217) | libres d'usage, revente des mouvements seuls interdite |
| Cerf, biche, renard, loup | [Quaternius](https://quaternius.com) (Ultimate Animated Animals), via `@netforge/asset-library-files` | CC0 |
| Mobilier, statues, rats, fougères, rochers, souches | [Poly Haven](https://polyhaven.com) | CC0 |

- `personnages/*.json` : apparence du comte et du chasseur (`npm run persos` pour les reconstruire).
- `outils/telecharger_polyhaven.py <dossier> <noms…>` puis `outils/optimiser.mjs` : ajouter un meuble.

## Modifier le jeu

- `blender/construire_chateau.py` : tout le château et les personnages sont modélisés par ce script.
- `assets/chateau.blend` : la scène, à ouvrir dans Blender (le script la régénère et écrase les retouches manuelles).
- `src/jeu.js` : règles, défis, commandes. `src/page.html` : interface.
- `src/foret.js` : relief, arbres, sentiers, cimetière. `src/faune.js` : comportement des animaux.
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
