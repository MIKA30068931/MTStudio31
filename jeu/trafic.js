// Circulation automatique : voies à droite, carrefours, feux et freinage.
const VOIE = 2.8, CYCLE = 24;
const DIRS = [[0, 1], [1, 0], [0, -1], [-1, 0]];

// axe 0 = nord-sud (z), 1 = est-ouest (x) ; renvoie 'vert' | 'orange' | 'rouge'
export function etatFeu(axe, t) {
  const p = (t + axe * CYCLE / 2) % CYCLE;
  return p < 9 ? 'vert' : p < 11 ? 'orange' : 'rouge';
}

export function creerTrafic(rues) {
  const n = rues.length;
  const valide = (i, j) => i >= 0 && j >= 0 && i < n && j < n;
  const droite = ([fx, fz]) => [-fz, fx];

  // tronçon droit entre deux carrefours, sur la voie de droite
  function troncon(i, j, dir) {
    const [fx, fz] = dir, [rx, rz] = droite(dir), i2 = i + fx, j2 = j + fz;
    const a = [rues[i] + fx * 9 + rx * VOIE, rues[j] + fz * 9 + rz * VOIE];
    const b = [rues[i2] - fx * 15 + rx * VOIE, rues[j2] - fz * 15 + rz * VOIE];
    return { a, b, c: null, i: i2, j: j2, dir, long: Math.hypot(b[0] - a[0], b[1] - a[1]) };
  }
  // traversée du carrefour : ligne droite ou virage de Bézier
  function carrefour(t) {
    const [fx, fz] = t.dir;
    const choix = DIRS.filter(([x, z]) => !(x === -fx && z === -fz) && valide(t.i + x, t.j + z));
    const dir = choix[Math.floor(Math.random() * choix.length)];
    const suite = troncon(t.i, t.j, dir), r1 = droite(t.dir), r2 = droite(dir);
    const tourne = dir[0] !== fx;
    const c = tourne ? [rues[t.i] + (r1[0] + r2[0]) * VOIE, rues[t.j] + (r1[1] + r2[1]) * VOIE] : null;
    const d = Math.hypot(suite.a[0] - t.b[0], suite.a[1] - t.b[1]);
    return { a: t.b, b: suite.a, c, long: tourne ? d * 1.12 : d, suite, virage: tourne };
  }
  function placer(v) {
    const { a, b, c } = v.ia.t, u = Math.min(1, v.ia.s / v.ia.t.long), w = 1 - u;
    let x, z, dx, dz;
    if (c) {
      x = w * w * a[0] + 2 * w * u * c[0] + u * u * b[0];
      z = w * w * a[1] + 2 * w * u * c[1] + u * u * b[1];
      dx = w * (c[0] - a[0]) + u * (b[0] - c[0]);
      dz = w * (c[1] - a[1]) + u * (b[1] - c[1]);
    } else {
      dx = b[0] - a[0]; dz = b[1] - a[1];
      x = a[0] + dx * u; z = a[1] + dz * u;
    }
    v.modele.position.x = x;
    v.modele.position.z = z;
    const cap = Math.atan2(dx, dz);
    v.braquage = Math.max(-1, Math.min(1, Math.atan2(Math.sin(cap - v.cap), Math.cos(cap - v.cap)) * 12));
    v.cap = v.modele.rotation.y = cap;
  }

  return {
    engager(v, k) {
      let i, j, dir;
      do {
        i = Math.floor(Math.random() * n); j = Math.floor(Math.random() * n);
        dir = DIRS[k++ % 4];
      } while (!valide(i + dir[0], j + dir[1]));
      const t = troncon(i, j, dir);
      v.ia = { t, s: Math.random() * t.long * 0.8, v: 6, attente: 0, passe: 0 };
      placer(v);
    },
    avancer(v, dt, temps, gens) {
      const ia = v.ia, fx = Math.sin(v.cap), fz = Math.cos(v.cap), p = v.modele.position;
      let but = ia.t.virage ? 5.5 : 11.5;
      const freiner = (d) => { but = Math.min(but, Math.max(0, d) * 0.9); };
      if (ia.t.i !== undefined) {
        const feu = etatFeu(ia.t.dir[0] ? 1 : 0, temps), reste = ia.t.long - ia.s;
        if (feu !== 'vert' && (feu === 'rouge' || reste > 9)) freiner(reste - 0.3);
        else if (reste < 12) but = Math.min(but, 8);
      }
      ia.passe -= dt;
      let bloque = false;
      for (const o of gens) {
        if (o === v || (o.ia && ia.passe > 0)) continue;
        const q = o.modele.position, dx = q.x - p.x, dz = q.z - p.z, devant = dx * fx + dz * fz;
        if (devant < 0.5 || devant > 16 || Math.abs(dx * fz - dz * fx) > (o.rayon ? 1.7 : 1.4)) continue;
        // les voitures qui arrivent en face ne comptent pas
        if (o.ia && Math.cos(o.cap - v.cap) < -0.5) continue;
        freiner(devant - (o.rayon ? 6 : 4));
        bloque = true;
      }
      ia.attente = bloque && ia.v < 0.3 ? ia.attente + dt : 0;
      if (ia.attente > 7) { ia.passe = 2.5; ia.attente = 0; } // dénoue les blocages mutuels
      ia.v += Math.max(-9 * dt, Math.min(3.2 * dt, but - ia.v));
      ia.v = Math.max(0, ia.v);
      ia.s += ia.v * dt;
      if (ia.s >= ia.t.long) {
        ia.s -= ia.t.long;
        ia.t = ia.t.suite || carrefour(ia.t);
      }
      placer(v);
      v.vx = Math.sin(v.cap) * ia.v;
      v.vz = Math.cos(v.cap) * ia.v;
      v.roues.forEach((r, k) => {
        if (!r) return;
        r.rotation.x += (ia.v / v.rayon) * dt;
        r.rotation.y = k < 2 ? v.braquage * 0.4 : 0;
      });
    },
  };
}
