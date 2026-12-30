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

// Formes plates ou simples que le jeu dessinait à la volée : cône de vue des gardes (7 m) et anneau de la cour.
const { Document } = await import('@gltf-transform/core');
const d2 = new Document(), tampon = d2.createBuffer(), sc = d2.createScene();
const piece = (nom, pos, idx) => {
  const nor = new Float32Array(pos.length), P = (i) => pos.slice(i * 3, i * 3 + 3);
  for (let t = 0; t < idx.length; t += 3) {
    const [a, b, c] = [0, 1, 2].map((k) => P(idx[t + k])), u = b.map((v, i) => v - a[i]), w = c.map((v, i) => v - a[i]);
    const n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]];
    for (let k = 0; k < 3; k++) for (let i = 0; i < 3; i++) nor[idx[t + k] * 3 + i] += n[i];
  }
  for (let i = 0; i < nor.length; i += 3) { const l = Math.hypot(...nor.slice(i, i + 3)) || 1; for (let k = 0; k < 3; k++) nor[i + k] /= l; }
  const acc = (t, a) => d2.createAccessor().setType(t).setArray(a).setBuffer(tampon);
  const prim = d2.createPrimitive().setAttribute('POSITION', acc('VEC3', new Float32Array(pos))).setAttribute('NORMAL', acc('VEC3', nor))
    .setIndices(acc('SCALAR', new Uint16Array(idx))).setMaterial(d2.createMaterial(nom).setDoubleSided(true));
  sc.addChild(d2.createNode(nom).setMesh(d2.createMesh(nom).addPrimitive(prim)));
};
{ // secteur de 7 m, demi-angle 0,62, pointe à l'origine, ouvert vers +x
  const pos = [0, 0, 0], idx = [], n = 20;
  for (let i = 0; i <= n; i++) { const a = -0.62 + 1.24 * i / n; pos.push(7 * Math.cos(a), 0, 7 * Math.sin(a)); if (i) idx.push(0, i + 1, i); }
  piece('cone', pos, idx);
}
{ // anneau debout (rayon 0,85, épaisseur 0,09)
  const pos = [], idx = [], N = 28, M = 8;
  for (let i = 0; i < N; i++) for (let j = 0; j < M; j++) {
    const a = i / N * 2 * Math.PI, b = j / M * 2 * Math.PI, r = 0.85 + 0.09 * Math.cos(b);
    pos.push(r * Math.cos(a), r * Math.sin(a), 0.09 * Math.sin(b));
    const s = i * M + j, t = ((i + 1) % N) * M + j, u = i * M + (j + 1) % M, v = ((i + 1) % N) * M + (j + 1) % M;
    idx.push(s, t, u, t, v, u);
  }
  piece('anneau', pos, idx);
}
await io.write('unreal/export/formes.glb', d2);
console.log('formes.glb');
