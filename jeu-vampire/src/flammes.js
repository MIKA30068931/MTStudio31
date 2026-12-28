// Flammes animées : un panneau toujours face à la caméra, dessiné par un bruit qui monte.
import * as THREE from 'three';

const temps = { value: 0 };
const geometrie = new THREE.PlaneGeometry(1, 1).translate(0, 0.5, 0);
const matieres = new Map();

function matiere(couleur, mobile) {
  const cle = `${couleur}${mobile}`;
  if (!matieres.has(cle)) {
    matieres.set(cle, new THREE.ShaderMaterial({
      uniforms: { temps, teinte: { value: new THREE.Color(couleur ?? 0xff5a0a) }, coeur: { value: couleur ? 0.35 : 1 } },
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: `
        varying vec2 p; varying float g;
        void main(){
          vec3 centre = modelMatrix[3].xyz;
          float l = length(modelMatrix[0].xyz), h = length(modelMatrix[1].xyz);
          vec3 droite = normalize(vec3(viewMatrix[0][0], 0., viewMatrix[2][0]));
          vec3 m = centre + droite * position.x * l + vec3(0., position.y * h, 0.);
          p = vec2(position.x, position.y);
          g = ${mobile ? '7.' : 'fract(sin(dot(centre.xz + centre.y, vec2(12.9898, 78.233))) * 43758.5453) * 40.'};
          gl_Position = projectionMatrix * viewMatrix * vec4(m, 1.);
        }`,
      fragmentShader: `
        uniform float temps, coeur; uniform vec3 teinte; varying vec2 p; varying float g;
        float h(vec2 v){ return fract(sin(dot(v, vec2(127.1, 311.7))) * 43758.5453); }
        float b(vec2 v){ vec2 i = floor(v), f = fract(v); f = f*f*(3.-2.*f);
          return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
        float bruit(vec2 v){ return .6 * b(v) + .3 * b(v * 2.3) + .1 * b(v * 5.1); }
        void main(){
          float t = temps + g, y = p.y;
          float n = bruit(vec2(p.x * 5., y * 4. - t * 3.6) + g);
          float x = p.x + (bruit(vec2(y * 2.5 - t * 2.2, g)) - .5) * .42 * y;
          float haut = .82 + .18 * bruit(vec2(t * 3., g));
          float v = clamp(y / haut, 0., 1.);
          float large = .36 * pow(sin(3.14159 * clamp(v * .82 + .14, 0., 1.)), .7) * (1. - v * v);
          float d = abs(x) / max(large, .001) + (n - .5) * 1.5 * v;
          float forme = smoothstep(1.15, .25, d) * smoothstep(0., .1, y) * (1. - smoothstep(.72, 1., v));
          if (forme < .01) discard;
          float chaud = smoothstep(.85, .05, d) * (1. - smoothstep(.08, .55, v));
          vec3 c = mix(teinte * .75, teinte * 1.5 + vec3(.35, .3, .05) * coeur, smoothstep(.9, .3, d));
          c = mix(c, mix(teinte * 2., vec3(2.2, 1.9, 1.15), coeur), chaud);
          c += vec3(.02, .08, .45) * smoothstep(.16, .02, y) * coeur;
          gl_FragColor = vec4(c, forme * .95);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    }));
  }
  return matieres.get(cle);
}

/** mobile : flamme portée, dont le dessin ne dépend pas de l'endroit où elle se trouve. */
export function creerFlamme(hauteur, couleur, mobile = false) {
  const groupe = new THREE.Group(), f = new THREE.Mesh(geometrie, matiere(couleur, mobile));
  f.scale.set(hauteur * 0.8, hauteur * 1.3, 1);
  f.frustumCulled = false;
  groupe.add(f);
  return groupe;
}

/** Toutes les flammes fixes d'une pièce en un seul appel de dessin ; liste : [x, y, z, hauteur]. */
let fixe;
export function creerFlammes(liste) {
  if (!fixe) {
    fixe = matiere(undefined, false).clone();
    fixe.uniforms.temps = temps;
    fixe.vertexShader = 'attribute vec4 feu;\n' + fixe.vertexShader.replace('modelMatrix[3].xyz', 'feu.xyz')
      .replace(/float l = .*;/, 'float l = feu.w * .8, h = feu.w * 1.3;');
  }
  const geo = new THREE.InstancedBufferGeometry().copy(geometrie);
  geo.setAttribute('feu', new THREE.InstancedBufferAttribute(new Float32Array(liste.flat()), 4));
  geo.instanceCount = liste.length;
  const f = new THREE.Mesh(geo, fixe);
  f.frustumCulled = false;
  return f;
}

export function animerFlammes(dt) { temps.value += dt; }
