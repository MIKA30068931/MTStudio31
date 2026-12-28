import * as THREE from 'three'; import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
const b64 = (a) => { let s = ''; const u = new Uint8Array(a.buffer, a.byteOffset, a.byteLength); for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode.apply(null, u.subarray(i, i + 32768)); return btoa(s); };
// déformation lisse passant exactement par les repères (thin-plate spline)
function tps(src, dst) {
  const n = src.length, A = [], U = (r2) => (r2 ? r2 * Math.log(r2) : 0);
  for (let i = 0; i < n; i++) A.push([...src.map((q) => U((q[0] - src[i][0]) ** 2 + (q[1] - src[i][1]) ** 2)), 1, src[i][0], src[i][1], dst[i][0], dst[i][1]]);
  for (let k = 0; k < 3; k++) A.push([...src.map((q) => [1, q[0], q[1]][k]), 0, 0, 0, 0, 0]);
  const m = n + 3;
  for (let c = 0; c < m; c++) { let p = c; for (let r = c; r < m; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r; [A[c], A[p]] = [A[p], A[c]]; for (let r = 0; r < m; r++) if (r !== c) { const f = A[r][c] / A[c][c]; if (f) for (let k = c; k < m + 2; k++) A[r][k] -= f * A[c][k]; } }
  const w = A.map((l, i) => [l[m] / l[i], l[m + 1] / l[i]]);
  return (x, y) => { let a = w[n][0] + w[n + 1][0] * x + w[n + 2][0] * y, b = w[n][1] + w[n + 1][1] * x + w[n + 2][1] * y; for (let i = 0; i < n; i++) { const u = U((x - src[i][0]) ** 2 + (y - src[i][1]) ** 2); a += w[i][0] * u; b += w[i][1] * u; } return [a, b]; };
}
window.go = async (data, R, mode) => {
  window.createImageBitmap = undefined;
  const g = await new GLTFLoader().parseAsync(Uint8Array.from(atob(data), (c) => c.charCodeAt(0)).buffer, '');
  const w = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); w.setSize(1024, 1024); document.body.appendChild(w.domElement);
  const s = new THREE.Scene(); s.background = new THREE.Color(0x3a3a40); s.add(g.scene, new THREE.AmbientLight(0xffffff, 1.5)); const l = new THREE.DirectionalLight(0xffffff, 1.5); l.position.set(.3, .8, 3); s.add(l); s.updateMatrixWorld(true);
  const t = g.scene.getObjectByName('Head').getWorldPosition(new THREE.Vector3()), c = new THREE.PerspectiveCamera(7.6, 1, .1, 10); c.position.set(0, t.y + .04, t.z + 2.1); c.lookAt(0, t.y + .04, t.z); c.updateMatrixWorld();
  const vue = async () => { w.render(s, c); await new Promise((f) => setTimeout(f, 600)); w.render(s, c); return w.domElement.toDataURL(); };
  // photo → repère du rendu : même cadrage (yeux, menton, front), sans déformer
  const P = R.photo, Q = R.rendu, cal = [0, 1, 22, 31], mp = [0, 1].map((k) => cal.reduce((a, i) => a + P[i][k], 0) / 4), mq = [0, 1].map((k) => cal.reduce((a, i) => a + Q[i][k], 0) / 4);
  const e = (L, m) => cal.reduce((a, i) => a + (L[i][0] - m[0]) ** 2 + (L[i][1] - m[1]) ** 2, 0), k = Math.sqrt(e(Q, mq) / e(P, mp)); const cible = P.map((p) => [(p[0] - mp[0]) * k + mq[0], (p[1] - mp[1]) * k + mq[1]]);
  if (mode === 'forme') {
    const fixes = [[60, 60], [512, -60], [964, 60], [20, 560], [1004, 560], [40, 1000], [984, 1000], [300, 1000], [512, 1030], [724, 1000], [180, 330], [844, 330]];
    const f = tps([...Q, ...fixes], [...cible, ...fixes]), sortie = {}, v = new THREE.Vector3(), a = new THREE.Vector3(), M = new THREE.Matrix4(), B = new THREE.Matrix4();
    g.scene.traverse((m) => {
      if (!m.isSkinnedMesh || !/^(Skin|Mouth|Skin details|Eyes|Eyebrows|Eyelashes|Hair)$/.test(m.material.name)) return;
      const pos = m.geometry.attributes.position, si = m.geometry.attributes.skinIndex, sw = m.geometry.attributes.skinWeight, d = new Float32Array(pos.count * 3); m.skeleton.update();
      for (let i = 0; i < pos.count; i++) {
        v.fromBufferAttribute(pos, i); m.applyBoneTransform(i, v); v.applyMatrix4(m.matrixWorld);
        const h = THREE.MathUtils.smoothstep(v.y, t.y - .115, t.y - .055) * (1 - THREE.MathUtils.smoothstep(Math.abs(v.x), .13, .2)); if (!h) continue;
        a.copy(v).project(c); const x = (a.x + 1) * 512, y = (1 - a.y) * 512, [nx, ny] = f(x, y); a.x += (nx - x) * h / 512; a.y -= (ny - y) * h / 512; a.unproject(c).sub(v);
        M.set(...Array(16).fill(0)); for (let j = 0; j < 4; j++) { B.multiplyMatrices(m.skeleton.bones[si.getComponent(i, j)].matrixWorld, m.skeleton.boneInverses[si.getComponent(i, j)]); const p = sw.getComponent(i, j); B.elements.forEach((q, n) => { M.elements[n] += q * p; }); }
        M.multiply(m.bindMatrix).invert(); const D = a.clone().add(v).applyMatrix4(M).sub(v.clone().applyMatrix4(M)); d[i * 3] = D.x; d[i * 3 + 1] = D.y; d[i * 3 + 2] = D.z;
      }
      sortie[m.name] = b64(d);
    });
    return { sortie, noms: Object.keys(sortie) };
  }
  const image = await vue(), out = {}, mats = {};
  g.scene.traverse((m) => { if (m.isMesh) (mats[m.material.name] ||= []).push(m); });
  s.background = null; w.setClearColor(0, 0);
  for (const [nom, N] of [['Skin', 2048], ['Eyes', 1024], ['Uniform shirt', 1024], ['Hair', 1024], ['Overcoat', 1024]]) {
    const im = mats[nom][0].material.map.image, rt = new THREE.WebGLRenderTarget(N, N, { type: THREE.FloatType, magFilter: 1003, minFilter: 1003 });
    const mm = new THREE.ShaderMaterial({ side: 2, vertexShader: '#include <common>\n#include <skinning_pars_vertex>\nvarying vec4 vS; varying vec3 vN; void main(){\n#include <beginnormal_vertex>\n#include <begin_vertex>\n#include <skinbase_vertex>\n#include <skinnormal_vertex>\n#include <skinning_vertex>\nvS = projectionMatrix * modelViewMatrix * vec4(transformed, 1.); vN = normalMatrix * objectNormal; gl_Position = vec4(uv.x * 2. - 1., uv.y * 2. - 1., 0., 1.); }',
      fragmentShader: 'varying vec4 vS; varying vec3 vN; void main(){ vec2 p = vS.xy / vS.w * .5 + .5; gl_FragColor = vec4(p.x, 1. - p.y, normalize(vN).z, 1.); }' });
    for (const L of Object.values(mats)) for (const m of L) m.visible = false;
    const bornes = [9, 9, -9, -9];
    for (const m of mats[nom]) { m.visible = true; m.frustumCulled = false; m.material = mm; const u = m.geometry.attributes.uv; for (let i = 0; i < u.count; i++) { bornes[0] = Math.min(bornes[0], u.getX(i)); bornes[1] = Math.min(bornes[1], u.getY(i)); bornes[2] = Math.max(bornes[2], u.getX(i)); bornes[3] = Math.max(bornes[3], u.getY(i)); } }
    w.setRenderTarget(rt); w.clear(); w.render(s, c); const f = new Float32Array(N * N * 4); w.readRenderTargetPixels(rt, 0, 0, N, N, f);
    const cv = document.createElement('canvas'); cv.width = im.width; cv.height = im.height; cv.getContext('2d').drawImage(im, 0, 0); out[nom] = { tex: cv.toDataURL(), bornes }; (window.uvs ||= {})[nom] = b64(f);
  }
  return { image, out, calage: { k, mp, mq } };
};
