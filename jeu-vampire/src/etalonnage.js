// Étalonnage : la dernière étape de l'image, pensée comme sur un film.
// Balance, exposition et contraste sur l'image linéaire, virage ombres / lumières, courbe ACES,
// puis halation, vignettage et grain. Chaque lieu a son « look » ; on passe de l'un à l'autre en fondu.
import * as THREE from 'three';
import { Pass, FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js';

/*
 expo : diaphragmes          balance : gain rouge, vert, bleu
 contraste : pente autour du gris moyen (1 = neutre)      sat : saturation
 ombres / lumieres : teinte du virage, à luminance constante
 violet / vert : corrections secondaires, part de magenta ramenée au bleu et de vert éteinte
 vignette : assombrissement des angles      brume : couleur du lointain      densite : épaisseur de la brume
*/
const LOOKS = {
  titre: { expo: 0.3, balance: [1.0, 1.0, 1.02], contraste: 1.2, sat: 1.0, violet: 0.4, vert: 0.2, ombres: [0.74, 0.96, 1.34], lumieres: [1.14, 1.0, 0.82], vignette: 0.55, brume: 0x141433, densite: 0.011 },
  crypte: { expo: 0.35, balance: [1.0, 1.02, 0.96], contraste: 1.24, sat: 0.92, violet: 0.75, vert: 0.3, ombres: [0.62, 1.0, 1.36], lumieres: [1.18, 1.0, 0.74], vignette: 0.6, brume: 0x0c1522, densite: 0.013 },
  hall: { expo: 0.4, balance: [1.02, 1.02, 0.93], contraste: 1.2, sat: 0.95, violet: 0.7, vert: 0.2, ombres: [0.62, 1.02, 1.32], lumieres: [1.18, 1.01, 0.72], vignette: 0.52, brume: 0x0e161f, densite: 0.012 },
  biblio: { expo: 0.35, balance: [1.03, 1.02, 0.92], contraste: 1.16, sat: 0.97, violet: 0.4, vert: 0.1, ombres: [0.68, 1.0, 1.3], lumieres: [1.15, 1.02, 0.8], vignette: 0.52, brume: 0x10151f, densite: 0.012 },
  chapelle: { expo: 0.35, balance: [0.95, 1.01, 1.07], contraste: 1.24, sat: 0.88, violet: 0.75, vert: 0.3, ombres: [0.6, 0.97, 1.44], lumieres: [1.2, 1.04, 0.7], vignette: 0.55, brume: 0x0c1729, densite: 0.014 },
  gardes: { expo: 0.35, balance: [1.0, 1.02, 0.95], contraste: 1.28, sat: 0.8, violet: 0.8, vert: 0.4, ombres: [0.66, 1.02, 1.28], lumieres: [1.16, 1.01, 0.76], vignette: 0.6, brume: 0x0e151c, densite: 0.013 },
  cave: { expo: 0.4, balance: [0.96, 1.05, 0.92], contraste: 1.22, sat: 0.78, violet: 0.9, vert: 0, ombres: [0.68, 1.1, 1.06], lumieres: [1.16, 1.05, 0.7], vignette: 0.7, brume: 0x0c1815, densite: 0.018 },
  cour: { expo: 0.4, balance: [0.9, 1.02, 1.08], contraste: 1.24, sat: 0.84, violet: 0.7, vert: 0.3, ombres: [0.6, 1.0, 1.44], lumieres: [1.08, 1.02, 0.9], vignette: 0.48, brume: 0x0e1c30, densite: 0.012 },
  cuisine: { expo: 0.42, balance: [1.05, 1.0, 0.88], contraste: 1.24, sat: 0.9, violet: 0.8, vert: 0.2, ombres: [0.7, 1.0, 1.2], lumieres: [1.2, 1.0, 0.7], vignette: 0.62, brume: 0x141210, densite: 0.014 },
  cachots: { expo: 0.42, balance: [0.94, 1.04, 0.96], contraste: 1.3, sat: 0.72, violet: 0.9, vert: 0.1, ombres: [0.62, 1.06, 1.16], lumieres: [1.18, 1.03, 0.7], vignette: 0.72, brume: 0x0b1416, densite: 0.02 },
  trone: { expo: 0.72, balance: [1.02, 0.99, 0.98], contraste: 1.26, sat: 0.92, violet: 0.6, vert: 0.3, ombres: [0.7, 0.92, 1.38], lumieres: [1.18, 1.0, 0.74], vignette: 0.55, brume: 0x120f1c, densite: 0.011 },
  chambre: { expo: 0.4, balance: [1.04, 1.0, 0.93], contraste: 1.18, sat: 0.96, violet: 0.4, vert: 0.2, ombres: [0.74, 0.96, 1.28], lumieres: [1.16, 1.0, 0.78], vignette: 0.55, brume: 0x15101a, densite: 0.011 },
  bain: { expo: 0.42, balance: [1.05, 0.97, 0.96], contraste: 1.28, sat: 0.95, violet: 0.4, vert: 0.6, ombres: [0.8, 0.9, 1.26], lumieres: [1.2, 0.98, 0.78], vignette: 0.6, brume: 0x1a0c12, densite: 0.02 },
  fiancees: { expo: 0.4, balance: [0.98, 0.99, 1.06], contraste: 1.22, sat: 0.86, violet: 0.2, vert: 0.4, ombres: [0.72, 0.9, 1.42], lumieres: [1.14, 1.0, 0.84], vignette: 0.6, brume: 0x141024, densite: 0.016 },
  labo: { expo: 0.42, balance: [0.95, 1.06, 0.93], contraste: 1.24, sat: 0.9, violet: 0.8, vert: 0, ombres: [0.64, 1.1, 1.1], lumieres: [1.14, 1.06, 0.72], vignette: 0.6, brume: 0x0c1a14, densite: 0.016 },
  portraits: { expo: 0.4, balance: [1.03, 1.01, 0.93], contraste: 1.18, sat: 0.94, violet: 0.4, vert: 0.2, ombres: [0.7, 0.98, 1.3], lumieres: [1.16, 1.01, 0.78], vignette: 0.55, brume: 0x12121c, densite: 0.011 },
  musique: { expo: 0.4, balance: [1.04, 1.01, 0.91], contraste: 1.2, sat: 0.96, violet: 0.4, vert: 0.2, ombres: [0.7, 0.98, 1.28], lumieres: [1.18, 1.02, 0.74], vignette: 0.55, brume: 0x14121a, densite: 0.011 },
  terrasse: { expo: 0.48, balance: [0.94, 1.0, 1.06], contraste: 1.24, sat: 0.9, violet: 0.7, vert: 0.5, ombres: [0.6, 0.95, 1.46], lumieres: [1.18, 1.02, 0.76], vignette: 0.5, brume: 0x16263c, densite: 0.012 },
  foret: { expo: 0.5, balance: [0.92, 1.0, 1.07], contraste: 1.24, sat: 0.86, violet: 0.75, vert: 0.6, ombres: [0.58, 0.95, 1.5], lumieres: [1.16, 1.02, 0.78], vignette: 0.55, brume: 0x16263c, densite: 0.017 },
  // les nuits du Livre des Défis
  brouillard: { expo: 0.42, balance: [1.0, 1.02, 0.98], contraste: 1.12, sat: 0.62, violet: 0.9, vert: 0.6, ombres: [0.8, 1.0, 1.14], lumieres: [1.2, 1.02, 0.7], vignette: 0.6, brume: 0x2b2f33, densite: 0.05 },
  sanguin: { expo: 0.55, balance: [1.04, 0.98, 0.94], contraste: 1.3, sat: 0.95, violet: 0.7, vert: 0.7, ombres: [0.86, 0.94, 1.2], lumieres: [1.24, 0.98, 0.7], vignette: 0.66, brume: 0x120c10, densite: 0.014 },
  ecarlate: { expo: 0.6, balance: [1.35, 0.7, 0.66], contraste: 1.35, sat: 1.1, violet: 0.4, vert: 0.9, ombres: [1.5, 0.7, 0.76], lumieres: [1.36, 0.86, 0.62], vignette: 0.6, brume: 0x300408, densite: 0.014 },
  orage: { expo: 0.5, balance: [0.86, 1.0, 1.12], contraste: 1.34, sat: 0.6, violet: 0.8, vert: 0.8, ombres: [0.62, 1.0, 1.36], lumieres: [1.02, 1.02, 0.96], vignette: 0.72, brume: 0x161e28, densite: 0.02 },
  marche: { expo: 0.34, balance: [1.08, 0.99, 0.86], contraste: 1.2, sat: 1.08, violet: 0.4, vert: 0.3, ombres: [0.72, 0.94, 1.32], lumieres: [1.26, 1.0, 0.62], vignette: 0.56, brume: 0x1c1420, densite: 0.012 },
  aube: { expo: 0.42, balance: [1.05, 1.0, 0.95], contraste: 1.18, sat: 1.05, violet: 0.3, vert: 0.5, ombres: [0.66, 0.92, 1.42], lumieres: [1.3, 1.02, 0.62], vignette: 0.42, brume: 0x26243e, densite: 0.007 },
  fournaise: { expo: 0.35, balance: [1.04, 1.0, 0.92], contraste: 1.3, sat: 0.86, violet: 0.8, vert: 0.3, ombres: [0.92, 0.94, 1.1], lumieres: [1.32, 0.98, 0.56], vignette: 0.66, brume: 0x2a120a, densite: 0.024 },
  manoir: { expo: 0.5, balance: [1.06, 1.01, 0.9], contraste: 1.18, sat: 0.98, violet: 0.5, vert: 0.3, ombres: [0.7, 0.96, 1.28], lumieres: [1.22, 1.02, 0.7], vignette: 0.52, brume: 0x12141f, densite: 0.01 },
  nuitnoire: { expo: -0.35, balance: [0.8, 1.0, 1.24], contraste: 1.35, sat: 0.5, violet: 0.8, vert: 0.8, ombres: [0.6, 1.0, 1.44], lumieres: [0.94, 1.02, 1.08], vignette: 0.8, brume: 0x060a12, densite: 0.03 },
  poison: { expo: 0.44, balance: [0.94, 1.08, 0.82], contraste: 1.26, sat: 0.84, violet: 0.9, vert: 0, ombres: [0.7, 1.1, 1.0], lumieres: [1.14, 1.08, 0.66], vignette: 0.62, brume: 0x1c2a14, densite: 0.03 },
  bal: { expo: 0.78, balance: [1.08, 1.0, 0.86], contraste: 1.16, sat: 1.08, violet: 0.3, vert: 0.2, ombres: [0.78, 0.94, 1.22], lumieres: [1.26, 1.02, 0.66], vignette: 0.5, brume: 0x1c1216, densite: 0.008 },
  neige: { expo: 0.4, balance: [0.92, 1.0, 1.08], contraste: 1.16, sat: 0.82, violet: 0.6, vert: 0.8, ombres: [0.68, 0.98, 1.34], lumieres: [1.18, 1.02, 0.78], vignette: 0.5, brume: 0x222c40, densite: 0.02 },
  pieu: { expo: 0.42, balance: [0.86, 1.0, 1.16], contraste: 1.3, sat: 0.28, violet: 0.4, vert: 0.4, ombres: [0.74, 0.98, 1.3], lumieres: [0.98, 1.02, 1.02], vignette: 0.78, brume: 0x121a26, densite: 0.016 },
  ciel: { expo: 0.45, balance: [0.94, 1.0, 1.07], contraste: 1.24, sat: 0.94, violet: 0.65, vert: 0.6, ombres: [0.6, 0.94, 1.5], lumieres: [1.14, 1.01, 0.82], vignette: 0.45, brume: 0x182a46, densite: 0.0095 },
};

const nuanceur = `
  precision highp float;
  uniform sampler2D tDiffuse, tVolume, tProfondeur;
  uniform mat4 projInv;
  uniform vec2 tailleVolume;
  #include <tonemapping_pars_fragment>
  #include <colorspace_pars_fragment>
  uniform vec3 balance, ombres, lumieres;
  uniform vec2 taille;
  uniform float expo, contraste, sat, violet, vert, vignette, temps, danger, faiblesse, eclair, force;
  varying vec2 vUv;
  const vec3 L = vec3(.2126, .7152, .0722);
  float h(vec2 v){ vec3 p = fract(vec3(v.xyx) * .1031); p += dot(p, p.yzx + 33.33); return fract((p.x + p.y) * p.z); }
  float bruit(vec2 v){ vec2 i = floor(v), f = fract(v); f = f*f*(3.-2.*f);
    return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
  vec3 teinter(vec3 c, vec3 t){ return c * t / dot(t, L); }

  void main(){
    vec3 brut = texture2D(tDiffuse, vUv).rgb;
    if (!(dot(brut, vec3(1.)) < 1e5)) brut = vec3(0.);
    vec3 c = brut;
    vec2 q = vUv - .5;

    // lumière volumétrique : quatre voisins de la demi-définition, pondérés par leur profondeur pour rester derrière les contours
    vec4 pv = projInv * vec4(vUv * 2. - 1., texture2D(tProfondeur, vUv).r * 2. - 1., 1.);
    float loin = min(length(pv.xyz / pv.w), 300.), total = 0.;
    vec3 air = vec3(0.);
    for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) {
      vec4 e = texture2D(tVolume, vUv + vec2(float(i), float(j)) * 1.15 / tailleVolume);
      float w = 1. / (.04 + abs(e.a - loin) / max(loin, .5)) * (i == 0 && j == 0 ? 1.4 : 1.);
      air += e.rgb * w; total += w;
    }
    c += air / total;

    // halation : la lumière vive traverse le film et revient en rouge orangé autour d'elle
    vec3 halo = vec3(0.);
    float r = taille.y * .0075;
    for (int i = 0; i < 8; i++) {
      float a = float(i) * .7854 + .3;
      vec3 v = texture2D(tDiffuse, vUv + vec2(cos(a), sin(a)) * r * (mod(float(i), 2.) < .5 ? 1. : .55) / taille).rgb;
      halo += max(vec3(0.), min(v, vec3(6.)) - .9);
    }
    c += dot(halo, L) * .125 * vec3(.42, .1, .02);

    // vignettage optique, avant la courbe : les angles perdent de la lumière, pas du noir ajouté
    float bord = dot(q * vec2(1.05, .95), q * vec2(1.05, .95)) * 2.;
    c *= pow(max(0., 1. - bord * .62), 2. * (vignette + danger * .22 + faiblesse * .45));

    c = c * balance * exp2(expo - danger * .12 - faiblesse * .15 + eclair * .3);
    // secondaires : le magenta du ciel et des dalles glisse vers le bleu nuit, le vert des sapins s'éteint ;
    // les couleurs vives (flammes du grimoire, anneaux) ne sont pas touchées
    float vif = smoothstep(.35, .9, max(c.r, max(c.g, c.b)));
    c.r -= violet * (1. - vif) * max(0., min(c.r, c.b) - c.g) * .85;
    float g0 = max(0., c.g - max(c.r, c.b));
    c += vert * (1. - vif) * g0 * vec3(.35, -.45, .4);
    // contraste en logarithme, pivot sur le gris moyen de ce monde nocturne ; pied adouci pour garder la matière des ombres
    vec3 lg = log2(max(c, vec3(1e-5)) / .09);
    float k = contraste + danger * .06;
    lg = lg * mix(vec3(k), vec3(1.), smoothstep(-3., -7., lg));
    c = .09 * exp2(lg);

    // virage : ombres froides, lumières chaudes
    float l = dot(c, L), z = smoothstep(-4.5, 1.6, log2(max(l, 1e-5) / .09));
    vec3 so = mix(ombres, vec3(1.02, .88, 1.02), danger * .45);
    c = teinter(c, mix(so, lumieres, z));

    // saturation ; le sang et les flammes gardent leur couleur quand le reste s'éteint
    l = dot(c, L);
    float rouge = smoothstep(.15, .6, (c.r - max(c.g, c.b)) / max(c.r, 1e-4));
    float s = mix(sat - danger * .1 - faiblesse * .6, max(sat, 1.), rouge * .8);
    c = max(vec3(0.), mix(vec3(l), c, s));
    // densité : une couleur très pure s'assombrit un peu au lieu de fluorescer, comme sur pellicule
    float m = max(c.r, max(c.g, c.b)), pur = m > 0. ? 1. - min(c.r, min(c.g, c.b)) / m : 0.;
    c *= 1. - .14 * pur * pur * (1. - rouge);

    c = ACESFilmicToneMapping(c);
    c = sRGBTransferOETF(vec4(clamp(c, 0., 1.), 1.)).rgb;
    c = c * .982 + vec3(.010, .013, .018); // noirs de tirage, jamais tout à fait éteints

    // grain argentique : présent dans les tons moyens, absent des noirs et des blancs
    float y = dot(c, L), t = floor(temps * 24.);
    vec2 g = vUv * taille * min(1., 1080. / taille.y) + vec2(h(vec2(t, 3.)), h(vec2(t, 7.))) * 512.;
    float n = (bruit(g * .75) - .5) * .7 + (h(g) - .5) * .35;
    c += n * .052 * smoothstep(0., .22, y) * (1. - smoothstep(.55, 1., y)) + (h(g + 91.) - .5) / 255.;

    if (force < 1.) c = mix(sRGBTransferOETF(vec4(ACESFilmicToneMapping(brut), 1.)).rgb, c, force);
    gl_FragColor = vec4(c, 1.);
  }`;

export class Etalonnage extends Pass {
  constructor(rendu) {
    super();
    const u = { tDiffuse: { value: null }, tVolume: { value: null }, tProfondeur: { value: null }, projInv: { value: null }, tailleVolume: { value: new THREE.Vector2(1, 1) }, toneMappingExposure: { value: rendu.toneMappingExposure }, taille: { value: new THREE.Vector2(1, 1) },
      balance: { value: new THREE.Vector3() }, ombres: { value: new THREE.Vector3() }, lumieres: { value: new THREE.Vector3() } };
    for (const n of ['expo', 'contraste', 'sat', 'violet', 'vert', 'vignette', 'temps', 'danger', 'faiblesse', 'eclair']) u[n] = { value: 0 };
    u.force = { value: 1 };
    this.u = u;
    this.needsSwap = false; // garder le même tampon à chaque image : c'est lui qui porte lissage et profondeur
    this.actif = true;
    this.fsQuad = new FullScreenQuad(new THREE.RawShaderMaterial({
      uniforms: u, fragmentShader: nuanceur, depthTest: false, depthWrite: false,
      vertexShader: `precision highp float; uniform mat4 modelViewMatrix, projectionMatrix; attribute vec3 position; attribute vec2 uv; varying vec2 vUv;
        void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
    }));
    this.brume = new THREE.Color();
    this.densite = 0.011;
    this.lieu = '';
  }

  setSize(l, h) { this.u.taille.value.set(l, h); }

  /** etat : lieu, danger (0-1), faiblesse (0-1), eclair (0-1) */
  maj(dt, { lieu, danger, faiblesse, eclair }, brouillard) {
    const k = LOOKS[lieu] || LOOKS.hall, u = this.u, f = this.lieu ? 1 - Math.exp(-dt * 1.8) : 1;
    this.lieu = lieu;
    for (const n of ['balance', 'ombres', 'lumieres']) u[n].value.lerp(vec.fromArray(k[n]), f);
    for (const n of ['expo', 'contraste', 'sat', 'violet', 'vert', 'vignette']) u[n].value += (k[n] - u[n].value) * f;
    u.danger.value += (danger - u.danger.value) * Math.min(1, dt * 2.5);
    u.faiblesse.value += (faiblesse - u.faiblesse.value) * Math.min(1, dt * 2);
    u.eclair.value = eclair;
    u.temps.value = (u.temps.value + dt) % 1000;
    u.force.value += ((this.actif ? 1 : 0) - u.force.value) * Math.min(1, dt * 8);
    if (u.force.value > 0.995) u.force.value = 1;
    this.brume.lerp(teinte.set(k.brume), f);
    this.densite += (k.densite - this.densite) * f;
    brouillard.color.set(0x1a0c24).lerp(this.brume, u.force.value);
    brouillard.density = 0.011 + (this.densite - 0.011) * u.force.value;
  }

  render(rendu, ecrire, lire) {
    this.u.tDiffuse.value = lire.texture;
    this.u.tProfondeur.value = lire.depthTexture;
    rendu.setRenderTarget(this.renderToScreen ? null : ecrire);
    this.fsQuad.render(rendu);
  }

  dispose() { this.fsQuad.material.dispose(); this.fsQuad.dispose(); }
}
const vec = new THREE.Vector3(), teinte = new THREE.Color();
