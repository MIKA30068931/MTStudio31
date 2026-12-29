// Présentation des pièces : à la première visite, un plan de cinéma suit le Comte qui entre.
// Une vidéo « cinematiques/<pièce>.mp4 » posée à côté de la page prend la place du plan calculé.
import * as THREE from 'three';
import { SALLES, plein } from './etages.js';

/** Pièces qui ont leur vidéo dans jeu/cinematiques/. */
const VIDEOS = [];

/** x, z : là où le Comte s'arrête, dos tourné vers yaw ; cote : -1 pour filmer de l'autre côté ; large, vise : chemin et regard imposés au second plan. */
const PLANS = {
  crypte: { sous: 'Un siècle de sommeil s’achève', texte: 'Votre tombeau, vos cierges, et le silence de ceux qui vous ont oublié.', x: 0, z: 13, yaw: Math.PI },
  hall: { sous: 'Le banquet des damnés', x: 0, z: 6.6, yaw: 0, face: [[1.9, 1.35, 5.3], [1.2, 1.5, 5.1]], large: [[-8.6, 6.4, 7.8], [-1.3, 2.1, 8.4]], vise: [[2, 1, -3], [1.5, 1.6, -4]] },
  biblio: { sous: 'Mille ans de sang et d’encre', texte: 'Le Grimoire maudit attend sur son lutrin.', x: -24, z: 0, yaw: 4.71 },
  chapelle: { sous: 'La seule lumière qui vous blesse', texte: 'Une relique dort au fond de la nef. L’aube y entre par les vitraux.', x: 15.6, z: 2.6, yaw: 4.45 },
  gardes: { sous: 'Des hommes qui ne dorment jamais', texte: 'Trois chasseurs montent la garde. Aucun ne regarde derrière lui.', x: 0, z: -12, yaw: 0 },
  cave: { sous: 'Le garde-manger des mauvais jours', texte: 'Entre les tonneaux, quelque chose court.', x: -21, z: -13, yaw: 0 },
  cour: { sous: 'Au-dessus du gouffre', texte: 'Sept anneaux de brume flottent sur le vide. Il faudra des ailes.', x: 21, z: -10.8, yaw: 0, libre: true, large: [[20.2, 1.7, -7.4], [20.4, 1.75, -8.2]], vise: [[21, 1.3, -17], [20.7, 1.7, -18]] },
  cuisine: { sous: 'Le festin se prépare', x: -15, z: 13, yaw: 4.2 },
  cachots: { sous: 'Les invités du Comte', x: 11, z: 14.6, yaw: 1.4 },
  trone: { sous: 'Ici, l’on s’agenouille', x: 0, z: -13.6, yaw: 0 },
  chambre: { sous: 'Le repos du maître', x: -19, z: -1.6, yaw: 1.25 },
  bain: { sous: 'La jeunesse a un prix', x: -19.4, z: 4.4, yaw: 1.6 },
  fiancees: { sous: 'Elles attendent votre retour', x: -19, z: -13, yaw: 1.57 },
  labo: { sous: 'Ce que la science n’ose nommer', x: -18, z: -19.6, yaw: 0.5 },
  portraits: { sous: 'Cinq siècles vous regardent', x: 16, z: -3.4, yaw: -1.1 },
  musique: { sous: 'Une note tenue depuis un siècle', x: 22, z: 5, yaw: -1.57 },
  terrasse: { sous: 'Votre domaine, sous la lune', x: 0, z: 13, yaw: Math.PI },
};
const DUREE = 6.5, PAS = 1.05, CLE = 'glencairn.cinematiques';
const stocke = (v) => { try { if (v === undefined) return localStorage.getItem(CLE) !== '0'; localStorage.setItem(CLE, v ? '1' : '0'); } catch { return true; } return v; };

