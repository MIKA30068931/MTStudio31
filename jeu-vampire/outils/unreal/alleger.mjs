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
  await io.write(chemin, doc);
  apres += statSync(chemin).size;
}
console.log(fichiers.length, 'fichiers :', (avant / 1e6).toFixed(0), '→', (apres / 1e6).toFixed(0), 'Mo');
