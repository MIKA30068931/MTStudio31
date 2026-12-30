# Le Sang de Glencairn dans Unreal

`export/` contient le jeu navigateur sorti pour Unreal 5.9 : le château complet tel que le jeu le
construit (`chateau_complet.glb`), les meubles, les personnages et `niveau.json` (murs, torches,
meubles : mètres, x vers l'est, y vers le haut, z vers le sud).

Refaire l'export, depuis `jeu-vampire/` :

```sh
node outils/unreal/convertir.mjs
node outils/unreal/banc.mjs /tmp/banc && node outils/unreal/exporter.cjs /tmp/banc
node outils/unreal/alleger.mjs
node outils/unreal/foret.cjs /tmp/banc   # forêt, village, camp, pont, animaux
```
