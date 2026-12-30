// node outils/unreal/petits.mjs : écrit unreal/export/petits.glb (chauve-souris et ses deux ailes, rat, relique, coupe),
// chaque pièce posée à l'origine : Unreal les assemble (les ailes pivotent à 10 cm du milieu du corps).
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { prune, dequantize } from '@gltf-transform/functions';
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read('assets/personnages.glb');
const scene = doc.getRoot().listScenes()[0];
const noeuds = Object.fromEntries(doc.getRoot().listNodes().map((n) => [n.getName(), n]));
const garder = { chauve_corps: 'cs_corps', aile_g: 'aile_g', aile_d: 'aile_d', rat: 'rat_corps', relique: 'sceau_corps', coupe: 'coupe_corps' };
const neufs = Object.entries(garder).map(([nom, src]) => {
  const mesh = noeuds[src].getMesh().setName(nom);
  mesh.listPrimitives().forEach((p) => p.getMaterial().setDoubleSided(true));
  return doc.createNode(nom).setMesh(mesh);
});
for (const n of doc.getRoot().listNodes()) if (!neufs.includes(n)) n.dispose();
for (const a of doc.getRoot().listAnimations()) a.dispose();
neufs.forEach((n) => scene.addChild(n));
await doc.transform(dequantize(), prune());
await io.write('unreal/export/petits.glb', doc);
console.log(doc.getRoot().listMeshes().map((m) => m.getName()).join(' '), doc.getRoot().listMaterials().map((m) => m.getName()).join(' '));
