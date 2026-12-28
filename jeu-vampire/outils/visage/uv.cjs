// donne à la tête la moitié gauche d'un atlas 2048 ; le reste du corps, caché par les habits, tient à droite
const rq = require('module').createRequire('/home/user/MTStudio31/jeu-vampire/package.json'); const { NodeIO } = rq('@gltf-transform/core'), { ALL_EXTENSIONS } = rq('@gltf-transform/extensions');
(async () => { const io = new NodeIO().registerExtensions(ALL_EXTENSIONS), doc = await io.read('comte_forme.glb'); const R = doc.getRoot();
for (const m of R.listMaterials()) console.log(m.getName(), m.getBaseColorFactor().map((v) => +v.toFixed(2)).join(), m.getBaseColorTexture()?.getMimeType(), m.getBaseColorTexture()?.getImage().length);
for (const mesh of R.listMeshes()) for (const q of mesh.listPrimitives()) { const nom = q.getMaterial().getName();
  if (nom === 'Eyebrows' || nom === 'Eyelashes') { q.dispose(); continue; }
  if (nom !== 'Skin') continue;
  const uv = q.getAttribute('TEXCOORD_0'), n = uv.getCount(), ix = q.getIndices().getArray(), pere = Uint32Array.from({ length: n }, (_, i) => i), tr = (i) => { while (pere[i] !== i) i = pere[i] = pere[pere[i]]; return i; };
  for (let i = 0; i < ix.length; i += 3) { pere[tr(ix[i + 1])] = tr(ix[i]); pere[tr(ix[i + 2])] = tr(ix[i]); }
  let best = 9, tete; const e = []; for (let i = 0; i < n; i++) { uv.getElement(i, e); const d = Math.hypot(e[0] - .84, e[1] - .53); if (d < best) { best = d; tete = tr(i); } }
  const a = new Float32Array(n * 2), b = [9, 9, -9, -9]; let c = 0; for (let i = 0; i < n; i++) { uv.getElement(i, e); if (tr(i) === tete) { c++; b[0] = Math.min(b[0], e[0]); b[1] = Math.min(b[1], e[1]); b[2] = Math.max(b[2], e[0]); b[3] = Math.max(b[3], e[1]); a[i * 2] = (e[0] - .63) * 2940 / 2048; a[i * 2 + 1] = (e[1] - .175) * 2940 / 2048; } else { a[i * 2] = (1100 + e[0] * 940) / 2048; a[i * 2 + 1] = e[1] * 940 / 2048; } }
  uv.setNormalized(false).setArray(a); console.log('tete', c, 'sur', n, b); }
await io.write('comte_uv.glb', doc); })();
