// Défis 8 à 16 : duels, domination, bal masqué, village à défendre, et les épreuves « hardcore ».
import * as THREE from 'three';
import { PUITS, FEU_CAMP, HERBES } from './lieux.js';
import { creerFlamme } from './flammes.js';
import { ETAGE, bloque } from './etages.js';
import { texturer } from './ambiance.js';
import { COULEURS_BAL, ecart } from './figurants.js';
import { foule, flaner, herse, PLACE, RUELLES } from './epreuves1.js';

const alea = (a, b) => a + Math.random() * (b - a), pris = (l) => l[Math.floor(Math.random() * l.length)];
const fer = (c = 0x8a8f98) => ({ metalness: 0.8, roughness: 0.35, color: c });
/** Les corps se défont en cendres ; tant qu'ils sont là, un regard suffit à les trouver. */
function cendres(E, dt, duree = 4, temoins = []) {
  for (const c of [...E.corps]) {
    const age = E.t - c.mortA;
    if (age < duree) for (const f of temoins) if (E.voit(f, c, (f.vue || 8) + 1)) return f;
    if (age > duree - 0.6) { if (!c.cendre) { c.cendre = 1; E.fumer(c.x, c.y, c.z, 0.7, 1.4, 0x3a3440); } c.enfonce = (c.enfonce || 0) + dt * 0.7; }
    if (age > duree + 1) { E.figurants.retirer(c); E.corps.splice(E.corps.indexOf(c), 1); }
  }
  return null;
}

