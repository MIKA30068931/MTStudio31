// Le Livre des Défis : pages, cartons d'ouverture, jauges, pouvoirs, dialogues et bilans.
const CSS = `
#livre{position:fixed;inset:0;overflow:auto;background:rgba(5,3,9,.93);padding:18px 16px 40px;z-index:30}
#livre .page{max-width:1080px;margin:auto}
#livre h2{font-size:clamp(24px,5vw,38px);font-variant:small-caps;color:#f1e6ea;display:flex;justify-content:space-between;align-items:center;border-bottom:3px solid #8f0c1f}
#livre h3{color:var(--or);font-size:16px;margin:18px 0 8px;font-weight:normal;letter-spacing:.04em}
#livre .grille{display:grid;grid-template-columns:repeat(auto-fill,minmax(245px,1fr));gap:10px}
#livre button.carte{text-align:left;font:13px/1.4 Georgia,serif;color:#e6dccf;background:linear-gradient(160deg,#221422,#120a14);border:1px solid #5a4550;border-radius:8px;padding:11px 13px;cursor:pointer}
#livre button.carte:hover,#livre button.carte:focus-visible{border-color:var(--or);outline:0}
#livre .carte b{display:block;font-size:16px;color:#fff;margin-bottom:2px}
#livre .carte i{display:block;color:#b99a62;font-size:12px;margin-bottom:5px}
#livre .carte.fait{border-color:#8f0c1f}#livre .carte.fait b::after{content:' ●';color:#ff2a3c}
.lien{background:none;border:1px solid #76606c;color:#e6dccf;border-radius:6px;font:14px Georgia,serif;padding:8px 14px;cursor:pointer}
.lien.fort{background:var(--sang);border-color:var(--or);color:#fff}
#epreuve{position:fixed;top:max(10px,env(safe-area-inset-top));left:50%;transform:translateX(-50%);width:min(400px,42vw);text-align:center;text-shadow:0 1px 3px #000,0 0 8px #000;pointer-events:none;padding:4px 14px 9px;border-radius:10px;background:linear-gradient(rgba(10,5,12,.62),rgba(10,5,12,.42));box-sizing:border-box}
#epreuve b{color:var(--or);font-variant:small-caps;font-size:17px}#epreuve p{font-size:13px}
#epreuve .j{margin-top:4px;font-size:11px;text-align:left}#epreuve .j div{height:7px;background:#170a10;border:1px solid #76606c;border-radius:4px;overflow:hidden}
#epreuve .j span{display:block;height:100%}#epreuve .chrono{font-size:24px;color:#fff}#epreuve .chrono.vif{color:#ff4a4a}
#pouvoirs{position:fixed;left:50%;transform:translateX(-50%);bottom:10px;display:flex;gap:7px;z-index:4}
#pouvoirs button{position:relative;width:56px;height:50px;border-radius:8px;border:1px solid #76606c;background:var(--fond);color:#e6dccf;font:11px Georgia,serif;cursor:pointer;padding:3px;touch-action:none;overflow:hidden}
#pouvoirs button b{display:block;font-size:15px;color:var(--or)}#pouvoirs button u{position:absolute;left:0;bottom:0;height:4px;background:#b48cff}
#pouvoirs button.interdit{filter:grayscale(1);opacity:.55}#pouvoirs button.interdit::after{content:'⛓';position:absolute;inset:0;font-size:32px;line-height:48px;color:#ccc}
.enjeu #message{bottom:72px}
#bandes{position:fixed;inset:0;pointer-events:none;z-index:6;transition:box-shadow .5s}
#bandes.cine{box-shadow:inset 0 11vh 0 #000,inset 0 -11vh 0 #000}
.endefi #barre{width:max(30px,min(200px,calc(50vw - min(200px,21vw) - 112px)))}.endialogue #message{visibility:hidden}
.endefi #quetes,.endefi #sceau-compte,.endefi #lieu,.endefi #info{display:none}
.cinema #vie,.cinema #outils,.cinema #carte,.cinema #sceau-compte,.cinema #quetes,.cinema #pouvoirs,.cinema #epreuve,.cinema .rond,.cinema #message{visibility:hidden}
#carton{position:fixed;left:0;right:0;bottom:14vh;text-align:center;padding:0 20px;z-index:7;text-shadow:0 2px 12px #000,0 0 3px #000;pointer-events:none;opacity:0;transition:opacity .6s}
#carton.vu{opacity:1}.presentation #carton{text-align:left;left:4vw;right:auto;max-width:min(430px,80vw);padding:0 0 0 14px;border-left:3px solid #8f0c1f;bottom:13.5vh}.presentation #carton h2{font-size:clamp(22px,3.6vw,38px)}#carton h2{font-size:clamp(26px,5vw,46px);font-variant:small-caps;color:#fff;font-weight:normal}#carton i{color:var(--or)}#carton p{max-width:680px;margin:6px auto 0;font-size:15px}
#choix,#bilan{position:fixed;left:50%;top:50%;transform:translate(-50%,-50%);z-index:12;width:min(520px,calc(100vw - 28px));background:rgba(14,8,16,.95);border:1px solid var(--or);border-radius:10px;padding:18px 20px;text-align:center}
#choix{top:auto;bottom:76px;transform:translateX(-50%)}#choix b{color:var(--or)}#choix button{display:block;width:100%;margin-top:7px;text-align:left}
#bilan h2{font-variant:small-caps;font-weight:normal;font-size:30px}#bilan .rangee{display:flex;gap:8px;justify-content:center;flex-wrap:wrap;margin-top:14px}
#soif{position:fixed;inset:0;pointer-events:none;opacity:0;box-shadow:inset 0 0 22vmax 9vmax #7c000e}
@media (max-width:700px),(max-height:520px){#epreuve{width:46vw}#epreuve p{font-size:11px}#pouvoirs{left:10px;transform:none;bottom:max(10px,env(safe-area-inset-bottom))}#pouvoirs button{width:48px;height:46px}#carton p{font-size:13px}}
@media (max-aspect-ratio:3/4){#epreuve{top:calc(82px + env(safe-area-inset-top));width:calc(100vw - 20px);padding:3px 12px 7px}#epreuve .chrono{font-size:20px;line-height:1.1}.endefi #barre{width:28vw}.endefi #carte{top:calc(216px + env(safe-area-inset-top))}.endefi #message{bottom:212px}#choix{bottom:190px}}
@media (pointer:coarse){#pouvoirs{left:10px;transform:none}#pouvoirs [data-p=vol]{display:none}}
`;
const el = (html) => { const d = document.createElement('div'); d.innerHTML = html; return d.firstElementChild; };
const $ = (id) => document.getElementById(id);

