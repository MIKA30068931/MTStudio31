// Flou de mouvement : chaque pixel est étalé selon son déplacement réel depuis l'image précédente.
// 1. vitesses : la caméra (grâce à la profondeur) puis chaque voiture ; 2. vitesse dominante par
// pavé, pour que le flou déborde des contours ; 3. étalement qui tient compte de qui est devant.
// La voiture suivie par la caméra reste donc nette pendant que la rue file.
import * as THREE from 'three';
import { Pass, FullScreenQuad } from 'three/addons/postprocessing/Pass.js';

const COUCHE = 3, POSE = 0.016, MAXI = 0.034;   // calque des voitures, temps de pose (s), demi-étalement maximal
const PLEIN = 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }';
const BORNER = `uniform float uPose, uRapport;
  vec2 borner(vec2 d){ d *= uPose * .5; vec2 e = d * vec2(uRapport, 1.); float l = length(e); return l > ${MAXI} ? d * ${MAXI} / l : d; }`;

export function creerFlou(camera, scene) {
  const options = { type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false };
  const cible = new THREE.WebGLRenderTarget(4, 4, { ...options, depthBuffer: true }), paves = new THREE.WebGLRenderTarget(4, 4, options);
  const uPose = { value: 0 }, uRapport = { value: 1 }, uProfondeur = { value: null };
  const uVP = { value: new THREE.Matrix4() }, uAvant = { value: new THREE.Matrix4() }, uInverse = { value: new THREE.Matrix4() };
  const uObjet = { value: new THREE.Matrix4() }, uTaille = { value: new THREE.Vector2() };

  const decor = new FullScreenQuad(new THREE.ShaderMaterial({
    uniforms: { uPose, uRapport, uProfondeur, uAvant, uInverse }, depthTest: false, depthWrite: false, vertexShader: PLEIN,
    fragmentShader: `uniform sampler2D uProfondeur; uniform mat4 uAvant, uInverse; varying vec2 v; ${BORNER}
      void main(){
        float z = texture2D(uProfondeur, v).x;
        vec4 m = uInverse * vec4(vec3(v, z) * 2. - 1., 1.); m /= m.w;
        vec4 a = uAvant * m;
        vec2 d = a.w > .05 ? v - (a.xy / a.w * .5 + .5) : vec2(0.);
        gl_FragColor = vec4(borner(d), z, 1.); }`,
  }));
  const objet = new THREE.ShaderMaterial({
    uniforms: { uPose, uRapport, uProfondeur, uVP, uObjet, uTaille }, side: THREE.DoubleSide,
    vertexShader: `uniform mat4 uVP, uObjet; varying vec4 a, b;
      void main(){ vec4 m = modelMatrix * vec4(position, 1.); b = uVP * m; a = uObjet * m; gl_Position = b; }`,
    fragmentShader: `uniform sampler2D uProfondeur; uniform vec2 uTaille; varying vec4 a, b; ${BORNER}
      float loin(float z){ return .3 * 1500. / (1500. - z * 1499.7); }
      void main(){
        // cachée par un mur ou une autre voiture : le décor garde sa propre vitesse
        if (loin(gl_FragCoord.z) > loin(texture2D(uProfondeur, gl_FragCoord.xy / uTaille).x) * 1.015 + .12) discard;
        vec2 d = a.w > .05 ? (b.xy / b.w - a.xy / a.w) * .5 : vec2(0.);
        gl_FragColor = vec4(borner(d), gl_FragCoord.z, 1.); }`,
  });
  const dominer = new FullScreenQuad(new THREE.ShaderMaterial({
    uniforms: { tVitesse: { value: cible.texture }, uPas: { value: new THREE.Vector2() }, uRapport }, depthTest: false, depthWrite: false, vertexShader: PLEIN,
    fragmentShader: `uniform sampler2D tVitesse; uniform vec2 uPas; uniform float uRapport; varying vec2 v;
      void main(){ vec2 m = vec2(0.); float g = 0.;
        for (int y = -5; y <= 5; y++) for (int x = -5; x <= 5; x++) {
          vec2 d = texture2D(tVitesse, clamp(v + vec2(x, y) * uPas * .3, 0., 1.)).xy; float l = length(d * vec2(uRapport, 1.));
          if (l > g) { g = l; m = d; } }
        gl_FragColor = vec4(m, 0., 1.); }`,
  }));
  const etaler = new FullScreenQuad(new THREE.ShaderMaterial({
    defines: { N: 12 }, depthTest: false, depthWrite: false, vertexShader: PLEIN,
    uniforms: { tDiffuse: { value: null }, tVitesse: { value: cible.texture }, tPaves: { value: paves.texture }, uRapport },
    fragmentShader: `uniform sampler2D tDiffuse, tVitesse, tPaves; uniform float uRapport; varying vec2 v;
      float loin(float z){ return .3 * 1500. / (1500. - z * 1499.7); }
      float devant(float a, float b){ return clamp(1. - (a - b) / (.02 * min(a, b) + .15), 0., 1.); }
      float lumi(vec3 e){ return dot(e, vec3(.2126, .7152, .0722)) * 3.; }
      float cone(float d, float l){ return clamp(1. - d / max(l, 1e-5), 0., 1.); }
      float plein(float d, float l){ return 1. - smoothstep(.95 * l, 1.05 * l + 1e-5, d); }
      void main(){
        vec4 c = texture2D(tDiffuse, v);
        vec2 r = vec2(uRapport, 1.);
        float j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715))));
        vec2 dir = texture2D(tPaves, v + (j - .5) * .012).xy;
        if (length(dir * r) < .0009) { gl_FragColor = c; return; }
        vec3 ici = texture2D(tVitesse, v).xyz; float zi = loin(ici.z), li = length(ici.xy * r), total = length(dir * r);
        float w = 1. / (1. + li * float(N) * 60.); w /= 1. + lumi(c.rgb); vec3 s = c.rgb * w;
        for (int i = 0; i < N; i++) {
          float t = (float(i) + j) / float(N) * 2. - 1.;
          vec2 p = clamp(v + dir * t, .001, .999);
          vec3 o = texture2D(tVitesse, p).xyz; float zo = loin(o.z), lo = length(o.xy * r), d = abs(t) * total;
          float k = devant(zo, zi) * cone(d, lo) + devant(zi, zo) * cone(d, li) + plein(d, lo) * plein(d, li) * 2.;
          vec3 e = texture2D(tDiffuse, p).rgb; k /= 1. + lumi(e); // un éclat isolé ne laisse pas de trait
          s += e * k; w += k;
        }
        gl_FragColor = vec4(s / w, c.a); }`,
  }));

  // ---------------------------------------------------------- voitures suivies
  const voitures = new Map();
  const inverse = new THREE.Matrix4(), ici = new THREE.Vector3(), avant = new THREE.Vector3();
  const vpAvant = new THREE.Matrix4(), vp = new THREE.Matrix4(), oeilAvant = new THREE.Vector3(), axeAvant = new THREE.Vector3(), axe = new THREE.Vector3();
  let connu = false, precedent = 0, disque;

  // jante floue : les rayons se fondent en un voile métallique strié
  function toile() {
    const c = document.createElement('canvas'), g = c.getContext('2d');
    c.width = c.height = 256;
    for (let r = 127; r > 20; r -= 1) {
      const t = r / 127, l = 78 + 40 * Math.sin(t * 9) + 22 * Math.sin(r * 1.9) + 12 * Math.sin(r * 4.7);
      g.strokeStyle = `rgba(${l},${l + 3},${l + 8},${0.62 + 0.2 * Math.sin(t * 7 + 1)})`;
      g.lineWidth = 1.6;
      g.beginPath();
      g.arc(128, 128, r, 0, 7);
      g.stroke();
    }
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 4;
    return t;
  }
  function suivreVoiture(modele, roues, rayon) {
    const objetAvant = new THREE.Matrix4();
    modele.traverse((o) => {
      if (!o.isMesh || o.name === 'contact') return;
      o.layers.enable(COUCHE);
      o.onBeforeRender = (r, s, c, g, m) => {
        if (m !== objet) return;
        uObjet.value.copy(objetAvant);
        m.uniformsNeedUpdate = true;
      };
    });
    disque ??= { forme: new THREE.CircleGeometry(1, 40).rotateY(Math.PI / 2), matiere: new THREE.MeshStandardMaterial({ name: 'jante_floue', map: toile(), metalness: 0.75, roughness: 0.42, transparent: true, depthWrite: false, side: THREE.DoubleSide }) };
    const matiere = disque.matiere.clone();
    const voiles = roues.map((roue) => {
      if (!roue) return null;
      const m = new THREE.Mesh(disque.forme, matiere);
      m.position.x = Math.sign(roue.position.x) * 0.158;
      m.scale.setScalar(rayon * 0.655);
      m.visible = false;
      roue.add(m);
      return m;
    });
    voitures.set(modele, { objetAvant, place: new THREE.Matrix4(), connue: false, roues, voiles, matiere, angle: 0 });
  }

  // à appeler avant de dessiner : durée écoulée, voiles des jantes
  function preparer(temps) {
    const dt = temps - precedent;
    precedent = temps;
    uPose.value = dt > 0.0005 && dt < 0.2 ? POSE / dt : 0;
    for (const [modele, v] of voitures) {
      const roue = v.roues[2] ?? v.roues[0];
      if (!roue) continue;
      const tour = uPose.value ? Math.abs(roue.rotation.x - v.angle) / dt : v.tour ?? 0;
      v.angle = roue.rotation.x;
      v.tour = tour;
      const a = Math.min(1, Math.max(0, (tour - 10) / 32)), vue = a > 0.02 && modele.position.distanceToSquared(camera.position) < 4900;
      v.matiere.opacity = a * a * (3 - 2 * a);
      v.voiles.forEach((m) => { if (m) m.visible = vue; });
    }
  }

  const capture = new Pass();
  capture.needsSwap = false;
  capture.setSize = (l, h) => {
    cible.setSize(Math.ceil(l / 2), Math.ceil(h / 2));
    paves.setSize(Math.ceil((l / h) * 20), 20);
    dominer.material.uniforms.uPas.value.set(1 / paves.width, 1 / paves.height);
    uTaille.value.set(cible.width, cible.height);
    uRapport.value = l / h;
  };
  capture.render = (rendu, ecrire, lire) => {
    vp.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    ici.setFromMatrixPosition(camera.matrixWorld);
    camera.getWorldDirection(axe);
    // changement de plan : pas de flou entre deux cadrages
    const coupe = !connu || ici.distanceTo(oeilAvant) > 6 || axe.dot(axeAvant) < 0.94;
    uVP.value.copy(vp);
    uInverse.value.copy(vp).invert();
    uAvant.value.copy(coupe ? vp : vpAvant);
    uProfondeur.value = lire.depthTexture;
    for (const [modele, v] of voitures) {
      if (!modele.parent) { voitures.delete(modele); v.matiere.dispose(); continue; }
      ici.setFromMatrixPosition(modele.matrixWorld);
      avant.setFromMatrixPosition(v.place);
      if (coupe) v.objetAvant.copy(vp);
      else if (!v.connue || ici.distanceTo(avant) > 6) v.objetAvant.copy(vpAvant);
      else v.objetAvant.copy(vpAvant).multiply(v.place).multiply(inverse.copy(modele.matrixWorld).invert());
      v.place.copy(modele.matrixWorld);
      v.connue = true;
    }
    const cibleAvant = rendu.getRenderTarget(), auto = rendu.autoClear, fond = scene.background, masque = camera.layers.mask;
    rendu.autoClear = false;
    rendu.setRenderTarget(cible);
    rendu.clear();
    decor.render(rendu);
    scene.background = null;
    scene.overrideMaterial = objet;
    scene.matrixWorldAutoUpdate = false;
    rendu.shadowMap.autoUpdate = false;
    camera.layers.set(COUCHE);
    rendu.render(scene, camera);
    camera.layers.mask = masque;
    rendu.shadowMap.autoUpdate = true;
    scene.matrixWorldAutoUpdate = true;
    scene.overrideMaterial = null;
    scene.background = fond;
    rendu.setRenderTarget(paves);
    dominer.render(rendu);
    rendu.setRenderTarget(cibleAvant);
    rendu.autoClear = auto;
    vpAvant.copy(vp);
    oeilAvant.setFromMatrixPosition(camera.matrixWorld);
    axeAvant.copy(axe);
    connu = true;
  };
  const flou = new Pass();
  flou.render = function (rendu, ecrire, lire) {
    etaler.material.uniforms.tDiffuse.value = lire.texture;
    rendu.setRenderTarget(this.renderToScreen ? null : ecrire);
    etaler.render(rendu);
  };
  return {
    capture, flou, suivreVoiture, preparer,
    activer(oui) { capture.enabled = flou.enabled = oui; if (!oui) connu = false; },
    finesse(n) { etaler.material.defines.N = n; etaler.material.needsUpdate = true; },
  };
}
