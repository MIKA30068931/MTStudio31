// Fumée et traces de pneus, flammes de nitro.
import * as THREE from 'three';

const N = 420, TRACES = 1400;

export function creerEffets(scene, horsReflets) {
  // ------------------------------------------------ particules
  const pos = new Float32Array(N * 3), vie = new Float32Array(N * 4), vit = new Float32Array(N * 3), duree = new Float32Array(N);
  vie.fill(1); // x = âge 0..1, y = taille, z = genre (0 fumée, 1 flamme), w = graine
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('vie', new THREE.BufferAttribute(vie, 4));
  const mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    uniforms: { uH: { value: 800 }, uLum: { value: 1 } },
    vertexShader: `attribute vec4 vie; varying vec4 vV; uniform float uH;
      void main(){ vV = vie; vec4 p = modelViewMatrix * vec4(position, 1.);
        gl_PointSize = vie.x >= 1. ? 0. : min(uH * vie.y * mix(.35, 1. + (1. - vie.z), vie.x) / -p.z, 420.);
        gl_Position = projectionMatrix * p; }`,
    fragmentShader: `varying vec4 vV; uniform float uLum;
      float h(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5453); }
      float bruit(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
        return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
      void main(){ if (vV.x >= 1.) discard;
        vec2 q = gl_PointCoord - .5; float d = length(q) * 2.;
        float n = bruit(q * 5. + vV.w * 40. + vV.x * 1.5) * .6 + bruit(q * 11. - vV.w * 17.) * .4;
        float m = smoothstep(1., .15, d + (n - .5) * .9);
        if (vV.z > .5) { float a = m * (1. - vV.x); gl_FragColor = vec4(mix(vec3(.5, 1.4, 6.), vec3(4., 1.4, .3), vV.x) * a, 0.); }
        else { float a = m * .34 * (1. - vV.x) * smoothstep(0., .08, vV.x); gl_FragColor = vec4(vec3(.72, .70, .68) * uLum * (.75 + n * .4) * a, a); }
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const nuage = new THREE.Points(geo, mat);
  nuage.frustumCulled = false;
  nuage.renderOrder = 5;
  scene.add(nuage);
  let k = 0;
  function emettre(x, y, z, vx, vy, vz, taille, genre, temps) {
    pos.set([x, y, z], k * 3);
    vit.set([vx, vy, vz], k * 3);
    vie.set([0, taille, genre, Math.random()], k * 4);
    duree[k] = temps;
    k = (k + 1) % N;
  }

  // ------------------------------------------------ traces au sol
  const tp = new Float32Array(TRACES * 18), tg = new THREE.BufferGeometry();
  tg.setAttribute('position', new THREE.BufferAttribute(tp, 3));
  const traces = new THREE.Mesh(tg, new THREE.MeshBasicMaterial({ color: 0x08080a, transparent: true, opacity: 0.42, depthWrite: false, side: THREE.DoubleSide,
    polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -6 }));
  traces.frustumCulled = false;
  scene.add(traces);
  horsReflets(traces);
  let t = 0;
  const bouts = new WeakMap(); // voiture → dernier bord de chaque trace

  return {
    // roues arrière qui glissent, et nitro
    voiture(c, dt, { patine, nitro }) {
      const p = c.modele.position, fx = Math.sin(c.cap), fz = Math.cos(c.cap), derniers = bouts.get(c) ?? [null, null];
      [-1, 1].forEach((s, i) => {
        const x = p.x - fx * 1.42 + fz * s * 0.82, z = p.z - fz * 1.42 - fx * s * 0.82, y = p.y + 0.012;
        if (!patine) { derniers[i] = null; return; }
        const vl = Math.hypot(c.vx, c.vz) || 1, nx = -c.vz / vl * 0.12, nz = c.vx / vl * 0.12;
        const bord = [x + nx, y, z + nz, x - nx, y, z - nz], a = derniers[i];
        if (!a) derniers[i] = bord;
        else if (Math.hypot(a[0] - bord[0], a[2] - bord[2]) > 0.25) {
          tp.set([a[0], a[1], a[2], a[3], a[4], a[5], bord[0], y, bord[2], bord[0], y, bord[2], a[3], a[4], a[5], bord[3], y, bord[5]], t * 18);
          t = (t + 1) % TRACES;
          tg.attributes.position.needsUpdate = true;
          derniers[i] = bord;
        }
        if (Math.random() < dt * 34) emettre(x, 0.25, z, c.vx * 0.22 + (Math.random() - 0.5) * 1.5, 0.7 + Math.random() * 0.6, c.vz * 0.22 + (Math.random() - 0.5) * 1.5, 1.5 + Math.random(), 0, 1.5 + Math.random() * 0.9);
      });
      bouts.set(c, derniers);
      if (nitro) for (const s of [-1, 1]) if (Math.random() < dt * 70) {
        emettre(p.x - fx * 2.45 + fz * s * 0.55, p.y + 0.42, p.z - fz * 2.45 - fx * s * 0.55, c.vx - fx * 5, 0.2, c.vz - fz * 5, 0.42, 1, 0.13);
      }
    },
    avancer(dt, nuit, hauteurEcran) {
      mat.uniforms.uLum.value = nuit ? 0.12 : 1;
      mat.uniforms.uH.value = hauteurEcran;
      for (let i = 0; i < N; i++) {
        if (vie[i * 4] >= 1) continue;
        vie[i * 4] = Math.min(1, vie[i * 4] + dt / duree[i]);
        for (let j = 0; j < 3; j++) pos[i * 3 + j] += vit[i * 3 + j] * dt;
        const f = Math.exp(-1.4 * dt);
        vit[i * 3] *= f; vit[i * 3 + 2] *= f;
      }
      geo.attributes.position.needsUpdate = geo.attributes.vie.needsUpdate = true;
    },
  };
}
