// Pelage des animaux : la peau, puis des couches de poils couchés dans le sens naturel.
// L'attribut _poil (blender/affiner_animaux.py) donne en chaque point le sens et la longueur du poil.
import * as THREE from 'three';
import { reliefProjete } from './relief.js';

const BRUIT = `
  float hp(vec3 p){ p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
  float bp(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
    return mix(mix(mix(hp(i), hp(i+vec3(1,0,0)), f.x), mix(hp(i+vec3(0,1,0)), hp(i+vec3(1,1,0)), f.x), f.y),
      mix(mix(hp(i+vec3(0,0,1)), hp(i+vec3(1,0,1)), f.x), mix(hp(i+vec3(0,1,1)), hp(i+vec3(1,1,1)), f.x), f.y), f.z); }
`;

/** unite : longueur d'un mètre dans le repère du modèle. */
function matiere(unite, couches) {
  const m = new THREE.MeshLambertMaterial({ vertexColors: true, side: couches ? THREE.FrontSide : THREE.DoubleSide });
  m.onBeforeCompile = (sh) => {
    sh.uniforms.metre = { value: 1 / unite }; // un seul programme pour toutes les espèces
    sh.vertexShader = `uniform float metre; attribute vec3 _poil;${couches ? 'attribute float couche;' : ''}
      varying vec3 vRacine, vPeau; varying float vH, vL;\n` + sh.vertexShader
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        vRacine = position * metre;
        vPeau = normal;
        vL = length(_poil) * metre;
        vH = ${couches ? 'couche' : '0.'};
        ${couches ? 'transformed += normal * length(_poil) * couche * (.62 - .22 * couche) + _poil * couche * couche * .85;' : ''}`);
    sh.fragmentShader = `varying vec3 vRacine, vPeau; varying float vH, vL;\n${BRUIT}` + sh.fragmentShader
      .replace('#include <color_fragment>', `#include <color_fragment>
        float loin = smoothstep(9., 26., length(vViewPosition));
        float meche = bp(vRacine * 42.), teinte = bp(vRacine * 11.);
        ${couches ? `
          if (vL < .0025) discard;
          vec3 g = vRacine * mix(300., 190., smoothstep(.02, .07, vL));
          g = mat3(.36, .48, -.8, -.8, .6, 0., .48, .64, .6) * g + 1.7 * vec3(bp(vRacine * 60.), bp(vRacine * 60. + 7.), bp(vRacine * 60. + 13.));
          vec3 c = floor(g);
          float fin = clamp(1.6 - length(fwidth(g)) * .7, 0., 1.);   // de loin, on ne distingue plus les brins
          float brin = hp(c), haut = .35 + .65 * fract(brin * 7.31);
          haut *= .72 + .5 * meche;                       // mèches inégales
          vec3 e = fract(g) - .5, pn = mat3(.36, .48, -.8, -.8, .6, 0., .48, .64, .6) * normalize(vPeau);
          float r = length(e - pn * dot(e, pn));         // écart au brin, mesuré le long de la peau
          if (vH > haut || r > .62 * (1. - .75 * vH / haut) + .06) discard;
          diffuseColor.rgb *= mix(.95, .42 + .95 * vH, .35 + .65 * fin) * (1. + .56 * fin * (brin - .5));
        ` : 'diffuseColor.rgb *= mix(mix(1., .5, smoothstep(.003, .012, vL)), .8 + .3 * meche, loin);'}
        diffuseColor.rgb *= .80 + .28 * meche + .24 * teinte;`)
      // liseré : la lumière accroche la pointe des poils
      .replace('#include <opaque_fragment>', `
        float bord = pow(1. - abs(dot(normalize(normal), normalize(vViewPosition))), 3.);
        outgoingLight *= vec3(.94, 1.06, 1.02) * (1.5 + bord * ${couches ? '1.1 * vH' : '.5'});
        #include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => `pelage${couches}`;
  return m;
}

/** Les couleurs sont enregistrées en racine carrée (plus fin dans les sombres). */
function couleurs(geo) {
  if (geo.userData.lineaire) return;
  const a = geo.attributes.color, t = new Float32Array(a.count * 3);
  for (let i = 0; i < a.count; i++) for (let k = 0; k < 3; k++) t[i * 3 + k] = a.getComponent(i, k) ** 2;
  geo.setAttribute('color', new THREE.BufferAttribute(t, 3));
  geo.userData.lineaire = true;
}

/** Prépare un modèle chargé ; à faire une fois par espèce. */
export function preparerPelage(gltf) {
  let unite = 1; // unités du maillage par mètre
  gltf.scene.traverse((o) => { if (o.userData.unite) unite = 1 / o.userData.unite; });
  const peau = reliefProjete(matiere(unite, false), 'poil', 5 / unite, 0.9), poils = matiere(unite, true);
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    couleurs(o.geometry);
    const nom = o.material.name;
    if (nom === 'poil') {
      o.material = peau;
    } else if (nom === 'oeil') {
      // la nuit, l'œil des bêtes renvoie la lumière vers celui qui regarde
      o.material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.06, metalness: 0 });
      o.material.onBeforeCompile = (sh) => {
        sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
          float face = max(0., dot(normalize(normal), normalize(vViewPosition)));
          totalEmissiveRadiance += vec3(.55, .62, .22) * pow(face, 9.) * smoothstep(3., 9., length(vViewPosition)) * .9;`);
      };
    } else {
      o.material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.62, metalness: 0 });
      reliefProjete(o.material, 'poil', 4 / unite, 0.9); // bois du cerf
    }
  });
  return poils;
}

/** Ajoute les couches de poils à un animal ; renvoie le réglage de densité selon la distance. */
export function poserPoils(corps, poils, nb) {
  const peaux = [], manteaux = [];
  corps.traverse((o) => { if (o.isSkinnedMesh && o.geometry.attributes._poil) peaux.push(o); });
  for (const p of peaux) {
    const g = new THREE.InstancedBufferGeometry();
    g.index = p.geometry.index;
    for (const [k, a] of Object.entries(p.geometry.attributes)) g.setAttribute(k, a);
    // couches rangées pour qu'un nombre réduit reste bien réparti
    const h = [];
    for (let pas = nb; pas >= 1; pas = Math.floor(pas / 2)) for (let i = pas; i <= nb; i += pas) if (!h.includes(i)) h.push(i);
    g.setAttribute('couche', new THREE.InstancedBufferAttribute(new Float32Array(h.map((i) => i / nb)), 1));
    g.instanceCount = nb;
    const m = new THREE.SkinnedMesh(g, poils);
    m.bind(p.skeleton, p.bindMatrix);
    m.position.copy(p.position); m.quaternion.copy(p.quaternion); m.scale.copy(p.scale);
    m.receiveShadow = true;
    m.frustumCulled = false;
    m.castShadow = false;
    m.layers.set(1); // le reflet se contente de la peau
    p.parent.add(m);
    manteaux.push(m);
  }
  return (d) => {
    const n = d < 7 ? nb : d < 13 ? Math.ceil(nb / 2) : d < 26 ? Math.ceil(nb / 4) : 0;
    for (const m of manteaux) { m.visible = n > 0; m.geometry.instanceCount = n; }
  };
}
