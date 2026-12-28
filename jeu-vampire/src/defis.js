// Moteur des seize défis : mise en place des scènes, regards des gardes, morsures, pouvoirs, cinéma et bilans.
import * as THREE from 'three';
import { ecart } from './figurants.js';
import { creerLivre } from './livre.js';
import { appui, bloque, ajouterVolumes, fantome } from './etages.js';
import { texturer } from './ambiance.js';
import { marques as registre } from './sauvegarde.js';
import { EPREUVES as UN } from './epreuves1.js';
import { EPREUVES as DEUX } from './epreuves2.js';

export const CATEGORIES = ['Gestion du sang et de la soif', 'Lumière, feu et faiblesses', 'Combat et pouvoirs surnaturels', 'Moralité et masques', 'Défis « Hardcore »'];
const EPREUVES = [...UN, ...DEUX].sort((a, b) => a.cat - b.cat);
const COUTS = { hypnose: 8, brume: 10 }, REPOS = { hypnose: 1.4, brume: 6, bond: 0.9 };

export function creerDefis(C) {
  const { scene, camera, J, figurants, sons, SONS, message, eclat, vue, touches } = C;
  const marques = registre.lire(EPREUVES.map((e) => e.id)), attente = { hypnose: 0, brume: 0, bond: 0 };
  let E = null, avant = null, serie = null, tCine = 0, ralenti = 1;
  const livre = creerLivre({
    categories: CATEGORIES, epreuves: EPREUVES.filter((e) => !e.cache), marques, lancer: (id) => D.lancer(id), fermer: () => D.fermer(),
    pouvoir: (p) => (p === 'livre' ? D.ouvrir() : p === 'vol' ? C.transformer() : D[p]()),
    relacher: (a) => { livre.bilan(); J.pause = false; if (a === 'reprendre') return; if (a === 'encore') D.lancer(serie ? 'sansrepos' : E.def.id); else if (a === 'suite') D.suivant(); else { D.quitter(); if (a === 'livre') D.ouvrir(); } },
  });

  // ---------- brume : un nuage qui remplace le corps
  const nuee = new THREE.Group();
  {
    const c = document.createElement('canvas'); c.width = c.height = 64;
    const g = c.getContext('2d'), d = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    d.addColorStop(0, 'rgba(255,255,255,.55)'); d.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = d; g.fillRect(0, 0, 64, 64);
    const t = new THREE.CanvasTexture(c);
    nuee.fumee = t;
    for (let i = 0; i < 14; i++) nuee.add(new THREE.Sprite(new THREE.SpriteMaterial({ map: t, color: 0x6d6488, transparent: true, depthWrite: false, opacity: 0.5 })));
    nuee.visible = false;
    scene.add(nuee);
  }

  // ---------- ce dont une épreuve dispose
  function nouvelle(def) {
    const poses = [], retraits = [];
    const e = {
      def, t: 0, etape: 0, ombres: [], jauges: [], texte: '', reste: null, fini: null, corps: [], ...C, D, livre, fumee: nuee.fumee,
      get vivants() { return figurants.liste.filter((f) => !f.mort); },
      pnj(role, x, z, o = {}) { const f = figurants.creer(role, x, z, { y: def.depart?.y ?? 0, ...o }); f.pv = o.pv ?? 100; return f; },
      ajouter(o) { scene.add(o); poses.push(o); return o; },
      volumes(rects, dalles = []) { retraits.push(ajouterVolumes(rects, dalles)); return retraits[retraits.length - 1]; },
      finir(f) { retraits.push(f); },
      boite(couleur, l, h, p, x, y, z, plus = {}) { const { ry = 0, rx = 0, rz = 0, base, matiere, ...m } = plus; const o = new THREE.Mesh(new THREE.BoxGeometry(l, h, p), new (base ? THREE.MeshBasicMaterial : THREE.MeshStandardMaterial)({ color: couleur, ...(base ? {} : { roughness: 0.9 }), ...m })); o.position.set(x, y, z); o.rotation.set(rx, ry, rz); if (matiere) { o.material.name = matiere; texturer(o); } return e.ajouter(o); },
      repere(x, z, y, couleur = 0xffc84a, r = 1) { // anneau et colonne de lumière
        const o = new THREE.Group();
        o.add(new THREE.Mesh(new THREE.TorusGeometry(r, 0.05, 6, 32).rotateX(Math.PI / 2), new THREE.MeshBasicMaterial({ color: couleur, fog: false })),
          new THREE.Mesh(new THREE.CylinderGeometry(r * 0.75, r, 3, 24, 1, true).translate(0, 1.5, 0), new THREE.MeshBasicMaterial({ color: couleur, transparent: true, opacity: 0.12, side: THREE.DoubleSide, depthWrite: false, fog: false })));
        y ??= appui(x, z, J.y); o.position.set(x, y + 0.1, z); e.ajouter(o);
        return { x, z, y, o, r };
      },
      sur: (p, r = p.r + 0.3) => !J.chauve && Math.hypot(J.x - p.x, J.z - p.z) < r && Math.abs(J.y - (p.y ?? J.y)) < 1.6,
      loin: (p, q = J) => Math.hypot(p.x - q.x, p.z - q.z),
      dire: message,
      objectif(t) { e.texte = t; },
      /** Le figurant voit-il ce point ? (distance, cône, murs, brume et cachettes) */
      voit(f, p = J, portee = f.vue || 9) {
        if (f.mort || f.sommeil > 0 || f.etourdi > 0 || f.aveugle > 0) return false;
        if (p === J && (J.brume > 0 || e.cache)) return false;
        const d = Math.hypot(p.x - f.x, p.z - f.z);
        if (d > portee || Math.abs((p.y ?? f.y) - f.y) > 3) return false;
        return Math.abs(ecart(Math.atan2(p.x - f.x, p.z - f.z) - f.cap)) < (f.demi || 0.6) && vue(f, p, f.y);
      },
      /** Ronde et vigilance ; vrai quand le garde est sûr de ce qu'il voit. */
      garder(f, dt, { v = 1.5, calme } = {}) {
        if (f.mort || f.sommeil > 0 || f.etourdi > 0) { f.soupcon = 0; return false; }
        const vu = !calme && e.voit(f), d = e.loin(f);
        f.soupcon = Math.max(0, Math.min(1, f.soupcon + (vu ? dt * (d < 3 ? 2.6 : d < 6 ? 1.3 : 0.8) : -dt * 0.4)));
        const ouie = !calme && !vu && e.court && d < 5.5 && !(J.brume > 0) && Math.abs(J.y - f.y) < 2;
        if (vu && f.soupcon > 0.2 || ouie) { f.cap += Math.sign(ecart(Math.atan2(J.x - f.x, J.z - f.z) - f.cap)) * Math.min(2.4 * dt, 1); if (ouie && !f.oui) { f.oui = 1; sons.jouer('branche', { x: f.x, z: f.z, vol: 0.5 }); } } else { f.oui = 0; if (f.but) { if (figurants.aller(f, ...f.but, 2.2, dt) < 0.7 || (f.tBut -= dt) < 0) { f.pause = f.halte || 3; f.but = null; } } else figurants.patrouiller(f, dt, v); }
        return f.soupcon >= 1;
      },
      /** Coup annoncé : le bras se lève, puis tombe. Renvoie 'touche', 'pare' ou rien. */
      frapper(f, dt, { portee = 1.7, degats = 15, elan = 0.6, repos = 1.3, texte } = {}) {
        f.tCoup = (f.tCoup ?? repos * 0.5) - dt;
        const d = e.loin(f);
        if (f.elan > 0) {
          f.elan -= dt; f.bras = 'leve';
          if (f.elan > 0) return null;
          f.bras = null; f.tCoup = repos; f.perso.jouer('Punch', 1.5, true); sons.jouer('siffle', { x: f.x, z: f.z, vitesse: 1.2 });
          if (e.pare > 0 && d < portee + 0.6) { f.etourdi = 2; sons.jouer('lame'); eclat(J.x, J.y + 1.3, J.z, 0xffe0a0, 12); return 'pare'; }
          if (d < portee && !(J.esquive > 0) && Math.abs(J.y - f.y) < 1.5) { C.blesser(degats, texte); return 'touche'; }
          return 'rate';
        }
        if (f.tCoup <= 0 && d < portee) f.elan = elan;
        return null;
      },
      tuer(f) { figurants.tuer(f); f.mortA = e.t; e.corps.push(f); eclat(f.x, f.y + 1.3, f.z); },
      /** Trait d'arbalète ou flèche enflammée. */
      trait(x, y, z, cap, { feu, v = 15, degats = 18, texte, cible } = {}) {
        const o = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 0.8, 5).rotateX(Math.PI / 2), new THREE.MeshBasicMaterial({ color: feu ? 0xff7a20 : 0xd8d0c0 }));
        if (feu) { const l = new THREE.Sprite(new THREE.SpriteMaterial({ map: nuee.fumee, color: 0xff6a10, blending: THREE.AdditiveBlending, depthWrite: false })); l.scale.setScalar(0.9); l.position.z = 0.4; o.add(l); }
        o.position.set(x, y, z); o.rotation.y = cap; e.ajouter(o);
        (e.traits ||= []).push({ o, cap, v, vie: 3, degats, texte, feu, cible });
      },
      fumer(x, y, z, r, vie, couleur = 0x8a8490) { const o = new THREE.Group(); for (let i = 0; i < 9; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: nuee.fumee, color: couleur, transparent: true, opacity: 0.7, depthWrite: false })); s.scale.setScalar(r * 1.5); s.position.set((Math.random() - 0.5) * r * 1.4, 0.4 + Math.random() * r * 0.8, (Math.random() - 0.5) * r * 1.4); o.add(s); } o.position.set(x, y, z); e.ajouter(o); (e.fumees ||= []).push({ o, vie, x, z, r, tot: vie }); return o; },
      demander(nom, texte, choix, suite) { J.gel = true; livre.choix(nom, texte, choix, (i) => { J.gel = false; suite(i); }); },
      reussir(texte) { if (e.fini) return; e.fini = 'ok'; e.fin = texte; tCine = 2.6; ralenti = 0.35; SONS.sceau(); eclat(J.x, J.y + 1.6, J.z, 0xffc84a, 26); },
      echouer(texte) { if (e.fini) return; e.fini = 'non'; e.fin = texte; tCine = 1.3; ralenti = 0.3; SONS.mal(); document.getElementById('voile').classList.add('rouge'); },
      liberer() { poses.forEach((o) => { scene.remove(o); o.traverse?.((c) => { c.geometry?.dispose(); if (!c.isSprite) c.material?.dispose?.(); }); }); retraits.forEach((f) => f()); },
    };
    return e;
  }

  // ---------- pluie du pont
  let pluie = null;
  function pleuvoir(dt) {
    if (!pluie) { if (!J.pluie) return; pluie = new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(900 * 6).map((_, i, t) => { const k = i % 6; if (k === 0) t.g = [(Math.random() - 0.5) * 34, Math.random() * 14, (Math.random() - 0.5) * 34]; return t.g[k % 3] + (k === 4 ? 0.7 : k === 3 ? 0.08 : 0); }), 3)), new THREE.LineBasicMaterial({ color: 0x9fb4d0, transparent: true, opacity: 0.42, depthWrite: false })); pluie.frustumCulled = false; scene.add(pluie); }
    pluie.visible = !!J.pluie;
    if (!J.pluie) return;
    pluie.position.set(camera.position.x, camera.position.y - 7, camera.position.z);
    const p = pluie.geometry.attributes.position; for (let i = 0; i < p.count; i += 2) { let y = p.getY(i) - 24 * dt; if (y < 0) y += 14; p.setY(i, y); p.setY(i + 1, y + 0.7); } p.needsUpdate = true;
  }

  function vider() {
    if (!E) return;
    E.def.fin?.(E); E.liberer(); figurants.vider(); J.ponction = null;
    Object.assign(J, { gel: false, frein: 1, look: null, aube: 0, foudre: 0, brume: 0, derive: null, saut: 0, esquive: 0, bondMax: 0, pluie: 0 });
    livre.soif(0); livre.choix(); sons.orchestre(null);
    document.getElementById('voile').classList.remove('rouge');
  }
  const v3 = new THREE.Vector3(), HAUT = new THREE.Vector3(0, 1, 0);
  function bloqueSansBrume() { const b = fantome.actif; fantome.actif = () => false; const r = bloque(J.x, J.z, 0.45, undefined, J.y); fantome.actif = b; return r; }
  function finCarton() { if (!E?.intro) return; E.intro = null; livre.carton(); J.gel = false; C.recadrer(); message(E.def.consigne, 7); }

  const D = {
    EPREUVES, marques, livre,
    get E() { return E; },
    get ralenti() { return ralenti; },
    /** Où l'éclairage se concentre : le sujet du plan pendant l'ouverture, le Comte ensuite. */
    get foyer() { const p = E?.intro && E.def.plan; return p ? { x: p[2][0], y: E.def.depart.y || 0, z: p[2][2] } : J; },
    ouvrir() { if (!J.actif || J.gel) return; if (E) { D.pauseEpreuve(); return; } J.pause = true; livre.ouvrir(); },
    fermer() { livre.fermer(); J.pause = false; },
    pauseEpreuve() { if (E.fini || E.intro) return; J.pause = true; livre.bilan(true, E.def.titre, E.def.consigne, [['reprendre', 'Reprendre'], ['encore', 'Recommencer'], ['quitter', 'Abandonner le défi']]); },
    lancer(id, reprise) {
      J.pause = false;
      const def = EPREUVES.find((d) => d.id === id);
      if (!E) { // la partie est mise de côté
        C.sauver();
        if (J.chauve) C.transformer();
        avant = Object.fromEntries(['x', 'y', 'z', 'angle', 'sang', 'temps', 'chutes', 'proies', 'alt'].map((k) => [k, J[k]]));
      } else vider();
      if (def.serie) { serie = { liste: def.serie, i: 0, sang: 100, def }; J.usure = 0; return D.lancer(def.serie[0], true); }
      if (!reprise) { serie = null; J.usure = 0; }
      E = nouvelle(def); ralenti = 1; livre.bilan();
      C.absents(true);
      Object.assign(J, { chauve: false, vy: 0, gel: true, morsure: 0, brume: 0, esquive: 0, frein: 1 }, { y: 0, ...def.depart }, { sang: serie ? Math.max(30, Math.min(serie.sang, def.depart.sang || 100)) : def.depart.sang || 100 });
      if (def.look) J.look = def.look;
      C.recadrer();
      def.installer(E);
      E.intro = { t: 0, duree: 6.5 };
      livre.titre(def);
      livre.carton(serie ? `Nuit ${serie.i + 1} — ${def.titre}` : def.titre, def.lieu, def.scene);
      if (def.musique) sons.orchestre(def.musique);
      E.arrivee = appui(J.x, J.z, J.y);
    },
    suivant() { // défi « Sans repos » : la nuit suivante, avec les blessures de la précédente
      serie.sang = J.sang; serie.i++; J.usure = serie.i;
      D.lancer(serie.liste[serie.i], true);
    },
    quitter() {
      vider(); E = null; serie = null; ralenti = 1; J.usure = 0;
      livre.titre(null); livre.carton(); livre.bilan();
      Object.assign(J, avant, { chauve: false, vy: 0, pause: false, eclair: 0 });
      C.absents(false); C.recadrer();
    },
    passer() { if (E?.intro && E.intro.t > 0.4) { finCarton(); return true; } return false; },
    permis(p) { // le défi peut sceller un pouvoir
      const i = E?.def.interdits?.[p];
      if (i) { message(i, 2.5); SONS.mal(); E.def.enfreindre?.(E, p); }
      return !i;
    },
    // ---------- pouvoirs
    hypnose() {
      if (!J.actif || J.chauve || J.gel || J.pause || attente.hypnose > 0 || !D.permis('hypnose')) return;
      if (J.sang < COUTS.hypnose + 1) { message('Trop faible pour hypnotiser.', 1.5); return; }
      attente.hypnose = REPOS.hypnose;
      if (E?.def.hypnose?.(E)) { J.sang -= COUTS.hypnose; return; }
      const portee = E?.def.porteeHypnose || 7.5, proies = E ? figurants.liste : [...C.chasseurs.liste, ...C.faune.liste.filter((a) => a.meute)];
      const but = proies.filter((f) => !f.mort && f.hypnotisable !== false && !(f.sommeil > 4) && Math.hypot(f.x - J.x, f.z - J.z) < portee && Math.abs((f.y ?? J.y) - J.y) < 4 && vue(J, f, J.y))
        .sort((a, b) => D.ecartVise(a) - D.ecartVise(b))[0];
      if (!but) { message('Personne à hypnotiser devant vous.', 1.5); attente.hypnose = 0.3; return; }
      J.sang -= COUTS.hypnose;
      J.angle = Math.atan2(but.x - J.x, but.z - J.z);
      sons.jouer('note', { i: 3, vitesse: 0.5 }); sons.jouer('souffle', { vitesse: 0.6, vol: 0.6 });
      eclat(but.x, (but.y ?? J.y) + 1.8, but.z, 0xb070ff, 10);
      if (E) { if (E.def.domine) E.def.domine(E, but); else { but.sommeil = 14; but.soupcon = 0; E.def.endormi?.(E, but); } } else but.sommeil = 12;
      if (!E?.def.domine) message('Il dort debout. Approchez sans crainte.', 2);
    },
    ecartVise(f) { const d = Math.hypot(f.x - J.x, f.z - J.z), a = E?.vise ?? Math.atan2(-(camera.position.x - J.x), -(camera.position.z - J.z)); return d * 0.25 + Math.abs(ecart(Math.atan2(f.x - J.x, f.z - J.z) - a)) * 3; },
    brume() {
      if (!J.actif || J.chauve || J.gel || J.pause || attente.brume > 0 || !D.permis('brume')) return;
      if (J.sang < COUTS.brume + 1) { message('Trop faible pour vous dissoudre.', 1.5); return; }
      J.sang -= COUTS.brume; attente.brume = REPOS.brume; J.brume = 3.6;
      sons.jouer('souffle', { vitesse: 0.5, vol: 1.2 });
      E?.def.enBrume?.(E);
    },
    /** Bond : esquive au sol, saut au-dessus du vide quand il y a de quoi atterrir. */
    bond() {
      if (!J.actif || J.chauve || J.gel || J.pause || attente.bond > 0 || J.chute > 0.5 || !D.permis('bond')) return;
      attente.bond = REPOS.bond;
      const cap = J.reelle > 0.5 || J.marche ? J.angle : J.angle, sx = Math.sin(cap), sz = Math.cos(cap);
      let longueur = 3.6;
      for (let d = J.bondMax || 5.2; d >= 3.6; d -= 0.4) { // franchit-il un vide ?
        const x = J.x + sx * d, z = J.z + sz * d, s = appui(x, z, J.y + 0.5);
        if (Math.abs(appui(J.x + sx * d * 0.5, J.z + sz * d * 0.5, J.y) - J.y) > 0.9 && (J.y - s < 1.2 || J.bondMax) && !bloque(x, z, 0.4, undefined, s)) { longueur = d; J.franchit = true; break; }
      }
      J.saut = longueur / 11; J.sautTotal = J.saut; J.capSaut = cap; J.esquive = 0.42;
      sons.jouer('siffle', { vol: 0.7, vitesse: 0.9 });
    },
    // ---------- agir : morsures
    agir() {
      if (!E) return false;
      if (E.intro) { D.passer(); return true; }
      if (E.fini || J.gel) return true;
      if (E.def.agir?.(E)) return true;
      const f = E.vivants.filter((p) => p.mordable !== false && E.loin(p) < 1.9 && Math.abs(p.y - J.y) < 1.4).sort((a, b) => E.loin(a) - E.loin(b))[0];
      if (!f) return true;
      const dos = Math.abs(ecart(Math.atan2(J.x - f.x, J.z - f.z) - f.cap)) > 1.15;
      if (!dos && !f.facile && !(f.sommeil > 0) && !(f.etourdi > 0)) { message('Il vous fait face : prenez-le par derrière, ou hypnotisez-le (H).', 2); return true; }
      if (E.def.refuse?.(E, f)) return true;
      J.angle = Math.atan2(f.x - J.x, f.z - J.z);
      const mode = E.def.morsure || 'mort';
      if (mode === 'mort') { SONS.morsure(); J.sang = Math.min(100, J.sang + (E.def.gain ?? 20)); E.tuer(f); E.def.tue?.(E, f); } else { J.ponction = { f, t: 0, mode }; SONS.morsure(); }
      return true;
    },
    ponctionner(dt) {
      const p = J.ponction, f = p.f, tenu = touches.has('KeyE') || p.auto;
      p.t += dt; f.etourdi = Math.max(f.etourdi, 0.4); f.soupcon = 0; J.morsure = 0.3; J.frein = 0;
      J.angle = Math.atan2(f.x - J.x, f.z - J.z);
      if (p.mode === 'longue') {
        E.jauges.push(['Tenez E : le sang noble coule…', p.t / 2.4, '#ff3040']);
        if (p.t >= 2.4) { J.ponction = null; J.sang = Math.min(100, J.sang + 25); E.tuer(f); E.def.tue?.(E, f); } else if (!tenu) { J.ponction = null; f.etourdi = 0; f.cap = Math.atan2(J.x - f.x, J.z - f.z); message('Relâché trop tôt : tenez la morsure (E).', 2); }
      } else {
        f.sang -= 30 * dt; J.sang = Math.min(100, J.sang + 15 * dt);
        E.jauges.push([f.sang < 45 ? 'ARRÊTEZ ! Relâchez E' : 'Vie de la proie — relâchez E avant le rouge', f.sang / 100, f.sang < 45 ? '#ff2020' : '#c04050']);
        if (f.sang <= 25) { J.ponction = null; E.tuer(f); E.def.tue?.(E, f); } else if (!tenu && p.t > 0.35) { J.ponction = null; f.etourdi = 9; f.sommeil = 9; E.def.bu?.(E, f); }
      }
      if (!J.ponction) J.frein = 1;
    },
    mort() { if (!E) return false; J.sang = 0.5; if (!E.fini) E.echouer(E.def.mortTexte || 'Votre sang ne coule plus.'); return true; },
    blesse(n, texte) { return E ? E.def.blesse?.(E, n, texte) : false; },
    // ---------- à chaque image
    maj(dt, vitesse) {
      pleuvoir(dt);
      if (J.brume > 0 && J.brume <= dt && bloqueSansBrume()) J.brume = dt + 0.05;
      for (const k in attente) attente[k] = Math.max(0, attente[k] - dt);
      J.brume = Math.max(0, (J.brume || 0) - dt); J.esquive = Math.max(0, (J.esquive || 0) - dt);
      nuee.visible = J.brume > 0 || nuee.reste > 0;
      if (J.brume > 0) nuee.reste = 0.6; else nuee.reste = Math.max(0, (nuee.reste || 0) - dt);
      if (nuee.visible) {
        nuee.position.set(J.x, J.y, J.z);
        nuee.children.forEach((s, i) => { const t = J.temps * 1.7 + i * 2.4; s.position.set(Math.sin(t) * 0.55, 0.25 + (i % 7) * 0.26 + Math.sin(t * 1.3) * 0.15, Math.cos(t * 0.9) * 0.55); s.scale.setScalar(1.1 + 0.4 * Math.sin(t)); s.material.opacity = 0.5 * Math.min(1, nuee.reste / 0.6); });
      }
      const i = E?.def.interdits || {};
      livre.pouvoirs({ hypnose: { interdit: i.hypnose, attente: attente.hypnose / REPOS.hypnose }, brume: { interdit: i.brume, attente: attente.brume / REPOS.brume }, vol: { interdit: i.vol }, bond: { interdit: i.bond, attente: attente.bond / REPOS.bond } });
      if (!E) return;
      if (E.intro) { E.def.decor?.(E, dt); if ((E.intro.t += dt) > E.intro.duree) finCarton(); return; }
      if (E.fini) return;
      E.t += dt; E.jauges = []; E.pare = Math.max(0, (E.pare || 0) - dt);
      E.court = vitesse > 5.6 && J.reelle > 3;
      E.cache = !J.chauve && !E.court && E.ombres.some(([x, z, r]) => Math.hypot(J.x - x, J.z - z) < r);
      if (E.cache) E.jauges.push(['Dissimulé dans l’ombre', 1, '#5a4a90']);
      if (E.def.soif) J.sang -= E.def.soif * dt;
      if (J.ponction) D.ponctionner(dt);
      E.def.maj(E, dt, vitesse);
      if (E.def.limite && !E.fini) { E.reste = Math.max(0, E.def.limite - E.t); if (E.reste <= 0) E.echouer(E.def.tard || 'Le temps est écoulé.'); }
      for (const t of [...(E.traits || [])]) { // flèches et carreaux
        const p = t.o.position, pas = t.v * dt; t.vie -= dt;
        p.x += Math.sin(t.cap) * pas; p.z += Math.cos(t.cap) * pas;
        let fini = t.vie <= 0 || !t.cible && bloque(p.x, p.z, 0.05, true, p.y - 1.4);
        if (!fini && t.cible) { if (Math.hypot(p.x - t.cible.x, p.z - t.cible.z) < 0.6) { t.touche?.(); fini = true; } } else if (!fini && Math.hypot(p.x - J.x, p.z - J.z) < 0.55 && Math.abs(J.y + 1.2 - p.y) < 1.3 && !(J.esquive > 0) && !(J.brume > 0)) { C.blesser(t.degats, t.texte); fini = true; }
        if (fini) { E.def.impact?.(E, t); scene.remove(t.o); E.traits.splice(E.traits.indexOf(t), 1); }
      }
      for (const f of [...(E.fumees || [])]) { f.vie -= dt; f.o.children.forEach((s, k) => { s.material.opacity = 0.7 * Math.min(1, f.vie / f.tot * 2); s.position.y += dt * 0.12 * (k % 3); }); if (f.vie <= 0) { scene.remove(f.o); E.fumees.splice(E.fumees.indexOf(f), 1); } }
      livre.bord(E.def.titre, E.texte, E.jauges, E.reste);
    },
    /** Temps réel, même au ralenti : fins de scène. */
    horloge(dt) {
      if (!E?.fini || tCine <= 0) return;
      tCine -= dt;
      if (tCine > 0) return;
      ralenti = 1; J.gel = true;
      const der = serie && serie.i === serie.liste.length - 1;
      if (E.fini === 'ok') {
        const id = serie ? serie.def.id : E.def.id;
        if (!serie || der) { marques.add(id); registre.ecrire(marques); }
        livre.bilan(true, serie && !der ? `Nuit ${serie.i + 1} accomplie` : 'Défi accompli', E.fin, serie && !der ? [['suite', 'Nuit suivante, sans repos'], ['quitter', 'Abandonner']] : [['livre', 'Le Livre des Défis'], ['encore', 'Rejouer'], ['quitter', 'Reprendre ma partie']]);
      } else livre.bilan(false, 'Défi échoué', E.fin, [['encore', 'Recommencer'], ['livre', 'Le Livre des Défis'], ['quitter', 'Reprendre ma partie']]);
    },
    /** Plans de cinéma : ouverture, puis lente orbite à la fin. */
    cadrer(cam, dtReel) {
      if (!E) return;
      if (E.intro && E.def.plan) {
        const [a, b, c, d = c] = E.def.plan, t = Math.min(1, E.intro.t / E.intro.duree), k = t * t * (3 - 2 * t);
        cam.position.set(...a.map((v, i) => v + (b[i] - v) * k));
        cam.lookAt(...c.map((v, i) => v + (d[i] - v) * k));
      } else if (E.fini === 'ok') {
        E.orbite = (E.orbite || 0) + dtReel;
        const y = J.y + 1.5; cam.position.sub(v3.set(J.x, y, J.z)).applyAxisAngle(HAUT, dtReel * 0.35).add(v3); cam.lookAt(J.x, y, J.z);
      } else if (E.def.guet && !E.fini) { // aux aguets : l'œil passe le bord du rideau
        const d = cam.getWorldDirection(v3), a = E.vise = Math.atan2(d.x, d.z), sx = Math.sin(a), sz = Math.cos(a);
        cam.position.set(J.x + sx * 1.35, J.y + 2, J.z + sz * 1.35); cam.lookAt(cam.position.x + sx, cam.position.y + Math.max(-0.4, d.y * 0.4 + 0.08), cam.position.z + sz);
      } else if (E.secousse > 0) { E.secousse -= dtReel; cam.position.y += (Math.random() - 0.5) * 0.12; cam.rotation.z += (Math.random() - 0.5) * 0.02; } else if (E.roulis) cam.rotation.z += E.roulis;
    },
  };
  fantome.actif = () => J.brume > 0;
  return D;
}