export function creerPresentations({ J, carton, avant, apres }) {
  let P = null, actives = stocke();
  const film = document.createElement('video');
  Object.assign(film, { id: 'film', muted: true, playsInline: true, preload: 'auto', hidden: true });
  film.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;object-fit:cover;background:#000;z-index:5;pointer-events:none';
  document.body.append(film);
  const v = new THREE.Vector3();

  /** Une position de caméra, ramenée dans la pièce et devant les murs. */
  function poser(piece, t, [px, py, pz]) {
    const [x0, z0, x1, z1] = SALLES[piece].r, m = 0.6, y = P.y + py;
    if (PLANS[piece].libre) return [px, y, pz];
    const x = Math.min(x1 - m, Math.max(x0 + m, px)), z = Math.min(z1 - m, Math.max(z0 + m, pz));
    let k = 1;
    for (let i = 4; i <= 20; i++) if (plein(t.x + (x - t.x) * i / 20, t.z + (z - t.z) * i / 20, 0.25, P.y + 1.5 + (y - P.y - 1.5) * i / 20, 0.2)) { k = Math.max(0.2, (i - 2) / 20); break; }
    return [t.x + (x - t.x) * k, y, t.z + (z - t.z) * k];
  }
  /** Deux plans : le Comte entre, de face ; puis la pièce, par-dessus son épaule. */
  function preparer(piece) {
    const d = PLANS[piece], sx = Math.sin(d.yaw), sz = Math.cos(d.yaw), y = P.y, c = d.cote || 1; // derrière lui : (sx, sz) ; à sa droite : (-sz, sx)
    const point = (av, dr, h) => [d.x - sx * av - sz * dr * c, h, d.z - sz * av + sx * dr * c], mondes = (l) => l.map(([x, h, z]) => [x, y + h, z]);
    const face = d.face || [point(1.9, 1.5, 1.35), point(2.5, 0.7, 1.5)];
    const large = d.large || [point(-2.2, 1.9, 2.5), point(-3.2, 1.15, 1.75)];
    return {
      face: face.map((q) => poser(piece, d, q)),
      large: large.map((q) => poser(piece, d, q)), vise: mondes(d.vise || [point(3, 1.2, 1), point(3, 0.75, 1.45)]),
    };
  }
  function finir() {
    if (!P) return;
    const { piece, garde } = P;
    P = null; film.pause(); film.hidden = true; carton(); document.body.classList.remove('presentation');
    Object.assign(J, garde);
    apres(piece);
  }
  addEventListener('pointerdown', () => { if (P?.t > 0.5) finir(); });
  return {
    get actif() { return !!P; },
    get plan() { return P; },
    pieces: Object.keys(PLANS),
    /** Lance la présentation si la pièce n'a pas encore été vue. */
    entrer(piece) {
      J.vues ||= new Set();
      if (P || !actives || !PLANS[piece] || J.vues.has(piece)) return false;
      J.vues.add(piece);
      const d = PLANS[piece], sx = Math.sin(d.yaw), sz = Math.cos(d.yaw);
      P = { piece, t: 0, duree: DUREE, y: 0, garde: { x: J.x, y: J.y, z: J.z, angle: J.angle, vy: 0, gel: false, reelle: 0 } };
      P.y = SALLES[piece].y[0] > 4 ? 5.4 : 0;
      Object.assign(J, { x: d.x + sx * 2.6, z: d.z + sz * 2.6, y: P.y, vy: 0, angle: d.yaw + Math.PI, gel: true, chute: 0 });
      P.cap = J.angle;
      P.cam = preparer(piece);
      document.body.classList.add('presentation');
      avant(P.cap);
      carton(SALLES[piece].nom, d.sous, d.texte || SALLES[piece].texte || '');
      if (VIDEOS.includes(piece)) {
        const moi = P;
        film.src = `cinematiques/${piece}.mp4`;
        film.onplaying = () => { if (P === moi) { film.hidden = false; P.t = Math.min(P.t, 0.6); P.duree = film.duration || DUREE; } };
        film.play()?.catch(() => { film.hidden = true; });
      }
      return true;
    },
    passer() { if (P?.t > 0.4) finir(); return true; },
    /** Coupe les présentations, ou les rétablit en rejouant celle de la pièce. */
    basculer(piece) { actives = stocke(!actives); if (actives) { J.vues = new Set(); this.entrer(piece); } return actives; },
    maj(dt) {
      const d = PLANS[P.piece], reste = Math.hypot(d.x - J.x, d.z - J.z), pas = Math.min(reste, PAS * dt);
      J.x += Math.sin(P.cap) * pas; J.z += Math.cos(P.cap) * pas; J.angle = P.cap; J.reelle = reste > 0.05 ? PAS : 0;
      if ((P.t += dt) > P.duree) finir();
    },
    cadrer(cam) {
      if (!P) return;
      const coupe = P.duree * 0.42, un = P.t < coupe, t = Math.min(1, un ? P.t / coupe : (P.t - coupe) / (P.duree - coupe)), k = un ? t : 1 - (1 - t) ** 2;
      const mi = ([a, b]) => v.set(...a.map((q, i) => q + (b[i] - q) * k));
      cam.position.copy(mi(un ? P.cam.face : P.cam.large));
      if (un) { const dx = J.x - cam.position.x, dz = J.z - cam.position.z, n = Math.hypot(dx, dz) || 1; cam.lookAt(J.x + dz / n * 0.75, J.y + 1.4, J.z - dx / n * 0.75); } // il marche à droite du cadre, le titre à gauche
      else cam.lookAt(mi(P.cam.vise));
    },
  };
}
