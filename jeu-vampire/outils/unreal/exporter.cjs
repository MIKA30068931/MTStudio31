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
    let gardes = 0, ignores = 0;
    for (const [nom, src] of [['Chateau', chateau], ...toits.map((t) => [t.name, t]), ['Cathedrale', cathedrale], ...decors.map((d, i) => ['Decors' + i, d])]) {
      if (!src) continue;
      src.updateWorldMatrix(true, true);
      const groupe = new THREE.Group();
      groupe.name = nom;
      src.traverse((o) => {
        if (!o.isMesh || o.isSkinnedMesh || o.isInstancedMesh) return;
        const m = [].concat(o.material);
        const cone = o.userData.remplace || (!o.visible && m[0].name === 'tartan_bleu'); // les anciens cônes des tours
        if (cone || m.some((x) => x.isShaderMaterial || x.isMeshBasicMaterial)) { ignores++; return; }
        let g = o.geometry.clone();
        if (m[0].flatShading) { if (g.index) g = g.toNonIndexed(); g.computeVertexNormals(); }
        for (const a of Object.keys(g.attributes)) if (!['position', 'normal', 'uv', 'color'].includes(a)) g.deleteAttribute(a);
        const copie = new THREE.Mesh(g, o.material);
        copie.name = (o.name || o.parent.name || nom).replace(/[^\w-]/g, '_') + '_' + gardes++;
        o.matrixWorld.decompose(copie.position, copie.quaternion, copie.scale);
        groupe.add(copie);
      });
      racine.add(groupe);
    }
    const glb = await new window.__GLTFExporter().parseAsync(racine, { binary: true, onlyVisible: false, maxTextureSize: 1024 });
    const url = await new Promise((ok) => { const f = new FileReader(); f.onload = () => ok(f.result); f.readAsDataURL(new Blob([glb])); });
    return { gardes, ignores, decors: decors.length, cathedrale: !!cathedrale, b64: url.slice(url.indexOf(',') + 1) };
  });
  fs.mkdirSync('unreal/export', { recursive: true });
  fs.writeFileSync('unreal/export/chateau_complet.glb', Buffer.from(r.b64, 'base64'));
  delete r.b64;
  console.log(r, (fs.statSync('unreal/export/chateau_complet.glb').size / 1e6).toFixed(1) + ' Mo');
  await b.close();
})();
