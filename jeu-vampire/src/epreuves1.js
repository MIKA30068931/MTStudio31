// Défis 1 à 8 : soif, lumière et feu. Chaque épreuve pose son décor, ses figurants et ses règles.
import * as THREE from 'three';
import { PUITS, GRILLES, PONT } from './lieux.js';
import { creerFlamme } from './flammes.js';
import { appui, ETAGE, bloque } from './etages.js';

const alea = (a, b) => a + Math.random() * (b - a), pris = (l) => l[Math.floor(Math.random() * l.length)];
const GENS = ['villageois', 'villageoise', 'villageois2', 'villageoise2', 'marchand', 'serviteur'];
/** Voile béni : lueur dorée qui s'éteint sur les bords, croix et rayons. */
function aura() {
  const c = document.createElement('canvas'); c.width = 128; c.height = 192; const g = c.getContext('2d');
  const f = g.createRadialGradient(64, 96, 6, 64, 96, 96); f.addColorStop(0, 'rgba(255,214,120,.55)'); f.addColorStop(0.55, 'rgba(230,150,40,.28)'); f.addColorStop(1, 'rgba(160,80,10,0)'); g.fillStyle = f; g.fillRect(0, 0, 128, 192);
  g.strokeStyle = 'rgba(255,226,150,.35)'; for (let i = 0; i < 24; i++) { const a = i / 24 * 6.283, r = 26 + (i % 2) * 16; g.beginPath(); g.moveTo(64 + Math.cos(a) * 22, 78 + Math.sin(a) * 22); g.lineTo(64 + Math.cos(a) * r, 78 + Math.sin(a) * r); g.stroke(); }
  g.shadowColor = '#ffb040'; g.shadowBlur = 10; g.fillStyle = 'rgba(255,240,190,.95)'; g.fillRect(61, 48, 6, 92); g.fillRect(44, 72, 40, 6); g.beginPath(); g.lineWidth = 3; g.strokeStyle = 'rgba(255,236,180,.8)'; g.arc(64, 75, 15, 0, 6.3); g.stroke();
  return new THREE.CanvasTexture(c);
}
/** Points de promenade dans le village, loin des murs. */
export const PLACE = [[62, 52], [67, 51.4], [73, 51.4], [78, 52], [80.6, 57], [77, 61.4], [70, 60], [63, 61.4], [61.5, 56.5], [66.5, 56.8], [74, 56.8], [60, 49], [80.4, 47.6]];
export const RUELLES = [[60.3, 64.6], [70.6, 64.4], [80.6, 64.4], [60.4, 46.2], [70.4, 45.4], [80.3, 47], [48.3, 54]];
export function flaner(E, f, dt, v = 1.1) {
  if (f.sommeil > 0 || f.etourdi > 0) return;
  if (f.arret > 0) { f.arret -= dt; return; }
  f.vers ||= pris(PLACE);
  f.patience = (f.patience ?? 14) - dt;
  if (E.figurants.aller(f, ...f.vers, v, dt) < 0.8 || f.patience < 0) { f.vers = pris(PLACE); f.patience = 14; f.arret = alea(0.5, 3.5); }
}
export const foule = (E, n, o = {}) => Array.from({ length: n }, (_, i) => { const [x, z] = PLACE[i % PLACE.length]; return E.pnj(GENS[i % GENS.length], x + alea(-0.8, 0.8), z + alea(-0.8, 0.8), { cap: alea(0, 6), arret: alea(0, 3), ...o }); });
/** Grille qui ferme un passage ; ouvrir() la lève. */
export function herse(E, x, z, l, y = 0, selonZ = false) {
  const o = new THREE.Group(), fer = new THREE.MeshStandardMaterial({ color: 0x2a2a30, metalness: 0.7, roughness: 0.5 });
  for (let i = 0; i <= l / 0.3; i++) { const b = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 3, 5), fer); b.position.set(selonZ ? 0 : -l / 2 + i * 0.3, 1.5, selonZ ? -l / 2 + i * 0.3 : 0); o.add(b); }
  for (const h of [0.4, 1.4, 2.4]) { const b = new THREE.Mesh(new THREE.BoxGeometry(selonZ ? 0.06 : l, 0.06, selonZ ? l : 0.06), fer); b.position.y = h; o.add(b); }
  o.position.set(x, y, z); E.ajouter(o);
  const enlever = E.volumes([{ r: selonZ ? [x - 0.2, z - l / 2, x + 0.2, z + l / 2] : [x - l / 2, z - 0.2, x + l / 2, z + 0.2], b: y, h: y + 3, mur: false }]);
  return { o, ouvert: false, ouvrir() { if (this.ouvert) return; this.ouvert = true; enlever(); E.sons.jouer('grille', { x, z }); }, maj(dt) { if (this.ouvert && o.position.y < y + 3) o.position.y += dt * 2.2; } };
}

