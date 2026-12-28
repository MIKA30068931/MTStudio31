// Lumière volumétrique : l'air devient visible là où la lumière le traverse.
//  - rayons de lune : on avance le long du regard en lisant la vraie carte d'ombres (arbres, murs, arches) ;
//  - torches : halo calculé exactement le long du regard, arrêté par le décor ;
//  - rayons d'écran : la lune et les vitraux de la cathédrale débordent autour des silhouettes.
// Calcul en demi-définition ; la recomposition suit les contours grâce à la profondeur gardée dans l'alpha.
import * as THREE from 'three';
import { Pass, FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js';

const NB = 8;
const nuanceur = `
  precision highp float;
  // profondeur rangée sur quatre octets par la carte d'ombres de three.js
  float unpackRGBAToDepth(vec4 v){ return dot(v, vec4(255. / 256., 255. / 65536., 255. / 16777216., 1. / 16777216.)); }
  uniform sampler2D tDiffuse, tProfondeur, tOmbre;
  uniform mat4 projInv, camMonde, ombreMat;
  uniform vec3 oeil, versLune, teinteLune, feux[${NB}], centre;
  uniform float forces[${NB}], lune, brume, sol, temps, proche, lointain, rayons, aspect;
  varying vec2 vUv;
  float h(vec3 p){ p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
  float bruit(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
    return mix(mix(mix(h(i), h(i+vec3(1,0,0)), f.x), mix(h(i+vec3(0,1,0)), h(i+vec3(1,1,0)), f.x), f.y),
      mix(mix(h(i+vec3(0,0,1)), h(i+vec3(1,0,1)), f.x), mix(h(i+vec3(0,1,1)), h(i+vec3(1,1,1)), f.x), f.y), f.z); }
  void main(){
    float z = texture2D(tProfondeur, vUv).r;
    vec4 v = projInv * vec4(vUv * 2. - 1., z * 2. - 1., 1.);
    vec3 dv = v.xyz / v.w;
    float loin = length(dv), dist = min(loin, 200.);
    vec3 d = normalize((camMonde * vec4(dv, 0.)).xyz), somme = vec3(0.);
    float grain = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715))));

    if (lune > .001) {
      float T = min(dist, 46.), pas = T / float(PAS), acc = 0.;
      for (int i = 0; i < PAS; i++) {
        vec3 p = oeil + d * pas * (float(i) + grain);
        vec4 s = ombreMat * vec4(p, 1.);
        vec3 q = s.xyz / s.w;
        vec2 b = abs(q.xy - .5);
        float eclaire = .12;
        if (max(b.x, b.y) < .5 && q.z < 1.) eclaire = mix(step(q.z - .002, unpackRGBAToDepth(texture2D(tOmbre, q.xy))), .12, smoothstep(.38, .5, max(b.x, b.y)));
        // brume plus dense au ras du sol, en nappes qui dérivent
        float nappe = bruit(p * vec3(.16, .35, .16) + vec3(temps * .12, 0., temps * .07));
        acc += eclaire * exp(-max(0., p.y - sol) * .1) * (.2 + 1.9 * nappe * nappe);
      }
      float mu = dot(d, versLune), g = .62; // la brume renvoie surtout la lumière vers l'avant
      float phase = .16 + .55 * (1. - g * g) / pow(1. + g * g - 2. * g * mu, 1.5);
      somme += teinteLune * vec3(.62, .85, 1.25) * acc * pas * phase * lune * brume;
    }
    for (int i = 0; i < ${NB}; i++) {
      if (forces[i] < .002) continue;
      vec3 o = feux[i] - oeil;
      float b = dot(o, d), r = sqrt(dot(o - d * b, o - d * b) + .07);
      float a = (atan((dist - b) / r) + atan(b / r)) / r;
      somme += vec3(1., .43, .13) * a * exp(-r * .75) * forces[i];
    }
    if (rayons > .001) {
      vec2 pas = (centre.xy - vUv) * .9 / 22., q = vUv + pas * grain;
      float poids = 1.; vec3 r = vec3(0.);
      for (int i = 0; i < 22; i++) {
        vec3 c = min(texture2D(tDiffuse, q).rgb, vec3(2.));
        r += max(vec3(0.), c - .42) * poids * step(0., q.x) * step(q.x, 1.) * step(0., q.y) * step(q.y, 1.);
        q += pas; poids *= .955;
      }
      somme += r / 22. * rayons * exp(-length((vUv - centre.xy) * vec2(aspect, 1.)) * 1.5);
    }
    gl_FragColor = vec4(somme, min(loin, 300.));
  }`;

export class Volumetrie extends Pass {
  constructor(camera, lune, pas) {
    super();
    this.needsSwap = false;
    this.camera = camera;
    this.lune = lune;
    this.cible = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false });
    const v = (x) => ({ value: x });
    this.u = { tDiffuse: v(null), tProfondeur: v(null), tOmbre: v(null), projInv: v(camera.projectionMatrixInverse), camMonde: v(camera.matrixWorld), ombreMat: v(lune.shadow.matrix),
      oeil: v(new THREE.Vector3()), versLune: v(new THREE.Vector3()), teinteLune: v(new THREE.Color()), centre: v(new THREE.Vector3()),
      feux: v(Array.from({ length: NB }, () => new THREE.Vector3())), forces: v(new Float32Array(NB)),
      lune: v(0), brume: v(0.02), sol: v(0), temps: v(0), proche: v(0.1), lointain: v(500), rayons: v(0), aspect: v(1) };
    this.fsQuad = new FullScreenQuad(new THREE.RawShaderMaterial({
      uniforms: this.u, defines: { PAS: pas }, fragmentShader: nuanceur, depthTest: false, depthWrite: false,
      vertexShader: `precision highp float; uniform mat4 modelViewMatrix, projectionMatrix; attribute vec3 position; attribute vec2 uv; varying vec2 vUv;
        void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
    }));
    this.finesse = 0.5;
  }

  setSize(l, h) {
    this.u.aspect.value = l / h;
    this.cible.setSize(Math.max(1, Math.round(l * this.finesse)), Math.max(1, Math.round(h * this.finesse)));
  }

  /** Machine lente : moins de pas, moins de points. */
  alleger() {
    this.finesse = 0.33;
    this.fsQuad.material.defines.PAS = 7;
    this.fsQuad.material.needsUpdate = true;
  }

  /** reglages : lune, brume, sol, rayons (0 = éteint), source (Vector3 du monde pour les rayons d'écran) */
  maj(dt, { lune, brume, sol, rayons, source }) {
    const u = this.u, c = this.camera;
    c.updateMatrixWorld();
    u.temps.value = (u.temps.value + dt) % 1000;
    u.oeil.value.setFromMatrixPosition(c.matrixWorld);
    u.versLune.value.subVectors(this.lune.position, this.lune.target.position).normalize();
    u.teinteLune.value.copy(this.lune.color);
    u.lune.value = this.lune.castShadow && this.lune.shadow.map ? lune : 0;
    u.tOmbre.value = this.lune.shadow.map?.texture ?? null;
    u.brume.value = brume;
    u.sol.value = sol;
    const p = u.centre.value.copy(source).project(c), devant = p.z < 1;
    p.set(p.x / 2 + 0.5, p.y / 2 + 0.5, 0);
    const hors = Math.max(Math.abs(p.x - 0.5), Math.abs(p.y - 0.5)) - 0.5; // s'éteint quand la source sort du cadre
    u.rayons.value = devant ? rayons * Math.min(1, Math.max(0, 1 - hors / 0.35)) : 0;
  }

  render(rendu, ecrire, lire) {
    this.u.tDiffuse.value = lire.texture;
    this.u.tProfondeur.value = lire.depthTexture;
    rendu.setRenderTarget(this.cible);
    this.fsQuad.render(rendu);
  }

  dispose() { this.cible.dispose(); this.fsQuad.material.dispose(); this.fsQuad.dispose(); }
}

/** Faisceau vertical de lumière : épaisseur d'air réellement traversée par le regard, poussière en suspension. */
export function matiereFaisceau(teinte, rayon) {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.BackSide, blending: THREE.AdditiveBlending, fog: false,
    uniforms: { teinte: { value: new THREE.Color(teinte) }, rayon: { value: rayon }, temps: { value: 0 } },
    vertexShader: `varying vec3 m; varying vec3 c; void main(){ vec4 p = modelMatrix * vec4(position, 1.); m = p.xyz; c = modelMatrix[3].xyz; gl_Position = projectionMatrix * viewMatrix * p; }`,
    fragmentShader: `
      uniform vec3 teinte; uniform float rayon, temps; varying vec3 m, c;
      float h(vec3 p){ p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
      float b(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
        return mix(mix(mix(h(i), h(i+vec3(1,0,0)), f.x), mix(h(i+vec3(0,1,0)), h(i+vec3(1,1,0)), f.x), f.y),
          mix(mix(h(i+vec3(0,0,1)), h(i+vec3(1,0,1)), f.x), mix(h(i+vec3(0,1,1)), h(i+vec3(1,1,1)), f.x), f.y), f.z); }
      void main(){
        vec3 d = normalize(m - cameraPosition), o = cameraPosition - c;
        float A = max(dot(d.xz, d.xz), 1e-4), B = dot(o.xz, d.xz), t = max(0., -B / A);
        float ecart = length(o.xz + d.xz * t) / rayon;           // distance du regard à l'axe
        float corde = sqrt(max(0., 1. - ecart * ecart));          // part du faisceau traversée
        vec3 p = cameraPosition + d * min(t, distance(cameraPosition, m));
        float air = .45 + .75 * b(p * 2.2 + vec3(0., -temps * .25, temps * .1)) + .35 * b(p * 7. + vec3(temps * .2));
        float grains = smoothstep(.93, 1., b(p * 26. + vec3(temps * .5, -temps * .35, 0.))) * 2.;
        float a = pow(corde, 1.6) * (air + grains) * (.5 + .5 * smoothstep(0., 6., p.y));
        gl_FragColor = vec4(teinte * a * .2, 1.);
      }`,
  });
}
