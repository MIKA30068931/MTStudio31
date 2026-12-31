// Chaîne d'image : halo (bloom), étalonnage par niveau, profondeur de champ simulée, grain, vignettage.
import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';

// ombres / lumieres : teintes ajoutées aux zones sombres et claires.
export const LOOKS = [
  { expo: 1.15, contraste: 1.1, saturation: 1.1, ombres: [-0.01, -0.005, 0.045], lumieres: [1.08, 0.99, 0.88], bloom: 0.55, seuil: 0.8 }, // crypte : bleu nuit / bougie
  { expo: 1.18, contraste: 1.08, saturation: 1.05, ombres: [-0.012, 0.012, 0.04], lumieres: [0.93, 1.02, 1.1], bloom: 0.6, seuil: 0.78 }, // nuit de lune
  { expo: 1.05, contraste: 1.1, saturation: 1.15, ombres: [-0.015, 0.012, 0.035], lumieres: [1.12, 1.0, 0.87], bloom: 0.4, seuil: 0.85 }, // orange / sarcelle
  { expo: 1.05, contraste: 1.08, saturation: 1.18, ombres: [-0.008, 0.005, 0.02], lumieres: [1.04, 1.02, 0.97], bloom: 0.25, seuil: 0.9 },
  { expo: 1.1, contraste: 1.12, saturation: 1.15, ombres: [0.0, -0.005, 0.03], lumieres: [1.04, 1.0, 1.02], bloom: 0.7, seuil: 0.7 },
  { expo: 1.1, contraste: 1.12, saturation: 1.2, ombres: [0.015, -0.008, 0.03], lumieres: [1.03, 0.98, 1.07], bloom: 0.75, seuil: 0.68 },
  { expo: 1.1, contraste: 1.15, saturation: 1.2, ombres: [-0.005, 0.0, 0.035], lumieres: [1.0, 1.02, 1.08], bloom: 0.8, seuil: 0.66 },
];

const Etalonnage = {
  uniforms: {
    tDiffuse: { value: null }, temps: { value: 0 }, flou: { value: 1 }, texel: { value: new THREE.Vector2() },
    contraste: { value: 1 }, saturation: { value: 1 }, ombres: { value: new THREE.Vector3() }, lumieres: { value: new THREE.Vector3(1, 1, 1) },
  },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform float temps, flou, contraste, saturation;
    uniform vec2 texel; uniform vec3 ombres, lumieres; varying vec2 vUv;
    void main(){
      // Flou en haut et en bas de l'écran (effet maquette), net au centre.
      float f = smoothstep(0.24, 0.5, abs(vUv.y - 0.5)) * flou;
      vec3 c = texture2D(tDiffuse, vUv).rgb;
      if (f > 0.01) {
        for (int i = 0; i < 8; i++) {
          float a = float(i) * 0.785398;
          c += texture2D(tDiffuse, vUv + vec2(cos(a), sin(a)) * texel * f * 4.0).rgb;
        }
        c /= 9.0;
      }
      float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
      c = mix(vec3(l), c, saturation);
      c = (c - 0.5) * contraste + 0.5;
      c += ombres * (1.0 - smoothstep(0.0, 0.6, l));
      c *= mix(vec3(1.0), lumieres, smoothstep(0.2, 0.9, l));
      vec2 d = vUv - 0.5;
      c *= 1.0 - dot(d, d) * 0.55;
      float grain = fract(sin(dot(vUv * 913.0 + fract(temps), vec2(12.9898, 78.233))) * 43758.5453);
      c += (grain - 0.5) * 0.028;
      gl_FragColor = vec4(c, 1.0);
    }`,
};

export function creerCinema(rendu, scene, camera) {
  rendu.toneMapping = THREE.ACESFilmicToneMapping;
  const cible = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 });
  const composeur = new EffectComposer(rendu, cible);
  const halo = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.5, 0.5, 0.8);
  const etalonnage = new ShaderPass(Etalonnage);
  composeur.addPass(new RenderPass(scene, camera));
  composeur.addPass(halo);
  composeur.addPass(new OutputPass());
  composeur.addPass(etalonnage);
  const u = etalonnage.uniforms;
  let actif = true;
  return {
    regler(i) {
      const k = LOOKS[i];
      rendu.toneMappingExposure = k.expo;
      halo.strength = k.bloom;
      halo.threshold = k.seuil;
      u.contraste.value = k.contraste;
      u.saturation.value = k.saturation;
      u.ombres.value.fromArray(k.ombres);
      u.lumieres.value.fromArray(k.lumieres);
    },
    taille(l, h, ratio) {
      composeur.setPixelRatio(ratio);
      composeur.setSize(l, h);
      u.texel.value.set(1 / l, 1 / h);
    },
    qualite(haute) { actif = haute; },
    dessiner(temps) {
      u.temps.value = temps;
      if (actif) composeur.render();
      else rendu.render(scene, camera);
    },
  };
}