export const EPREUVES = [
  // ------------------------------------------------------------------ 1
  {
    id: 'regime', cat: 0, titre: 'Le Régime strict', lieu: 'Les bas-fonds de Kilbrae, sous la brume',
    resume: 'Traversez le quartier bouclé sans tuer un seul humain : rats des égouts, ou petites gorgées.',
    scene: 'La milice a bouclé le village. La faim vous ronge, les rats couinent sous les grilles. Une seule mort humaine, et tout est perdu.',
    consigne: 'Aucune mort humaine. Mordez les rats (E) près des grilles d’égout. Un garde tient la porte du sud : endormez-le (H) ou buvez à peine (tenez E, relâchez à temps).',
    look: 'brouillard', depart: { x: 48.3, z: 37, angle: 0, sang: 45 }, plan: [[62.5, 6.4, 62.5], [65.5, 3.4, 60.5], [70, 1.5, 54], [74, 1.4, 51]],
    soif: 1.5, morsure: 'doux', mortTexte: 'La faim vous a terrassé avant la porte.',
    interdits: { vol: 'La brume des cheminées colle aux ailes : pas d’envol cette nuit.' },
    installer(E) {
      const g = (x, z, ronde, o) => E.pnj('milicien', x, z, { ronde, vue: 8, demi: 0.55, flambeau: true, ...o });
      E.gardes = [g(48.3, 60, [[48.3, 63], [48.3, 46]]), g(61.5, 51.6, [[61.5, 51.6], [78, 51.6], [78, 57], [61.5, 57]]), g(83.3, 62, [[83.3, 62], [83.3, 47.5]]), g(77, 63.2, [[77, 63.2], [62, 63.2]])];
      E.portier = g(70.6, 71.9, null, { cap: Math.PI, vue: 7.5 });
      E.porte = herse(E, 70, 74, 5);
      E.rats = GRILLES.concat([[70.4, 47.2]]).map(([x, z]) => { const o = E.rat(); o.scale.setScalar(5.5); o.position.set(x, 0, z); E.ajouter(o); return { o, x, z, cx: x, cz: z, cap: alea(0, 6), t: 0 }; });
      E.sortie = E.repere(70, 77, undefined, 0x9fd8ff); E.sortie.o.visible = false;
      E.objectif('Rejoignez la porte du sud. Trouvez la clé du portier.');
    },
    agir(E) {
      const r = E.rats.find((q) => E.loin(q) < 1.7);
      if (!r) return false;
      E.rats.splice(E.rats.indexOf(r), 1); E.scene.remove(r.o); E.eclat(r.x, 0.3, r.z); E.SONS.morsure(); E.J.sang = Math.min(100, E.J.sang + 16);
      E.dire('Un rat. Sang médiocre, mains propres (+16).', 2); return true;
    },
    tue(E) { E.echouer('Un homme est mort. Le régime strict ne pardonne pas la dernière goutte.'); },
    bu(E, f) { E.gorgees = (E.gorgees || 0) + 1; E.dire(f === E.portier ? 'Il titube… et la clé change de poche.' : 'Quelques gorgées. Il ne se souviendra de rien.', 2.5); if (f === E.portier) E.cle = true; },
    maj(E, dt) {
      for (const r of E.rats) { // ils courent autour de leur grille et couinent
        r.t -= dt; const d = E.loin(r);
        if (r.t <= 0) { r.t = alea(0.5, 1.6); r.cap = Math.hypot(r.x - r.cx, r.z - r.cz) > 2 ? Math.atan2(r.cx - r.x, r.cz - r.z) : alea(0, 6.28); if (d < 12 && Math.random() < 0.3) E.sons.jouer('chouette', { x: r.x, z: r.z, vol: 0.25, vitesse: 3.4 }); }
        const v = (d < 3 ? 3.2 : 1.4) * dt, x = r.x + Math.sin(r.cap) * v, z = r.z + Math.cos(r.cap) * v;
        if (!bloque(x, z, 0.25)) { r.x = x; r.z = z; } r.o.position.set(r.x, 0, r.z); r.o.rotation.y = r.cap;
      }
      for (const f of [...E.gardes, E.portier]) if (E.garder(f, dt)) return E.echouer('La milice vous a reconnu : la cloche sonne, le quartier s’éveille.');
      if (!E.cle && E.portier.sommeil > 0 && E.loin(E.portier) < 1.7 && !E.J.ponction) { E.cle = true; E.SONS.gain(); E.dire('Vous cueillez la clé à sa ceinture.', 2.5); }
      if (E.cle && !E.porte.ouvert) { E.porte.ouvrir(); E.sortie.o.visible = true; E.objectif('La porte est ouverte. Quittez le quartier, les mains propres.'); }
      E.porte.maj(dt);
      E.jauges.push(['Soupçon de la milice', Math.max(...[...E.gardes, E.portier].map((f) => f.soupcon)), '#ffb040']);
      if (E.cle && E.sur(E.sortie, 2.4)) { E.sons.jouer('cloche', { vitesse: 0.8, vol: 0.6 }); E.reussir('L’allée est déserte, la cloche sonne doucement. Aucun mort cette nuit : seulement quelques hommes un peu pâles.'); }
    },
  },
  // ------------------------------------------------------------------ 2
  {
    id: 'nobles', cat: 0, titre: 'Sangs nobles uniquement', lieu: 'La Grande Salle, un soir de réception',
    resume: 'Trois sangs brillent d’or écarlate : l’inquisiteur, le duc, l’alchimiste. Ignorez tous les autres.',
    scene: 'Du haut du balcon, votre vision sanguine s’éveille : la foule est grise. Trois cœurs seulement battent d’or écarlate.',
    consigne: 'Mordez les 3 nobles, par derrière, en tenant E. Brisez un vase (E) pour attirer le plus proche dans un recoin.',
    look: 'sanguin', depart: { x: 0, y: ETAGE, z: -6.8, angle: 0, sang: 70 }, plan: [[-9, 9.4, -7], [9, 8.6, -7], [0, 1, 2]],
    morsure: 'longue', interdits: { vol: 'Un battement d’ailes sous la charpente, et tous lèveraient la tête.' },
    installer(E) {
      const F = E.figurants;
      E.nobles = [E.pnj('inquisiteur', -4, -6, { y: 0, ronde: [[-4.5, -5.9], [4.5, -5.9]], halte: 6 }), E.pnj('duc', 3.6, 3, { y: 0, ronde: [[3.6, 3.4], [3.6, -3.6]], halte: 6 }), E.pnj('alchimiste', -3.8, 2, { y: 0, ronde: [[-3.8, -3.6], [-3.8, 3.4]], halte: 6 })];
      E.nobles.forEach((f) => { F.teindre(f, 'or'); f.marque = 0xff9020; });
      E.autres = [E.pnj('soldat', 5.7, -7, { y: 0, ronde: [[5.7, -6.8], [5.7, 3]], vue: 6, demi: 0.5 }), E.pnj('soldat', -5.7, 3, { y: 0, ronde: [[-5.7, 3], [-5.7, -6.8]], vue: 6, demi: 0.5 }),
        E.pnj('serviteur', -2.6, 6.3, { y: 0, ronde: [[-2.6, 6.3], [2.6, 6.3]], vue: 4, demi: 0.5 }), E.pnj('serviteur', 2.4, -7.6, { y: 0, cap: Math.PI, vue: 3.5, demi: 0.45 }), E.pnj('soldat', 0, 8.1, { y: 0, cap: Math.PI, vue: 5, demi: 0.4 })];
      E.autres.forEach((f) => F.teindre(f, 'gris'));
      E.vases = [[-10.4, -6.8], [10.4, -6.8], [-10.3, -2.4], [10.3, -2.4]].map(([x, z]) => { const o = new THREE.Mesh(new THREE.LatheGeometry([[0.1, 0], [0.28, 0.25], [0.26, 0.5], [0.12, 0.72], [0.17, 0.85]].map(([a, b]) => new THREE.Vector2(a, b)), 16), new THREE.MeshStandardMaterial({ color: 0x2c5a8a, roughness: 0.2, metalness: 0.1, side: THREE.DoubleSide })); o.position.set(x, 0, z); E.ajouter(o); return { x, z, o, t: 0 }; });
      E.ombres = E.vases.map((v) => [v.x * 0.98, v.z, 1.7]);
      E.objectif('Nobles : 0/3. Les recoins sous les galeries vous cachent.');
    },
    refuse(E, f) { if (E.nobles.includes(f)) return false; E.echouer('Sang vulgaire ! Vous avez cédé à une proie facile.'); return true; },
    agir(E) {
      if (E.vivants.some((f) => E.nobles.includes(f) && E.loin(f) < 1.9)) return false;
      const v = E.vases.find((q) => q.t <= 0 && E.loin(q) < 2 && E.J.y < 1);
      if (!v) return false;
      v.t = 14; v.o.visible = false; E.sons.jouer('lame', { vitesse: 2 }); E.sons.jouer('pierre', { vitesse: 1.8, vol: 2 }); E.eclat(v.x, 0.5, v.z, 0x5080c0, 16);
      const f = E.nobles.filter((n) => !n.mort).sort((a, b) => E.loin(a, v) - E.loin(b, v))[0];
      if (f) { f.but = [v.x * 0.97, v.z]; f.tBut = 14; f.pause = 0; E.dire('Le bruit intrigue l’un d’eux. Effacez-vous…', 2.5); }
      return true;
    },
    tue(E, f) {
      f.marque = null; const n = E.nobles.filter((q) => q.mort).length;
      E.J.eclair = 1; E.objectif(`Nobles : ${n}/3.`);
      if (n === 3) { E.secousse = 0.8; E.J.look = 'ecarlate'; E.sons.jouer('tonnerre', { vitesse: 0.8 }); E.sortie = E.repere(0, -7.2, ETAGE); E.objectif('Le sang des trois lignées vous traverse. Remontez au balcon : le clocher vous attend.'); }
    },
    maj(E, dt) {
      for (const v of E.vases) if (v.t > 0 && (v.t -= dt) <= 0) v.o.visible = true;
      for (const n of E.nobles) if (!n.mort) E.garder(n, dt, { v: 1.2, calme: true });
      for (const f of E.autres) if (E.garder(f, dt, { v: 1.3 })) return E.echouer('« Le Comte ! À moi ! » Vous êtes découvert.');
      for (const c of E.corps) if (E.t - c.mortA > 3.5) c.enfonce = (c.enfonce || 0) + dt * 0.4; // les corps se dissolvent en cendres
      E.jauges.push(['Alerte', Math.max(0, ...E.autres.filter((f) => !f.mort).map((f) => f.soupcon)), '#ffb040']);
      if (E.sortie && E.sur(E.sortie)) E.reussir('Les verrières ont rougi un instant. Trois lignées éteintes, et pas une goutte de roture.');
    },
  },
  // ------------------------------------------------------------------ 3
  {
    id: 'contrelamontre', cat: 0, titre: 'Contre-la-montre sanguin', lieu: 'Le pont en ruine du loch, sous l’orage',
    resume: 'Une malédiction double votre soif. Courez de pillard en pillard, puis sautez le pont-levis.',
    scene: 'La malédiction du pont : votre cœur s’emballe, votre vue se ferme. Seul le sang chaud repousse le voile rouge.',
    consigne: 'Courez (Maj) vers l’ouest et mordez tout ce qui fuit (E). Le dernier archer donne l’élan : sautez (C) par-dessus le vide.',
    look: 'orage', get depart() { return { x: PONT.x1 - 2.2, y: PONT.y, z: PONT.z, angle: -Math.PI / 2, sang: 56 }; }, get plan() { return [[-46, PONT.y + 9, -36], [-70, PONT.y + 5, -42], [-75, PONT.y, -51], [-92, PONT.y, -51]]; },
    soif: 8.5, gain: 20, morsure: 'mort', mortTexte: 'La soif vous a rattrapé au milieu du pont.',
    interdits: { vol: 'La foudre rôde : la malédiction vous rive au pont.', hypnose: 'Votre cœur bat trop fort pour hypnotiser.' },
    installer(E) {
      const { y, z } = PONT;
      E.proies = [[-57, 0.6], [-62, -1], [-66, 1.2], [-70.5, 0.2], [-75.5, -1], [-80, 0.8], [-84.5, 0]].map(([x, dz], i) => E.pnj('pillard', x, z + dz, { y, cap: -Math.PI / 2, facile: true, vue: 0, num: i }));
      E.archer = E.pnj('archer', -91, z, { y, cap: Math.PI / 2, facile: true }); E.archer.marque = 0xff4030;
      E.rive = E.repere(-100, z, undefined, 0xff5040, 1.6);
      E.J.pluie = 1; E.objectif('Vers l’ouest. Mordez pour rester debout.');
    },
    tue(E, f) { E.J.eclair = 1; if (f === E.archer) { E.elan = true; E.J.bondMax = 11; E.objectif('Le pont-levis se lève : courez et sautez (C) !'); E.dire('Le sang de l’archer brûle dans vos jambes. SAUTEZ (C) !', 4); } },
    fin(E) { E.J.pluie = 0; },
    maj(E, dt) {
      const { J } = E;
      if ((E.tFoudre = (E.tFoudre ?? 2) - dt) < 0) { E.tFoudre = alea(2.5, 6); J.foudre = 1; E.sons.jouer('tonnerre', { vol: 1.2, delai: alea(0.1, 0.7) }); }
      if ((E.tCoeur = (E.tCoeur ?? 0) - dt) < 0) { E.tCoeur = 0.35 + J.sang / 110; E.sons.jouer('coeur', { vitesse: 1.15, vol: 1.3 }); }
      for (const f of E.proies) if (!f.mort && !(f.etourdi > 0)) { // ils fuient en trébuchant
        const d = E.loin(f); if (d < 13 && f.x > -89) { E.figurants.aller(f, f.x - 4, PONT.z + Math.sin(f.num + E.t) * 0.9, d < 5 ? 5.2 : 3.6, dt); }
      }
      if (!E.archer.mort) { const f = E.archer, d = E.loin(f); f.cap = Math.atan2(J.x - f.x, J.z - f.z); f.vise = d < 22 && d > 2.5; if (f.vise && (f.tir = (f.tir ?? 1.5) - dt) < 0 && vueLibre(E, f)) { f.tir = 1.9; E.sons.jouer('lame', { x: f.x, z: f.z }); E.trait(f.x, f.y + 1.45, f.z, f.cap, { degats: 9, v: 17, texte: 'Une flèche !' }); } }
      E.livre.soif(Math.max(0, 1 - J.sang / 70));
      E.jauges.push(['Distance', Math.min(1, (PONT.x1 - J.x) / 42), '#ff5040']);
      if (J.x < -95.5 && J.y < PONT.y - 0.4 || J.x < -97 && J.y - E.solY(J.x, J.z) < 0.3) { E.livre.soif(0); E.secousse = 0.5; E.sons.jouer('coup'); E.reussir('Vous roulez dans la boue de l’autre rive. Le voile rouge se dissipe, votre cœur se tait enfin.'); }
    },
  },
  // ------------------------------------------------------------------ 4
  {
    id: 'frenesie', cat: 0, titre: 'Résistance à la frénésie', lieu: 'Le marché nocturne de Kilbrae',
    resume: 'Affamé, traversez la foule du marché aux lanternes sans toucher personne.',
    scene: 'Lanternes, épices, viande fraîche. Et tous ces cous nus. Votre jauge est au plus bas : ne mordez personne.',
    consigne: 'Traversez le marché jusqu’à la ruelle du sud-est, sans courir : votre cœur s’affole. Tenez E : volonté, pour résister à l’appel du sang. Ne bousculez personne.',
    look: 'marche', musique: 'marche', depart: { x: 48.4, z: 54, angle: Math.PI / 2, sang: 9 }, plan: [[61, 6, 62], [66, 3.4, 60], [70, 1.4, 54], [76, 1.4, 52]],
    interdits: { vol: 'Se transformer ici ? Autant hurler votre nom.', brume: 'La faim vous tient : impossible de vous dissoudre.', hypnose: 'Votre regard ne contrôle plus que votre propre faim.' },
    installer(E) { E.gens = foule(E, 20); E.frenesie = 0.25; E.volonte = 1; E.heurts = 0; E.fumes = []; E.marchand = E.pnj('marchand', 70.4, 58.4, { cap: Math.PI }); E.sortie = E.repere(80.5, 70.6, undefined, 0x9fd8ff); E.objectif('Traversez la place jusqu’à la ruelle calme, au sud-est.');
      for (const f of [...E.gens, E.marchand]) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: E.fumee, color: 0xff1020, transparent: true, opacity: 0.5, depthWrite: false })); s.scale.set(0.7, 1.7, 1); E.ajouter(s); E.fumes.push([s, f]); } },
    agir() { return true; },
    maj(E, dt) {
      const { J } = E, tenu = E.touches.has('KeyE') && E.volonte > 0;
      E.volonte = Math.max(0, Math.min(1, E.volonte + (tenu ? -dt * 0.17 : dt * 0.12)));
      const gens = [...E.gens, E.marchand];
      for (const [s, f] of E.fumes) { const t = (E.t * 0.6 + f.num * 0.3) % 1; s.position.set(f.x + Math.sin(E.t * 2 + f.num) * 0.12, 1.5 + t * 1.3, f.z); s.material.opacity = 0.42 * (1 - t); }
      for (const f of E.gens) flaner(E, f, dt * (E.pic > 0 ? 0.2 : 1));
      const pres = gens.map((f) => [E.loin(f), f]).sort((a, b) => a[0] - b[0]), [d, cou] = pres[0];
      E.frenesie += dt * ((d < 3.2 ? 0.13 * (1 - d / 3.2) + 0.03 : -0.03) - (tenu ? 0.12 : 0) + (E.court ? 0.12 : 0));
      const appel = Math.max(0, E.frenesie - 0.15) * (d < 3.6 ? 1 : 0) * (tenu ? 0.15 : 1), a = Math.atan2(cou.x - J.x, cou.z - J.z);
      J.derive = [Math.sin(a) * appel * 2.3, Math.cos(a) * appel * 2.3];
      E.roulis = Math.sin(E.t * 1.7) * 0.035 * E.frenesie;
      E.livre.soif(0.25 + 0.55 * E.frenesie);
      if (d < 0.72 && !(E.tHeurt > 0)) { E.tHeurt = 1.6; E.heurts++; E.frenesie += 0.14; E.sons.jouer('coup', { vol: 0.5 }); E.dire(['« Hé ! Regardez où vous allez ! »', '« Vos mains sont glacées, monsieur… »', '« Ces yeux… Seigneur ! »'][E.heurts - 1] || '', 2); cou.cap = a + Math.PI; cou.arret = 2; }
      E.tHeurt = Math.max(0, (E.tHeurt || 0) - dt);
      if ((E.tCoeur = (E.tCoeur ?? 0) - dt) < 0) { E.tCoeur = 1.1 - 0.6 * E.frenesie; E.sons.jouer('coeur', { vol: 1 + E.frenesie }); }
      if (E.etape === 0 && E.loin(E.marchand) < 5) { E.etape = 1; E.pic = 3.4; E.frenesie = Math.max(E.frenesie, 0.45); E.sons.jouer('lame', { vitesse: 1.6 }); E.dire('Le marchand s’entaille le doigt. DÉTOURNEZ LE REGARD et tenez E !', 3.4); E.goutte = E.ajouter(new THREE.Mesh(new THREE.SphereGeometry(0.05, 8, 6), new THREE.MeshBasicMaterial({ color: 0xff0010 }))); E.goutte.position.set(70.4, 1.35, 57.9); E.marchand.marque = 0xff0010; }
      if (E.pic > 0) {
        E.pic -= dt; J.frein = 0.55; E.goutte.position.y = Math.max(0.05, 1.35 - (3.4 - E.pic) * 0.4); E.livre.soif(0.7 + 0.2 * Math.sin(E.t * 9));
        const face = Math.cos(Math.atan2(E.marchand.x - J.x, E.marchand.z - J.z) - J.angle) > 0.25;
        E.frenesie += dt * (face ? 0.3 : tenu ? -0.05 : 0.1);
        if (E.pic <= 0) { J.frein = 1; E.marchand.marque = null; E.scene.remove(E.goutte); E.dire('Vous avez tenu. La ruelle est derrière lui.', 2.5); }
      }
      E.frenesie = Math.max(0, E.frenesie);
      E.jauges.push(['Frénésie', E.frenesie, '#ff2030'], [`Volonté (tenez E) — bousculades ${E.heurts}/3`, E.volonte, '#8fb8ff']);
      if (E.frenesie >= 1) { E.sons.jouer('morsure'); return E.echouer('Vos crocs ont décidé pour vous. Le marché hurle.'); }
      if (E.heurts >= 3) return E.echouer('Trop de regards sur ce passant livide et brutal. On crie au vampire.');
      if (E.sur(E.sortie)) { E.roulis = 0; E.sons.jouer('souffle', { vitesse: 0.7 }); E.reussir('Derrière les échoppes, le silence. Vous soufflez enfin : personne n’a rien vu, personne n’a saigné… par vous.'); }
    },
    fin(E) { E.livre.soif(0); },
  },
  // ------------------------------------------------------------------ 5
  {
    id: 'aube', cat: 1, titre: 'Danse avec l’aube', lieu: 'Les toits de Glencairn, au lever du soleil',
    resume: 'Courez d’ombre en ombre sur les toits pendant que le soleil se lève, jusqu’à la lucarne de la crypte.',
    scene: 'L’horizon est encore bleu nuit. Dans quelques instants, le soleil percera entre les cheminées : l’ardoise deviendra mortelle.',
    consigne: 'Filez vers l’ouest (Maj, bond : C). Les cheminées et les auvents projettent des ombres qui rétrécissent. La lucarne est au bout.',
    look: 'aube', depart: { x: 27.5, y: 10.7, z: 6.5, angle: Math.PI, sang: 100 }, plan: [[-31, 16, -2], [-25, 13.4, -16], [6, 12, -15], [22, 13.5, -12]],
    limite: 44, tard: 'Le soleil est haut. Il ne reste qu’un peu de cendre sur l’ardoise.', mortTexte: 'La lumière vous a réduit en cendres.',
    interdits: { vol: 'Une chauve-souris en plein soleil brûle en un battement d’ailes.', hypnose: 'Personne, ici, que le soleil.', brume: 'La brume se dissipe à la lumière.' },
    installer(E) {
      const T = 10.7;
      E.abris = [[25, 3, 1.6, 2.6, 'c'], [22, -1.5, 2, 2.4, 'c'], [17.5, -5.5, 1.8, 2.6, 'a'], [15.7, -8.2, 1.8, 2.4, 'c'], [9, -12, 2.2, 2.8, 'a'], [4.5, -15.5, 1.6, 2.6, 'c'], [-0.5, -13, 2.2, 2.4, 'a'], [-5, -16.5, 1.7, 2.7, 'c'], [-9.5, -12.5, 1.8, 2.4, 'c'], [-14.5, -9.5, 2.2, 2.8, 'a'], [-18, -5, 1.6, 2.5, 'c'], [-21.5, -1, 1.8, 2.4, 'c'], [-24.5, 3, 1.8, 2.6, 'a'], [-13, -17.5, 1.8, 2.6, 'c'], [-6, -21.5, 2, 2.6, 'a'], [0.4, -24, 1.7, 2.6, 'c']];
      const rects = [];
      for (const [x, z, l, h, type] of E.abris) {
        if (type === 'c') { E.boite(0x5a4a48, 1.1, h, l * 1.5, x, T + h / 2, z, { matiere: 'taille1' }); E.boite(0x3a3034, 1.3, 0.25, l * 1.5 + 0.25, x, T + h, z, { matiere: 'pierre' }); for (const s of [-0.4, 0.4]) { const m = E.boite(0x6a3a28, 0.4, 0.5, 0.4, x, T + h + 0.35, z + s * l); m.rotation.y = 0.4; } rects.push({ r: [x - 0.55, z - l * 0.75, x + 0.55, z + l * 0.75], b: T, h: T + h, mur: false }); } else { // auvent de toile sur mâts
          E.boite(0x7c1a18, 0.06, l * 1.7, h * 0.95, x, T + h * 0.62, z, { rx: Math.PI / 2, rz: 0, side: THREE.DoubleSide }).rotation.set(Math.PI / 2, 0.75, 0); for (const s of [-1, 1]) { E.boite(0x3a2818, 0.1, h, 0.1, x + 0.7, T + h / 2, z + s * l * 0.8); }
        }
      }
      E.volumes(rects, [{ r: [9.6, -12, 14.5, -7], b: T, h: T + 0.35 }]);
      for (let i = 0; i < 9; i++) E.boite([0x5a3a20, 0x4a2e1a][i % 2], 0.5, 0.1, 5, 9.9 + i * 0.54, T + 0.3, -9.5, { matiere: 'bois' }); // planches jetées par-dessus le muret
      // la lumière sur les toits : une image recalculée au fil du soleil
      E.L = 128; E.P = 80; E.pix = new Uint8Array(E.L * E.P * 4);
      E.tex = new THREE.DataTexture(E.pix, E.L, E.P); E.tex.magFilter = THREE.LinearFilter; E.tex.needsUpdate = true;
      const nappe = new THREE.Mesh(new THREE.PlaneGeometry(64, 40).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: E.tex, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, fog: false }));
      nappe.position.set(0, T + 0.09, -9); E.ajouter(nappe);
      E.soleil = E.ajouter(new THREE.Sprite(new THREE.SpriteMaterial({ map: E.fumee, color: 0xffb050, blending: THREE.AdditiveBlending, depthWrite: false, fog: false }))); E.soleil.scale.setScalar(70);
      const lucarne = E.boite(0x2a1c14, 1.6, 0.2, 1.6, -27, T + 0.1, 6.2); lucarne.material.color.set(0x140a0c);
      E.boite(0x2a1c14, 1.6, 0.2, 1.6, -2, T + 0.1, -24);
      E.fin_ = E.repere(-27, 6.2, T, 0x9fd8ff); E.objectif('La lucarne, au bout des toits de l’ouest.');
    },
    /** 0 à l’ombre, 1 en plein soleil. */
    soleil(E, x, z) {
      const t = E.t - 5; if (t < 0) return 0;
      const e = 0.09 + t * 0.0125; // hauteur du soleil, à l'est
      for (const [ax, az, l, h] of E.abris) { const d = ax - x; if (d > -1.1 && d < h / Math.tan(e) && Math.abs(z - az) < l * 0.95) return 0; }
      const front = Math.min(1, t / 3) * 64 - (32 - x); // le soleil touche d'abord l'est
      return Math.max(0, Math.min(1, front / 5));
    },
    maj(E, dt) {
      const { J } = E, p = Math.min(1, E.t / 40);
      J.aube = p; E.soleil.position.set(260, -18 + p * 85, -30);
      if ((E.tPix = (E.tPix || 0) - dt) < 0) { E.tPix = 0.12; for (let j = 0, k = 0; j < E.P; j++) for (let i = 0; i < E.L; i++, k += 4) { const v = this.soleil(E, -32 + (i + 0.5) * 0.5, 11 - (j + 0.5) * 0.5); E.pix[k] = 255 * v; E.pix[k + 1] = 168 * v; E.pix[k + 2] = 70 * v; E.pix[k + 3] = 150; } E.tex.needsUpdate = true; }
      const s = J.y > 9 ? this.soleil(E, J.x, J.z) : 0;
      if (s > 0.15) { J.sang -= 34 * s * dt; if ((E.tGres = (E.tGres || 0) - dt) < 0) { E.tGres = 0.35; E.SONS.brule(); E.eclat(J.x, J.y + 1.2, J.z, 0xffa040, 5); E.fumer(J.x, J.y + 0.8, J.z, 0.5, 0.9, 0x4a4040); } }
      E.livre.soif(s * 0.6);
      E.jauges.push([s > 0.15 ? 'LE SOLEIL VOUS BRÛLE' : 'À l’ombre', s > 0.15 ? 1 : 0.15, s > 0.15 ? '#ffb030' : '#5a4a90']);
      if (J.y < 9.5) return E.echouer('Vous avez quitté les toits : la cour est déjà baignée de soleil.');
      if (E.etape === 0 && E.sur(E.fin_, 1.6)) { // la première est condamnée : il faut revenir, face au soleil
        E.etape = 1; E.scene.remove(E.fin_.o); E.sons.jouer('bois', { vitesse: 0.8 }); E.sons.jouer('coup');
        for (const r of [0.5, -0.4]) E.boite(0x7a5230, 1.9, 0.08, 0.28, -27, 10.95, 6.2, { ry: r });
        E.fin_ = E.repere(-2, -24, 10.7, 0x9fd8ff); E.dire('Clouée ! Les chasseurs sont passés par là. L’autre lucarne, au nord-est, vite !', 3.5); E.objectif('La lucarne du nord, face au soleil.');
      } else if (E.sur(E.fin_, 1.6)) { E.sons.jouer('grille'); E.livre.soif(0); J.aube = 1; E.reussir('Le volet claque derrière vous. Un dernier rai de lumière, puis l’obscurité fraîche de la crypte.'); }
    },
  },
  // ------------------------------------------------------------------ 6
  {
    id: 'brulure', cat: 1, titre: 'Zéro brûlure', lieu: 'Les cachots, la crypte et les cuisines, tenus par l’Inquisition',
    resume: 'Flèches enflammées, mares d’huile, bourreau au fléau ardent : pas une seule brûlure.',
    scene: 'L’Inquisition tient vos sous-sols. Braseros, huile et poix : un seul faux pas et tout s’embrase.',
    consigne: 'D’est en ouest, sans une brûlure. Un battement de cape (E) souffle une torche proche. Au bout : l’écluse.',
    look: 'fournaise', depart: { x: 13.9, z: 14.9, angle: -Math.PI / 2, sang: 100 }, plan: [[5.6, 3.3, 10.8], [1.5, 2.2, 12.6], [-5.6, 1.4, 15]],
    interdits: { vol: 'Trop de flammes, trop peu de plafond.', brume: 'La chaleur dissipe la brume avant qu’elle ne se forme.' },
    blesse(E) { E.echouer('Brûlé ! Le feu ne vous laisse qu’une chance.'); return true; },
    installer(E) {
      E.torches = [E.pnj('milicien', 11.5, 14.6, { y: 0, ronde: [[11.9, 14.4], [8.6, 14.4]], flambeau: true, vue: 0 }), E.pnj('milicien', 9.8, 11.6, { y: 0, ronde: [[8.6, 15.4], [11.9, 15.4]], flambeau: true, vue: 0 })];
      E.archers = [E.pnj('archer', -5.6, 14.6, { y: 0, cap: Math.PI / 2, vue: 0, tir: 1.2 }), E.pnj('archer', -5.6, 15.5, { y: 0, cap: Math.PI / 2, vue: 0, tir: 2.2 })];
      E.archers.forEach((a) => { a.vise = 1; a.mordable = false; }); E.torches.forEach((a) => { a.mordable = false; });
      const rects = [];
      for (const [x, z] of [[4.2, 14.3], [1.4, 15.4], [-1.6, 14.2]]) { E.boite(0x4a4650, 0.9, 1.9, 1.1, x, 0.95, z, { matiere: 'taille1' }); E.boite(0x5a5660, 1.1, 0.15, 1.3, x, 1.95, z, { matiere: 'pierre' }); rects.push({ r: [x - 0.45, z - 0.55, x + 0.45, z + 0.55], b: 0, h: 5, mur: true }); }
      E.volumes(rects);
      E.huiles = [[3, 15.4], [0, 14.2], [-3.4, 15.2], [-9.6, 14], [-10.2, 17.6], [-14.6, 12.4], [-16.8, 15.2]].map(([x, z]) => { const o = new THREE.Mesh(new THREE.CircleGeometry(0.85, 20).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x0a0806, roughness: 0.08, metalness: 0.4 })); o.position.set(x, 0.04, z); E.ajouter(o); const f = creerFlamme(1.1, undefined, true); f.position.set(x, 0.05, z); f.visible = false; E.ajouter(f); return { x, z, f, feu: 0 }; });
      E.bourreau = E.pnj('bourreau', -10, 12.6, { y: 0, ronde: [[-17, 12.6], [-10, 12.6], [-10, 17.4], [-17, 17.4]], vue: 0 }); E.bourreau.mordable = false;
      E.roue = E.ajouter(new THREE.Mesh(new THREE.TorusGeometry(0.5, 0.07, 8, 24), new THREE.MeshStandardMaterial({ color: 0x6a4a2a, metalness: 0.6, roughness: 0.4 }))); E.roue.position.set(-15, 1.3, 10); E.ecluse = E.repere(-15, 10.7, 0, 0x60c0ff);
      E.objectif('Traversez les cachots vers l’ouest.');
    },
    agir(E) { // battement de cape
      if (E.loin(E.ecluse) < 1.6) return true;
      if (E.tCape > 0) return true;
      E.tCape = 2.2; E.sons.jouer('ailes'); E.J.morsure = 0.3;
      const f = E.torches.filter((t) => E.loin(t) < 3.4)[0];
      if (f) { f.eteint = 7; E.sons.jouer('brule', { vol: 0.6 }); E.fumer(f.x, 1.2, f.z, 0.6, 1.2); E.dire('La torche s’éteint. Passez !', 1.6); }
      for (const h of E.huiles) if (h.feu > 0 && E.loin(h) < 3) h.feu = 0;
      return true;
    },
    impact(E, t) { if (t.feu) this.allumer(E, t.o.position.x, t.o.position.z, 1.6); },
    allumer(E, x, z, r) { for (const h of E.huiles) if (!(h.feu > 0) && Math.hypot(h.x - x, h.z - z) < r) { h.feu = 3.5; E.sons.jouer('brule', { x: h.x, z: h.z }); } },
    maj(E, dt) {
      const { J } = E; E.tCape = Math.max(0, (E.tCape || 0) - dt);
      for (const f of E.torches) { if (f.eteint > 0) f.eteint -= dt; else f.eteint = 0; E.figurants.patrouiller(f, dt, 1.7, 0.8); if (!f.eteint && E.loin(f) < 1.05 && !(J.esquive > 0)) return C_(E, 'La torche a léché votre cape.'); }
      for (const f of E.archers) { f.cap = Math.PI / 2; if (J.x < 7.2 && J.x > -5 && (f.tir -= dt) < 0) { f.tir = 2.1; E.sons.jouer('siffle', { x: f.x, z: f.z }); E.trait(f.x + 0.6, 1.4, f.z, Math.PI / 2, { feu: true, v: 11, texte: '' }); } f.facile = true; }
      for (const t of E.traits || []) if (t.feu) this.allumer(E, t.o.position.x, t.o.position.z, 0.7);
      const b = E.bourreau; E.figurants.patrouiller(b, dt, 1.75, 0.35); this.allumer(E, b.x, b.z, 0.9);
      if (E.loin(b) < 1.7 && !(J.esquive > 0)) return C_(E, 'Le fléau ardent du bourreau.');
      for (const h of E.huiles) { h.feu = Math.max(0, h.feu - dt); h.f.visible = h.feu > 0; if (h.feu > 0.2 && E.loin(h) < 0.95 && !(J.esquive > 0)) return C_(E, 'L’huile en feu.'); }
      if (E.etape === 0 && J.x < 6.8) { E.etape = 1; E.objectif('Le couloir des archers : de pilier en pilier, sans toucher l’huile enflammée.'); }
      if (E.etape === 1 && J.x < -7.6) { E.etape = 2; E.objectif('Le bourreau tourne autour de la table. Atteignez l’écluse, au nord, et tenez E.'); }
      if (E.loin(E.ecluse) < 1.5) {
        const tenu = E.touches.has('KeyE'); E.vanne = Math.max(0, (E.vanne || 0) + (tenu ? dt : -dt)); E.roue.rotation.z = E.vanne * 3; E.jauges.push(['Tenez E : le verrou de l’écluse', E.vanne / 2.6, '#60c0ff']);
        if (tenu && Math.random() < dt * 4) E.sons.jouer('grille', { vol: 0.3, vitesse: 1.4 });
        if (E.vanne > 2.6) { E.huiles.forEach((h) => { h.f.visible = false; }); [b, ...E.torches].forEach((f) => { f.eteint = 99; }); const eau = E.boite(0x2a6a90, 38, 0.3, 11.5, 0, 0.25, 15, { transparent: true, opacity: 0.6, roughness: 0.05 }); eau.position.y = 0.3; E.secousse = 1.2; J.look = 'crypte'; E.sons.jouer('souffle', { vitesse: 0.35, vol: 2 }); E.reussir('Un torrent glacé envahit les cachots. Toutes les flammes meurent d’un coup, et votre cape n’a pas une trace.'); }
      }
    },
  },
  // ------------------------------------------------------------------ 7
  {
    id: 'invitation', cat: 1, titre: 'Sans invitation', lieu: 'Le château de Glencairn, portes bénies',
    resume: 'Les grandes portes vous sont interdites. Cheminée, égout ou fenêtre : volez le titre de propriété et ressortez par le balcon.',
    scene: 'Un prêtre a béni les portes en votre absence. Un nouveau maître dort dans vos draps. Reprenez l’acte de propriété, sans passer par l’entrée.',
    consigne: 'Une aura dorée garde chaque porte. Trois accès : la cheminée du toit ouest, la grille de l’égout à l’est, la fenêtre de la terrasse. À l’intérieur, ne touchez pas le tapis de l’entrée.',
    look: 'manoir', depart: { x: 0, z: 37, angle: Math.PI, sang: 100 }, plan: [[14, 9, 44], [-12, 12, 40], [0, 4, 18], [0, 7, 12]],
    morsure: 'doux',
    installer(E) {
      E.auras = [[0, 21.2, 3.2, 0], [-30.3, 0, 3.2, 1], [0, -49.2, 4, 0]].map(([x, z, l, t]) => { const o = E.ajouter(new THREE.Mesh(new THREE.PlaneGeometry(l + 0.6, 4.4), new THREE.MeshBasicMaterial({ map: aura(), transparent: true, opacity: 0.4, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false }))); o.position.set(x, 2.2, z); o.rotation.y = t ? Math.PI / 2 : 0; return { x, z, o }; });
      E.acces = [{ ...E.repere(-24, -3, 10.7, 0xb070ff), vers: [-16.4, ETAGE, -2.4], nom: 'le conduit de la cheminée' }, { ...E.repere(21.8, 15, undefined, 0xb070ff), vers: [16.6, 0, 14.6], nom: 'la grille rouillée de l’égout' }];
      E.fenetre = E.repere(15.2, 10.4, ETAGE, 0xb070ff); E.boite(0x5a4038, 1.6, 2.4, 1.6, -24, 11.9, -1.2, { matiere: 'taille1' }); E.boite(0x2a2024, 1.9, 0.2, 1.9, -24, 13.1, -1.2, { matiere: 'pierre' });
      E.majordome = E.pnj('majordome', -8, -6.8, { y: ETAGE, ronde: [[-8, -6.8], [8, -6.8]], vue: 7, demi: 0.5 });
      E.gens = [E.majordome, E.pnj('soldat', 26, -4, { y: ETAGE, ronde: [[27, -4], [15, -4]], vue: 7, demi: 0.5 }), E.pnj('soldat', 5, 6.4, { y: 0, ronde: [[4, -6], [4, 5.4]], vue: 7, demi: 0.5 }), E.pnj('serviteur', 21, 6, { y: ETAGE, ronde: [[25, 6.4], [16, 6.4]], vue: 5, demi: 0.5 })];
      E.boite(0x4a2c18, 1.7, 0.12, 0.9, 17, ETAGE + 0.85, -6.8); for (const [a, b] of [[-0.75, -0.35], [0.75, -0.35], [-0.75, 0.35], [0.75, 0.35]]) E.boite(0x3a2010, 0.1, 0.8, 0.1, 17 + a, ETAGE + 0.4, -6.8 + b);
      E.volumes([{ r: [16.15, -7.25, 17.85, -6.35], b: ETAGE, h: ETAGE + 0.9, mur: false }]);
      E.acte = E.boite(0xf0e0b0, 0.35, 0.03, 0.5, 17, ETAGE + 0.94, -6.8, { emissive: 0xc09030, emissiveIntensity: 0.8, ry: 0.3 }); E.but = E.repere(17, -5.7, ETAGE, 0xffc84a, 0.7);
      E.objectif('Trouvez une entrée que nul humain n’emprunte.');
    },
    agir(E) {
      const a = E.acces.find((q) => E.sur(q, 1.8));
      if (a) { E.passage([a.vers[0], a.vers[1], a.vers[2]]); E.dire(`Vous vous glissez par ${a.nom}.`, 3); E.dedans = true; E.entree = a.nom; return true; }
      if (!E.vole && E.sur(E.but, 1.6)) { E.vole = true; E.scene.remove(E.acte); E.but.o.visible = false; E.SONS.gain(); E.fenetre.o.visible = false; E.sortie = E.repere(0, 19.2, ETAGE, 0xffc84a); E.objectif('L’acte est à vous. Gagnez la terrasse et envolez-vous (F) au-dessus de la forêt.'); return true; }
      return false;
    },
    tue(E) { E.echouer('Un cadavre au matin, et tout le comté saura. Il fallait passer sans laisser de trace.'); },
    maj(E, dt) {
      const { J } = E, piece = E.pieceDe(J.x, J.y, J.z);
      for (const a of E.auras) { a.o.material.opacity = 0.62 + 0.2 * Math.sin(E.t * 2.2); if (J.y < 4 && E.loin(a) < 1.9) return E.echouer('L’aura vous foudroie : un vampire n’entre pas sans invitation.'); }
      if (piece && piece !== 'terrasse' && piece !== 'cour' && !E.dedans) { E.dedans = true; E.entree = 'la fenêtre de la terrasse'; E.dire('Le parquet craque sous vos pas. Le majordome veille.', 3); }
      if (E.dedans && !E.vole) E.objectif('L’acte est sur le bureau de la Galerie des Portraits, à l’étage, à l’est.');
      if (piece === 'hall' && J.y < 0.6 && Math.abs(J.x) < 1.3 && Math.abs(J.z) < 8.5 && !(J.saut > 0)) return E.echouer('Le tapis de l’entrée, béni lui aussi, s’embrase sous vos pas.');
      for (const f of E.gens) if (E.garder(f, dt, { v: 1.4 })) return E.echouer(f === E.majordome ? 'Le majordome lève sa lanterne et crie.' : 'On vous a vu. Le château se réveille.');
      E.jauges.push(['Vigilance', Math.max(...E.gens.map((f) => f.soupcon)), '#ffb040']);
      if (E.vole && J.chauve && (J.z > 23 || J.y > 13)) E.reussir(`Entré par ${E.entree || 'la fenêtre'}, sorti par le balcon. L’acte de propriété est à vous, et aucune porte n’a tourné.`);
    },
  },
];
const vueLibre = (E, f) => E.vue(f, E.J, f.y);
function C_(E, t) { E.SONS.brule(); E.echouer(`Brûlé ! ${t}`); }
