import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, prune, weld, simplify, simplifyPrimitive, joinPrimitives, textureCompress, quantize, join, flatten, resample } from '@gltf-transform/functions';
import { MeshoptSimplifier } from 'meshoptimizer';
import sharp from 'sharp';
import { statSync } from 'node:fs';
const [src, dst, tris, taille, perso] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read(src);
await MeshoptSimplifier.ready;
let n = 0;
for (const m of doc.getRoot().listMeshes()) for (const p of m.listPrimitives()) n += (p.getIndices()?.getCount() ?? p.getAttribute('POSITION').getCount()) / 3;
const t = [dedup(), prune()];
if (!perso) t.push(flatten(), join());
t.push(weld());
// dames, nobles, Corvin : le visage garde toute sa finesse, seules les étoffes et la barbe sont allégées
const HABILLES = ['dame', 'noble', 'corvin'], VISAGE = ['Skin', 'Skin details', 'Eyes', 'Eyebrows', 'Hair'];
const INVISIBLES = ['Eyelashes', 'Heel soles', 'Shirt backing'], PETITS = /^(Pearls|Heels|Silver|Earring pearls|Epaulettes|Overcoat buttons|Oxford|Buckle|Silver cross|Gloves|Boot)/;
if (HABILLES.includes(perso)) t.push((d) => {
  const lots = d.getRoot().listMeshes().flatMap((m) => m.listPrimitives()).map((p) => [p, p.getIndices().getCount() / 3, VISAGE.includes(p.getMaterial()?.getName())]);
  const fixe = lots.reduce((q, [, c, v]) => q + (v ? c : 0), 0), libre = lots.reduce((q, [, c, v]) => q + (v ? 0 : c), 0);
  for (const [p, c, v] of lots) if (!v && c > 300) simplifyPrimitive(p, { simplifier: MeshoptSimplifier, ratio: Math.min(1, (+tris - fixe) / libre), error: 0.006 });
  // la jupe suit le bassin d'un bloc : sinon chaque jambe déchire l'ourlet
  for (const node of d.getRoot().listNodes()) {
    const os = node.getSkin()?.listJoints(), hanches = os?.findIndex((j) => j.getName() === 'Hips');
    if (!os) continue;
    for (const p of node.getMesh().listPrimitives()) if (/skirt/.test(p.getMaterial()?.getName() || '')) {
      const j = p.getAttribute('JOINTS_0'), w = p.getAttribute('WEIGHTS_0');
      for (let i = 0; i < j.getCount(); i++) { j.setElement(i, [hanches, 0, 0, 0]); w.setElement(i, [1, 0, 0, 0]); }
    }
  }
  // un seul lot par matière, et les petites pièces unies fondues ensemble avec leur couleur portée par les sommets
  const noeuds = d.getRoot().listNodes().filter((q) => q.getMesh()), tampon = d.getRoot().listBuffers()[0], groupes = new Map();
  const petits = d.createMaterial('Petites pièces').setRoughnessFactor(0.45).setMetallicFactor(0.1);
  for (const node of noeuds) for (const p of node.getMesh().listPrimitives()) {
    let m = p.getMaterial(); const nom = m.getName(), petit = PETITS.test(nom);
    if (INVISIBLES.includes(nom)) { node.getMesh().removePrimitive(p); continue; }
    if (petit) {
      const k = m.getBaseColorTexture() ? [0.06, 0.05, 0.05] : m.getBaseColorFactor().slice(0, 3), n = p.getAttribute('POSITION').getCount(), c = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) c.set(k, i * 3);
      p.setAttribute('COLOR_0', d.createAccessor().setType('VEC3').setArray(c).setBuffer(tampon)).setAttribute('TEXCOORD_0', null).setMaterial(petits); m = petits;
    }
    if (!groupes.has(m)) groupes.set(m, []);
    groupes.get(m).push([node, p]);
  }
  for (const lot of groupes.values()) if (lot.length > 1) {
    const uni = joinPrimitives(lot.map(([, p]) => p));
    for (const [node, p] of lot) node.getMesh().removePrimitive(p);
    lot[0][0].getMesh().addPrimitive(uni);
  }
  for (const node of noeuds) if (!node.getMesh().listPrimitives().length) node.dispose();
});
else if (n > +tris) t.push(simplify({ simplifier: MeshoptSimplifier, ratio: +tris / n, error: perso ? 0.004 : 0.02 }));
if (perso) t.push(resample());
if (perso === 'comte') for (const m of doc.getRoot().listMaterials()) {
  const tex = m.getBaseColorTexture();
  if (!tex) continue;
  if (m.getName() === 'Skin') { // teint livide
    tex.setImage(await sharp(tex.getImage()).modulate({ saturation: 0.42, brightness: 1.08 }).png().toBuffer()).setMimeType('image/png');
  } else if (m.getName() === 'Eyes') { // iris rouge sang
    const { data, info } = await sharp(tex.getImage()).raw().toBuffer({ resolveWithObject: true });
    for (let i = 0; i < data.length; i += info.channels) {
      const [r, g, b] = [data[i], data[i + 1], data[i + 2]], fort = Math.max(g, b);
      if (fort - r > 14) { data[i] = Math.min(255, fort * 1.35); data[i + 1] = r * 0.12; data[i + 2] = r * 0.14; }
    }
    tex.setImage(await sharp(data, { raw: info }).png().toBuffer()).setMimeType('image/png');
  }
}
t.push(textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [+taille, +taille], quality: 78 }), quantize(), prune());
await doc.transform(...t);
await io.write(dst, doc);
console.log(dst.split('/').pop(), Math.round(n), '->', (statSync(dst).size / 1024 | 0) + ' Ko');
