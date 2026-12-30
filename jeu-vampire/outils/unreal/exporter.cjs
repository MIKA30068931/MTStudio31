// node outils/unreal/exporter.cjs <dossier_banc> : écrit unreal/export/chateau_complet.glb
// Sort la scène telle que le jeu la construit (château, toits, tours, cathédrale, décors).
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 160, height: 90 } });
  await p.goto('file://' + path.resolve(process.argv[2], 'index.html'));
  await p.waitForFunction(() => window.__jeu, null, { timeout: 90000 });
  const r = await p.evaluate(async () => {
    const { THREE, scene } = window.__jeu;
    const enfants = scene.children;
    const chateau = enfants.find((o) => o.name === 'Scene' && o.getObjectByName('murs_0c'));
    const toits = enfants.filter((o) => o.name.startsWith('toiture_'));
    const cathedrale = enfants.find((o) => o.getObjectByName?.('cathedrale') && o !== chateau);
    const decors = enfants.filter((o) => { let n = 0; o.traverse((c) => { n += c.isMesh ? 1 : 0; }); return o.type === 'Group' && o.visible && n > 100 && o !== chateau && !o.getObjectByProperty('isSkinnedMesh', true); });
    const racine = new THREE.Group();
    racine.name = 'Glencairn';
    // Une seule pièce par matière, positions déjà dans le repère du monde : Unreal les pose toutes à l'origine.
    const lots = new Map();
    let gardes = 0, ignores = 0;
    for (const src of [chateau, ...toits, cathedrale, ...decors]) {
      if (!src) continue;
      src.updateWorldMatrix(true, true);
      src.traverse((o) => {
        if (!o.isMesh || o.isSkinnedMesh || o.isInstancedMesh) return;
        const m = [].concat(o.material);
        const cone = !o.visible && m[0].name === 'tartan_bleu'; // les anciens cônes des tours
        if (cone || m.length > 1 || m[0].isShaderMaterial || m[0].isMeshBasicMaterial) { ignores++; return; }
        let g = o.geometry.clone();
        if (g.index) g = g.toNonIndexed();
        for (const nom of Object.keys(g.attributes)) if (!['position', 'normal', 'uv', 'color'].includes(nom)) g.deleteAttribute(nom);
        for (const nom of Object.keys(g.attributes)) { // tableaux ordinaires, pour pouvoir fusionner
          const at = g.attributes[nom], t = new Float32Array(at.count * at.itemSize);
          for (let i = 0; i < at.count; i++) for (let k = 0; k < at.itemSize; k++) t[i * at.itemSize + k] = at.getComponent(i, k);
          g.setAttribute(nom, new THREE.BufferAttribute(t, at.itemSize));
        }
        g.morphAttributes = {};
        g.applyMatrix4(o.matrixWorld);
        if (o.matrixWorld.determinant() < 0) { // objet en miroir : on remet les faces à l'endroit
          for (const at of Object.values(g.attributes)) for (let i = 0; i < at.count; i += 3) for (let k = 0; k < at.itemSize; k++) { const x = at.getComponent(i + 1, k); at.setComponent(i + 1, k, at.getComponent(i + 2, k)); at.setComponent(i + 2, k, x); }
        }
        if (m[0].flatShading || !g.attributes.normal) g.computeVertexNormals();
        const cle = m[0].uuid + Object.keys(g.attributes).sort().join() + (g.attributes.color?.itemSize || '');
        if (!lots.has(cle)) lots.set(cle, { mat: m[0], geos: [] });
        lots.get(cle).geos.push(g);
        gardes++;
      });
    }
    let n = 0;
    for (const { mat, geos } of lots.values()) {
      const g = geos.length > 1 ? window.__fusion(geos) : geos[0];
      const nom = `M${String(n++).padStart(2, '0')}_${(mat.name || 'matiere').replace(/[^\w-]/g, '_')}`;
      mat.name = nom;
      const piece = new THREE.Mesh(g, mat);
      piece.name = nom;
      racine.add(piece);
    }
    const glb = await new window.__GLTFExporter().parseAsync(racine, { binary: true, onlyVisible: false, maxTextureSize: 1024 });
    const url = await new Promise((ok) => { const f = new FileReader(); f.onload = () => ok(f.result); f.readAsDataURL(new Blob([glb])); });
    return { gardes, ignores, lots: racine.children.length, decors: decors.length, cathedrale: !!cathedrale, b64: url.slice(url.indexOf(',') + 1) };
  });
  fs.mkdirSync('unreal/export', { recursive: true });
  fs.writeFileSync('unreal/export/chateau_complet.glb', Buffer.from(r.b64, 'base64'));
  delete r.b64;
  console.log(r, (fs.statSync('unreal/export/chateau_complet.glb').size / 1e6).toFixed(1) + ' Mo');
  await b.close();
})();
