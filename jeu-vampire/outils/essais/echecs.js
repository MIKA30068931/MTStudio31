window.X = {
  regime: [/homme est mort/, (e) => { const f = e.gardes[0]; R.prendre(f, { tenir: 5 }); }], regime2: [/milice vous a reconnu/, (e) => { for (let k = 0; k < 6 && !e.fini; k++) { const f = e.gardes[0]; R.aller(() => ({ x: f.x + Math.sin(f.cap) * 2.5, z: f.z + Math.cos(f.cap) * 2.5 }), { max: 12, r: 0.8 }); R.attendre(2); } }, 'regime'],
  nobles: [/Sang vulgaire/, (e) => { const f = e.autres[3]; R.D.permis; R.aller({ x: f.x, z: f.z + 1.6, y: 0 }, { max: 40, r: 1, tick: () => R.dormir(e) }); R.prendre(f); }],
  contrelamontre: [/soif vous a rattrapé/, () => R.attendre(20)], frenesie: [/crocs|regards/, (e) => { for (let k = 0; k < 20 && !e.fini; k++) R.aller(() => e.gens.slice().sort((a, b) => R.d2(a) - R.d2(b))[0], { r: 0.6, max: 8, replan: 0.3 }), R.attendre(0.5); }],
  aube: [/cendres/, () => R.attendre(45)], brulure: [/Brûlé/, (e) => { R.aller(() => e.torches[0], { r: 0.6, max: 15 }); R.attendre(5); }], invitation: [/aura vous foudroie/, () => R.aller([0, 21.5], { max: 20 })],
  purjus: [/hallebarde/, () => R.attendre(90)], invisible: [/cor sonne/, (e) => { R.D.brume(); R.aller([-76, 63], { court: 1, max: 12 }); R.attendre(10); }], duelsol: [/évanoui|dague/, () => R.attendre(102)],
  domination: [/rideau/, () => { R.aller([0, -14.5], { court: 1, max: 10 }); R.attendre(8); }], bal: [/masques sont tournés/, () => { for (let k = 0; k < 12; k++) R.aller([k % 2 ? -8 : 8, -18], { court: 1, max: 6 }); }],
  betail: [/maison s’effondre|cape/, () => R.attendre(80)], temoin: [/témoin a quitté|Trente secondes/, (e) => { R.attendre(40, { jusqua: () => e.bailli.i === 2 && e.bailli.pause > 4 }); R.aller(e.bailli, { r: 1.5, max: 20 }); R.agir(); R.attendre(32); }],
  pieu: [/Vu\.|heurté/, (e) => { R.aller(() => e.g[0], { court: 1, max: 20, r: 0.6 }); R.attendre(5); }], tombeau: [/soleil vous a rattrapé/, () => R.attendre(34)],
};
