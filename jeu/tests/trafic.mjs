// Simule 10 minutes de circulation : personne ne reste bloqué, peu de contacts.
import assert from 'node:assert';
import { creerTrafic, etatFeu } from '../trafic.js';
const rues = [-155, -93, -31, 31, 93, 155];
const t = creerTrafic(rues);
const v = Array.from({ length: 30 }, (_, i) => {
  const o = { cap: 0, rayon: 0.35, roues: [], braquage: 0, modele: { position: { x: 0, y: 0, z: 0 }, rotation: {} } };
  t.engager(o, i);
  return o;
});
for (let k = 0; k < 600; k++) for (const axe of [0, 1]) {
  assert(!(etatFeu(axe, k) === 'vert' && etatFeu(1 - axe, k) !== 'rouge'), 'deux axes ouverts en même temps');
}
const dt = 1 / 30, dist = v.map(() => 0), arret = v.map(() => 0);
let pire = 0, contacts = 0;
for (let k = 0; k < 18000; k++) {
  v.forEach((o, i) => {
    t.avancer(o, dt, k * dt, v);
    dist[i] += o.ia.v * dt;
    arret[i] = o.ia.v < 0.2 ? arret[i] + dt : 0;
    pire = Math.max(pire, arret[i]);
    assert(Math.abs(o.modele.position.x) < 163 && Math.abs(o.modele.position.z) < 163, 'sortie de route');
  });
  if (k > 900 && k % 30 === 0) for (let a = 0; a < 30; a++) for (let b = 0; b < a; b++) {
    const p = v[a].modele.position, q = v[b].modele.position;
    if (Math.hypot(p.x - q.x, p.z - q.z) < 1.8) contacts++;
  }
}
console.log(`distance min ${Math.min(...dist) | 0} m, arrêt le plus long ${pire.toFixed(0)} s, chevauchements ${contacts} / ${570 * 435} paires`);
assert(Math.min(...dist) > 1200 && pire < 60);
console.log('TRAFIC OK');
