// node outils/unreal/foret.cjs <dossier_banc> : écrit unreal/export/foret_complete.glb et foret.json
// Sort la forêt et les lieux (village, camp, pont) tels que le jeu les construit.
// Un seul modèle par sorte d'arbre ou de rocher : foret.json dit où Unreal doit les répéter.
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 160, height: 90 } });
  await p.goto('file://' + path.resolve(process.argv[2], 'index.html'));
  await p.waitForFunction(() => window.__jeu, null, { timeout: 90000 });
  const r = await p.evaluate(async () => {
    const { THREE, scene, lieux, faune, solY } = window.__jeu;
    const foret = scene.children.find((o) => o.children.filter((c) => c.isInstancedMesh).length > 50 && o.children.some((c) => c.material?.isShaderMaterial));
    const racine = new THREE.Group();
    racine.name = 'Foret';
    const matieres = new Map();
    const standard = (m, nom) => { // Unreal ne reçoit que des matières « standard »
      if (matieres.has(m)) return matieres.get(m);
      const lum = m.isMeshBasicMaterial;
      const s = new THREE.MeshStandardMaterial({ name: nom, color: lum ? 0x000000 : m.color, map: m.map || null, normalMap: m.normalMap || null,
        emissive: lum ? m.color : 0x000000, roughness: m.roughness ?? 1, metalness: 0, vertexColors: m.vertexColors, side: m.side, alphaTest: m.alphaTest });
      if (m.normalScale) s.normalScale.copy(m.normalScale);
      matieres.set(m, s);
      return s;
    };
    const nette = (o, matrice) => { // tableaux ordinaires, sans attributs inutiles
      let g = o.geometry.clone();
      if (o.material.flatShading && g.index) g = g.toNonIndexed();
      for (const n of Object.keys(g.attributes)) {
        if (!['position', 'normal', 'uv', 'color'].includes(n)) { g.deleteAttribute(n); continue; }
        const at = g.attributes[n], t = new Float32Array(at.count * at.itemSize);
        for (let i = 0; i < at.count; i++) for (let k = 0; k < at.itemSize; k++) t[i * at.itemSize + k] = at.getComponent(i, k);
        g.setAttribute(n, new THREE.BufferAttribute(t, at.itemSize));
      }
      g.morphAttributes = {};
      if (matrice) g.applyMatrix4(matrice);
      if (o.material.flatShading || !g.attributes.normal) g.computeVertexNormals();
      return g;
    };
    const ajouter = (nom, g, m) => { const piece = new THREE.Mesh(g, standard(m, nom)); piece.name = nom; racine.add(piece); };
    const n2 = (i) => String(i).padStart(2, '0');

    // le terrain, puis une sorte par couple (forme, matière) répété
    foret.updateWorldMatrix(true, true);
    const terrain = foret.children.find((o) => o.isMesh && !o.isInstancedMesh && !o.material.isShaderMaterial);
    ajouter('T_terrain', nette(terrain, terrain.matrixWorld), terrain.material);
    const sortes = new Map(), pos = new THREE.Vector3(), q = new THREE.Quaternion(), e = new THREE.Vector3(), m4 = new THREE.Matrix4();
    for (const o of foret.children.filter((c) => c.isInstancedMesh)) {
      const cle = o.geometry.uuid + o.material.uuid;
      if (!sortes.has(cle)) {
        o.geometry.computeBoundingBox();
        const bb = o.geometry.boundingBox, nom = 'F' + n2(sortes.size);
        sortes.set(cle, { nom, lambert: o.material.isMeshLambertMaterial, decoupe: o.material.alphaTest > 0, haut: +(bb.max.y - bb.min.y).toFixed(2), places: [] });
        ajouter(nom, nette(o, null), o.material);
      }
      for (let i = 0; i < o.count; i++) {
        o.getMatrixAt(i, m4);
        m4.premultiply(o.matrixWorld).decompose(pos, q, e);
        sortes.get(cle).places.push([...pos.toArray(), q.x, q.y, q.z, q.w, ...e.toArray()].map((v) => +v.toFixed(4)));
      }
    }

    // village, camp et pont : déjà fondus par matière
    const lumieres = [], nomsLieux = ['village', 'camp', 'pont'];
    lieux.sites.forEach((s, k) => {
      s.groupe.updateWorldMatrix(true, true);
      let i = 0;
      for (const o of s.groupe.children) {
        if (!o.isMesh || o.material.isShaderMaterial) continue;
        ajouter(`L_${nomsLieux[k]}_${n2(i++)}_${o.material.name}`, nette(o, o.matrixWorld), o.material);
      }
      lumieres.push(...s.torches);
    });

    const animaux = faune.liste.map((a) => {
      a.perso.o.position.set(0, 0, 0);
      a.perso.o.updateMatrixWorld(true);
      let bas = 1e9, haut = -1e9;
      a.perso.o.traverse((c) => { if (c.isBone) { c.getWorldPosition(pos); bas = Math.min(bas, pos.y); haut = Math.max(haut, pos.y); } });
      return { type: a.type, x: +a.x.toFixed(2), y: +solY(a.x, a.z).toFixed(2), z: +a.z.toFixed(2), cap: +a.cap.toFixed(3), os: +(haut - bas).toFixed(3) };
    });

    const glb = await new window.__GLTFExporter().parseAsync(racine, { binary: true, onlyVisible: false, maxTextureSize: 1024 });
    const url = await new Promise((ok) => { const f = new FileReader(); f.onload = () => ok(f.result); f.readAsDataURL(new Blob([glb])); });
    return { b64: url.slice(url.indexOf(',') + 1), plan: { sortes: [...sortes.values()], lumieres: lumieres.map((l) => l.map((v) => +v.toFixed(2))), animaux, loch: { x: -74, y: 0.4, z: -42, l: 44.2, p: 36.4 } }, pieces: racine.children.length };
  });
  fs.writeFileSync('unreal/export/foret_complete.glb', Buffer.from(r.b64, 'base64'));
  fs.writeFileSync('unreal/export/foret.json', JSON.stringify(r.plan));
  console.log('pièces', r.pieces, (fs.statSync('unreal/export/foret_complete.glb').size / 1e6).toFixed(1) + ' Mo', 'lumières', r.plan.lumieres.length, 'animaux', r.plan.animaux.length);
  console.log(r.plan.sortes.map((s) => `${s.nom} x${s.places.length} h=${s.haut}${s.lambert ? ' lambert' : ''}${s.decoupe ? ' découpé' : ''}`).join('\n'));
  await b.close();
})();
