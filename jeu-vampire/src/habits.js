// Modélisation procédurale du Comte : cape simulée, agrafes et mèches de cheveux, construites par le code au démarrage.
import * as THREE from 'three';
import { motifRepete } from './relief.js';

const COLS = 17, RANGS = 15, LONG = 1.12, PAS = 1 / 60;

/** Cape de velours doublée de rouge : un filet de points (Verlet) qui pend aux épaules, suit l'élan et bute sur le corps. */
export function creerCape(scene, perso) {
  const racine = perso.o, os = (n) => racine.getObjectByName(n), n = COLS * RANGS;
  const pos = new Float32Array(n * 3), avant = new Float32Array(n * 3), uv = new Float32Array(n * 2), index = [], liens = [];
  // forme au repos : resserrée aux épaules, évasée et plissée en bas
  const repos = (c, r, v) => {
    const u = c / (COLS - 1) * 2 - 1, t = r / (RANGS - 1), pli = Math.cos(c * Math.PI * 0.75);
    return v.set(u * (0.225 + 0.27 * t), 1.5 - Math.abs(u) ** 3 * 0.05 - LONG * t * (1 - 0.06 * u * u), -0.105 + 0.085 * u * u * (1 - t) - 0.09 * t - pli * 0.045 * Math.min(1, t * 3 + 0.12));
  };
  const a = new THREE.Vector3(), b = new THREE.Vector3(), id = (c, r) => r * COLS + c;
  const lier = (i, j, souple) => { repos(i % COLS, i / COLS | 0, a); repos(j % COLS, j / COLS | 0, b); liens.push(i, j, a.distanceTo(b), souple); };
  for (let r = 0; r < RANGS; r++) for (let c = 0; c < COLS; c++) {
    uv.set([c / (COLS - 1), 1 - r / (RANGS - 1)], id(c, r) * 2);
    if (r) lier(id(c, r - 1), id(c, r), 1);
    if (c) lier(id(c - 1, r), id(c, r), 0.8);
    if (r && c) { lier(id(c - 1, r - 1), id(c, r), 0.25); lier(id(c, r - 1), id(c - 1, r), 0.25); index.push(id(c - 1, r - 1), id(c, r - 1), id(c - 1, r), id(c, r - 1), id(c, r), id(c - 1, r)); }
    if (r > 1) lier(id(c, r - 2), id(c, r), 0.35);
    if (c > 1) lier(id(c - 2, r), id(c, r), 0.18);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3).setUsage(THREE.DynamicDrawUsage));
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  g.setIndex(index);
  const mat = (couleur, cote, brillance) => new THREE.MeshPhysicalMaterial({ color: couleur, side: cote, roughness: 0.82, sheen: 1, sheenRoughness: 0.45, sheenColor: brillance, normalMap: motifRepete('velours', 3), normalScale: new THREE.Vector2(0.5, 0.5) });
  const tissu = new THREE.Group();
  for (const m of [mat(0x0b0a10, THREE.FrontSide, 0x2a2c44), mat(0x5c0710, THREE.BackSide, 0xa01524)]) {
    const o = new THREE.Mesh(g, m);
    o.castShadow = o.receiveShadow = true;
    o.frustumCulled = false;
    tissu.add(o);
  }
  tissu.children[1].castShadow = false;
  scene.add(tissu);

  // points d'attache, dans le repère du haut du dos
  racine.updateMatrixWorld(true);
  const dos = os('Spine2'), attaches = [];
  for (let c = 0; c < COLS; c++) attaches.push(dos.worldToLocal(racine.localToWorld(repos(c, 0, new THREE.Vector3()))));
  // agrafes d'or sur les épaules, une torsade et une pierre
  const or = new THREE.MeshStandardMaterial({ color: 0xb08a3c, metalness: 1, roughness: 0.32 }), pierre = new THREE.MeshPhysicalMaterial({ color: 0x7a0210, roughness: 0.08, clearcoat: 1, emissive: 0x300004 });
  for (const c of [0, COLS - 1]) {
    const agrafe = new THREE.Group();
    agrafe.add(new THREE.Mesh(new THREE.TorusKnotGeometry(0.017, 0.0042, 64, 6, 2, 5), or), new THREE.Mesh(new THREE.SphereGeometry(0.0095, 12, 8).scale(1, 1, 0.6), pierre));
    repos(c, 0, agrafe.position); agrafe.position.z += 0.012; agrafe.position.y += 0.004;
    agrafe.rotation.y = c ? 0.5 : -0.5;
    perso.accrocher(agrafe, 'Spine2');
  }

  // obstacles : dos, cuisses, mollets (capsules)
  const CAPSULES = [['Hips', 'Spine2', 0.155, 0.075], ['Hips', 'Spine2', 0.155, -0.075], ['LeftUpLeg', 'LeftLeg', 0.125, 0], ['RightUpLeg', 'RightLeg', 0.125, 0], ['LeftLeg', 'LeftFoot', 0.085, 0], ['RightLeg', 'RightFoot', 0.085, 0]]
    .map(([d, f, r, dx]) => ({ d: os(d), f: os(f), r, dx, p: new THREE.Vector3(), q: new THREE.Vector3() }));
  const droite = new THREE.Vector3(), avantV = new THREE.Vector3(), centre = new THREE.Vector3(NaN);
  let temps = 0, reste = 0, taille = 1;
  const reposer = () => { taille = racine.getWorldScale(b).x; for (let r = 0; r < RANGS; r++) for (let c = 0; c < COLS; c++) { racine.localToWorld(repos(c, r, a)); a.toArray(pos, id(c, r) * 3); a.toArray(avant, id(c, r) * 3); } };

  function pas(sol, vent) {
    temps += PAS;
    for (let i = COLS; i < n; i++) {
      const k = i * 3, t = (i / COLS | 0) / RANGS, c = i % COLS;
      const souffle = Math.sin(temps * 1.7 + c * 0.45 + t * 2.2) * 0.6 + Math.sin(temps * 3.9 + c * 0.9 - t * 4) * 0.4;
      const ax = vent.x * souffle * t, az = vent.z * souffle * t;
      for (let e = 0; e < 3; e++) {
        const v = (pos[k + e] - avant[k + e]) * 0.982;
        avant[k + e] = pos[k + e];
        pos[k + e] += v + (e === 1 ? -9.8 : e ? az : ax) * PAS * PAS;
      }
    }
    for (let tour = 0; tour < 7; tour++) {
      for (let l = 0; l < liens.length; l += 4) {
        const i = liens[l] * 3, j = liens[l + 1] * 3, dx = pos[j] - pos[i], dy = pos[j + 1] - pos[i + 1], dz = pos[j + 2] - pos[i + 2];
        const d = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1e-6, wi = i < COLS * 3 ? 0 : 1, wj = j < COLS * 3 ? 0 : 1;
        if (!wi && !wj) continue;
        const f = (d - liens[l + 2] * taille) / d * liens[l + 3] / (wi + wj);
        pos[i] += dx * f * wi; pos[i + 1] += dy * f * wi; pos[i + 2] += dz * f * wi;
        pos[j] -= dx * f * wj; pos[j + 1] -= dy * f * wj; pos[j + 2] -= dz * f * wj;
      }
      if (tour % 2) continue;
      for (const o of CAPSULES) {
        const ex = o.q.x - o.p.x, ey = o.q.y - o.p.y, ez = o.q.z - o.p.z, l2 = ex * ex + ey * ey + ez * ez, ray = o.r * taille;
        for (let i = COLS * 3; i < n * 3; i += 3) {
          const t = Math.min(1, Math.max(0, ((pos[i] - o.p.x) * ex + (pos[i + 1] - o.p.y) * ey + (pos[i + 2] - o.p.z) * ez) / l2));
          const dx = pos[i] - o.p.x - ex * t, dy = pos[i + 1] - o.p.y - ey * t, dz = pos[i + 2] - o.p.z - ez * t, d = Math.sqrt(dx * dx + dy * dy + dz * dz);
          if (d >= ray) continue;
          // toujours repoussée vers l'arrière : la cape ne traverse jamais le corps
          const devant = dx * avantV.x + dz * avantV.z > 0, f = (ray - d) / (d || 1);
          if (devant) { pos[i] -= avantV.x * ray * 0.5; pos[i + 2] -= avantV.z * ray * 0.5; } else { pos[i] += dx * f; pos[i + 1] += dy * f; pos[i + 2] += dz * f; }
        }
      }
      for (let i = COLS * 3; i < n * 3; i += 3) if (pos[i + 1] < sol + 0.03) { pos[i + 1] = sol + 0.03; avant[i] += (pos[i] - avant[i]) * 0.3; avant[i + 2] += (pos[i + 2] - avant[i + 2]) * 0.3; }
    }
  }
  const ventV = new THREE.Vector3();
  return {
    tissu,
    /** après la pose du personnage ; vent : 0 dedans, 1 dehors */
    maj(dt, sol, vent = 0) {
      tissu.visible = racine.visible;
      if (!racine.visible) { centre.x = NaN; return; }
      racine.updateMatrixWorld(true);
      racine.getWorldPosition(a);
      if (!(a.distanceToSquared(centre) < 4)) reposer(); // apparition ou téléportation
      centre.copy(a);
      droite.setFromMatrixColumn(racine.matrixWorld, 0).normalize();
      avantV.setFromMatrixColumn(racine.matrixWorld, 2).normalize();
      for (const o of CAPSULES) { o.d.getWorldPosition(o.p).addScaledVector(droite, o.dx); o.f.getWorldPosition(o.q).addScaledVector(droite, o.dx); }
      ventV.set(1.4 + vent * 2.6, 0, 0.9 + vent * 2);
      reste = Math.min(reste + dt, PAS * 4);
      const tours = Math.floor(reste / PAS), debut = pos.slice(0, COLS * 3);
      for (let s = 1; s <= tours; s++) { // les attaches avancent progressivement entre deux images
        for (let c = 0; c < COLS; c++) { dos.localToWorld(b.copy(attaches[c])); for (let e = 0; e < 3; e++) pos[c * 3 + e] = debut[c * 3 + e] + (b.getComponent(e) - debut[c * 3 + e]) * s / tours; }
        pas(sol, ventV); reste -= PAS;
      }
      for (let c = 0; c < COLS; c++) dos.localToWorld(b.copy(attaches[c])).toArray(pos, c * 3);
      g.attributes.position.needsUpdate = true;
      g.computeVertexNormals();
    },
  };
}

