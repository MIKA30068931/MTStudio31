// Réflexion planaire : la scène est rendue une seconde fois depuis l'autre côté du plan (dalles ou eau),
// puis projetée sur les surfaces mouillées, déformée par leur relief.
import * as THREE from 'three';
import { motif } from './relief.js';

const BRUIT = `
  float hm(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
  float bm(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
    return mix(mix(hm(i), hm(i+vec2(1,0)), f.x), mix(hm(i+vec2(0,1)), hm(i+vec2(1,1)), f.x), f.y); }`;
export const HORS_REFLET = 1; // calque des objets absents du miroir : sols, repères de jeu, pelage

export class Miroir {
  constructor(rendu, scene, camera, leger) {
    Object.assign(this, { rendu, scene, camera, actif: true, finesse: leger ? 0.25 : 0.5, cadence: leger ? 2 : 1, tour: 0 });
    camera.layers.enable(HORS_REFLET);
    this.cible = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    this.vue = new THREE.PerspectiveCamera();
    this.u = { tReflet: { value: this.cible.texture }, matReflet: { value: new THREE.Matrix4() }, refletSol: { value: 0 }, hauteurSol: { value: 0 }, refletEau: { value: 0 }, temps: { value: 0 }, versLune: { value: new THREE.Vector3() }, eclatLune: { value: 0 } };
    this.regard = new THREE.Vector3(); this.pos = new THREE.Vector3(); this.plan = new THREE.Plane(); this.v4 = new THREE.Vector4(); this.q = new THREE.Vector4();
    this.pyramide = new THREE.Frustum(); this.mat = new THREE.Matrix4();
  }

  redim(l, h) { this.cible.setSize(Math.max(4, Math.round(l * this.finesse)), Math.max(4, Math.round(h * this.finesse))); }

  /** Machine lente : reflet plus petit, une image sur deux, puis plus de reflet du tout. */
  alleger() { if (this.cadence > 1) this.actif = false; this.finesse = 0.25; this.cadence = 2; }

  voit(sphere) {
    this.camera.updateMatrixWorld();
    return this.pyramide.setFromProjectionMatrix(this.mat.multiplyMatrices(this.camera.projectionMatrix, this.camera.matrixWorldInverse)).intersectsSphere(sphere);
  }

