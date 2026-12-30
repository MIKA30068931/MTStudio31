// Passe les images opaques des modèles exportés en JPEG (les images à transparence restent en PNG).
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import sharp from 'sharp';
import { readdirSync, statSync } from 'node:fs';

const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const fichiers = readdirSync('unreal/export', { recursive: true }).filter((n) => n.endsWith('.glb') && !n.startsWith('foret'));
let avant = 0, apres = 0;
for (const f of fichiers) {
  const chemin = `unreal/export/${f}`, doc = await io.read(chemin);
  avant += statSync(chemin).size;
  for (const t of doc.getRoot().listTextures()) {
    const image = sharp(t.getImage());
    if (!(await image.stats()).isOpaque) continue;
    const jpg = await image.jpeg({ quality: 92, chromaSubsampling: '4:4:4' }).toBuffer();
    if (jpg.length < t.getImage().byteLength) t.setImage(jpg).setMimeType('image/jpeg');
  }
  // Unreal n'a qu'un jeu de couleurs par maillage : les parties qui n'en ont pas deviendraient rouges.
  for (const maille of doc.getRoot().listMeshes()) {
    const parts = maille.listPrimitives();
    if (!parts.some((p) => p.getAttribute('COLOR_0'))) continue;
    for (const p of parts.filter((q) => !q.getAttribute('COLOR_0'))) {
      const blanc = new Float32Array(p.getAttribute('POSITION').getCount() * 3).fill(1);
      p.setAttribute('COLOR_0', doc.createAccessor().setType('VEC3').setArray(blanc).setBuffer(doc.getRoot().listBuffers()[0]));
    }
  }
  await io.write(chemin, doc);
  apres += statSync(chemin).size;
}
console.log(fichiers.length, 'fichiers :', (avant / 1e6).toFixed(0), '→', (apres / 1e6).toFixed(0), 'Mo');
