// Modèles réalistes : personnages animés (ara3d / MakeHuman, CC0) et mobilier (Poly Haven, CC0).
import * as THREE from 'three';
import * as SkeletonUtils from 'three/examples/jsm/utils/SkeletonUtils.js';
import comte from '../assets/persos/comte.glb';
import chasseur from '../assets/persos/chasseur.glb';
import biche from '../assets/foret/biche.glb';
import cerf from '../assets/foret/cerf.glb';
import loup from '../assets/foret/loup.glb';
import renard from '../assets/foret/renard.glb';
import fougere from '../assets/foret/fougere.glb';
import rocher from '../assets/foret/rocher.glb';
import souche from '../assets/foret/souche.glb';
import tronc from '../assets/foret/tronc.glb';
import m0 from '../assets/objets/Chandelier_03.glb';
import m1 from '../assets/objets/GothicCabinet_01.glb';
import m2 from '../assets/objets/GothicCommode_01.glb';
import m3 from '../assets/objets/brass_candleholders.glb';
import m4 from '../assets/objets/brass_goblets.glb';
import m5 from '../assets/objets/dining_chair_02.glb';
import m6 from '../assets/objets/gothic_statue.glb';
import m7 from '../assets/objets/kite_shield.glb';
import m9 from '../assets/objets/lion_head.glb';
import m10 from '../assets/objets/marble_bust_01.glb';
import m11 from '../assets/objets/ornate_mirror_01.glb';
import m12 from '../assets/objets/street_rat.glb';
import m13 from '../assets/objets/treasure_chest.glb';
import m14 from '../assets/objets/vintage_grandfather_clock_01.glb';
import m15 from '../assets/objets/wine_barrel_01.glb';
import m16 from '../assets/objets/wooden_crate_02.glb';

const FICHIERS = { comte, chasseur, biche, cerf, loup, renard, fougere, rocher, souche, tronc, Chandelier_03: m0, GothicCabinet_01: m1, GothicCommode_01: m2, brass_candleholders: m3, brass_goblets: m4, dining_chair_02: m5, gothic_statue: m6, kite_shield: m7, lion_head: m9, marble_bust_01: m10, ornate_mirror_01: m11, street_rat: m12, treasure_chest: m13, vintage_grandfather_clock_01: m14, wine_barrel_01: m15, wooden_crate_02: m16 };

export async function chargerModeles(chargeur) {
  // les textures passent par <img>, autorisé partout (fetch de blob: ne l'est pas toujours)
  window.createImageBitmap = undefined;
  const paires = await Promise.all(Object.entries(FICHIERS).map(async ([nom, octets]) => {
    const gltf = await chargeur.parseAsync(octets().buffer, '');
    gltf.scene.traverse((o) => {
      if (!o.isMesh) return;
      o.receiveShadow = true;
      o.castShadow = true;
      if (o.isSkinnedMesh) o.frustumCulled = false;
    });
    return [nom, gltf];
  }));
  return Object.fromEntries(paires);
}

export function poserObjets(scene, modeles, liste) {
  const lustres = [], tous = [];
  for (const { id, p, r, s } of liste) {
    const o = modeles[id].scene.clone(true);
    o.position.set(...p);
    o.rotation.y = r;
    o.scale.set(...s);
    scene.add(o);
    tous.push(o);
    if (/goblet|candle|mirror|shield/.test(id)) o.traverse((c) => { c.castShadow = false; });
    if (id.startsWith('Chandelier')) {
      o.traverse((c) => { c.castShadow = false; });
      lustres.push(o);
    }
  }
  return { lustres, tous };
}

export function creerPerso(gltf) {
  const o = new THREE.Group();
  const corps = SkeletonUtils.clone(gltf.scene);
  o.add(corps);
  const mixer = new THREE.AnimationMixer(corps);
  let actuel = null;
  const perso = {
    o, mixer,
    jouer(nom, vitesse = 1, uneFois = false) {
      const clip = gltf.animations.find((a) => a.name.startsWith(nom));
      const action = mixer.clipAction(clip);
      action.timeScale = vitesse;
      if (action === actuel) return;
      action.reset();
      action.setLoop(uneFois ? THREE.LoopOnce : THREE.LoopRepeat);
      action.clampWhenFinished = uneFois;
      action.play();
      if (actuel) actuel.crossFadeTo(action, 0.18, false);
      actuel = action;
    },
    // accroche un objet à un os, dans la pose de repos
    accrocher(objet, os) {
      o.add(objet);
      o.updateMatrixWorld(true);
      corps.getObjectByName(os).attach(objet);
    },
    porterCape(modele) {
      const pivot = new THREE.Group(), epaules = new THREE.Group();
      const tissu = modele.clone(true);
      tissu.traverse((c) => {
        if (!c.isMesh) return;
        c.material = c.material.clone();
        c.material.flatShading = false;
        c.material.color.multiplyScalar(0.55);
      });
      tissu.position.set(0, 0, 0);
      tissu.rotation.set(0, 0, 0);
      pivot.add(tissu);
      epaules.add(pivot);
      epaules.position.set(0, 1.47, -0.12);
      epaules.rotation.y = Math.PI;
      epaules.scale.set(0.68, 0.88, 0.62);
      perso.accrocher(epaules, 'Spine2');
      return pivot;
    },
    lanterne() {
      const l = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.2, 0.14), new THREE.MeshBasicMaterial({ color: 0xffb050 }));
      o.updateMatrixWorld(true);
      corps.getObjectByName('LeftHand').getWorldPosition(l.position);
      l.position.y -= 0.18;
      perso.accrocher(l, 'LeftHand');
      return perso;
    },
  };
  return perso;
}