  /** hauteur du plan ; surface : 'sol', 'eau' ou null ; caches : groupes inutiles dans ce reflet */
  maj(dt, hauteur, surface, caches = []) {
    const { u, camera, vue } = this;
    u.temps.value = (u.temps.value + dt) % 1000;
    const oui = this.actif && surface && camera.position.y > hauteur + 0.05;
    u.refletSol.value = oui && surface === 'sol' ? 1 : 0;
    u.refletEau.value = oui && surface === 'eau' ? 1 : 0;
    if (!oui) { this.derniere = null; return; }
    if (this.derniere === surface && this.tour++ % this.cadence) return;
    this.derniere = surface;

    camera.updateMatrixWorld();
    this.u.hauteurSol.value = hauteur;
    const miroir = (p) => p.setY(2 * hauteur - p.y);
    vue.position.copy(miroir(this.pos.setFromMatrixPosition(camera.matrixWorld)));
    camera.getWorldDirection(this.regard); this.regard.y *= -1;
    vue.up.set(0, 1, 0).applyQuaternion(camera.quaternion).reflect(HAUT);
    vue.lookAt(this.regard.add(vue.position));
    vue.near = camera.near; vue.far = camera.far;
    vue.updateMatrixWorld();
    vue.projectionMatrix.copy(camera.projectionMatrix);
    u.matReflet.value.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(vue.projectionMatrix).multiply(vue.matrixWorldInverse);
    // plan de coupe oblique : rien de ce qui est sous la surface ne remonte dans le reflet
    this.plan.setComponents(0, 1, 0, -hauteur).applyMatrix4(vue.matrixWorldInverse);
    const c = this.v4.set(this.plan.normal.x, this.plan.normal.y, this.plan.normal.z, this.plan.constant), e = vue.projectionMatrix.elements, q = this.q;
    q.set((Math.sign(c.x) + e[8]) / e[0], (Math.sign(c.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14]);
    c.multiplyScalar(2 / c.dot(q));
    e[2] = c.x; e[6] = c.y; e[10] = c.z + 1 - 0.003; e[14] = c.w;
    vue.projectionMatrixInverse.copy(vue.projectionMatrix).invert();

    const vus = caches.map((g) => g.visible);
    caches.forEach((g) => { g.visible = false; });
    const avant = this.rendu.getRenderTarget();
    this.rendu.setRenderTarget(this.cible);
    this.rendu.clear();
    this.rendu.render(this.scene, vue);
    this.rendu.setRenderTarget(avant);
    caches.forEach((g, i) => { g.visible = vus[i]; });
  }

  /** Dalles humides : flaques nettes dans les creux, pierre luisante autour. */
  mouiller(o, inondation = 0) {
    o.layers.set(HORS_REFLET);
    const m = o.material;
    if (m.userData.mouille) return;
    m.userData.mouille = true;
    m.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, this.u, { inondation: { value: inondation } });
      sh.vertexShader = 'varying vec3 vMonde; varying vec4 vReflet; uniform mat4 matReflet;\n' + sh.vertexShader.replace('#include <project_vertex>', `#include <project_vertex>
        vec4 mondeM = modelMatrix * vec4(transformed, 1.); vMonde = mondeM.xyz; vReflet = matReflet * mondeM;`);
      sh.fragmentShader = `varying vec3 vMonde; varying vec4 vReflet; uniform sampler2D tReflet; uniform float refletSol, inondation, hauteurSol;\n${BRUIT}\n` + sh.fragmentShader
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
          float plat = step(.9, inverseTransformDirection(nonPerturbedNormal, viewMatrix).y) * step(abs(vMonde.y - hauteurSol), .2);
          float creuxM = bm(vMonde.xz * .34 + 3.7) * .68 + bm(vMonde.xz * 1.15) * .32 + inondation;
          float flaque = smoothstep(.57, .66, creuxM) * plat, humide = smoothstep(.3, .6, creuxM) * plat;
          normal = normalize(mix(normal, nonPerturbedNormal, flaque * .93));
          roughnessFactor = mix(mix(roughnessFactor, .5, humide), .1, flaque);
          diffuseColor.rgb *= 1. - .22 * humide - .3 * flaque;`)
        .replace('#include <opaque_fragment>', `
          vec3 nMonde = inverseTransformDirection(normal, viewMatrix);
          float rasant = pow(1. - saturate(dot(normalize(vViewPosition), nonPerturbedNormal)), 4.);
          vec3 reflet = texture2D(tReflet, vReflet.xy / vReflet.w + nMonde.xz * .05, mix(3.6, .2, flaque)).rgb;
          outgoingLight = min(outgoingLight, vec3(6.)); // un feu dans une flaque ne doit pas saturer le halo
          outgoingLight = mix(outgoingLight, min(reflet, vec3(6.)), refletSol * plat * mix(.1 + .3 * humide, .92, flaque) * (.14 + .86 * rasant));
          #include <opaque_fragment>`);
    };
    m.customProgramCacheKey = () => 'dalle-mouillee';
    m.needsUpdate = true;
  }

  /** Eau du loch : prof est la profondeur en chaque sommet. */
  matiereEau() {
    return new THREE.ShaderMaterial({
      transparent: true, fog: true,
      uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog), ...this.u, tVagues: { value: motif('vagues') } },
      vertexShader: `attribute float prof; uniform mat4 matReflet; varying float vProf; varying vec3 vMonde; varying vec4 vReflet;
        #include <fog_pars_vertex>
        void main(){ vec4 p = modelMatrix * vec4(position, 1.); vMonde = p.xyz; vProf = prof; vReflet = matReflet * p;
          vec4 mvPosition = viewMatrix * p; gl_Position = projectionMatrix * mvPosition;
          #include <fog_vertex>
        }`,
      fragmentShader: `uniform sampler2D tReflet, tVagues; uniform float temps, refletEau, eclatLune; uniform vec3 versLune; varying float vProf; varying vec3 vMonde; varying vec4 vReflet;
        #include <fog_pars_fragment>
        void main(){
          vec3 r = cameraPosition - vMonde; float loin = length(r); r /= loin;
          vec2 p = vMonde.xz;
          vec2 o = texture2D(tVagues, p * .07 + vec2(temps * .008, temps * .005)).xy + texture2D(tVagues, p * .19 - vec2(temps * .011, -temps * .014)).xy - 1.;
          o *= .55 / (1. + loin * .03);
          vec3 n = normalize(vec3(o.x * .35, 1., o.y * .35));
          float f = .03 + .97 * pow(1. - max(dot(r, n), 0.), 4.);
          vec3 ciel = mix(vec3(.05, .06, .13), vec3(.02, .025, .07), n.y * r.y);
          vec3 reflet = mix(ciel, texture2D(tReflet, vReflet.xy / vReflet.w + o * vec2(.045, .09), .4).rgb, refletEau);
          vec3 c = mix(vec3(.006, .014, .02), reflet, clamp(f * 1.15 + .12, 0., 1.));
          c += vec3(.75, .85, 1.) * pow(max(dot(n, normalize(versLune + r)), 0.), 900.) * 2.2 * eclatLune;  // la lune scintille sur les rides
          gl_FragColor = vec4(c, smoothstep(.0, .4, vProf));
          #include <fog_fragment>
        }`,
    });
  }
}
const HAUT = new THREE.Vector3(0, 1, 0);
