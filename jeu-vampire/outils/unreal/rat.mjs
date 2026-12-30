// node outils/unreal/rat.mjs : écrit unreal/export/rat.glb, le rat réaliste de l'ancien jeu (textures en PNG) avec son halo rouge au sol.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, KHRMaterialsUnlit, EXTTextureWebP } from '@gltf-transform/extensions';
import { dequantize, textureCompress, flatten, join } from '@gltf-transform/functions';
import sharp from 'sharp';
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read('assets/objets/street_rat.glb');
await doc.transform(dequantize(), textureCompress({ encoder: sharp, targetFormat: 'png' }), flatten(), join());
doc.createExtension(EXTTextureWebP).dispose();
const mailles = doc.getRoot().listMeshes();
if (mailles.length !== 1) throw new Error(`un seul maillage attendu, ${mailles.length} trouvés`);
// halo : couronne plate de rayons 7 et 8,5 cm (avant l'agrandissement x5,5)
const pos = [], idx = [], n = 24;
for (let i = 0; i <= n; i++) {
  const a = i / n * 2 * Math.PI;
  for (const r of [0.07, 0.085]) pos.push(r * Math.cos(a), 0.004, r * Math.sin(a));
  if (i < n) idx.push(2 * i, 2 * i + 3, 2 * i + 1, 2 * i, 2 * i + 2, 2 * i + 3);
}
const tampon = doc.getRoot().listBuffers()[0];
const acc = (t, a) => doc.createAccessor().setType(t).setArray(a).setBuffer(tampon);
const nor = new Float32Array(pos.length).map((_, i) => (i % 3 === 1 ? 1 : 0));
const rouge = doc.createMaterial('halo_rat').setBaseColorFactor([1, 0.03, 0.05, 1]).setEmissiveFactor([1, 0.03, 0.05]).setDoubleSided(true)
  .setExtension('KHR_materials_unlit', doc.createExtension(KHRMaterialsUnlit).createUnlit());
mailles[0].addPrimitive(doc.createPrimitive().setAttribute('POSITION', acc('VEC3', new Float32Array(pos))).setAttribute('NORMAL', acc('VEC3', nor))
  .setAttribute('TEXCOORD_0', acc('VEC2', new Float32Array(pos.length / 3 * 2))).setIndices(acc('SCALAR', new Uint16Array(idx))).setMaterial(rouge));
mailles[0].setName('rat_reel');
doc.getRoot().listNodes().forEach((x) => x.setName('rat_reel'));
await io.write('unreal/export/rat.glb', doc);
console.log('rat.glb', doc.getRoot().listNodes().length, 'noeud(s),', doc.getRoot().listTextures().map((t) => t.getMimeType()).join(' '), doc.getRoot().listExtensionsUsed().map((e) => e.extensionName).join(' '));
