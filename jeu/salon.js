// Salon du garage : plateau tournant, boîtes à lumière et sol laqué où la voiture se reflète.
import * as THREE from 'three';

function boite(l, h, couleur, force, position, vers = [0, 0.5, 0]) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(l, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(couleur).multiplyScalar(force), side: THREE.DoubleSide }));
  m.position.set(...position);
  m.lookAt(...vers);
  return m;
}

export function creerSalon(pmrem) {
  // ce que la carrosserie reflète : un grand plafonnier, deux longues rampes et un contre-jour orangé
  const lumieres = new THREE.Scene();
  lumieres.background = new THREE.Color(0x07080c);
  lumieres.add(boite(3.6, 9, 0xffffff, 13, [0, 5.5, 0]), boite(10, 0.7, 0xdfe9ff, 20, [6, 2.4, 0]), boite(10, 0.7, 0xdfe9ff, 20, [-6, 2.4, 0]),
    boite(5, 1.6, 0xff9a4a, 6, [0, 2.2, -8]), boite(5, 1.8, 0xffffff, 9, [3.5, 3, 7]),
    boite(40, 40, 0x2a2c36, 1, [0, -0.6, 0], [0, 5, 0.001]));

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x08090d);
  scene.fog = new THREE.Fog(0x08090d, 9, 26);
  scene.environment = pmrem.fromScene(lumieres, 0.004).texture;
  const cle = new THREE.DirectionalLight(0xffffff, 2.6), contre = new THREE.DirectionalLight(0xff9a4a, 1.1);
  cle.position.set(3, 6, 5);
  contre.position.set(-3, 3, -6);
  scene.add(cle, contre);

  // laque sombre, à demi transparente : dessous, un double retourné de la voiture sert de reflet
  const sol = new THREE.Mesh(new THREE.CircleGeometry(26, 64).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ color: 0x0b0c11, transparent: true, opacity: 0.8 }));
  sol.renderOrder = -2;
  const anneau = new THREE.Mesh(new THREE.RingGeometry(3.35, 3.42, 96).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: new THREE.Color(0xff8a1e).multiplyScalar(2.2) }));
  anneau.position.y = 0.004;
  // ombre de contact
  const toile = document.createElement('canvas'), g = toile.getContext('2d');
  toile.width = toile.height = 128;
  g.filter = 'blur(9px)';
  g.fillStyle = '#000';
  g.fillRect(30, 20, 68, 88);
  const ombre = new THREE.Mesh(new THREE.PlaneGeometry(3.6, 6.4).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(toile), transparent: true, opacity: 0.9, depthWrite: false }));
  ombre.position.y = 0.006;
  ombre.renderOrder = -1;
  // rampes visibles au fond de la salle
  const fond = new THREE.Group();
  for (let k = -3; k <= 3; k++) fond.add(boite(0.07, 3.4, k ? 0x8fa6d8 : 0xff8a1e, k ? 1.1 : 2.4, [k * 2.6, 1.7, -9.5 + Math.abs(k) * 0.5]));
  const plateau = new THREE.Group();
  plateau.add(ombre);
  scene.add(sol, anneau, fond, plateau);

  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 80), cible = new THREE.Vector3(0, 0.55, 0);
  let voiture = null, reflet = null, angle = -0.7, avant = 0;
  return {
    scene, camera,
    get actif() { return !!voiture; },
    montrer(modele) {
      if (voiture) plateau.remove(voiture, reflet);
      voiture = reflet = null;
      if (!modele) return;
      voiture = modele.clone(true);
      voiture.position.set(0, 0, 0);
      voiture.rotation.set(0, 0, 0);
      voiture.getObjectByName('contact').visible = false; // le salon a sa propre ombre
      const mannequin = voiture.getObjectByName('conducteur');
      if (mannequin) mannequin.visible = false;
      reflet = voiture.clone(true);
      reflet.scale.y = -1;
      reflet.traverse((o) => { if (o.isMesh) o.renderOrder = -3; });
      plateau.add(voiture, reflet);
    },
    animer(temps, rapport) {
      angle += Math.min(0.05, Math.max(0, temps - avant)) * 0.28;
      avant = temps;
      plateau.rotation.y = angle;
      camera.aspect = rapport;
      const recul = rapport < 1 ? 19 : 9.6;   // en hauteur sur un téléphone, on s'éloigne
      Object.assign(scene.fog, { near: recul, far: recul + 17 });
      camera.position.set(0.4, 1.55, recul);
      camera.lookAt(cible.set(0, rapport < 1 ? -1.1 : 0.12, 0)); // la voiture au-dessus des cartes
      camera.updateProjectionMatrix();
    },
  };
}
