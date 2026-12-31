// Lumière volumétrique (rayons chargés de poussière) et nappes de brume au sol.
import * as THREE from 'three';

const BRUIT = `
  float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float bruit(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }`;

function matiere(couleur, force, fragment) {
  return new THREE.ShaderMaterial({
    uniforms: { couleur: { value: new THREE.Color(couleur) }, force: { value: force }, temps: { value: 0 } },
    vertexShader: `varying vec2 vUv; varying vec3 vN, vVue, vMonde;
      void main(){ vUv = uv; vec4 m = modelMatrix * vec4(position, 1.0); vMonde = m.xyz;
        vec4 v = viewMatrix * m; vVue = -v.xyz; vN = normalMatrix * normal; gl_Position = projectionMatrix * v; }`,
    fragmentShader: `uniform vec3 couleur; uniform float force, temps; varying vec2 vUv; varying vec3 vN, vVue, vMonde; ${BRUIT} ${fragment}`,
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
  });
}

// Rayon conique allant de "haut" vers "bas".
export function rayon(haut, bas, rayonHaut, rayonBas, couleur, force) {
  const a = new THREE.Vector3(...haut), b = new THREE.Vector3(...bas);
  const geo = new THREE.CylinderGeometry(rayonHaut, rayonBas, a.distanceTo(b), 20, 1, true);
  const mat = matiere(couleur, force, `void main(){
    // Plus dense au coeur du faisceau, fondu aux bords et vers le sol.
    float coeur = pow(abs(dot(normalize(vN), normalize(vVue))), 2.0);
    float chute = smoothstep(0.0, 0.35, vUv.y) * (0.35 + 0.65 * vUv.y);
    float poussiere = 0.65 + 0.7 * bruit(vec2(vUv.x * 14.0, vUv.y * 5.0 - temps * 0.25));
    gl_FragColor = vec4(couleur, coeur * chute * poussiere * force);
  }`);
  const m = new THREE.Mesh(geo, mat);
  m.position.copy(a).add(b).multiplyScalar(0.5);
  m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), a.clone().sub(b).normalize());
  return m;
}

export function brume(taille, hauteur, couleur, force) {
  const mat = matiere(couleur, force, `void main(){
    vec2 p = vMonde.xz * 0.055 + vec2(temps * 0.05, temps * 0.022 + vMonde.y);
    float n = bruit(p) * 0.65 + bruit(p * 2.7) * 0.35;
    float bord = 1.0 - smoothstep(0.35, 0.5, length(vUv - 0.5));
    gl_FragColor = vec4(couleur, smoothstep(0.42, 0.85, n) * force * bord);
  }`);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(taille, taille), mat);
  m.rotation.x = -Math.PI / 2;
  m.position.y = hauteur;
  return m;
}
