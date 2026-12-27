import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, prune, weld, simplify, textureCompress, quantize, join, flatten, resample } from '@gltf-transform/functions';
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
if (n > +tris) t.push(simplify({ simplifier: MeshoptSimplifier, ratio: +tris / n, error: perso ? 0.004 : 0.02 }));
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