export function creerLivre({ categories, epreuves, marques, lancer, fermer, pouvoir, relacher }) {
  document.head.append(Object.assign(document.createElement('style'), { textContent: CSS }));
  const hud = $('hud');
  hud.append(el('<div id="soif"></div>'), el('<div id="epreuve" hidden></div>'),
    el(`<div id="pouvoirs">${[['hypnose', 'H', 'Hypnose'], ['brume', 'V', 'Brume'], ['vol', 'F', 'Vol'], ['bond', 'C', 'Bond']].map(([p, k, n]) => `<button data-p="${p}" aria-label="${n} (${k})"><b>${k}</b>${n}<u></u></button>`).join('')}</div>`),
    el('<div id="bandes"></div>'), el('<div id="carton"></div>'), el('<div id="choix" hidden></div>'), el('<div id="bilan" hidden></div>'));
  $('outils').prepend(el('<button id="b-livre" aria-label="Livre des Défis (L)"><svg viewBox="0 0 24 24"><path d="M12 6c-2-2-5-2-9-2v14c4 0 7 0 9 2 2-2 5-2 9-2V4c-4 0-7 0-9 2zM12 6v14"/></svg></button>'));
  const page = el('<div id="livre" hidden></div>');
  document.body.append(page);
  const boutons = Object.fromEntries([...document.querySelectorAll('#pouvoirs button')].map((b) => [b.dataset.p, b]));
  for (const [p, b] of Object.entries(boutons)) b.addEventListener('pointerdown', (e) => { e.preventDefault(); pouvoir(p); });
  let choix = null, avant = '';
  const L = {
    get ouvert() { return !page.hidden; },
    ouvrir() {
      page.innerHTML = `<div class="page"><h2>Le Livre des Défis <button class="lien" data-a="fermer">Fermer (L)</button></h2>
        <p style="margin-top:8px">Seize nuits à revivre. Votre partie vous attend : vous la retrouverez là où vous l’avez laissée. Marques obtenues : <b style="color:#ff5566">${marques.size}/16</b></p>
        ${categories.map((c, i) => `<h3>${c}</h3><div class="grille">${epreuves.filter((e) => e.cat === i).map((e) => `<button class="carte${marques.has(e.id) ? ' fait' : ''}" data-e="${e.id}"><b>${e.titre}</b><i>${e.lieu}</i>${e.resume}</button>`).join('')}</div>`).join('')}</div>`;
      page.hidden = false;
      page.scrollTop = 0;
    },
    fermer() { page.hidden = true; },
    titre(e) { document.body.classList.toggle('endefi', !!e); $('epreuve').hidden = !e; avant = ''; },
    /** tableau de bord : objectif, jauges [nom, valeur 0-1, couleur], chronomètre */
    bord(nom, objectif, jauges, chrono) {
      const h = `<b>${nom}</b>${chrono === null ? '' : `<div class="chrono${chrono < 10 ? ' vif' : ''}">${Math.ceil(chrono)}</div>`}<p>${objectif}</p>` + jauges.map(([n, v, c]) => `<div class="j">${n}<div><span style="width:${Math.round(Math.max(0, Math.min(1, v)) * 100)}%;background:${c}"></span></div></div>`).join('');
      if (h !== avant) $('epreuve').innerHTML = avant = h;
    },
    pouvoirs(etat) { for (const [p, b] of Object.entries(boutons)) { b.classList.toggle('interdit', !!etat[p]?.interdit); b.lastElementChild.style.width = `${Math.round((etat[p]?.attente || 0) * 100)}%`; } },
    soif(v) { $('soif').style.opacity = v; },
    carton(titre, lieu, texte) {
      document.body.classList.toggle('cinema', !!titre);
      $('bandes').classList.toggle('cine', !!titre);
      if (titre) $('carton').innerHTML = `<h2>${titre}</h2><i>${lieu}</i><p>${texte}</p>`;
      $('carton').classList.toggle('vu', !!titre);
    },
    choix(nom, texte, liste, suite) {
      choix = suite ? (i) => { if (i >= liste.length) return; choix = null; $('choix').hidden = true; document.body.classList.remove('endialogue'); suite(i); } : null;
      document.body.classList.toggle('endialogue', !!suite);
      $('choix').hidden = !suite;
      if (suite) $('choix').innerHTML = `<b>${nom}</b><p>${texte}</p>${liste.map((t, i) => `<button class="lien" data-c="${i}">${i + 1}. ${t}</button>`).join('')}`;
    },
    get dialogue() { return !!choix; },
    repondre(i) { choix?.(i); },
    bilan(ok, titre, texte, actions) {
      $('bilan').hidden = !titre;
      if (titre) $('bilan').innerHTML = `<h2 style="color:${ok ? '#ffd27a' : '#ff5566'}">${titre}</h2><p>${texte}</p><div class="rangee">${actions.map(([a, t], i) => `<button class="lien${i ? '' : ' fort'}" data-b="${a}">${t}</button>`).join('')}</div>`;
    },
  };
  page.addEventListener('click', (e) => { const c = e.target.closest('[data-e]'); if (c) { L.fermer(); lancer(c.dataset.e); } else if (e.target.closest('[data-a]')) fermer(); });
  $('b-livre').addEventListener('click', (e) => { e.currentTarget.blur(); if (L.ouvert) fermer(); else pouvoir('livre'); });
  $('choix').addEventListener('click', (e) => { const c = e.target.closest('[data-c]'); if (c) L.repondre(+c.dataset.c); });
  $('bilan').addEventListener('click', (e) => { const c = e.target.closest('[data-b]'); if (c) relacher(c.dataset.b); });
  return L;
}