export const EPREUVES = [
  // ------------------------------------------------------------------ 8
  {
    id: 'purjus', cat: 2, titre: 'Vampire « pur jus »', lieu: 'La terrasse du donjon, sous la pleine lune',
    resume: 'Maître Corvin a scellé vos pouvoirs. Griffes, parades, esquives : tuez-le à mains nues.',
    scene: 'Le chasseur plante son totem : votre magie se brise en chaînes. Il ne vous reste que vos griffes. Et les colonnes, déjà fissurées.',
    consigne: 'Griffez (E). Quand sa lame s’élève, bondissez (C) ou griffez au dernier instant pour parer. Attirez sa charge contre une colonne.',
    look: 'terrasse', depart: { x: 0, y: ETAGE, z: 11.4, angle: 0, sang: 100 }, plan: [[-13, 9, 12], [10, 8, 13], [0, 6.6, 16.5]],
    interdits: { vol: 'Le totem boit votre magie : pas d’ailes.', hypnose: 'Le totem boit votre magie : pas d’hypnose.', brume: 'Le totem boit votre magie : pas de brume.' }, mortTexte: 'Maître Corvin essuie sa hallebarde.',
    installer(E) {
      const y = ETAGE, b = E.boss = E.pnj('boss', 0, 17.2, { y, cap: Math.PI, vue: 0, pv: 100 }); b.mordable = false; b.hypnotisable = false;
      E.totem = E.ajouter(new THREE.Group()); E.totem.position.set(-3.4, y, 18.2); // à l'écart : il ne cache pas le duel
      const bois = new THREE.MeshStandardMaterial({ color: 0x3a2418, roughness: 0.9 }), os = new THREE.MeshStandardMaterial({ color: 0x6e6656, roughness: 1 });
      E.totem.add(new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.14, 2.3, 7).translate(0, 1.15, 0), bois), new THREE.Mesh(new THREE.BoxGeometry(1, 0.12, 0.12).translate(0, 1.75, 0), bois), new THREE.Mesh(new THREE.SphereGeometry(0.17, 18, 14).scale(0.86, 1, 1.05).translate(0, 2.44, 0), os), new THREE.Mesh(new THREE.BoxGeometry(0.17, 0.13, 0.16).translate(0, 2.29, 0.06), os), ...[-1, 1].map((k) => new THREE.Mesh(new THREE.SphereGeometry(0.045, 10, 8).translate(k * 0.06, 2.43, 0.145), new THREE.MeshBasicMaterial({ color: 0x9040ff }))), new THREE.Mesh(new THREE.TorusGeometry(0.75, 0.025, 6, 40).rotateX(1.57).translate(0, 0.08, 0), new THREE.MeshBasicMaterial({ color: 0x9040ff })));
      for (const [x, z, r] of [[-7, 13, 0.3], [6.4, 17.2, -0.3], [-10.6, 17, 0.2], [11.4, 12.6, -0.15], [3.6, 11.3, 0.4], [-4.4, 19.2, -0.35]]) { E.boite(0xaab0ba, 0.07, 1.2, 0.02, x, y + 0.6, z, { ...fer(0xaab0ba), rz: r }); E.boite(0x8a6a2a, 0.34, 0.05, 0.05, x - r * 0.9, y + 1.12, z, { rz: r }); }
      E.colonnes = [[-8.6, 15.4], [8.6, 15.4]].map(([x, z]) => { const o = E.ajouter(new THREE.Group()), m = new THREE.MeshStandardMaterial({ color: 0x8a8494, roughness: 0.9 }); m.name = 'taille1'; for (let i = 0; i < 6; i++) { const t = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.52, 0.72, 14).translate(0, 0.36 + i * 0.74, 0), m); texturer(t); o.add(t); } o.position.set(x, y, z); return { x, z, o, oter: E.volumes([{ r: [x - 0.5, z - 0.5, x + 0.5, z + 0.5], b: y, h: y + 4.4, mur: false }]) }; });
      for (const [x, z] of [[-13, 12.4], [13.4, 18.4]]) for (let i = 0; i < 2; i++) { const t = E.ajouter(new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.5, 1.4, 14).rotateZ(1.57).rotateY(0.6 + i), new THREE.MeshStandardMaterial({ name: 'taille1', color: 0x7c7686, roughness: 0.9 }))); texturer(t); t.position.set(x + i * 1.3, y + 0.5, z + i * 0.8); }
      E.mode = 'approche'; E.tMode = 2; E.objectif('Brisez la garde de Maître Corvin.');
    },
    agir(E) {
      const { J, boss: b } = E;
      if (E.tGriffe > 0) return true;
      E.tGriffe = 0.42; J.morsure = 0.4; E.sons.jouer('siffle', { vitesse: 1.4 });
      const d = E.loin(b);
      if (E.final && d < 2.4) { E.boss.pv = 0; E.sons.jouer('lame', { vitesse: 0.6 }); E.eclat(b.x, b.y + 1.4, b.z, 0xd0d8e0, 24); E.tuer(b); E.J.eclair = 1; E.reussir('Vous brisez la hallebarde sur votre genou, puis l’homme. Pas une once de magie : rien que vos mains.'); return true; }
      if (b.elan > 0 && b.elan < 0.34 && d < 3) { E.pare = 0.4; E.dire('Parade !', 1); return true; }
      if (d < 2.3) { J.angle = Math.atan2(b.x - J.x, b.z - J.z); const fort = b.etourdi > 0; b.pv -= fort ? 4 : 2; E.sons.jouer('coup', { vol: 0.8 }); E.eclat(b.x, b.y + 1.4, b.z, 0xb00010, fort ? 12 : 6); if (fort) J.sang = Math.min(100, J.sang + 1.5); }
      return true;
    },
    maj(E, dt) {
      const { J, boss: b } = E; E.tGriffe = Math.max(0, (E.tGriffe || 0) - dt); E.totem.rotation.y += dt * 0.4; E.tMode -= dt;
      const d = E.loin(b), rage = b.pv < 50;
      if (b.etourdi > 0) { b.elan = 0; b.bras = null; } else if (E.mode === 'charge') {
        const v = 9.5 * dt; b.x += Math.sin(b.cap) * v; b.z += Math.cos(b.cap) * v; b.anime = 'Run'; b.cadence = 1.8;
        const c = E.colonnes.find((q) => !q.tombe && E.loin(b, q) < 1.3);
        if (c) { c.tombe = 1; c.oter(); b.pv -= 18; b.etourdi = 4.2; E.mode = 'approche'; E.tMode = 6; E.secousse = 0.6; E.sons.jouer('coup', { vol: 2, vitesse: 0.6 }); E.sons.jouer('pierre', { vol: 2, vitesse: 0.5 }); E.fumer(c.x, ETAGE, c.z, 1.6, 2.5); E.dire('La colonne s’abat sur lui ! Frappez !', 2.5); } else if (E.loin(b) < 1.5 && !(J.esquive > 0)) { E.mode = 'approche'; E.tMode = 4; E.blesser(20, 'Sa charge vous fauche.'); } else if (E.tMode < 0 || bloque(b.x, b.z, 0.5, undefined, b.y) || b.x < -17 || b.x > 17 || b.z < 10.2 || b.z > 20.4) { b.x -= Math.sin(b.cap) * v * 2; b.z -= Math.cos(b.cap) * v * 2; E.mode = 'approche'; E.tMode = 4; }
      } else if (E.mode === 'vise') { b.cap = Math.atan2(J.x - b.x, J.z - b.z); b.bras = 'garde'; if (E.tMode < 0) { b.bras = null; E.mode = E.apres; E.tMode = 1.7; if (E.mode === 'tir') { for (const k of rage ? [-0.16, 0, 0.16] : [0]) E.trait(b.x, b.y + 1.5, b.z, b.cap + k, { v: 19, degats: 12, texte: 'Un carreau béni !' }); E.sons.jouer('lame'); E.mode = 'approche'; E.tMode = rage ? 3 : 4.5; } else E.sons.jouer('grogne', { x: b.x, z: b.z, vitesse: 0.8 }); } } else {
        b.cap += ecart(Math.atan2(J.x - b.x, J.z - b.z) - b.cap) * Math.min(1, dt * (b.elan > 0 ? 1.5 : 6));
        if (!(b.elan > 0) && d > 2) E.figurants.aller(b, J.x, J.z, rage ? 3.6 : 2.6, dt);
        const r = E.frapper(b, dt, { portee: 2.7, degats: rage ? 20 : 16, elan: rage ? 0.6 : 0.8, repos: rage ? 1 : 1.5, texte: 'La hallebarde vous entaille.' });
        if (r === 'pare') E.dire('Sa garde est ouverte. Déchaînez-vous !', 1.6);
        if (E.tMode < 0 && !(b.elan > 0) && d > 3.6) { E.mode = 'vise'; E.tMode = 0.85; E.apres = Math.random() < 0.62 ? 'charge' : 'tir'; E.dire(E.apres === 'charge' ? 'Il va charger !' : 'Il arme son arbalète !', 1.1); }
      }
      if (b.pv <= 4 && !E.final) { E.final = true; b.pv = 4; b.etourdi = 60; b.marque = 0xff2030; E.J.eclair = 0.7; E.objectif('Sa garde est brisée. Approchez : brisez l’arme et l’homme (E).'); }
      b.marque = E.final ? 0xff2030 : b.elan > 0 ? 0xffffff : null;
      E.jauges.push(['Maître Corvin', b.pv / 100, '#b8bcc8']);
    },
  },
  // ------------------------------------------------------------------ 9
  {
    id: 'invisible', cat: 2, titre: 'Invisible de bout en bout', lieu: 'Le camp des chasseurs, dans la forêt',
    resume: 'Videz le camp entier : hypnose, brume, ombre. Pas un cri, pas une alerte.',
    scene: 'Tentes, miradors, un feu de garde. Six hommes. Le cor d’alarme est à portée de main : il ne doit jamais sonner.',
    consigne: 'La brume (V) traverse la palissade. Endormez (H), mordez par derrière (E), soufflez le feu central (E) pour plonger le camp dans le noir.',
    look: 'foret', depart: { x: -91.5, z: 63, angle: Math.PI / 2, sang: 90 }, plan: [[-94, 7, 50], [-84, 9, 46], [-74, 1, 63]],
    gain: 20, interdits: { vol: 'Un froissement d’ailes, et les arbalètes se lèvent.' },
    installer(E) {
      const g = (x, z, ronde, o) => E.pnj('soldat', x, z, { ronde, vue: 8, demi: 0.55, ...o });
      E.g = [g(-78, 59.6, [[-78, 59.6], [-70.4, 60.6], [-70.6, 65.4], [-77.6, 66.6]]), g(-70.6, 65.4, [[-70.6, 65.4], [-70.4, 60.6], [-78, 59.6], [-77.6, 66.6]]), g(-83, 63, [[-83, 60.6], [-83, 65.8]]), g(-65, 61, [[-65, 61], [-65, 66]]), g(-74, 65, null, { cap: Math.PI }), E.pnj('archer', -73.8, 57.6, { ronde: [[-78.6, 57.8], [-70.4, 57]], vue: 9, demi: 0.5 })];
      E.feu = creerFlamme(2, undefined, true); E.feu.position.set(FEU_CAMP.x, 0.3, FEU_CAMP.z); E.ajouter(E.feu); E.lueur = E.ajouter(new THREE.PointLight(0xff8a35, 40, 18, 1.6)); E.lueur.position.set(FEU_CAMP.x, 1.6, FEU_CAMP.z);
      E.ombres = HERBES.map((h) => [...h]); E.objectif('Sentinelles : 6. Les hautes herbes vous cachent.');
    },
    agir(E) {
      if (E.noir || E.loin(FEU_CAMP) > 3 || E.vivants.some((f) => E.loin(f) < 1.9)) return false;
      E.noir = 26; E.feu.visible = false; E.lueur.intensity = 0; E.sons.jouer('ailes'); E.sons.jouer('souffle', { vitesse: 0.5, vol: 2 }); E.fumer(FEU_CAMP.x, 0.3, FEU_CAMP.z, 1.4, 3);
      E.dire('« Qui a éteint le feu ? » — « Tais-toi… j’ai entendu quelque chose. »', 4); return true;
    },
    maj(E, dt) {
      if (E.noir > 0) { E.noir -= dt; E.J.look = 'nuitnoire'; if (E.noir <= 0) { E.J.look = 'foret'; E.noir = -1; E.feu.visible = true; E.lueur.intensity = 40; E.dire('Quelqu’un a rallumé le feu.', 2.5); } }
      for (const f of E.g) { if (f.mort) continue; f.vue = E.noir > 0 ? 2.6 : f.role === 'archer' ? 9 : 8; f.cone.scale.setScalar(E.noir > 0 ? 0.32 : 1); if (E.garder(f, dt, { v: E.noir > 0 ? 0.9 : 1.5 })) return E.echouer('Le cor sonne dans la nuit. Le camp est debout.'); }
      const vu = cendres(E, dt, 4.5, E.g.filter((f) => !f.mort));
      if (vu) { E.sons.jouer('cor', { x: vu.x, z: vu.z }); return E.echouer('Un corps, à la vue de tous. Le cor sonne.'); }
      const n = E.g.filter((f) => !f.mort).length; E.objectif(`Sentinelles : ${n}. ${E.noir > 0 ? `Le noir est à vous (${Math.ceil(E.noir)} s).` : 'Les corps se changent en cendres en quelques secondes.'}`);
      E.jauges.push(['Alerte', Math.max(0, ...E.g.filter((f) => !f.mort).map((f) => f.soupcon)), '#ffb040']);
      if (!n && !E.corps.length) E.reussir('Le camp est plongé dans un silence de mort. Aucun cri, aucune alerte. Au matin, on trouvera six manteaux vides.');
    },
  },
  // ------------------------------------------------------------------ 10
  {
    id: 'duelsol', cat: 2, titre: 'Le Duel au sol', lieu: 'Les ruelles de Kilbrae',
    resume: 'Traquez le renégat dans les venelles : pas d’envol, il lâche des fumigènes et ferme les herses derrière lui.',
    scene: 'Un brouillard empoisonné couvre les toits. Le renégat connaît chaque ruelle. Vous le traquerez à pied, dans la boue.',
    consigne: 'Courez (Maj) et rattrapez le renégat. Évitez ses fumigènes. Une herse vous barre la route ? Contournez, ou arrachez-la (E). Il finira dans une impasse.',
    look: 'poison', depart: { x: 66.6, z: 51.4, angle: -Math.PI / 2, sang: 100 }, plan: [[63, 5.4, 60.5], [64, 3.6, 58], [60.6, 1.4, 52], [60.3, 1.2, 66]],
    limite: 100, tard: 'Le renégat s’est évanoui dans la brume.', mortTexte: 'La dague du renégat était trempée d’argent.',
    interdits: { vol: 'La brume empoisonnée brûle les ailes au-dessus des toits !' }, enfreindre(E, p) { if (p === 'vol') E.blesser(12); },
    installer(E) {
      E.r = E.pnj('renegat', 62, 53, { vue: 0, pv: 5 }); E.r.mordable = false; E.r.hypnotisable = false; E.r.marque = 0x60ff90;
      E.route = [[60.3, 60.6], [60.3, 63.4], [60.3, 72.6], [70.5, 72.6], [70.6, 64], [80.6, 63.4], [83.4, 57], [83.4, 46.4], [80.3, 44], [80.3, 35.7], [70.4, 35.7], [70.4, 45.4], [61.4, 46.6], [60.6, 52], [48.4, 54.4], [48.4, 64], [48.4, 72.5]]; E.i = 0;
      E.herses = [[60.3, 66.5, 2.6, 3], [70.5, 67.4, 2.6, 5], [80.3, 39.6, 2.6, 10], [70.4, 39.6, 2.6, 12]].map(([x, z, l, i]) => ({ x, z, l, i }));
      const nuage = E.ajouter(new THREE.Group()); for (let i = 0; i < 46; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: E.fumee, color: 0x5a7a30, transparent: true, opacity: 0.3, depthWrite: false })); s.scale.setScalar(alea(9, 15)); s.position.set(alea(46, 94), alea(7.5, 11), alea(34, 74)); nuage.add(s); }
      E.nuage = nuage; E.objectif('Rattrapez le renégat.');
    },
    agir(E) {
      const h = E.herses.find((q) => q.g && !q.g.ouvert && E.loin(q) < 2);
      if (h) { h.tire = (h.tire || 0) + 1; E.J.morsure = 0.3; E.sons.jouer('grille', { vitesse: 1.3 }); if (h.tire >= 3) { h.g.ouvrir(); E.dire('Vous arrachez la herse de ses gonds.', 1.5); } return true; }
      const r = E.r; if (E.tGriffe > 0) return true;
      E.tGriffe = 0.45; E.J.morsure = 0.4; E.sons.jouer('siffle', { vitesse: 1.4 });
      if (E.loin(r) < 2.2) {
        if (r.elan > 0 && r.elan < 0.3) { E.pare = 0.4; return true; }
        if (!E.accule && r.elanFuite > 0) return true;
        r.pv = Math.max(E.accule ? 0 : 3, r.pv - 1); r.etourdi = E.accule ? 0.3 : 0; E.sons.jouer('coup'); E.eclat(r.x, r.y + 1.3, r.z);
        if (r.pv <= 0) { E.tuer(r); E.reussir('Au fond de l’impasse, le silence revient. Vous n’avez pas quitté le pavé une seule fois.'); } else if (!E.accule) { E.fumer(r.x, r.y, r.z, 1.7, 5); r.elanFuite = 2; E.dire('Il vous échappe dans la fumée !', 1.6); }
      }
      return true;
    },
    maj(E, dt) {
      const { J, r } = E; E.tGriffe = Math.max(0, (E.tGriffe || 0) - dt); E.nuage.rotation.y = Math.sin(E.t * 0.05) * 0.03;
      J.frein = 1; for (const f of E.fumees || []) if (E.loin(f) < f.r + 0.5) { J.frein = 0.42; E.livre.soif(0.25); }
      if (J.frein === 1) E.livre.soif(0);
      for (const h of E.herses) h.g?.maj(dt);
      const d = E.loin(r);
      if (!E.accule) {
        r.elanFuite = Math.max(0, (r.elanFuite || 0) - dt);
        const v = r.elanFuite > 0 ? 8.5 : d < 5 ? 6.4 : d < 14 ? 5.6 : 4.2;
        if (E.figurants.aller(r, ...E.route[E.i], v, dt) < 0.9) {
          const h = E.herses.find((q) => q.i === E.i && !q.g); if (h && d > 2.4) h.g = herse(E, h.x, h.z, h.l);
          if (++E.i >= E.route.length) { E.accule = true; r.pv = Math.max(3, r.pv); E.objectif('Une impasse ! Il tire sa dague. Finissez-en (E, bond : C).'); E.dire('« Alors viens, sangsue ! »', 2.5); }
        }
        if ((E.tFumi = (E.tFumi ?? 5) - dt) < 0 && d < 12) { E.tFumi = 6.5; E.fumer(r.x, r.y, r.z, 1.9, 6); E.sons.jouer('brule', { x: r.x, z: r.z, vol: 0.6 }); }
      } else if (!r.mort) {
        r.cap += ecart(Math.atan2(J.x - r.x, J.z - r.z) - r.cap) * Math.min(1, dt * 7);
        if (!(r.elan > 0) && !(r.etourdi > 0) && d > 1.5) E.figurants.aller(r, J.x, J.z, 3.4, dt);
        if (!(r.etourdi > 0)) E.frapper(r, dt, { portee: 1.8, degats: 15, elan: 0.5, repos: 1.1, texte: 'L’argent de la dague vous mord.' });
      }
      E.jauges.push(['Le renégat', r.pv / 5, '#60d080']);
    },
    fin(E) { E.livre.soif(0); },
  },
  // ------------------------------------------------------------------ 11
  {
    id: 'domination', cat: 2, titre: 'Domination en chaîne', lieu: 'La Salle des Gardes, occupée par la garnison',
    resume: 'Depuis l’ombre, faites s’entretuer toute la garnison. Pas un seul coup porté de vos mains.',
    scene: 'Un capitaine, cinq soldats, deux archers sur la mezzanine. Vous êtes derrière le rideau. Un regard suffira.',
    consigne: 'Restez derrière les rideaux. Dominez (H) un homme : ses yeux deviennent violets et il frappe son voisin. Ne vous montrez jamais.',
    look: 'gardes', guet: true, depart: { x: -10.2, z: -10.6, angle: Math.PI - 0.35, sang: 100 }, plan: [[9, 4, -11], [2, 3.4, -11], [0, 1.2, -18], [-6, 1.2, -20]],
    porteeHypnose: 26, interdits: { vol: 'Un battement d’ailes trahirait votre cachette.', brume: 'Inutile : l’ombre vous suffit.' }, mortTexte: 'Vous vous êtes vidé avant de les vider.',
    installer(E) {
      const s = (role, x, z, o) => { const f = E.pnj(role, x, z, { y: 0, vue: 9, demi: 0.55, pv: 100, ...o }); f.mordable = false; return f; };
      E.g = [s('capitaine', 3, -15.4, { ronde: [[3.4, -15.6], [-3.4, -15.6]], pv: 150 }), s('soldat', -8, -17, { ronde: [[-8, -17], [-8, -23.4]] }), s('soldat', 8, -17, { ronde: [[8, -23.4], [8, -17]] }), s('soldat', -3.6, -20.6, { cap: 1.2 }), s('soldat', 3.6, -20.6, { cap: -1.2 }), s('soldat', 0, -12.6, { ronde: [[3, -12.4], [-4, -12.4]] }), s('archer', -8.6, -25.2, { y: 2.6, fixe: true, cap: 0, vue: 0 }), s('archer', 8.6, -25.2, { y: 2.6, fixe: true, cap: 0, vue: 0 })];
      for (const x of [-8.6, 8.6]) { E.boite(0x4a3020, 4.4, 0.14, 2, x, 2.53, -25.3); E.boite(0x3a2418, 4.4, 0.1, 0.08, x, 3.4, -24.35); for (const u of [-2, 0, 2]) { E.boite(0x3a2418, 0.12, 2.5, 0.12, x + u, 1.25, -24.4); E.boite(0x3a2418, 0.08, 0.8, 0.08, x + u, 3, -24.35); } }
      E.ombres = [[-10.3, -10.6, 1.7], [10.3, -10.6, 1.7]];
      for (const x of [-9.1, 9.1]) for (let i = 0; i < 6; i++) E.boite(0x5a0c14, 0.1, 4, 0.34, x + (i % 2) * 0.1, 2, -11.9 + i * 0.32, { roughness: 1 });
      E.objectif('Garnison : 8 hommes. Choisissez votre première marionnette (H).');
    },
    agir(E) { E.dire('Vos mains doivent rester propres.', 1.5); return true; },
    domine(E, f) {
      f.hypno = 11; f.marque = 0xb050ff; f.soupcon = 0; E.sons.jouer('lame', { x: f.x, z: f.z, vitesse: 0.8 });
      const v = E.g.filter((g) => !g.mort);
      if (v.length === 1) { E.dire('Seul, épuisé, il retourne sa lame contre lui.', 3); f.fatal = 1.6; } else E.dire(f.role === 'capitaine' ? '« Capitaine… que faites-vous ?! »' : 'Ses yeux deviennent violets.', 2);
    },
    maj(E, dt) {
      const vifs = E.g.filter((f) => !f.mort);
      for (const f of vifs) {
        if (f.fatal > 0) { f.fatal -= dt; f.bras = 'garde'; if (f.fatal <= 0) E.tuer(f); continue; }
        f.hypno = Math.max(0, (f.hypno || 0) - dt); if (!f.hypno && f.marque) f.marque = null;
        if (f.ennemi?.mort || f.ennemi === f) f.ennemi = null;
        if (f.hypno > 0 && !f.ennemi) f.ennemi = vifs.filter((g) => g !== f).sort((a, b) => E.loin(a, f) - E.loin(b, f))[0];
        const c = f.ennemi;
        if (c && (f.hypno > 0 || c.hypno > 0 || c.ennemi === f)) { // mêlée
          const d = E.loin(c, f); f.cap += ecart(Math.atan2(c.x - f.x, c.z - f.z) - f.cap) * Math.min(1, dt * 8); f.tCoup = (f.tCoup ?? alea(0.3, 0.8)) - dt;
          if (f.role === 'archer') { f.vise = 1; if (f.tCoup < 0) { f.tCoup = 1.5; E.trait(f.x, f.y + 1.4, f.z, f.cap, { v: 20, cible: c }); const t = E.traits[E.traits.length - 1]; t.touche = () => blesse(E, c, 30, f); E.sons.jouer('siffle', { x: f.x, z: f.z }); } } else if (d > 1.5 && c.y < 1) E.figurants.aller(f, c.x, c.z, 3.4, dt);
          else if (c.y > 1) f.ennemi = vifs.filter((g) => g !== f && g.y < 1)[0] || (f.lance = f.lance || 1, f.tCoup < 0 && (f.tCoup = 1.4, blesse(E, c, 34, f), E.sons.jouer('siffle')), c);
          else if (f.tCoup < 0) { f.tCoup = 1; f.perso.jouer('Punch', 1.6, true); E.sons.jouer(pris(['lame', 'coup']), { x: f.x, z: f.z }); blesse(E, c, f.hypno > 0 ? 30 : 16, f); }
        } else { f.ennemi = null; f.vise = 0; if (f.role !== 'archer' && E.garder(f, dt, { v: 1.3 })) return E.echouer('« Là, derrière le rideau ! » On vous a vu.'); }
      }
      E.objectif(`Garnison : ${vifs.length}. ${vifs.length === 1 ? 'Le dernier est à vous (H).' : 'Changez de marionnette quand elle tombe.'}`);
      E.jauges.push(['Alerte', Math.max(0, ...vifs.map((f) => f.soupcon)), '#ffb040']);
      if (vifs.length === 1 && E.J.sang < 10) E.J.sang = 10; // le dernier sort est toujours possible
      if (vifs.length > 1 && E.J.sang < 9 && !vifs.some((f) => f.hypno > 0)) return E.echouer('Plus assez de sang pour dominer : la garnison se ressaisit.');
      if (!vifs.length) E.reussir('Le dernier s’écroule. Vous écartez le rideau et traversez la salle sans une égratignure, sans avoir levé la main.');
    },
  },
  // ------------------------------------------------------------------ 12
  {
    id: 'bal', cat: 3, titre: 'Le Bal des Masques', lieu: 'La Salle du Trône, un soir de bal',
    resume: 'Écoutez, flattez, isolez votre cible, puis revenez danser avant la fin de la valse.',
    scene: 'Lustres, violons, champagne. Sous l’un de ces masques, Lord Ravensworth finance vos chasseurs. Il ne doit pas voir la fin du bal.',
    consigne: 'Marchez (X), ne fixez personne, ne bousculez personne. Écoutez les 3 conversations marquées, puis parlez au baron.',
    look: 'bal', musique: 'valse', depart: { x: 0, y: ETAGE, z: -10.2, angle: Math.PI, sang: 100 }, plan: [[-9, 9.4, -11], [8, 8.6, -12], [0, 6, -17]],
    limite: 210, tard: 'La valse s’achève. On compte les danseurs : il en manque un, et ce n’est pas Lord Ravensworth.',
    interdits: { vol: 'En plein bal ? Le chapeau, encore, passerait. Pas les ailes.', brume: 'Trop de témoins pour se dissoudre.', bond: 'Un gentilhomme ne bondit pas.' },
    installer(E) {
      const y = ETAGE; E.couples = [0, 1, 2, 3, 4].map((i) => { const a = E.pnj(`dame${i}`, 0, 0, { y, fixe: true }), b = E.pnj(`noble${(i + 3) % 8}`, 0, 0, { y, fixe: true }); a.bras = b.bras = 'valse'; a.mordable = b.mordable = false; return [a, b, i / 5 * 6.283]; });
      E.groupes = [[-9.4, -16.6, 'dame5', 'noble2'], [9.4, -16.2, 'dame6', 'noble5'], [-9.2, -10.9, 'dame7', 'noble6']].map(([x, z, a, b], i) => { const f = E.pnj(a, x - 0.5, z, { y, cap: Math.PI / 2, fixe: true }), g = E.pnj(b, x + 0.55, z, { y, cap: -Math.PI / 2, fixe: true }); f.mordable = g.mordable = false; const r = E.repere(x, z, y, 0x80c0ff, 1.7); return { x, z, f, g, r, t: 0, texte: ['« Le baron ne parle plus que de son cheval, Tempête. Il a gagné à Perth ! »', '« Surtout, ne lui parlez pas de sa femme. Elle est partie avec un évêque. »', '« Le mot de passe du salon privé ? “Lune d’argent”, voyons. »'][i] }; });
      E.baron = E.pnj('duc', 9.6, -20.2, { y, cap: -Math.PI / 2, fixe: true }); E.baron.mordable = false;
      E.lord = E.pnj('noble7', 9.3, -11, { y, cap: -2, vue: 5 }); E.lord.mordable = false;
      E.musiciens = [[-9.6, -23.2, 0.8], [-8, -24, 0.4], [9.6, -23.4, -0.8]].map(([x, z, cap]) => { const f = E.pnj('musicien', x, z, { y, cap, fixe: true }); f.bras = 'violon'; f.mordable = false; return f; });
      E.gardes = [E.pnj('soldat', -11, -20.4, { y, cap: Math.PI / 2, vue: 5, demi: 0.5, fixe: true }), E.pnj('soldat', 11, -14.6, { y, cap: -Math.PI / 2, vue: 5, demi: 0.5, fixe: true })]; E.gardes.forEach((g) => { g.mordable = false; });
      E.boite(0xe8dcc8, 1.5, 0.9, 1.5, 9.4, y + 0.45, -8.9 - 3.4); const or = { ...fer(0xd8a840) }; for (const [r, h] of [[0.7, 1], [0.45, 1.4], [0.24, 1.75]]) { const o = E.ajouter(new THREE.Mesh(new THREE.CylinderGeometry(r, r * 0.75, 0.12, 20), new THREE.MeshStandardMaterial(or))); o.position.set(9.4, y + h, -12.3); const v = E.ajouter(new THREE.Mesh(new THREE.CylinderGeometry(r * 0.95, r * 0.95, 0.04, 20), new THREE.MeshStandardMaterial({ color: 0xffdf90, roughness: 0.05, emissive: 0x805010 }))); v.position.set(9.4, y + h + 0.06, -12.3); }
      E.volumes([{ r: [8.6, -13.1, 10.2, -11.5], b: y, h: y + 1.2, mur: false }]);
      for (let i = 0; i < 22; i++) { const o = E.boite([0xffd890, 0xff9050][i % 2], 0.12, 0.2, 0.12, -11 + (i % 11) * 2.2, y + 3.9 - 0.7 * Math.abs(Math.sin(i * 0.9)), i < 11 ? -14 : -20, { base: true }); o.rotation.y = i; }
      E.doute = 0; E.objectif('Conversations écoutées : 0/3.');
    },
    agir(E) {
      const { J } = E;
      if (E.etape === 1 && E.loin(E.baron) < 2.2) { this.parler(E, 0); return true; }
      if (E.etape === 2 && !E.lord.mort && E.loin(E.lord) < 1.9) {
        const pres = E.vivants.filter((f) => f !== E.lord && E.loin(f, E.lord) < 9 && E.vue(f, J, J.y));
        if (pres.length) { E.doute += 0.45; E.dire('Pas ici ! Attendez qu’il soit seul.', 2); return true; }
        E.SONS.morsure(); J.sang = Math.min(100, J.sang + 20); E.tuer(E.lord); E.etape = 3; E.lord.marque = null; E.cavaliere = E.couples[0][0]; E.dame = E.pnj('dame3', 0, -19.4, { y: ETAGE, cap: 0, fixe: true }); E.dame.mordable = false; E.dame.marque = 0xffc84a; E.but = E.repere(0, -18.4, ETAGE);
        E.objectif('Retournez au bal et invitez la dame en or à danser (E), avant la fin du morceau.'); return true;
      }
      if (E.etape === 3 && E.loin(E.dame) < 2.2) { E.dame.bras = 'valse'; E.dame.cap = Math.atan2(J.x - E.dame.x, J.z - E.dame.z); E.reussir('Vous dansez les dernières mesures. On cherchera Lord Ravensworth demain ; ce soir, tout le monde vous a vu valser.'); return true; }
      return true;
    },
    parler(E, i) {
      const Q = [['« Monsieur ! Nous connaissons-nous ? Vous me regardez comme un acheteur. »', ['On ne parle que de Tempête, baron. Quelle victoire à Perth !', 'Je voulais surtout saluer la baronne.', 'Je vous trouve très… appétissant.'], 0], ['« Ha ! Un connaisseur ! Et… avez-vous une épouse, vous-même ? »', ['Comme vous, baron : elle préfère les évêques.', 'Parlons plutôt de chevaux, c’est moins dangereux.', 'J’en ai trois. Elles dorment.'], 1], ['« Vous me plaisez. Il y a un salon privé… si l’on connaît le mot. »', ['Sang et velours.', 'Tempête.', 'Lune d’argent.'], 2]];
      const [t, c, bon] = Q[i];
      E.demander('Le baron de Strathmore', t, c, (k) => {
        if (k !== bon) { E.doute += 0.3; E.dire('Le baron fronce les sourcils…', 2); if (E.doute < 1) this.parler(E, i); return; }
        E.SONS.gain();
        if (i < 2) return this.parler(E, i + 1);
        E.etape = 2; E.lord.mordable = true; E.lord.marque = 0xff2030; E.lord.ronde = [[8, -9.9], [-4.6, -10.2], [-4.6, -22.8], [-11.6, -22.6], [-15.6, -22.8], [-20.4, -21.4]]; E.lord.unefois = true; E.lord.i = 0; E.dire('Il vous glisse la clé du salon. Et Lord Ravensworth s’y rend justement…', 4); E.objectif('Suivez Lord Ravensworth jusqu’au laboratoire, à l’ouest, et mordez-le sans témoin.');
      });
    },
    maj(E, dt, vitesse) {
      const { J } = E;
      this.decor(E, dt);
      const dansSalle = E.pieceDe(J.x, J.y, J.z) === 'trone', invites = E.vivants.filter((f) => f !== E.lord || E.etape < 2);
      let fixe = null, frole = false;
      if (dansSalle) for (const f of invites) { const d = E.loin(f); if (d < 0.75) frole = true; if (d < 3 && J.reelle < 0.4 && Math.cos(Math.atan2(f.x - J.x, f.z - J.z) - J.angle) > 0.93) fixe = f; }
      E.tFixe = fixe ? (E.tFixe || 0) + dt : 0;
      const ecoute = E.groupes.find((g) => g.t < 4 && E.loin(g) < 2.3);
      if (E.tFixe > 2.2 && !(ecoute && E.tFixe < 6)) E.doute += dt * 0.12;
      if (frole && !(E.tHeurt > 0)) { E.tHeurt = 1.2; E.doute += 0.15; E.dire('« Monsieur ! Un peu de tenue ! »', 1.6); } E.tHeurt = Math.max(0, (E.tHeurt || 0) - dt);
      if (dansSalle && vitesse > 5.2) E.doute += dt * 0.2; else if (dansSalle && vitesse > 3) E.doute += dt * 0.05; else E.doute = Math.max(0, E.doute - dt * 0.022);
      if (ecoute && E.etape === 0) { ecoute.t += dt; E.jauges.push(['Vous écoutez…', ecoute.t / 4, '#80c0ff']); if (ecoute.t >= 4) { ecoute.r.o.visible = false; E.SONS.gain(); E.dire(ecoute.texte, 6.5); const n = E.groupes.filter((g) => g.t >= 4).length; E.objectif(`Conversations écoutées : ${n}/3.`); if (n === 3) { E.etape = 1; E.baron.marque = 0xffc84a; E.objectif('Flattez le baron, près du trône de droite (E). Servez-vous de ce que vous avez entendu.'); } } }
      if (E.etape === 2 && !E.lord.mort) { const f = E.lord; if (f.sommeil > 0) f.sommeil = 0; if (f.i < f.ronde.length && f.unefois) { if (E.figurants.aller(f, ...f.ronde[f.i], 1.5, dt) < 0.6) f.i++; } else { f.unefois = false; f.cap = -Math.PI / 2; } const pousse = E.t; void pousse; }
      if (E.etape === 3) cendres(E, dt, 3);
      E.jauges.push(['Soupçon des invités', E.doute, '#d070ff']);
      if (E.doute >= 1) return E.echouer('L’orchestre s’arrête. Tous les masques sont tournés vers vous.');
    },
    /** Les couples tournent, dès l'ouverture. */
    decor(E, dt) { E.td = (E.td || 0) + dt; for (const c of E.couples) { const [a, b, p] = c, t = p + E.td * 0.34, x = Math.sin(t) * 3.1, z = -17 + Math.cos(t) * 4.3, s = E.td * 1.9 + p * 3; for (const [f, k] of [[a, 0], [b, Math.PI]]) { f.x = x + Math.sin(s + k) * 0.36; f.z = z + Math.cos(s + k) * 0.36; f.cap = s + k + Math.PI; f.o.rotation.y = f.cap; f.anime = 'Walk'; f.cadence = 0.8; } } },
    hypnose(E) { E.doute += 0.35; E.dire('Vos yeux ont lui. On chuchote…', 2); return true; },
  },
  // ------------------------------------------------------------------ 13
  {
    id: 'betail', cat: 3, titre: 'Protéger le bétail', lieu: 'Kilbrae, assiégé par les torches',
    resume: 'Des chasseurs viennent brûler VOTRE garde-manger. Arrêtez-les sans que les villageois voient le monstre.',
    scene: 'Ils sont venus brûler le village qu’ils croient hanté. C’est ridicule : ces gens sont à vous. Personne ne touche à vos réserves.',
    consigne: 'Mordez les porteurs de torche (E) avant qu’ils ne brûlent les maisons. Aucun villageois ne doit vous voir à l’œuvre : fuyez les lanternes.',
    look: 'neige', depart: { x: 62, z: 53, angle: -Math.PI / 2, sang: 80 }, plan: [[63, 6, 61], [58.5, 3.2, 55.5], [47, 1.6, 54]],
    gain: 12, interdits: { vol: 'Une chauve-souris géante au-dessus du clocher ? Ils comprendraient.' }, mortTexte: 'Les chasseurs brandissent votre cape. Le village brûle.',
    installer(E) {
      E.maisons = [[55.6, 44.4, 'au nord-ouest'], [76, 63.6, 'au sud'], [83.6, 48.6, 'à l’est']].map(([x, z, ou]) => { const f = creerFlamme(2.2, undefined, true); f.position.set(x, 2.4, z < 50 ? z - 0.8 : z + 0.8); f.visible = false; E.ajouter(f); return { x, z, ou, feu: 0, f }; });
      E.gens = [[65.4, 44.4, 0], [55.6, 63.6, Math.PI], [85.6, 63.4, Math.PI]].map(([x, z, cap], i) => { const f = E.pnj(['villageoise', 'villageois', 'villageoise2'][i], x, z, { cap, vue: 9, demi: 0.65, flambeau: true, num: i }); f.maison = [x, z, cap]; f.dehors = 0; f.tSortie = 9 + i * 7; f.o.visible = false; f.aveugle = 1; f.mordable = false; return f; });
      E.ass = []; E.vague = 0; E.doute = 0; E.neige = E.ajouter(new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(1800).map((_, i) => (i % 3 === 1 ? Math.random() * 9 : (Math.random() - 0.5) * 40)), 3)), new THREE.PointsMaterial({ color: 0xffffff, size: 0.07, transparent: true, opacity: 0.8 }))); E.neige.frustumCulled = false; this.vague(E);
    },
    vague(E) {
      const n = [2, 3, 3][E.vague++]; E.dire(['Deux torches à la porte de l’ouest !', 'Trois autres, par le sud !', 'Dernière vague. Ils se séparent !'][E.vague - 1], 3); E.sons.jouer('cor', { vol: 0.6 });
      for (let i = 0; i < n; i++) { const [x, z] = E.vague === 2 ? [69.4 + i * 0.8, 71 + i * 0.7] : [47.4, 52.6 + i * 1.3], f = E.pnj('pillard', x, z, { flambeau: true, vue: 6, demi: 0.55 }); f.cible = E.maisons.filter((m) => m.feu < 1)[(i + E.vague) % 3] || E.maisons[0]; E.ass.push(f); }
    },
    maj(E, dt) {
      const { J } = E, p = E.neige.geometry.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, (p.getY(i) - dt * 1.3 + 9) % 9); p.needsUpdate = true; E.neige.position.set(J.x, 0, J.z);
      const vifs = E.ass.filter((f) => !f.mort);
      for (const f of vifs) {
        if (f.sommeil > 0 || f.etourdi > 0) continue;
        const vu = E.voit(f); f.soupcon = Math.max(0, Math.min(1, f.soupcon + (vu ? dt * 1.4 : -dt * 0.25)));
        if (f.soupcon >= 1) f.colere = 6; f.colere = Math.max(0, (f.colere || 0) - dt);
        if (f.colere > 0) { const d = E.loin(f); f.cap += ecart(Math.atan2(J.x - f.x, J.z - f.z) - f.cap) * Math.min(1, dt * 6); if (d > 1.5 && !(f.elan > 0)) E.figurants.aller(f, J.x, J.z, 4, dt); E.frapper(f, dt, { portee: 1.8, degats: 14, texte: 'Une torche en plein visage !' }); continue; }
        const m = f.cible, d = E.figurants.aller(f, m.x + (f.num % 3 - 1) * 0.7, m.z, 2.1, dt);
        if (d < 1.5) { f.anime = null; f.cap = m.z < 50 && m.x < 80 ? Math.PI : m.x > 80 ? Math.PI / 2 : 0; m.feu += dt / 17; m.f.visible = true; m.f.scale.setScalar(0.3 + m.feu); }
      }
      for (const m of E.maisons) if (!vifs.some((f) => E.loin(f, m) < 2.2)) { m.feu = Math.max(0, m.feu - dt / 40); m.f.visible = m.feu > 0.03; }
      for (const f of E.gens) { // ils sortent sur le perron avec une lanterne, puis rentrent
        f.tSortie -= dt; const dehors = f.dehors > 0; f.o.position.y = -9;
        if (!dehors) { f.fixe = true; f.y = -6; f.aveugle = 1; f.soupcon = 0; if (f.tSortie < 0) { f.dehors = 6.5; f.fixe = false; f.y = 0; f.aveugle = 0; [f.x, f.z, f.cap] = f.maison; E.sons.jouer('grille', { x: f.x, z: f.z, vol: 0.4, vitesse: 1.5 }); E.dire('Une porte s’ouvre : un villageois sort avec sa lanterne !', 2.2); } } else { f.dehors -= dt; f.cap = f.maison[2] + Math.sin(f.dehors) * 0.6; if (f.dehors <= 0) f.tSortie = alea(11, 19); if ((J.ponction || J.morsure > 0.25 || J.brume > 3) && !E.cache && E.loin(f) < 9 && Math.cos(Math.atan2(J.x - f.x, J.z - f.z) - f.cap) > 0.75 && E.vue(f, J, 0)) E.doute += dt * 1.6; }
      }
      const vu = cendres(E, dt, 3, E.gens.filter((g) => g.dehors > 0)); if (vu) E.doute += dt * 0.9;
      const feu = Math.max(...E.maisons.map((m) => m.feu)), pire = E.maisons.find((m) => m.feu === feu);
      E.objectif(`Vague ${E.vague}/3 — chasseurs : ${vifs.length}${feu > 0.05 ? ` — la maison ${pire.ou} brûle !` : ''}`);
      E.jauges.push(['Incendie', feu, '#ff7020'], ['Doute des villageois', E.doute, '#d070ff']);
      if (feu >= 1) return E.echouer('Une maison s’effondre. Vos réserves fuient dans la forêt.');
      if (E.doute >= 1) return E.echouer('« C’est LUI, le monstre ! » Vous avez sauvé un village qui, désormais, vous traquera.');
      if (!vifs.length) { if (E.vague < 3) { if ((E.tVague = (E.tVague ?? 3) - dt) < 0) { E.tVague = 3; this.vague(E); } } else if (!E.corps.length) { E.maisons.forEach((m) => { m.f.visible = false; }); E.sons.orchestre('marche'); for (let i = 0; i < 6; i++) { const a = i / 6 * 6.28, f = E.pnj(['villageois', 'villageoise', 'villageois2', 'villageoise2', 'marchand', 'serviteur'][i], PUITS.x + Math.sin(a) * 2.8, PUITS.z + Math.cos(a) * 2.8, { cap: a + 1.57 }); f.bras = 'valse'; } E.reussir('Au matin, ils chantent leur « miracle » autour du puits. Depuis la lisière, vous les comptez, un par un, avec tendresse.'); } }
    },
  },
  // ------------------------------------------------------------------ 14
  {
    id: 'temoin', cat: 3, titre: 'Zéro témoin', lieu: 'La grande place de Kilbrae, un soir de foule',
    resume: 'Éliminez le bailli au milieu de la foule, puis effacez tout en 30 secondes.',
    scene: 'Le bailli s’arrête chaque soir à la fontaine. Douze témoins, quatre ruelles. Dès le premier coup, vous aurez trente secondes.',
    consigne: 'Mordez le bailli près de la fontaine (E). Puis : onde d’oubli (H) sur les témoins avant qu’ils ne sortent, et traînez le corps (tenez E) dans l’ombre d’une ruelle.',
    look: 'marche', musique: 'marche', depart: { x: 62, z: 57, angle: 2, sang: 95 }, plan: [[79, 7, 62], [64, 5, 63], [70, 1.4, 54]],
    interdits: { vol: 'La foule regarderait en l’air. Restez au sol.' },
    installer(E) {
      E.gens = foule(E, 12); E.gens.forEach((f) => { f.vue = 9; f.demi = 0.9; f.mordable = false; });
      E.bailli = E.pnj('duc', 78, 61, { ronde: [[72.6, 55.6], [72.6, 52.2], [78, 52.2], [78, 60.6]], facile: true }); E.bailli.marque = 0xff3030;
      E.issues = [[46.4, 54], [70.4, 74.6], [80.3, 35.6], [60.4, 35.6]]; E.caches = [[60.3, 65.4], [70.5, 65.2], [70.4, 43.9], [80.3, 43.4]].map(([x, z]) => { const r = E.repere(x, z, undefined, 0x7060c0, 0.9); r.o.visible = false; return r; });
      E.objectif('Suivez le bailli. Choisissez votre instant.');
    },
    agir(E) { if (E.chrono) return true; return E.loin(E.bailli) >= 1.9; },
    refuse(E, f) { return f !== E.bailli; },
    tue(E, f) {
      if (E.loin(f, PUITS) > 9) E.dire('Trop loin de la place, mais soit.', 2);
      f.marque = null; E.chrono = 30; E.J.eclair = 1; E.sons.orchestre(null); E.sons.jouer('glas', { vitesse: 1.1 }); E.J.look = 'foret';
      for (const g of E.gens) { g.temoin = true; g.marque = 0xffe060; g.sortie = [...E.issues].sort((a, b) => Math.hypot(a[0] - g.x, a[1] - g.z) + alea(0, 9) - Math.hypot(b[0] - g.x, b[1] - g.z))[0]; g.peur = alea(0.4, 2.2); }
      E.caches.forEach((c) => { c.o.visible = true; }); E.dire('La foule hurle ! H : onde d’oubli. E : traîner le corps.', 3.5);
    },
    hypnose(E) {
      if (!E.chrono) return false;
      const o = E.ajouter(new THREE.Mesh(new THREE.TorusGeometry(1, 0.06, 8, 48).rotateX(1.57), new THREE.MeshBasicMaterial({ color: 0xa060ff, transparent: true }))); o.position.set(E.J.x, 0.8, E.J.z); (E.ondes ||= []).push([o, 0]);
      E.sons.jouer('note', { i: 2, vitesse: 0.5 }); let n = 0;
      for (const g of E.gens) if (g.temoin && !g.parti && E.loin(g) < 9.5) { g.temoin = false; g.marque = null; g.etourdi = 2.5; g.vers = null; n++; }
      E.dire(n ? `${n} mémoire${n > 1 ? 's' : ''} effacée${n > 1 ? 's' : ''}.` : 'Personne à portée.', 1.4); return true;
    },
    maj(E, dt) {
      const { J } = E; for (const o of E.ondes || []) { o[1] += dt; o[0].scale.setScalar(1 + o[1] * 16); o[0].material.opacity = Math.max(0, 1 - o[1] * 1.8); }
      if (!E.chrono) { for (const f of E.gens) flaner(E, f, dt); E.figurants.patrouiller(E.bailli, dt, 1.2, E.bailli.i === 1 ? 5 : 1); return; }
      E.chrono = Math.max(0, E.chrono - dt); E.reste = E.chrono; const b = E.bailli;
      for (const g of E.gens) {
        if (g.etourdi > 0 || g.parti) continue;
        if (!g.temoin) { flaner(E, g, dt); if (!E.cachee && E.voit(g, b, 4.5) && E.traine) { g.temoin = true; g.marque = 0xffe060; g.sortie = E.issues[g.num % 4]; g.peur = 1; } continue; }
        if (g.peur > 0) { g.peur -= dt; g.cap += dt * 5; continue; }
        if (E.figurants.aller(g, ...g.sortie, 3.3, dt) < 1.6) { E.echouer('Un témoin a quitté la place. Au matin, tout le comté connaîtra votre visage.'); return; }
      }
      E.traine = !E.cachee && E.touches.has('KeyE') && E.loin(b) < 2.3; J.frein = E.traine ? 0.62 : 1;
      if (E.traine) { const a = Math.atan2(b.x - J.x, b.z - J.z); b.x = J.x + Math.sin(a) * 1.1; b.z = J.z + Math.cos(a) * 1.1; b.cap = a; }
      const c = E.caches.find((q) => E.loin(b, q) < 1.6); if (c && !E.cachee) { E.cachee = true; J.frein = 1; E.SONS.gain(); E.fumer(b.x, 0, b.z, 1, 3, 0x2a2438); E.caches.forEach((q) => { q.o.visible = false; }); E.dire('Le corps disparaît dans l’ombre.', 1.5); } if (E.cachee) b.enfonce = (b.enfonce || 0) + dt * 0.5;
      const n = E.gens.filter((g) => g.temoin).length; E.objectif(`Témoins : ${n} — ${E.cachee ? 'corps caché' : 'traînez le corps (tenez E) vers un cercle violet'}`);
      if (!n && E.cachee) { E.sons.orchestre('marche'); J.look = 'marche'; return E.reussir(`Il restait ${Math.ceil(E.chrono)} secondes. La foule reprend sa promenade, comme si rien ne s’était jamais passé.`); }
      if (E.chrono <= 0) E.echouer(n ? 'Trente secondes. La rumeur court déjà.' : 'Trente secondes. Quelqu’un trébuche sur le corps du bailli.');
    },
  },
  // ------------------------------------------------------------------ 15
  {
    id: 'pieu', cat: 4, titre: 'Le Pieu au cœur', lieu: 'Le château, froid comme une tombe',
    resume: 'Un éclat de bois sacré dans la poitrine : un seul coup, et c’est la fin. Atteignez votre chambre.',
    scene: 'L’éclat de pieu frôle votre cœur. Au moindre choc, il le percera. Votre cercueil est à l’étage, dans votre chambre. Chaque couloir est un piège.',
    consigne: 'Un seul point de vie. Avancez lentement, restez hors des regards. Gagnez l’étage, puis la Chambre du Comte.',
    look: 'pieu', depart: { x: 27.4, z: 4, angle: Math.PI, sang: 100 }, plan: [[24, 3, -2], [18, 2.4, 0], [27, 1.2, 4], [27, 1.4, 4]], sansMorsure: true,
    interdits: { vol: 'Le pieu vous cloue au sol.', brume: 'Le bois sacré vous empêche de vous dissoudre.' }, blesse(E) { E.echouer('Le pieu a trouvé votre cœur.'); return true; },
    morsure: 'mort', gain: 0,
    installer(E) {
      const g = (role, x, z, y, ronde, o) => E.pnj(role, x, z, { y, ronde, vue: 7.5, demi: 0.55, ...o });
      E.g = [g('soldat', 15.4, -4, 0, [[15.4, -5], [15.4, 5]]), g('soldat', 5.4, -6, 0, [[5.4, -6.6], [5.4, 5.6]]), g('soldat', -5.4, 5, 0, [[-5.4, 5.6], [-5.4, -6.6]]), g('archer', 0, -6.8, ETAGE, [[7.6, -6.8], [-7.6, -6.8]]), g('soldat', -14.4, -2.8, ETAGE, [[-14, -2.8], [-18.6, -7.2]]), g('milicien', -4, 7.4, 0, [[-3.4, 7], [3.4, 7]], { flambeau: true })];
      E.ombres = [[10.3, -7, 1.5], [-10.3, -7, 1.5], [10.3, -3, 1.4], [-10.3, -3, 1.4], [6.4, 6.6, 1.1], [-6.4, 6.6, 1.1]];
      const c = E.boite(0x2a1a10, 1.1, 0.7, 2.3, -24.3, ETAGE + 0.35, -2.2); c.material.metalness = 0.2; E.boite(0x5a1018, 0.9, 0.06, 2.1, -24.3, ETAGE + 0.72, -2.2); E.but = E.repere(-22.8, -2.2, ETAGE); E.objectif('Atteignez la Chambre du Comte, à l’étage, à l’ouest.');
    },
    agir(E) { return false; },
    maj(E, dt) {
      if ((E.tCoeur = (E.tCoeur ?? 0) - dt) < 0) { E.tCoeur = pris([0.5, 0.75, 1.3]); E.sons.jouer('coeur', { vol: 1.2, vitesse: alea(0.8, 1.1) }); }
      for (const f of E.g) { if (f.mort) continue; if (E.garder(f, dt, { v: 1.35 })) { E.sons.jouer('lame', { x: f.x, z: f.z }); return E.echouer('Vu. Un carreau, un seul, et le pieu fait le reste.'); } if (E.loin(f) < 0.8 && Math.abs(f.y - E.J.y) < 1) return E.echouer('Il vous a heurté : le pieu a glissé.'); }
      cendres(E, dt, 5);
      E.jauges.push(['Un seul point de vie', 0.01, '#ff2030'], ['Alerte', Math.max(0, ...E.g.filter((f) => !f.mort).map((f) => f.soupcon)), '#ffb040']);
      if (E.sur(E.but)) { E.sons.jouer('loup', { vitesse: 0.6 }); E.sons.jouer('lame', { vitesse: 2.2, vol: 2 }); E.J.eclair = 1; E.secousse = 1.4; E.J.look = 'chambre'; E.eclat(E.J.x, E.J.y + 1.4, E.J.z, 0xc0d8ff, 40); E.reussir('Vous arrachez le pieu dans un cri. Toutes les vitres de l’aile ouest volent en éclats.'); }
    },
  },
  // ------------------------------------------------------------------ 16
  {
    id: 'sansrepos', cat: 4, titre: 'Sans repos', lieu: 'Forêt, village, château : quatre nuits d’affilée',
    resume: 'Enchaînez le camp, la traque et le duel, blessures comprises, puis atteignez votre cercueil avant l’aube.',
    serie: ['invisible', 'duelsol', 'purjus', 'tombeau'],
  },
  {
    id: 'tombeau', cache: true, cat: 4, titre: 'Le retour au tombeau', lieu: 'La crypte de Glencairn, à la dernière minute de la nuit',
    scene: 'Votre manteau est en lambeaux. Le sceau du caveau vient de céder, et le jour pointe derrière les collines.',
    consigne: 'Courez jusqu’à la crypte par la porte du sud, et couchez-vous dans votre cercueil (E) avant l’aube.',
    look: 'aube', depart: { x: 70, z: 80, angle: -Math.PI / 2, sang: 100 }, plan: [[76, 7, 88], [62, 5, 80], [0, 4, 21]],
    limite: 32, tard: 'Le soleil vous a rattrapé à quelques pas de la porte.', soif: 0.6, mortTexte: 'Vous tombez sur le seuil, vidé.',
    interdits: { vol: 'Le sort qui scelle le refuge vous cloue au sol.', brume: 'Trop épuisé pour vous dissoudre.' },
    installer(E) { const { cercueil: [x, z] } = E.niveau; E.but = E.repere(x, z - 1.9, 0, 0xff3040); E.objectif('La porte du sud, la crypte, le cercueil.'); E.loups = [[52, 80], [30, 58], [6, 38], [-3, 30]].map(([x2, z2]) => { const f = E.pnj('pillard', x2, z2, { vue: 9, flambeau: true, ronde: [[x2 - 4, z2], [x2 + 4, z2]] }); return f; }); },
    agir(E) { if (E.loin(E.but) < 2.4 && E.J.y < 1) { E.J.aube = 1; E.sons.jouer('grille', { vitesse: 0.6 }); E.sons.jouer('coup', { vitesse: 0.5, delai: 0.6 }); E.reussir('Le couvercle se referme. Dehors, le jour se lève. Quatre nuits, aucun repos : celui-ci, vous l’avez mérité.'); return true; } return false; },
    maj(E, dt) {
      E.J.aube = Math.min(1, E.t / 30);
      for (const f of E.loups) { if (f.mort || f.sommeil > 0) continue; if (E.garder(f, dt)) f.colere = 6; if ((f.colere = Math.max(0, (f.colere || 0) - dt)) > 0) { f.cap = Math.atan2(E.J.x - f.x, E.J.z - f.z); if (E.loin(f) > 1.5 && !(f.elan > 0)) E.figurants.aller(f, E.J.x, E.J.z, 4.4, dt); E.frapper(f, dt, { degats: 12, texte: 'Un dernier pillard vous barre la route.' }); } }
    },
  },
];
function blesse(E, c, n, par) {
  c.pv -= n; E.eclat(c.x, c.y + 1.3, c.z, 0xb00010, 5);
  if (!c.ennemi && par !== c) c.ennemi = par;
  for (const g of E.g) if (!g.mort && !g.ennemi && g !== par && E.loin(g, par) < 5 && Math.random() < 0.2) g.ennemi = par; // la panique gagne les voisins
  if (c.pv <= 0) E.tuer(c);
}
