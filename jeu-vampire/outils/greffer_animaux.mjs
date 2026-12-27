// extraire <src.glb> <geo.json> : surface brute + os, pour blender/affiner_animaux.py
// greffer <src.glb> <geo.json> <dst.glb> : remet la surface affinée sur le squelette et les animations d'origine
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dequantize, prune, quantize } from '@gltf-transform/functions'; import { readFileSync, writeFileSync, statSync } from 'node:fs';
const [mode, src, geo, dst] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read(src); await doc.transform(dequantize());
const R = doc.getRoot();
const noeuds = R.listNodes().filter((n) => n.getMesh() && (n.getSkin() || /Horns/.test(n.getName())));

/** Inverse d'une matrice affine : renvoie la position de l'os dans l'espace du maillage. */
function origine(m) {
  const [a, b, c, , d, e, f, , g, h, i, , x, y, z] = m;
  const D = a * (e * i - f * h) - d * (b * i - c * h) + g * (b * f - c * e);
  return [-(x * (e * i - f * h) + y * (g * f - d * i) + z * (d * h - g * e)) / D,
    -(x * (h * c - b * i) + y * (a * i - g * c) + z * (g * b - a * h)) / D,
    -(x * (b * f - e * c) + y * (d * c - a * f) + z * (a * e - d * b)) / D];
}

if (mode === 'extraire') {
  const sortie = noeuds.map((n) => {
    const skin = n.getSkin(), ibm = skin?.getInverseBindMatrices();
    // taille, dans la scène, d'une unité du maillage (les positions d'origine sont normalisées)
    let unite = 1;
    if (skin) { const [a, b, c] = ibm.getElement(0, []), w = skin.listJoints()[0].getWorldMatrix(); unite = Math.hypot(...[0, 1, 2].map((k) => w[k] * a + w[4 + k] * b + w[8 + k] * c)); }
    const o = { nom: n.getName(), unite, os: (skin?.listJoints() || []).map((j, i) => [j.getName(), origine(ibm.getElement(i, []))]), P: [], J: [], W: [], T: [], M: [], matieres: [] };
    for (const p of n.getMesh().listPrimitives()) {
      const b = o.P.length / 3, P = p.getAttribute('POSITION'), J = p.getAttribute('JOINTS_0'), W = p.getAttribute('WEIGHTS_0'), I = p.getIndices(), m = o.matieres.push(p.getMaterial()?.getName() || '') - 1;
      for (let i = 0; i < P.getCount(); i++) { o.P.push(...P.getElement(i, [])); o.J.push(...(J?.getElement(i, []) || [])); o.W.push(...(W?.getElement(i, []) || [])); }
      for (let i = 0; i < I.getCount(); i++) o.T.push(b + I.getScalar(i));
      for (let i = 0; i < I.getCount() / 3; i++) o.M.push(m);
    }
    return o;
  });
  writeFileSync(geo, JSON.stringify(sortie));
} else {
  const pieces = JSON.parse(readFileSync(geo)), buf = R.listBuffers()[0];
  const acc = (type, tab) => doc.createAccessor().setType(type).setArray(tab).setBuffer(buf);
  for (const n of noeuds) {
    const mesh = n.getMesh();
    for (const p of mesh.listPrimitives()) p.dispose();
    for (const g of pieces.filter((g) => g.sur === n.getName())) {
      const p = doc.createPrimitive().setMaterial(doc.createMaterial(g.matiere).setRoughnessFactor(g.rugosite).setMetallicFactor(0));
      p.setIndices(acc('SCALAR', new Uint16Array(g.T)));
      p.setAttribute('POSITION', acc('VEC3', new Float32Array(g.P))).setAttribute('NORMAL', acc('VEC3', new Float32Array(g.N)));
      p.setAttribute('COLOR_0', acc('VEC3', new Uint16Array(g.C.map((c) => Math.round(Math.sqrt(Math.min(1, Math.max(0, c))) * 65535)))).setNormalized(true)); // racine : relu au carré dans faune.js
      if (n.getSkin()) p.setAttribute('JOINTS_0', acc('VEC4', new Uint8Array(g.J))).setAttribute('WEIGHTS_0', acc('VEC4', new Float32Array(g.W)));
      if (g.F) { p.setAttribute('_POIL', acc('VEC3', new Float32Array(g.F))); n.setExtras({ unite: g.unite }); }
      mesh.addPrimitive(p);
    }
  }
  await doc.transform(prune({ keepAttributes: true }), quantize({ pattern: /^(NORMAL|WEIGHTS_0|JOINTS_0|COLOR_0)$/, quantizeColor: 8, quantizeNormal: 8 }));
  await io.write(dst, doc); console.log(dst.split('/').pop(), statSync(dst).size >> 10, 'Ko');
}
