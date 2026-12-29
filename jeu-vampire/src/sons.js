// Sons du jeu : vrais enregistrements placés dans l'espace, ambiances en boucle et deux musiques.
import nuit from '../assets/sons/nuit.mp3';
import traque from '../assets/sons/traque.mp3';
import cor from '../assets/sons/cor.mp3';
import vent from '../assets/sons/vent.mp3';
import grillons from '../assets/sons/grillons.mp3';
import feu from '../assets/sons/feu.mp3';
import loup0 from '../assets/sons/loup0.mp3';
import loup1 from '../assets/sons/loup1.mp3';
import grogne0 from '../assets/sons/grogne0.mp3';
import grogne1 from '../assets/sons/grogne1.mp3';
import aboie0 from '../assets/sons/aboie0.mp3';
import aboie1 from '../assets/sons/aboie1.mp3';
import chouette0 from '../assets/sons/chouette0.mp3';
import chouette1 from '../assets/sons/chouette1.mp3';
import corbeau from '../assets/sons/corbeau.mp3';
import tonnerre from '../assets/sons/tonnerre.mp3';
import coeur from '../assets/sons/coeur.mp3';
import ailes from '../assets/sons/ailes.mp3';
import envol from '../assets/sons/envol.mp3';
import morsure0 from '../assets/sons/morsure0.mp3';
import morsure1 from '../assets/sons/morsure1.mp3';
import boire from '../assets/sons/boire.mp3';
import brule from '../assets/sons/brule.mp3';
import siffle from '../assets/sons/siffle.mp3';
import bois from '../assets/sons/bois.mp3';
import coup0 from '../assets/sons/coup0.mp3';
import coup1 from '../assets/sons/coup1.mp3';
import cloche from '../assets/sons/cloche.mp3';
import glas from '../assets/sons/glas.mp3';
import lame from '../assets/sons/lame.mp3';
import souffle0 from '../assets/sons/souffle0.mp3';
import souffle1 from '../assets/sons/souffle1.mp3';
import branche from '../assets/sons/branche.mp3';
import grille from '../assets/sons/grille.mp3';
import pierre0 from '../assets/sons/pierre0.mp3';
import pierre1 from '../assets/sons/pierre1.mp3';
import pierre2 from '../assets/sons/pierre2.mp3';
import pierre3 from '../assets/sons/pierre3.mp3';
import herbe0 from '../assets/sons/herbe0.mp3';
import herbe1 from '../assets/sons/herbe1.mp3';
import herbe2 from '../assets/sons/herbe2.mp3';
import herbe3 from '../assets/sons/herbe3.mp3';
import note0 from '../assets/sons/note0.mp3';
import note1 from '../assets/sons/note1.mp3';
import note2 from '../assets/sons/note2.mp3';
import note3 from '../assets/sons/note3.mp3';

const FICHIERS = {
  nuit, traque, cor, vent, grillons, feu, loup0, loup1, grogne0, grogne1, aboie0, aboie1, chouette0, chouette1, corbeau, tonnerre,
  coeur, ailes, envol, morsure0, morsure1, boire, brule, siffle, bois, coup0, coup1, cloche, glas, lame, souffle0, souffle1, branche, grille,
  pierre0, pierre1, pierre2, pierre3, herbe0, herbe1, herbe2, herbe3, note0, note1, note2, note3,
};
/** [variantes, volume, portée en mètres quand le son est placé] */
const REGLAGES = {
  cor: [1, 0.55, 70], loup: [2, 0.35, 120], grogne: [2, 0.7, 26], aboie: [2, 0.7, 26], chouette: [2, 0.28, 90], corbeau: [1, 0.25, 60],
  tonnerre: [1, 0.4, 0], coeur: [1, 0.7, 0], ailes: [1, 0.35, 0], envol: [1, 0.5, 0], morsure: [2, 0.7, 20], boire: [1, 0.8, 20],
  brule: [1, 0.4, 0], siffle: [1, 0.6, 30], bois: [1, 0.5, 30], coup: [2, 0.8, 25], cloche: [1, 0.6, 0], glas: [1, 0.45, 0], lame: [1, 0.5, 20],
  souffle: [2, 0.6, 25], branche: [1, 0.35, 20], grille: [1, 0.35, 0], pierre: [4, 0.22, 15], herbe: [4, 0.3, 15], note: [4, 0.8, 0],
};
const hasard = (a, b) => a + Math.random() * (b - a);

