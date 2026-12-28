// Étalonnage, comme en vidéo : balance, ombres / tons moyens / hautes lumières réglés séparément,
// courbe de contraste à épaule douce, vibrance (les couleurs déjà vives sont épargnées), netteté, grain.
import * as THREE from 'three';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';

const NEUTRE = { balance: [1, 1, 1], ombres: [0, 0, 0], moyens: [1, 1, 1], hautes: [1, 1, 1], contraste: 0.3, vibrance: 0.15, saturation: 1, voile: 0, nettete: 0.35, vignette: 0.35, grain: 0.006 };
// chaque ambiance a une version de jour et une de nuit ; ce qui n'est pas dit reste neutre
const AMBIANCES = [
  { nom: 'Riviera', // peaux et façades chaudes, ombres légèrement bleu-vert
    jour: { balance: [1.02, 1, 0.98], ombres: [-0.012, 0.002, 0.012], moyens: [1.07, 1.03, 0.98], hautes: [1.02, 1.0, 0.97], contraste: 0.48, vibrance: 0.36 },
    nuit: { ombres: [0, 0.002, 0.004], moyens: [1.14, 1.12, 1.14], hautes: [1.05, 0.99, 0.9], contraste: 0.34, vibrance: 0.35, vignette: 0.3 } },
  { nom: 'Naturel',
    jour: { balance: [1.01, 1, 0.98], moyens: [1.04, 1.04, 1.04], contraste: 0.3, vibrance: 0.18, vignette: 0.2, grain: 0.003 },
    nuit: { moyens: [1.12, 1.12, 1.12], contraste: 0.25, vibrance: 0.15, vignette: 0.2, grain: 0.003 } },
  { nom: 'Orage électrique', // froid, dense, presque métallique
    jour: { balance: [0.95, 1, 1.06], ombres: [-0.015, -0.002, 0.016], moyens: [0.95, 1, 1.05], hautes: [1.02, 1.01, 0.98], contraste: 0.66, vibrance: 0.2, saturation: 0.82, vignette: 0.5 },
    nuit: { balance: [0.97, 1, 1.05], ombres: [0.002, 0.002, 0.012], moyens: [1.1, 1.1, 1.15], hautes: [1.06, 0.97, 1.02], contraste: 0.42, vibrance: 0.45 } },
  { nom: 'Pellicule', // noirs relevés, couleurs passées, grain visible
    jour: { balance: [1.04, 1, 0.93], ombres: [0.004, 0.006, 0.0], moyens: [1.05, 1.03, 0.96], hautes: [1.0, 0.97, 0.87], contraste: 0.42, vibrance: 0.05, saturation: 0.84, voile: 0.035, nettete: 0.15, vignette: 0.55, grain: 0.028 },
    nuit: { balance: [1.05, 1, 0.94], moyens: [1.14, 1.1, 1.06], hautes: [1.02, 0.97, 0.86], contraste: 0.32, saturation: 0.86, voile: 0.03, nettete: 0.15, vignette: 0.5, grain: 0.032 } },
];
const SALON = { moyens: [1.05, 1.05, 1.06], contraste: 0.3, vibrance: 0.25, vignette: 0.25 };

export function creerEtalonnage(cle = 'nitro-quartier-ambiance') {
  const uniforms = { tDiffuse: { value: null }, uPixel: { value: new THREE.Vector2(1, 1) }, uImage: { value: 0 } };
  for (const [k, v] of Object.entries(NEUTRE)) uniforms[k] = { value: Array.isArray(v) ? new THREE.Vector3(...v) : v };
  const passe = new ShaderPass(new THREE.ShaderMaterial({
    uniforms,
    vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `uniform sampler2D tDiffuse; uniform vec2 uPixel; varying vec2 v;
      uniform vec3 balance, ombres, moyens, hautes; uniform float contraste, vibrance, saturation, voile, nettete, vignette, grain, uImage;
      float lum(vec3 c){ return dot(c, vec3(.2126,.7152,.0722)); }
      float alea(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233))) * 43758.5453); }
      void main(){
        vec3 c = texture2D(tDiffuse, v).rgb;
        // netteté : le détail est borné par ses voisins, donc sans liseré clair
        vec3 a = texture2D(tDiffuse, v + vec2(uPixel.x, 0.)).rgb, b = texture2D(tDiffuse, v - vec2(uPixel.x, 0.)).rgb;
        vec3 d = texture2D(tDiffuse, v + vec2(0., uPixel.y)).rgb, e = texture2D(tDiffuse, v - vec2(0., uPixel.y)).rgb;
        vec3 mini = min(c, min(min(a, b), min(d, e))), maxi = max(c, max(max(a, b), max(d, e)));
        c = clamp(c + (c - (a + b + d + e) * .25) * nettete, mini, maxi);

        c *= balance;
        float l = lum(c), bas = 1. - smoothstep(0., .5, l), haut = smoothstep(.45, 1., l);
        c += ombres * bas * smoothstep(0., .06, l);
        c = pow(max(c, 0.), 1. / mix(moyens, vec3(1.), haut));
        c *= mix(vec3(1.), hautes, haut);
        // courbe en S autour d'un gris moyen, puis épaule qui retient les blancs
        vec3 s = c * c * (3. - 2. * min(c, 1.));
        c = mix(c, s, contraste);
        c = mix(c, .82 + .18 * (1. - exp(-(c - .82) / .18)), step(.82, c));
        // vibrance : plus la couleur est terne, plus elle est ravivée ; les ombres restent neutres
        l = lum(c);
        float vive = max(c.r, max(c.g, c.b)) - min(c.r, min(c.g, c.b));
        c = mix(vec3(l), c, saturation * (1. + vibrance * smoothstep(.08, .4, l) * (1. - smoothstep(.05, .75, vive))));
        vec2 q = v - .5;
        c *= 1. - smoothstep(.12, .85, dot(q, q) * 1.6) * vignette;
        c = voile + c * (1. - voile);
        c += (alea(gl_FragCoord.xy + uImage) - .5) * grain * (1.3 - l);
        gl_FragColor = vec4(clamp(c, 0., 1.), 1.); }`,
  }));
  passe.setSize = (l, h) => uniforms.uPixel.value.set(1 / l, 1 / h);

  const demande = new URLSearchParams(location.search).get('ambiance');
  let i = 0, vers = NEUTRE, avant = null, connu = false;
  try { i = Number(demande ?? localStorage.getItem(cle)) || 0; } catch { /* stockage indisponible */ }
  i = ((Math.trunc(i) % AMBIANCES.length) + AMBIANCES.length) % AMBIANCES.length;
  const tmp = new THREE.Vector3();
  return {
    passe,
    suivante() {
      i = (i + 1) % AMBIANCES.length;
      try { localStorage.setItem(cle, i); } catch { /* choix non sauvegardé */ }
      return AMBIANCES[i].nom;
    },
    // glisse vers l'ambiance voulue ; net d'un coup à l'ouverture du salon ou au changement d'heure
    regler(nuit, salon) {
      const mode = salon ? 'salon' : nuit ? 'nuit' : 'jour', t = !connu || mode !== avant ? 1 : 0.12;
      vers = { ...NEUTRE, ...(salon ? SALON : AMBIANCES[i][mode]) };
      for (const k of Object.keys(NEUTRE)) {
        const u = uniforms[k];
        if (Array.isArray(vers[k])) u.value.lerp(tmp.fromArray(vers[k]), t);
        else u.value += (vers[k] - u.value) * t;
      }
      uniforms.uImage.value = (uniforms.uImage.value + 7.13) % 97;
      avant = mode;
      connu = true;
    },
  };
}
