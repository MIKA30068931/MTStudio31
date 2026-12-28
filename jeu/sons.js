// Bruitages synthétisés : foule, moteurs qui montent en régime, crissements, corne, percussions.
export function creerSons(audio) {
  const sortie = audio.createGain(), limite = audio.createDynamicsCompressor(), T = audio.sampleRate;
  sortie.connect(limite).connect(audio.destination);
  const tampon = (duree, f) => {
    const b = audio.createBuffer(1, Math.round(duree * T), T), d = b.getChannelData(0);
    f(d);
    return b;
  };
  const bruit = tampon(2, (d) => { for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; });

  // foule : une soixantaine de voix (« ouais ! », « ohé »), des sifflets et des claquements de mains, en boucle
  const DUREE = 7;
  const foule = tampon(DUREE, (d) => {
    const n = d.length, ajouter = (i, v) => { d[i % n] += v; };
    for (let k = 0; k < 60; k++) {
      const femme = Math.random() < 0.5, f0 = (femme ? 300 : 170) * (0.85 + Math.random() * 0.4), dur = 0.5 + Math.random() * 1.1;
      const depart = Math.floor(Math.random() * n), m = Math.floor(dur * T), force = 0.015 + Math.random() * 0.03;
      const formants = [[430 + Math.random() * 120, 760 + Math.random() * 150], [900, 1500 + Math.random() * 500]]; // « ou » → « è »
      const etat = [[0, 0], [0, 0]];
      let phase = 0;
      for (let i = 0; i < m; i++) {
        const u = i / m, f = f0 * (1 + 0.45 * Math.sin(Math.PI * Math.min(1, u * 1.3))) * (1 + 0.012 * Math.sin(i / T * 38 + k));
        phase = (phase + f / T) % 1;
        const source = (1 - 2 * phase) + (Math.random() - 0.5) * 0.7, glisse = Math.min(1, u * 3);
        let v = 0;
        for (let q = 0; q < 2; q++) { // deux résonateurs
          const [a, b] = formants[q], w = 2 * Math.PI * (a + (b - a) * glisse) / T, r = 0.985, e = etat[q];
          const y = source * (1 - r) + 2 * r * Math.cos(w) * e[0] - r * r * e[1];
          e[1] = e[0]; e[0] = y; v += y;
        }
        ajouter(depart + i, v * force * Math.min(1, u * 14) * Math.min(1, (1 - u) * 4) * 3);
      }
    }
    for (let k = 0; k < 6; k++) { // sifflets
      const depart = Math.floor(Math.random() * n), m = Math.floor((0.35 + Math.random() * 0.5) * T), f0 = 1700 + Math.random() * 700;
      let phase = 0;
      for (let i = 0; i < m; i++) { const u = i / m; phase += 2 * Math.PI * f0 * (1 + 0.5 * Math.sin(u * Math.PI)) / T; ajouter(depart + i, Math.sin(phase) * 0.03 * Math.min(1, u * 20) * Math.min(1, (1 - u) * 6)); }
    }
    for (let k = 0; k < 170; k++) { // mains
      const depart = Math.floor(Math.random() * n), force = 0.02 + Math.random() * 0.05;
      for (let i = 0; i < 0.03 * T; i++) ajouter(depart + i, (Math.random() * 2 - 1) * force * Math.exp(-i / (0.006 * T)));
    }
    let max = 0;
    for (let i = 0; i < n; i++) max = Math.max(max, Math.abs(d[i]));
    for (let i = 0; i < n; i++) d[i] *= 0.8 / max;
  });
  const boucle = (b, gain, ...suite) => {
    const s = audio.createBufferSource(), g = audio.createGain();
    s.buffer = b; s.loop = true; g.gain.value = gain;
    [s, ...suite, g, sortie].reduce((a, c) => a.connect(c) && c);
    s.start();
    return g.gain;
  };
  const filtre = (type, f, q = 1) => { const x = audio.createBiquadFilter(); x.type = type; x.frequency.value = f; x.Q.value = q; return x; };
  const gFoule = boucle(foule, 0), gPneus = boucle(bruit, 0, filtre('bandpass', 1050, 9)), gRumeur = boucle(bruit, 0, filtre('bandpass', 520, 0.6));

  function moteur(quand, coups, grave, cote, force = 0.16) { // coups : [début, durée, régime 0..1]
    const o = audio.createOscillator(), o2 = audio.createOscillator(), forme = audio.createWaveShaper(), f = filtre('lowpass', 300, 2), g = audio.createGain(), p = audio.createStereoPanner();
    const fin = quand + Math.max(...coups.map(([a, b]) => a + b)) + 0.6;
    o.type = 'sawtooth'; o2.type = 'square';
    forme.curve = Float32Array.from({ length: 257 }, (_, i) => Math.tanh((i / 128 - 1) * 3.2));
    p.pan.value = cote;
    for (const [x, k] of [[o, 1], [o2, 0.5]]) {
      x.frequency.setValueAtTime(grave * k, quand);
      for (const [a, b, r] of coups) {
        x.frequency.setTargetAtTime(grave * (1 + r * 4.2) * k, quand + a, 0.09);
        x.frequency.setTargetAtTime(grave * k, quand + a + b, 0.2);
      }
      x.connect(forme); x.start(quand); x.stop(fin);
    }
    g.gain.setValueAtTime(0, quand);
    g.gain.linearRampToValueAtTime(force * 0.35, quand + 0.1);
    for (const [a, b, r] of coups) {
      g.gain.setTargetAtTime(force, quand + a, 0.05); g.gain.setTargetAtTime(force * 0.35, quand + a + b, 0.18);
      f.frequency.setTargetAtTime(500 + r * 2600, quand + a, 0.08); f.frequency.setTargetAtTime(320, quand + a + b, 0.15);
      souffle(quand + a + b, 0.3, 3800, 1600, 0.05 * r, cote); // la soupape du turbo relâche
    }
    g.gain.setTargetAtTime(0, fin - 0.4, 0.1);
    forme.connect(f).connect(g).connect(p).connect(sortie);
  }
  function souffle(quand, duree, f0, f1, force, cote = 0) {
    const s = audio.createBufferSource(), f = filtre('bandpass', f0, 2.2), g = audio.createGain(), p = audio.createStereoPanner();
    s.buffer = bruit; s.loop = true;
    p.pan.value = cote;
    f.frequency.setValueAtTime(f0, quand);
    f.frequency.exponentialRampToValueAtTime(f1, quand + duree);
    g.gain.setValueAtTime(0, quand);
    g.gain.linearRampToValueAtTime(force, quand + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0008, quand + duree);
    s.connect(f).connect(g).connect(p).connect(sortie);
    s.start(quand, Math.random()); s.stop(quand + duree);
  }
  function corne(quand) {
    for (const [f, d] of [[311, 0], [370, 0.01], [466, 0.02]]) {
      const o = audio.createOscillator(), g = audio.createGain();
      o.type = 'sawtooth'; o.frequency.value = f;
      g.gain.setValueAtTime(0, quand + d);
      for (const a of [0, 0.22, 0.44]) { g.gain.linearRampToValueAtTime(0.05, quand + a + 0.03); g.gain.setTargetAtTime(0.002, quand + a + (a > 0.4 ? 0.7 : 0.13), 0.025); }
      o.connect(g).connect(sortie); o.start(quand); o.stop(quand + 1.5);
    }
  }
  function tambour(quand, force = 0.5) {
    const o = audio.createOscillator(), g = audio.createGain();
    o.frequency.setValueAtTime(150, quand);
    o.frequency.exponentialRampToValueAtTime(42, quand + 0.12);
    g.gain.setValueAtTime(force, quand);
    g.gain.exponentialRampToValueAtTime(0.001, quand + 0.4);
    o.connect(g).connect(sortie); o.start(quand); o.stop(quand + 0.42);
  }
  // ------------------------------------------------ musique
  function note(quand, duree, f, force, { type = 'sawtooth', coupe = 1200, attaque = 0.006, cote = 0 } = {}) {
    const o = audio.createOscillator(), x = filtre('lowpass', coupe, 1.5), g = audio.createGain(), p = audio.createStereoPanner();
    o.type = type; o.frequency.value = f; p.pan.value = cote;
    g.gain.setValueAtTime(0, quand);
    g.gain.linearRampToValueAtTime(force, quand + attaque);
    g.gain.setTargetAtTime(0, quand + Math.max(attaque, duree * 0.7), duree * 0.12);
    o.connect(x).connect(g).connect(p).connect(sortie);
    o.start(quand); o.stop(quand + duree * 1.5);
  }
  function claque(quand, force = 0.3) {
    for (const d of [0, 0.012, 0.026]) souffle(quand + d, d > 0.02 ? 0.2 : 0.03, 1900, 1300, force);
  }
  function impact(quand) {
    const o = audio.createOscillator(), g = audio.createGain();
    o.frequency.setValueAtTime(95, quand);
    o.frequency.exponentialRampToValueAtTime(26, quand + 1.1);
    g.gain.setValueAtTime(0.9, quand);
    g.gain.exponentialRampToValueAtTime(0.001, quand + 1.7);
    o.connect(g).connect(sortie); o.start(quand); o.stop(quand + 1.75);
    souffle(quand, 1.6, 5000, 240, 0.35);
  }
  return {
    moteur, souffle, corne, tambour, note, claque, impact,
    maintenant: () => audio.currentTime,
    regler: (muet) => sortie.gain.setTargetAtTime(muet ? 0 : 1, audio.currentTime, 0.03),
    foule(v, temps = 0.4, quand = audio.currentTime) { gFoule.setTargetAtTime(v, quand, temps); gRumeur.setTargetAtTime(v * 0.12, quand, temps); },
    pneus(v, quand = audio.currentTime) { gPneus.setTargetAtTime(v, quand, 0.06); },
  };
}