/** Mèches libres : des rubans effilés poussent sur la chevelure et flottent. graine : même coiffure à chaque partie. */
export function creerMeches(perso, nombre = 220) {
  let graine = 1897;
  const alea = (a = 0, b = 1) => a + (graine = (graine * 16807) % 2147483647) / 2147483647 * (b - a);
  const racine = perso.o, cheveux = [];
  racine.updateMatrixWorld(true);
  racine.traverse((o) => { if (o.isSkinnedMesh && o.material.name === 'Hair') cheveux.push(o); });
  const tete = racine.worldToLocal(racine.getObjectByName('Head').getWorldPosition(new THREE.Vector3()));
  const vent = { value: new THREE.Vector3() }, P = new THREE.Vector3(), groupes = { Head: [[], [], [], null, []], Spine2: [[], [], [], null, []] };
  const total = cheveux.reduce((s, m) => s + m.geometry.attributes.position.count, 0);
  for (let i = 0, essais = 0; i < nombre && essais < 6000 && total; essais++) {
    const m = cheveux[Math.floor(alea(0, cheveux.length))], v = Math.floor(alea(0, m.geometry.attributes.position.count));
    racine.worldToLocal(m.localToWorld(m.getVertexPosition(v, P)));
    const dy = P.y - tete.y, dehors = new THREE.Vector3(P.x - tete.x, 0, P.z - tete.z + 0.02), rayon = dehors.length();
    dehors.normalize();
    // sur les côtés et derrière, jamais devant le visage
    if (rayon < 0.07 || dy > 0.17 || dy < -0.3 || (dehors.z > 0.55 && dy > -0.12)) continue;
    const g = groupes[dy > -0.1 ? 'Head' : 'Spine2'], base = g[0].length / 3, l = alea(0.14, 0.36), large = alea(0.001, 0.0032), courbe = alea(-1, 1), onde = alea(0, 6.3), N = 7;
    const cote = new THREE.Vector3(-dehors.z, 0, dehors.x), pt = P.clone().addScaledVector(dehors, 0.002);
    for (let k = 0; k <= N; k++) {
      const t = k / N, w = large * Math.sin(Math.PI * Math.min(1, 0.25 + t * 0.75)) * (1 - t * 0.6);
      const x = pt.clone().addScaledVector(dehors, 0.008 * Math.sin(t * 2.4) + 0.012 * t * t * courbe).addScaledVector(cote, 0.02 * courbe * t * t + 0.006 * Math.sin(t * 5 + onde) * t);
      x.y -= l * t;
      for (const s of [-1, 1]) { g[0].push(...x.clone().addScaledVector(cote, w * s)); g[1].push(...dehors.clone().addScaledVector(cote, s * 0.6).normalize()); g[2].push(t); g[4].push(...P); }
      if (k) { const q = base + k * 2; (g[3] ||= []).push(q - 2, q - 1, q, q - 1, q + 1, q); }
    }
    i++;
  }
  const mat = new THREE.MeshPhysicalMaterial({ color: 0x0b0a0d, roughness: 0.72, specularIntensity: 0.35, side: THREE.DoubleSide });
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.vent = vent;
    sh.vertexShader = 'attribute float bout; attribute vec3 pied; uniform vec3 vent;\n' + sh.vertexShader.replace('#include <project_vertex>', `vec4 mvPosition = modelMatrix * vec4(transformed, 1.);
      vec3 pied3 = (modelMatrix * vec4(pied, 1.)).xyz, brin = mvPosition.xyz - pied3; // la tête penche, la mèche pend toujours droit
      mvPosition.xyz = pied3 + vec3(brin.xz * mix(1., .3, bout), -length(brin)).xzy;
      mvPosition.xyz += vent * bout * bout; mvPosition = viewMatrix * mvPosition; gl_Position = projectionMatrix * mvPosition;`);
  };
  for (const [nom, [p, no, t, ix, pied]] of Object.entries(groupes)) {
    if (!ix) continue;
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(no, 3)); g.setAttribute('bout', new THREE.Float32BufferAttribute(t, 1)); g.setAttribute('pied', new THREE.Float32BufferAttribute(pied, 3)); g.setIndex(ix);
    const o = new THREE.Mesh(g, mat);
    o.frustumCulled = false;
    perso.accrocher(o, nom);
  }
  const ici = new THREE.Vector3(), la = new THREE.Vector3(NaN), but = new THREE.Vector3(), elan = new THREE.Vector3();
  let t = 0;
  return { maj(dt, dehors = 0) {
    t += dt;
    racine.getWorldPosition(ici);
    but.subVectors(la, ici).divideScalar(Math.max(dt, 1e-3) * 60); // la mèche traîne derrière la tête
    if (!(but.length() < 0.5)) but.set(0, 0, 0);
    la.copy(ici);
    but.y = but.length() * 0.25;
    but.x += Math.sin(t * 1.9) * (0.004 + dehors * 0.018); but.z += Math.sin(t * 1.3 + 1) * (0.004 + dehors * 0.012);
    but.clampLength(0, 0.13);
    vent.value.addScaledVector(elan.addScaledVector(but.sub(vent.value), dt * 60).multiplyScalar(Math.exp(-dt * 7)), dt); // ressort amorti
  } };
}