export function creerSons() {
  let ctx = null, muet = false, maitre, effets, salle, ambiance, filtre;
  const tampons = {}, boucles = {}, oreille = { x: 0, z: 0, yaw: 0 };
  let marche = 0, cote = 0, tCoeur = 0, tAiles = 0, tLoin = 12, danger = 0;

  const gain = (v, vers) => { const g = ctx.createGain(); g.gain.value = v; g.connect(vers); return g; };
  function reverberation(duree) {
    const n = ctx.sampleRate * duree, b = ctx.createBuffer(2, n, ctx.sampleRate);
    for (let c = 0; c < 2; c++) {
      const d = b.getChannelData(c);
      for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * Math.exp(-6 * i / n) * (i < 400 ? i / 400 : 1);
    }
    const r = ctx.createConvolver();
    r.buffer = b;
    return r;
  }

  /** Boucle par recouvrement : la reprise se superpose à la fin de la précédente. */
  function boucle(nom, vers, duree, fondu = 0) {
    return boucles[nom] = { nom, sortie: gain(0, vers), duree, fondu, suite: 0, niveau: 0, enCours: null };
  }
  function entretenir(b, voulu, vitesse, dt) {
    b.niveau += (voulu - b.niveau) * Math.min(1, dt * vitesse);
    if (b.niveau < 0.002) b.niveau = 0;
    b.sortie.gain.setTargetAtTime(b.niveau, ctx.currentTime, 0.05);
    if (!tampons[b.nom]) return;
    if (!b.niveau) { if (b.enCours) { b.enCours.stop(); b.enCours = null; } b.suite = 0; return; }
    if (ctx.currentTime < b.suite - 0.4) return;
    const t = Math.max(ctx.currentTime + 0.02, b.suite), s = ctx.createBufferSource(), g = gain(1, b.sortie);
    s.buffer = tampons[b.nom];
    const fin = b.duree || s.buffer.duration - b.fondu - 0.1;
    if (b.fondu) {
      g.gain.setValueAtTime(0.001, t); g.gain.linearRampToValueAtTime(1, t + b.fondu);
      g.gain.setValueAtTime(1, t + fin); g.gain.linearRampToValueAtTime(0.001, t + fin + b.fondu);
    }
    s.connect(g);
    s.start(t);
    b.enCours = s;
    b.suite = t + fin;
  }

  let pupitre = null, archets = null;
  const api = {
    /** À appeler depuis un geste de l'utilisateur. */
    demarrer() {
      if (ctx) return;
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      ctx = new AC();
      const limite = ctx.createDynamicsCompressor();
      limite.connect(ctx.destination);
      maitre = gain(muet ? 0 : 1, limite);
      effets = gain(0.9, maitre);
      const rev = reverberation(2.2);
      salle = gain(0, rev);
      rev.connect(maitre);
      effets.connect(salle);
      filtre = ctx.createBiquadFilter();
      filtre.type = 'lowpass';
      filtre.frequency.value = 500;
      filtre.connect(maitre);
      ambiance = gain(1, filtre);
      boucle('nuit', maitre, 80);
      boucle('traque', maitre, 80 / 3);
      boucle('vent', ambiance, 0, 2.5);
      boucle('grillons', ambiance, 0, 2);
      boucle('feu', effets, 0, 1);
      // les bruitages d'abord, les musiques ensuite
      (async () => {
        for (const nom of Object.keys(FICHIERS).sort((a, b) => FICHIERS[a].length - FICHIERS[b].length)) {
          try { tampons[nom] = await ctx.decodeAudioData(FICHIERS[nom].slice().buffer); } catch { /* ce son manquera */ }
        }
        api.pret = true;
      })();
      document.addEventListener('visibilitychange', () => (document.hidden ? ctx.suspend() : ctx.resume()));
    },
    couper(oui) { muet = oui; if (ctx) maitre.gain.setTargetAtTime(oui ? 0 : 1, ctx.currentTime, 0.05); },
    get muet() { return muet; },
    /** options : x, z (son placé), vol, vitesse, i (variante), delai */
    jouer(nom, { x, z, vol = 1, vitesse = hasard(0.94, 1.06), i, delai = 0 } = {}) {
      if (!ctx || muet) return;
      const [nb, base, portee] = REGLAGES[nom];
      const b = tampons[nb > 1 ? nom + (i ?? Math.floor(Math.random() * nb)) : nom];
      if (!b) return;
      let v = base * vol, pan = 0;
      if (x !== undefined && portee) {
        const dx = x - oreille.x, dz = z - oreille.z, d = Math.hypot(dx, dz);
        v *= Math.max(0, 1 - d / portee) ** 2;
        if (v < 0.004) return;
        if (d > 0.5) pan = (dx * Math.cos(oreille.yaw) - dz * Math.sin(oreille.yaw)) / d * Math.min(1, d / 4) * 0.8;
      }
      const s = ctx.createBufferSource();
      s.buffer = b;
      s.playbackRate.value = vitesse;
      const g = gain(v, effets);
      if (ctx.createStereoPanner) { const p = ctx.createStereoPanner(); p.pan.value = pan; s.connect(p).connect(g); } else s.connect(g);
      s.start(ctx.currentTime + delai);
    },
    /** etat : vitesse, yaw, feu (distance), poursuite (bool), interieur */
    maj(dt, J, etat) {
      if (!ctx) return;
      Object.assign(oreille, { x: J.x, z: J.z, yaw: etat.yaw });
      const dehors = J.dehors, haut = J.chauve ? Math.min(1, J.alt / 25) : 0;
      danger = etat.poursuite ? 4 : Math.max(0, danger - dt); // la tension retombe avec un temps de retard
      entretenir(boucles.nuit, danger > 0 ? 0 : 0.34, danger > 0 ? 2.5 : 0.6, dt);
      entretenir(boucles.traque, danger > 0 ? 0.42 : 0, danger > 0 ? 3 : 0.8, dt);
      entretenir(boucles.vent, dehors ? 0.16 + haut * 0.4 : 0.1, 1.5, dt);
      entretenir(boucles.grillons, dehors ? 0.16 * (1 - haut) : 0.02, 1.5, dt);
      entretenir(boucles.feu, 0.5 * Math.max(0, 1 - etat.feu / 9) ** 1.5, 4, dt);
      const t = ctx.currentTime;
      filtre.frequency.setTargetAtTime(dehors ? 9000 : 420, t, 0.4);
      salle.gain.setTargetAtTime(dehors ? 0.03 : 0.22, t, 0.4);

      if (J.chauve) {
        tAiles -= dt;
        if (tAiles <= 0) { tAiles = 1.35; api.jouer('ailes'); }
      } else if (etat.vitesse) { // le bruit tombe quand un pied se pose
        if (etat.pas) {
          cote = (cote + 1 + Math.floor(Math.random() * 3)) % 4;
          api.jouer(dehors ? 'herbe' : 'pierre', { i: cote, vol: etat.vitesse > 6 ? 1.5 : 1 });
          if (dehors && etat.vitesse > 6 && Math.random() < 0.08) api.jouer('branche');
        }
      }
      if (J.sang < 30) {
        tCoeur -= dt;
        if (tCoeur <= 0) { tCoeur = 0.75 + J.sang / 50; api.jouer('coeur', { vitesse: 1 }); }
      }
      tLoin -= dt;
      if (tLoin <= 0) { // la nuit vit au loin
        tLoin = hasard(9, 22);
        const a = hasard(0, 6.28), ou = { x: J.x + Math.sin(a) * 40, z: J.z + Math.cos(a) * 40 };
        const r = Math.random();
        if (dehors) api.jouer(r < 0.35 ? 'loup' : 'chouette', ou);
        else if (r < 0.3) api.jouer('corbeau', ou);
        else if (r < 0.5) api.jouer('tonnerre', { vol: 0.5, vitesse: 0.7 });
        else if (r < 0.7) api.jouer('loup', { ...ou, vol: 0.4 });
      }
    },
 /** Petit orchestre joué par le code : 'valse' pour le bal, 'marche' pour le marché, rien pour se taire. */
    orchestre(air) {
      clearInterval(pupitre); pupitre = null;
      archets?.gain.setTargetAtTime(0, ctx.currentTime, 0.4); archets = null;
      if (!ctx || !air) return;
      const sortie = archets = gain(air === 'valse' ? 0.16 : 0.11, maitre), pas = air === 'valse' ? 0.36 : 0.27, sol = (n) => 220 * 2 ** (n / 12);
      const rev = ctx.createGain(); rev.gain.value = 0.7; sortie.connect(rev).connect(effets);
      const ACCORDS = air === 'valse' ? [[0, 3, 7], [0, 3, 7], [5, 8, 12], [0, 3, 7], [7, 11, 14], [7, 11, 14], [0, 3, 7], [-5, -1, 2]] : [[0, 3, 7], [-2, 2, 5], [0, 3, 7], [-5, -1, 2]];
      const CHANT = air === 'valse' ? [[12, 2], [15, 1], [19, 3], [17, 2], [15, 1], [12, 3], [14, 2], [17, 1], [14, 2], [11, 1], [12, 3], [7, 3]] : [[12, 1], [14, 1], [15, 1], [12, 1], [14, .5], [12, .5], [10, 1], [7, 2], [12, 1], [15, 1], [19, 1], [17, 1], [15, .5], [14, .5], [12, 1], [12, 2]];
      const note = (f, t, d, type, v) => { const o = ctx.createOscillator(), g = ctx.createGain(), l = ctx.createBiquadFilter(); o.type = type; o.frequency.value = f; l.type = 'lowpass'; l.frequency.value = 1700; const doux = type === 'sawtooth' ? 0.09 : 0.008; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + doux); g.gain.setTargetAtTime(0, t + d * 0.7, type === 'sawtooth' ? 0.12 : 0.09); if (type === 'sawtooth') { const w = ctx.createOscillator(), p = ctx.createGain(); w.frequency.value = 5.4; p.gain.value = f * 0.006; w.connect(p).connect(o.frequency); w.start(t); w.stop(t + d + 0.6); } o.connect(l).connect(g).connect(sortie); o.start(t); o.stop(t + d + 0.7); };
      let t = ctx.currentTime + 0.1, tc = t, i = 0, k = 0;
      const temps = air === 'valse' ? 3 : 4;
      const jouer = () => {
        while (t < ctx.currentTime + 1.2) { const a = ACCORDS[Math.floor(i / temps) % ACCORDS.length]; if (i % temps === 0) note(sol(a[0] - 12), t, pas, 'triangle', 0.9); else for (const n of a) note(sol(n), t, pas * 0.5, 'triangle', 0.26); if (air === 'marche' && i % 2) note(sol(a[2] + 12), t + pas / 2, 0.08, 'square', 0.1); t += pas; i++; }
        while (tc < ctx.currentTime + 1.2) { const [n, d] = CHANT[k++ % CHANT.length]; note(sol(n + (Math.floor(k / CHANT.length) % 2 ? 0 : 12)), tc, d * pas, air === 'valse' ? 'sawtooth' : 'triangle', air === 'valse' ? 0.34 : 0.7); tc += d * pas; }
      };
      jouer(); pupitre = setInterval(jouer, 400);
    },
    etat: () => ({ actif: ctx?.state, charges: Object.keys(tampons).length, total: Object.keys(FICHIERS).length, niveaux: Object.fromEntries(Object.values(boucles).map((b) => [b.nom, +b.niveau.toFixed(2)])) }),
  };
  return api;
}
