// Prépare les modèles du jeu pour Unreal : positions non quantifiées et textures PNG (Unreal ne lit ni l'un ni l'autre bien).
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dequantize, textureCompress } from '@gltf-transform/functions';
import sharp from 'sharp';
import { readdirSync, mkdirSync, statSync, copyFileSync } from 'node:fs';

const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
for (const dossier of ['objets', 'persos', 'foret']) {
  mkdirSync(`unreal/export/${dossier}`, { recursive: true });
  for (const f of readdirSync(`assets/${dossier}`).filter((n) => n.endsWith('.glb'))) {
    const doc = await io.read(`assets/${dossier}/${f}`);
    await doc.transform(dequantize(), textureCompress({ encoder: sharp, targetFormat: 'png' }));
    for (const e of doc.getRoot().listExtensionsUsed()) if (['KHR_mesh_quantization', 'EXT_texture_webp'].includes(e.extensionName)) e.dispose();
    await io.write(`unreal/export/${dossier}/${f}`, doc);
    console.log(dossier, f, (statSync(`unreal/export/${dossier}/${f}`).size / 1e6).toFixed(1), 'Mo');
  }
}
copyFileSync('assets/niveau.json', 'unreal/export/niveau.json');
