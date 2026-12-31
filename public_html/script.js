// ============ À COMPLÉTER ============
// Tant qu'une valeur est vide, le bouton ou le lien correspondant reste masqué.
// ====== STOCK : après une vente, notez ici le nombre vendu ======
// ex : const VENDUS={'tournesols':1,'lot-paris':2};  (l’id de la pièce est dans le catalogue plus bas)
const VENDUS={};
// Quantité fabriquée par pièce. null = pas de limite.
const STOCK_FAMILLE={'Fleurs séchées':1,'Barrettes':1,'Pochettes et trousses':2};
const STOCK_LOT=3; // lots de lingettes (id commençant par « lot- »)
// Le serveur tient le stock à jour (commandes et ventes) ; les règles ci-dessus servent de point de départ
let EN_STOCK={};
const reste=p=>{if(p.id in EN_STOCK)return EN_STOCK[p.id];const s=p.id.startsWith('lot-')?STOCK_LOT:STOCK_FAMILLE[p.famille];return s==null?null:Math.max(0,s-(VENDUS[p.id]||0))};

// ====== FRAIS DE PORT (payés par l'acheteur), France métropolitaine ======
// Tarifs relevés le 29/12/2026. La Poste et Colissimo : grille applicable au 1er janvier 2027.
// Chaque tranche : [poids maximum en grammes, prix en €].
const PORT={
  'Lettre suivie':{tranches:[[20,2.17],[100,3.84],[250,6.26],[500,8.48],[1000,10.63],[2000,12.76]],emballage:30},
  'Mondial Relay, point relais':{tranches:[[500,4.15],[1000,5.99]],emballage:80,relais:true},
  'Colissimo, point de retrait':{tranches:[[250,5.09],[500,7.29],[1000,9.39],[2000,11.09]],emballage:80,relais:true},
  'Colissimo, à domicile':{tranches:[[250,5.79],[500,7.99],[1000,10.09],[2000,11.79]],emballage:80}
};
// Poids ESTIMÉS d'une pièce, en grammes : à remplacer par les vrais poids
const poids=p=>p.id.startsWith('lot-')?100:p.groupe==='Grands cercles'?500:p.groupe==='Petits cercles'?350:p.id.startsWith('pp-')?40:p.id.startsWith('gp-')?60:
  ({'Barrettes':10,'Élastiques':10,'Petits chouchous':15,'Grands chouchous':30,'Lingettes lavables':20,'Lettres en liège':80}[p.famille]||50);
// Trop épais pour une lettre suivie (3 cm maximum)
const colisSeulement=p=>p.famille==='Fleurs séchées'||p.famille==='Lettres en liège';

const REGLAGES={
  mondialrelay:'BDTEST  ', // code enseigne Mondial Relay (8 caractères). BDTEST = code de démonstration
  whatsapp:'',   // format international sans + ni espaces, ex : 33612345678
  email:'',      // adresse qui reçoit les demandes du formulaire
  instagram:'',  // adresse complète du compte
  facebook:''
};
// Créations proposées. "prix" en euros (ex : 4.5), ou null pour « Sur devis ». "carre" : photo carrée.
const FAMILLES=['Fleurs séchées','Lettres en liège','Barrettes','Élastiques','Petits chouchous','Grands chouchous','Pochettes et trousses','Lingettes lavables'];
const CREATIONS=[
  {id:'liege-lettre',famille:'Lettres en liège',nom:'Lettre au choix',desc:'Composée en bouchons de liège. Choisissez votre lettre ; la photo montre un B.',prix:null,img:'images/liege/lettre.webp',carre:true,choix:{label:'Lettre',valeurs:[...'ABCDEFGHIJKLMNOPQRSTUVWXYZ']}},
  {id:'liege-esperluette',famille:'Lettres en liège',nom:'Esperluette &',desc:'Pour relier deux initiales, en bouchons de liège.',prix:null,img:'images/liege/esperluette.webp',carre:true},
  {id:'liege-coeurs',famille:'Lettres en liège',nom:'Double cœur',desc:'Deux cœurs entrelacés, en bouchons de liège.',prix:null,img:'images/liege/double-coeur.webp',carre:true},
  {id:'grand-noel',famille:'Fleurs séchées',groupe:'Grands cercles',nom:'Grand cercle Noël',desc:'Mot « Noël » tricoté en rouge, fleurs séchées, baies et pommes de pin.',prix:28,img:'images/cercle-noel.webp'},
  {id:'grand-rouge-vert',famille:'Fleurs séchées',groupe:'Grands cercles',nom:'Grand cercle rouge et vert',desc:'Deux bouquets de verdure, baies rouges, lagurus et pommes de pin argentées.',prix:25,img:'images/cercle-rouge-vert.webp'},
  {id:'blanc-rouge',famille:'Fleurs séchées',groupe:'Petits cercles',nom:'Cercle blanc et rouge',desc:'Fougères blanches, lagurus, pommes de pin et ruban de dentelle.',prix:20,img:'images/cercle-blanc-rouge.webp'},
  {id:'kraft',famille:'Fleurs séchées',groupe:'Petits cercles',nom:'Cercle kraft',desc:'Tubes en papier kraft, lagurus crème et rouges, touches de jaune.',prix:20,img:'images/cercle-kraft.webp'},
  {id:'noir',famille:'Fleurs séchées',groupe:'Petits cercles',nom:'Cercle noir',desc:'Tubes noirs, fleurs corail, fuchsia et mauves.',prix:20,img:'images/cercle-noir.webp'},
  {id:'tournesols',famille:'Barrettes',nom:'Tournesols',desc:'Deux barrettes vertes, fleurs de tournesol.',prix:3,img:'images/barrettes/tournesols.webp',carre:true},
  {id:'fleurs-bleues',famille:'Barrettes',nom:'Fleurs menthe',desc:'Deux barrettes bleu marine, fleurs vert menthe.',prix:3,img:'images/barrettes/fleurs-bleues.webp',carre:true},
  {id:'arc-en-ciel-citron',famille:'Barrettes',nom:'Arc-en-ciel citron',desc:'Deux barrettes jaune pâle, arcs-en-ciel et nuages.',prix:3,img:'images/barrettes/arc-en-ciel-citron.webp',carre:true},
  {id:'arc-en-ciel-orange',famille:'Barrettes',nom:'Arc-en-ciel orange',desc:'Deux barrettes orange, arcs-en-ciel et nuages.',prix:3,img:'images/barrettes/arc-en-ciel-orange.webp',carre:true},
  {id:'fleurs-lilas',famille:'Barrettes',nom:'Fleurs lilas',desc:'Deux barrettes lilas, fleurs assorties.',prix:3,img:'images/barrettes/fleurs-lilas.webp',carre:true},
  {id:'organza-violet',famille:'Barrettes',nom:'Fleurs d\'organza',desc:'Deux barrettes violet foncé, fleurs en tissu mauve.',prix:3,img:'images/barrettes/organza-violet.webp',carre:true},
  {id:'coeurs-turquoise',famille:'Barrettes',nom:'Cœurs turquoise',desc:'Deux barrettes turquoise, cœurs pailletés.',prix:3,img:'images/barrettes/coeurs-turquoise.webp',carre:true},
  {id:'noeud-peche',famille:'Barrettes',nom:'Nœud pêche',desc:'Grand nœud en satin, fleur blanche et perle.',prix:3,img:'images/barrettes/noeud-peche.webp',carre:true},
  {id:'coeurs-corail',famille:'Barrettes',nom:'Cœurs corail',desc:'Deux barrettes argentées, cœurs orange et rose.',prix:3,img:'images/barrettes/coeurs-corail.webp',carre:true},
  {id:'coeurs-dores',famille:'Barrettes',nom:'Cœurs dorés',desc:'Deux barrettes argentées, cœurs à paillettes dorées.',prix:3,img:'images/barrettes/coeurs-dores.webp',carre:true},
  {id:'roses-noires',famille:'Barrettes',nom:'Roses noires',desc:'Deux barrettes argentées, roses noires.',prix:3,img:'images/barrettes/roses-noires.webp',carre:true},
  {id:'rennes',famille:'Barrettes',nom:'Rennes de Noël',desc:'Deux barrettes dorées, petits rennes.',prix:3,img:'images/barrettes/rennes.webp',carre:true},
  {id:'moufles',famille:'Barrettes',nom:'Moufles de Noël',desc:'Deux barrettes blanches, moufles rouges.',prix:3,img:'images/barrettes/moufles.webp',carre:true},
  {id:'noeuds-verts',famille:'Barrettes',nom:'Nœuds rennes',desc:'Deux petits nœuds verts à motifs de rennes.',prix:3,img:'images/barrettes/noeuds-verts.webp',carre:true},
  {id:'couronnes',famille:'Barrettes',nom:'Couronnes de Noël',desc:'Deux barrettes dorées, couronnes vertes.',prix:3,img:'images/barrettes/couronnes.webp',carre:true},
  {id:'sapins',famille:'Barrettes',nom:'Sapins de Noël',desc:'Deux barrettes dorées, sapins décorés.',prix:3,img:'images/barrettes/sapins.webp',carre:true},
  {id:'noeuds-rouges',famille:'Barrettes',nom:'Nœuds rouges',desc:'Deux petits nœuds en satin rouge.',prix:3,img:'images/barrettes/noeuds-rouges.webp',carre:true},
  {id:'noeuds-rayes',famille:'Barrettes',nom:'Nœuds rayés',desc:'Deux petits nœuds à vagues rouges et vertes.',prix:3,img:'images/barrettes/noeuds-rayes.webp',carre:true},
  {id:'fleurs-sechees',famille:'Barrettes',nom:'Nœud fleurs séchées',desc:'Nœud blanc garni de fleurs corail et crème.',prix:4,img:'images/barrettes/fleurs-sechees.webp',carre:true},
  {id:'tulle-papillons',famille:'Barrettes',nom:'Tulle papillons',desc:'Nœud en tulle rose imprimé de papillons.',prix:4,img:'images/barrettes/tulle-papillons.webp',carre:true},
  {id:'tulle-pois',famille:'Barrettes',nom:'Tulle à pois',desc:'Nœud en tulle blanc, petite fleur vieux rose.',prix:4,img:'images/barrettes/tulle-pois.webp',carre:true},
  {id:'rouge-rose',famille:'Barrettes',nom:'Nœud rouge à la rose',desc:'Satin rouge, rose foncée et touche dorée.',prix:4,img:'images/barrettes/rouge-rose.webp',carre:true},
  {id:'mousseline-rose',famille:'Barrettes',nom:'Mousseline rose',desc:'Double nœud rose à bords frangés, bijou argenté.',prix:4,img:'images/barrettes/mousseline-rose.webp',carre:true},
  {id:'satin-ivoire',famille:'Barrettes',nom:'Grand nœud ivoire',desc:'Nœud satiné à longs pans.',prix:4,img:'images/barrettes/satin-ivoire.webp',carre:true},
  {id:'ivoire-frange',famille:'Barrettes',nom:'Nœud ivoire long',desc:'Tissu ivoire frangé, longs pans, sur pince.',prix:4.5,img:'images/barrettes/ivoire-frange.webp',carre:true},
  {id:'ivoire-court',famille:'Barrettes',nom:'Nœud ivoire court',desc:'Tissu ivoire frangé, sur pince.',prix:4.5,img:'images/barrettes/ivoire-court.webp',carre:true},
  {id:'blanc-fleur-rose',famille:'Barrettes',nom:'Nœud fleurs roses',desc:'Nœud blanc, pétales roses et perles.',prix:4.5,img:'images/barrettes/blanc-fleur-rose.webp',carre:true},
  {id:'organza-coeurs',famille:'Barrettes',nom:'Organza à cœurs',desc:'Nœud rouge transparent à cœurs blancs.',prix:4.5,img:'images/barrettes/organza-coeurs.webp',carre:true},
  {id:'organza-degrade',famille:'Barrettes',nom:'Organza dégradé',desc:'Nœud transparent, du rose vif au blanc.',prix:4.5,img:'images/barrettes/organza-degrade.webp',carre:true},
  {id:'elastique-fuchsia',famille:'Élastiques',nom:'Élastiques fuchsia',desc:'Deux élastiques, nœuds fuchsia et roses dorées.',prix:3,img:'images/barrettes/elastique-fuchsia.webp',carre:true},
  {id:'elastique-noir',famille:'Élastiques',nom:'Élastiques noirs',desc:'Deux élastiques, nœuds noirs pailletés et roses dorées.',prix:3,img:'images/barrettes/elastique-noir.webp',carre:true},
  {id:'p-moutarde',famille:'Petits chouchous',nom:'Petit chouchou moutarde',desc:'En coton. Petites fleurs blanches sur fond moutarde.',prix:3,img:'images/chouchous/p-moutarde.webp?v=2',carre:true},
  {id:'p-eventails-corail',famille:'Petits chouchous',nom:'Petit chouchou éventails corail',desc:'En coton. Motif japonais corail.',prix:3,img:'images/chouchous/p-eventails-corail.webp?v=2',carre:true},
  {id:'p-satin-rouge',famille:'Petits chouchous',nom:'Petit chouchou satin rouge',desc:'Satin uni, à porter dans les cheveux ou au poignet.',prix:3.5,img:'images/chouchous/p-satin-rouge.webp?v=2',carre:true},
  {id:'p-satin-ivoire',famille:'Petits chouchous',nom:'Petit chouchou satin ivoire',desc:'Satin uni, à porter dans les cheveux ou au poignet.',prix:3.5,img:'images/chouchous/p-satin-ivoire.webp?v=2',carre:true},
  {id:'p-satin-noir',famille:'Petits chouchous',nom:'Petit chouchou satin noir',desc:'Satin uni, à porter dans les cheveux ou au poignet.',prix:3.5,img:'images/chouchous/p-satin-noir.webp?v=2',carre:true},
  {id:'p-rouge-noir',famille:'Petits chouchous',nom:'Petit chouchou rouge et noir',desc:'En satin. Motif noir sur fond rouge.',prix:3.5,img:'images/chouchous/p-rouge-noir.webp?v=2',carre:true},
  {id:'p-bleu-noir',famille:'Petits chouchous',nom:'Petit chouchou bleu et noir',desc:'En satin. Motif noir sur fond bleu.',prix:3.5,img:'images/chouchous/p-bleu-noir.webp?v=2',carre:true},
  {id:'g-moutarde',famille:'Grands chouchous',nom:'Grand chouchou moutarde',desc:'En coton. Petites fleurs blanches sur fond moutarde.',prix:4,img:'images/chouchous/g-moutarde.webp?v=2',carre:true},
  {id:'g-eventails-corail',famille:'Grands chouchous',nom:'Grand chouchou éventails corail',desc:'En coton. Motif japonais corail.',prix:4,img:'images/chouchous/g-eventails-corail.webp?v=2',carre:true},
  {id:'g-eventails-bleus',famille:'Grands chouchous',nom:'Grand chouchou éventails bleus',desc:'En coton. Motif japonais bleu.',prix:4,img:'images/chouchous/g-eventails-bleus.webp?v=2',carre:true},
  {id:'g-japonais',famille:'Grands chouchous',nom:'Grand chouchou japonais',desc:'En coton. Fleurs sur fond bleu nuit.',prix:4,img:'images/chouchous/g-japonais.webp?v=2',carre:true},
  {id:'g-bordeaux',famille:'Grands chouchous',nom:'Grand chouchou rouge et or',desc:'En coton. Fleurs dorées sur fond rouge.',prix:4,img:'images/chouchous/g-bordeaux.webp?v=2',carre:true},
  {id:'g-satin-rose',famille:'Grands chouchous',nom:'Grand chouchou satin rose',desc:'Satin uni, à porter dans les cheveux ou au poignet.',prix:4.5,img:'images/chouchous/g-satin-rose.webp?v=2',carre:true},
  {id:'g-satin-noir',famille:'Grands chouchous',nom:'Grand chouchou satin noir',desc:'Satin uni, à porter dans les cheveux ou au poignet.',prix:4.5,img:'images/chouchous/g-satin-noir.webp?v=2',carre:true},
  {id:'g-bleu-noir',famille:'Grands chouchous',nom:'Grand chouchou bleu et noir',desc:'En satin. Motif noir sur fond bleu.',prix:4.5,img:'images/chouchous/g-bleu-noir.webp?v=2',carre:true},
  {id:'pp-tourbillon',famille:'Pochettes et trousses',nom:'Petite pochette tourbillon',desc:'12 × 11 cm, coton et intérieur enduit. Bleu et jaune, à pression.',prix:6,img:'images/atelier/pochette-tourbillon.webp',carre:true},
  {id:'pp-moutarde',famille:'Pochettes et trousses',nom:'Petite pochette moutarde',desc:'12 × 11 cm, coton et intérieur enduit. Fleurs blanches, pression jaune.',prix:6,img:'images/atelier/pochette-moutarde.webp',carre:true},
  {id:'pp-eventails',famille:'Pochettes et trousses',nom:'Petite pochette éventails',desc:'12 × 11 cm, coton et intérieur enduit. Éventails corail, pression rouge.',prix:6,img:'images/atelier/pochette-eventails.webp',carre:true},
  {id:'pp-sakura',famille:'Pochettes et trousses',nom:'Petite pochette japonaise',desc:'12 × 11 cm, coton et intérieur enduit. Fleurs sur bleu nuit, pression rose.',prix:6,img:'images/atelier/pochette-sakura.webp',carre:true},
  {id:'gp-eventails',famille:'Pochettes et trousses',nom:'Trousse éventails',desc:'14 × 20 cm, tout en coton. Fermeture à glissière rouge.',prix:8,img:'images/atelier/grande-eventails.webp',carre:true},
  {id:'gp-sakura',famille:'Pochettes et trousses',nom:'Trousse japonaise',desc:'14 × 20 cm, tout en coton. Fleurs sur bleu nuit, à glissière.',prix:8,img:'images/atelier/grande-sakura.webp',carre:true},
  {id:'lot-paris',famille:'Lingettes lavables',nom:'Lot de 5 lingettes Paris',desc:'Motifs de Paris. 10 × 10 cm, coton OEKO-TEX® et éponge de bambou.',prix:6,img:'images/atelier/lot-paris.webp',carre:true},
  {id:'lot-poneys',famille:'Lingettes lavables',nom:'Lot de 5 lingettes poneys n°1',desc:'Tissu gris à poneys. 10 × 10 cm, coton OEKO-TEX® et éponge de bambou.',prix:6,img:'images/atelier/lot-poneys.webp',carre:true},
  {id:'lot-poneys-2',famille:'Lingettes lavables',nom:'Lot de 5 lingettes poneys n°2',desc:'Tissu gris à poneys. 10 × 10 cm, coton OEKO-TEX® et éponge de bambou.',prix:6,img:'images/atelier/lot-poneys-2.webp',carre:true},
  {id:'ling-eventails',famille:'Lingettes lavables',nom:'Lingette éventails',desc:'Motif éventails. 10 × 10 cm, coton OEKO-TEX® et éponge de bambou.',prix:1.5,img:'images/atelier/lingette-eventails.webp',carre:true},
  {id:'ling-paris',famille:'Lingettes lavables',nom:'Lingette Paris',desc:'Motif Paris. 10 × 10 cm, coton OEKO-TEX® et éponge de bambou.',prix:1.5,img:'images/atelier/lingette-paris.webp',carre:true},
  {id:'ling-moutarde',famille:'Lingettes lavables',nom:'Lingette moutarde',desc:'Petites fleurs blanches. 10 × 10 cm, coton OEKO-TEX® et éponge de bambou.',prix:1.5,img:'images/atelier/lingette-moutarde.webp',carre:true},
  {id:'arc-en-ciel',famille:'Lingettes lavables',nom:'Lingette arc-en-ciel',desc:'Motif arc-en-ciel. 10 × 10 cm, coton OEKO-TEX® et éponge de bambou.',prix:1.5,img:'images/lingette-arc-en-ciel.webp'}
];
// =====================================

const $=s=>document.querySelector(s);
const euros=n=>n.toLocaleString('fr-FR',{minimumFractionDigits:n%1?2:0,maximumFractionDigits:2})+' €';
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const lienWa=t=>'https://wa.me/'+REGLAGES.whatsapp+'?text='+encodeURIComponent(t);
$('#y').textContent=new Date().getFullYear();

// Menu mobile
const burger=$('.burger'),menu=$('#menu');
const basculer=o=>{menu.classList.toggle('open',o);burger.setAttribute('aria-expanded',o)};
burger.addEventListener('click',()=>basculer(!menu.classList.contains('open')));
menu.addEventListener('click',e=>{if(e.target.closest('a'))basculer(false)});

// Réseaux
{const r=$('#reseaux');for(const [n,u] of [['Instagram',REGLAGES.instagram],['Facebook',REGLAGES.facebook],['WhatsApp',REGLAGES.whatsapp&&lienWa('Bonjour, je vous contacte depuis votre site.')]])
  if(u){const a=el('a','',n);a.href=u;a.target='_blank';a.rel='noopener';if(r.childNodes.length)r.append(' · ');r.append(a);r.hidden=false}}

// Boutique
const qte={},tabs=$('#tabs'),onglets=FAMILLES;
// clé du panier : id, ou id|valeur choisie (ex : la lettre)
const lignes=()=>Object.keys(qte).filter(k=>qte[k]>0).map(k=>{const [id,v]=k.split('|'),p=CREATIONS.find(x=>x.id===id);return{p,n:qte[k],nom:p.nom+(v?' « '+v+' »':'')}});
const onglet=(f,i)=>{
  const b=el('button','tab',f);b.type='button';b.id='tab'+i;b.setAttribute('role','tab');b.setAttribute('aria-controls','shop');
  b.addEventListener('click',()=>montrer(i));tabs.append(b)};
onglets.forEach(onglet);
tabs.addEventListener('keydown',e=>{const d={ArrowRight:1,ArrowLeft:-1}[e.key];if(!d)return;
  let i=+document.activeElement.id.slice(3);do i=(i+d+onglets.length)%onglets.length;while(tabs.children[i].hidden);montrer(i);tabs.children[i].focus()});
let courant=0;
function montrer(i){
  courant=i;
  [...tabs.children].forEach((b,j)=>{b.setAttribute('aria-selected',i===j);b.tabIndex=i===j?0:-1});
  $('#shop').setAttribute('aria-labelledby','tab'+i);
  majCartes=[];
  let groupe;
  // les articles d'un même groupe restent ensemble, même ajoutés plus tard
  const liste=CREATIONS.filter(p=>p.famille===onglets[i]),rang=[...new Set(liste.map(p=>p.groupe||''))];
  liste.sort((a,b)=>rang.indexOf(a.groupe||'')-rang.indexOf(b.groupe||''));
  groupe='';
  $('#shop').replaceChildren(...liste.flatMap(p=>{
    const c=carte(p);if(p.groupe)c.classList.add(p.groupe==='Grands cercles'?'grand':'petit');
    if((p.groupe||'')===groupe)return[c];groupe=p.groupe||'';return[el('li','groupe',groupe),c]}))}
// Stock maximum d'une ligne du panier (99 quand la pièce n'est pas limitée)
const maxi=p=>{const r=reste(p);return r==null?99:r};
const borne=(k,n)=>{const p=CREATIONS.find(x=>x.id===k.split('|')[0]),v=p?Math.min(maxi(p),Math.max(0,Math.floor(n)||0)):0;if(v)qte[k]=v;else delete qte[k]};
let majCartes=[];
function carte(p){
  const a=el('li','prod'+(p.carre?' carre':'')),im=el('img');im.src=p.img;im.alt=p.nom;im.width=1152;im.height=p.carre?1152:1536;im.loading='lazy';
  const bas=el('div','bas'),add=el('button','ajout'),deja=el('p','deja');add.type='button';add.setAttribute('aria-label','Ajouter : '+p.nom);
  let sel;const cle=()=>sel?p.id+'|'+sel.value:p.id;
  const dispo=reste(p);
  const maj=()=>{const v=qte[cle()]||0,plein=v>=maxi(p);
    add.disabled=plein;add.textContent=dispo===0?'Rupture de stock':plein?'Déjà au panier':'Ajouter au panier';
    deja.textContent=v?'Dans votre panier : '+v:'';a.classList.toggle('choisi',v>0)};
  if(p.choix){sel=el('select');sel.setAttribute('aria-label',p.choix.label+' : '+p.nom);p.choix.valeurs.forEach(x=>sel.append(new Option(p.choix.label+' '+x,x)));sel.addEventListener('change',maj)}
  add.addEventListener('click',()=>{borne(cle(),(qte[cle()]||0)+1);panier();annonce(p.nom+' ajouté au panier')});
  maj();majCartes.push(maj);
  bas.append(el('span','prix',p.prix==null?'Prix sur demande':euros(p.prix)));const txt=el('div');txt.append(el('p','',p.desc));if(sel)txt.append(sel);
  if(dispo!=null){txt.append(el('p','stock',dispo?'Disponible':'Rupture de stock'));a.classList.toggle('rupture',!dispo)}
  bas.append(add,deja);a.append(im,el('h3','',p.nom),txt,bas);return a}
const total=()=>lignes().reduce((s,l)=>s+l.n*(l.p.prix||0),0);
const aDevis=()=>lignes().some(l=>l.p.prix==null);
const transporteur=()=>document.querySelector('[name=port]:checked').value;
const fraisPort=(t=transporteur())=>{const g=lignes().reduce((s,l)=>s+l.n*poids(l.p),PORT[t].emballage),x=PORT[t].tranches.find(x=>g<=x[0]);return x?x[1]:null};
const prixPort=f=>f==null?'à confirmer':euros(f);
const totalTexte=()=>{const f=fraisPort();return 'Total : '+euros(total()+(f||0))+(f==null?' + frais de port':'')+(aDevis()?' + pièces sur devis':'')};
const resume=()=>'Articles : '+euros(total())+(aDevis()?' + pièces sur devis':'')+'\nFrais de port ('+transporteur()+') : '+prixPort(fraisPort())+'\n'+totalTexte();
const champ=id=>$(id).value.trim();
const adressePostale=()=>champ('#c-rue')+', '+champ('#c-cp')+' '+champ('#c-ville');
const demande=()=>'Bonjour, je souhaite commander :\n'+lignes().map(l=>'- '+l.n+' × '+l.nom+' ('+l.p.famille+', '+(l.p.prix==null?'prix à confirmer':euros(l.p.prix)+' pièce')+')').join('\n')+'\n'+resume()+'\n'+(PORT[transporteur()].relais&&point?'Point retrait choisi : '+point:(PORT[transporteur()].relais?'Point relais souhaité : '+$('#relais').value.trim():'Livraison à domicile'))+'\nMon adresse : '+adressePostale()+'\n\n';
const boite=$('#panier');
// Choix du point retrait : module officiel Mondial Relay, chargé seulement à la demande
let point='';
const estMondial=()=>transporteur().startsWith('Mondial');
const charge=(src,sri)=>new Promise((ok,ko)=>{const s=document.createElement('script');s.src=src;if(sri){s.integrity=sri;s.crossOrigin='anonymous'}s.onload=ok;s.onerror=()=>{s.remove();ko()};document.head.append(s)});
let module;
const chargeModule=()=>module||(module=(window.jQuery?Promise.resolve():charge('https://cdn.jsdelivr.net/npm/jquery@3.7.1/dist/jquery.min.js','sha384-1H217gwSVyLSIfaLxHbE7dRb3v4mYCKbpQvzx0cegeju1MVsGrX5xXxAvs/HgeFs'))
  .then(()=>charge('https://widget.mondialrelay.com/parcelshop-picker/jquery.plugin.mondialrelay.parcelshoppicker.min.js'))
  .then(()=>{if(!window.jQuery.fn.MR_ParcelShopPicker)throw 0}).catch(e=>{module=null;throw e}));
// Colissimo : liste ouverte de La Poste (bureaux de poste, agences postales et relais poste)
const LAPOSTE='https://data.laposte.fr/data-fair/api/v1/datasets/laposte-poincont2/lines?size=200&qs=';
async function chercheColissimo(codes,etat,intro){
  const r=await fetch(LAPOSTE+encodeURIComponent('code_postal:('+codes.join(' OR ')+')'));if(!r.ok)throw 0;
  const l=(await r.json()).results.sort((a,b)=>a.code_postal.localeCompare(b.code_postal)||a.libelle_du_site.localeCompare(b.libelle_du_site));
  if(!l.length){etat.textContent='Aucun bureau de poste trouvé ici. Essayez un code postal voisin.';return}
  const ul=el('ul','points');l.forEach(x=>{const nom=x.libelle_du_site.replace(/ BP$/,''),lieu=x.adresse+', '+x.code_postal+' '+x.localite,li=el('li'),b=el('button');b.type='button';b.setAttribute('aria-pressed','false');
    b.append(el('b','',nom),el('span','',x.caracteristique_du_site+' · '+lieu));
    b.addEventListener('click',()=>{ul.querySelectorAll('button').forEach(o=>o.setAttribute('aria-pressed',o===b));point=nom+', '+lieu;etat.textContent='Point retrait choisi : '+point;panier()});
    li.append(b);ul.append(li)});
  $('#mr-carte').replaceChildren(ul);etat.textContent=intro+'Touchez un point retrait pour le choisir.'}
async function cherche(){
  const saisie=$('#relais').value.trim(),etat=$('#mr-etat');let cp=(saisie.match(/\b\d{5}\b/)||[''])[0],autour='',codes=[cp];
  if(!saisie){etat.textContent='Indiquez d’abord votre ville ou votre code postal.';$('#relais').focus();return}
  etat.textContent='Recherche des points retrait…';point='';$('#mr-carte').replaceChildren();
  // Les deux recherches partent d'un code postal : on le trouve à partir du nom de la ville
  if(!cp)try{const r=await fetch('https://geo.api.gouv.fr/communes?fields=nom,codesPostaux&boost=population&limit=1&nom='+encodeURIComponent(saisie)),[v]=await r.json();codes=v.codesPostaux.sort();cp=codes[0];
      autour=estMondial()?'Points autour de '+cp+' '+v.nom+'. Pour un autre quartier, saisissez son code postal. ':''}
    catch(e){etat.textContent='Ville introuvable. Essayez avec le code postal.';return}
  if(!estMondial()){try{await chercheColissimo(codes,etat,autour)}catch(e){etat.textContent='La liste n’est pas disponible. Indiquez le point retrait souhaité dans le champ ci-dessus.'}return}
  try{await chargeModule()}catch(e){etat.textContent='La carte n’est pas disponible. Indiquez le point retrait souhaité dans le champ ci-dessus.';return}
  const zone=el('div');zone.id='mr-zone';const cible=el('input');cible.type='hidden';cible.id='mr-id';$('#mr-carte').replaceChildren(zone,cible);
  window.jQuery(zone).MR_ParcelShopPicker({Target:'#mr-id',Brand:REGLAGES.mondialrelay,Country:'FR',PostCode:cp,ColLivMod:'24R',NbResults:'7',Responsive:true,ShowResultsOnMap:true,
    OnParcelShopSelected:d=>{point=[d.Nom,d.Adresse1,d.Adresse2,d.CP+' '+d.Ville].map(x=>(x||'').trim()).filter(Boolean).join(', ')+' (n° '+d.ID+')';etat.textContent='Point retrait choisi : '+point;panier()}});
  etat.textContent=autour+'Touchez un point retrait pour le choisir.'}
$('#mr-chercher').addEventListener('click',cherche);
$('#relais').addEventListener('keydown',e=>{if(e.key==='Enter'&&PORT[transporteur()].relais){e.preventDefault();cherche()}});
$('#relais').addEventListener('input',()=>{if(point){point='';$('#mr-etat').textContent=''}});
const annonce=t=>{$('#annonce').textContent=t};
function panier(){
  const c=lignes(),t=c.reduce((s,l)=>s+l.n,0);
  try{localStorage.setItem('agde_panier',JSON.stringify(qte))}catch(e){}
  $('#compteur').textContent=t;$('#compteur').hidden=!t;$('#ouvrir-panier').setAttribute('aria-label','Panier : '+t+' article'+(t>1?'s':''));
  majCartes.forEach(f=>f());
  $('#panier-vide').hidden=!!t;$('#panier-pied').hidden=!t;if(t)$('#panier-merci').hidden=true;
  $('#panier-lignes').replaceChildren(...Object.keys(qte).map((k,i)=>{const l=c[i],li=el('li'),im=el('img'),d=el('div'),q=el('div','qty'),m=el('button','','−'),n=el('output','',l.n),plus=el('button','','+'),x=el('button','lien','Retirer');
    im.src=l.p.img;im.alt='';m.type=plus.type=x.type='button';m.setAttribute('aria-label','Diminuer : '+l.nom);plus.setAttribute('aria-label','Augmenter : '+l.nom);x.setAttribute('aria-label','Retirer : '+l.nom);
    plus.disabled=l.n>=maxi(l.p);
    const change=(v,sel)=>{borne(k,v);panier();const b=$('#panier-lignes').querySelector('[aria-label="'+CSS.escape(sel+' : '+l.nom)+'"]');(b&&!b.disabled?b:$('#panier-fermer')).focus()};
    m.addEventListener('click',()=>change(l.n-1,'Diminuer'));plus.addEventListener('click',()=>change(l.n+1,'Augmenter'));x.addEventListener('click',()=>change(0,'Retirer'));
    q.append(m,n,plus);d.append(el('b','',l.nom),el('span','',l.p.prix==null?'Prix sur demande':euros(l.p.prix*l.n)),q,x);
    if(plus.disabled&&reste(l.p)!=null)d.append(el('small','','Stock maximum atteint'));
    li.append(im,d);return li}));
  const lettre=document.querySelector('[value="Lettre suivie"]');lettre.disabled=c.some(l=>colisSeulement(l.p));
  if(lettre.disabled&&lettre.checked)document.querySelector('[value="Mondial Relay, point relais"]').checked=true;
  $('#note-lettre').hidden=!lettre.disabled;
  document.querySelectorAll('[data-port]').forEach(s=>s.textContent=s.dataset.port==='Lettre suivie'&&lettre.disabled?'indisponible':prixPort(fraisPort(s.dataset.port)));
  // À domicile, l'adresse postale des coordonnées suffit
  $('#relais-label').textContent='Ville ou code postal du point relais';
  $('#relais-label').hidden=$('#relais').hidden=!PORT[transporteur()].relais;
  $('#mr').hidden=!PORT[transporteur()].relais;
  $('#mr-chercher').textContent='Voir les points retrait '+transporteur().split(',')[0];
  $('#panier-total').textContent=totalTexte();
  $('#panier-detail').textContent='Articles '+euros(total())+' + port '+prixPort(fraisPort());
  $('#cart-quote').textContent=aDevis()?'Demander un devis':'Commander';
  const w=$('#cart-wa');w.hidden=!t||!REGLAGES.whatsapp;if(REGLAGES.whatsapp)w.href=lienWa(demande())}
document.querySelectorAll('[name=port]').forEach(r=>r.addEventListener('change',()=>{point='';$('#mr-etat').textContent='';$('#mr-carte').replaceChildren();panier()}));
$('#relais').addEventListener('input',panier);
$('#ouvrir-panier').addEventListener('click',()=>boite.showModal());
$('#panier-fermer').addEventListener('click',()=>boite.close());
$('#panier-continuer').addEventListener('click',()=>{boite.close();$('#boutique').scrollIntoView()});
boite.addEventListener('click',e=>{if(e.target===boite)boite.close()});
// La commande est enregistrée sur le serveur, où la créatrice la retrouve dans son espace de gestion
$('#cart-quote').addEventListener('click',async()=>{
  const b=$('#cart-quote'),etat=$('#c-etat'),relais=PORT[transporteur()].relais;
  const d={nom:$('#c-nom').value.trim(),email:$('#c-email').value.trim(),telephone:$('#c-tel').value.trim(),site:$('#c-site').value,
    adresse:relais?point||champ('#relais'):'',rue:champ('#c-rue'),cp:champ('#c-cp'),ville:champ('#c-ville'),transport:transporteur(),port:fraisPort(),
    lignes:Object.keys(qte).map(cle=>({cle,n:qte[cle]}))};
  const manque=relais&&!d.adresse?$('#relais'):!d.nom?$('#c-nom'):!d.email&&!d.telephone?$('#c-email'):!d.rue?$('#c-rue'):!/^\d{5}$/.test(d.cp)?$('#c-cp'):!d.ville?$('#c-ville'):null;
  if(manque){etat.textContent=({relais:'Choisissez votre point retrait.','c-nom':'Indiquez votre nom.','c-rue':'Indiquez votre adresse (numéro et rue).','c-cp':'Indiquez un code postal à 5 chiffres.','c-ville':'Indiquez votre ville.'})[manque.id]||'Indiquez un email ou un téléphone.';manque.focus();return}
  b.disabled=true;etat.textContent='Envoi de la commande…';
  try{
    const r=await fetch('/api/commande',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)}),j=await r.json();
    if(r.status===409){garde={};await lireStock()}
    if(r.status===409&&!lignes().length){const m=$('#panier-merci');m.textContent=j.erreur+' Elle a été retirée de votre panier.';m.hidden=false;$('#panier-vide').hidden=true}
    if(!r.ok)throw new Error(j.erreur);
    Object.keys(qte).forEach(k=>delete qte[k]);etat.textContent='';panier();
    $('#panier-vide').hidden=true;const m=$('#panier-merci');lireStock();m.replaceChildren(el('b','','Au Grès des Envies vous remercie pour votre achat.'),el('span','','Votre commande n° '+j.numero+' est enregistrée. La créatrice vous contacte pour la confirmer. Aucun paiement n’a été effectué.'));m.hidden=false;boite.scrollTop=0;
  }catch(x){etat.textContent=(x instanceof TypeError||x instanceof SyntaxError||!x.message)?'La commande n’a pas pu être envoyée. Réessayez dans un instant.':x.message}
  b.disabled=false;
});
// Le panier est gardé dans le navigateur du visiteur, et recadré sur le stock actuel
let garde={};try{garde=JSON.parse(localStorage.getItem('agde_panier'))||{}}catch(e){}
Object.entries(garde).forEach(([k,n])=>borne(k,n));
montrer(0);panier();
// Stock réel : les boutons et le panier sont ajustés dès que le serveur répond
async function lireStock(){
  try{const lire=async u=>{const r=await fetch(u);if(!r.ok)throw 0;return r.json()},
      [stock,ajouts,retires]=await Promise.all(['/api/stock','/api/articles','/api/retires'].map(lire));
    EN_STOCK=stock;
    // Articles et catégories ajoutés depuis la gestion ; les articles retirés disparaissent
    ajouts.forEach(p=>{const i=CREATIONS.findIndex(x=>x.id===p.id);i<0?CREATIONS.push(p):CREATIONS[i]=p});
    for(let i=CREATIONS.length-1;i>=0;i--)if(retires.includes(CREATIONS[i].id))CREATIONS.splice(i,1);
  }catch(e){return}
  CREATIONS.forEach(p=>{if(!onglets.includes(p.famille)){onglets.push(p.famille);onglet(p.famille,onglets.length-1)}});
  onglets.forEach((f,i)=>tabs.children[i].hidden=!CREATIONS.some(p=>p.famille===f));
  if(tabs.children[courant].hidden)courant=Math.max(0,[...tabs.children].findIndex(b=>!b.hidden));
  Object.keys({...garde,...qte}).forEach(k=>borne(k,Math.max(qte[k]||0,garde[k]||0)));garde={};
  montrer(courant);panier();
}
lireStock();

// Cercle fleuri à composer : base selon la taille + tricotin (2 € la lettre, 6 € minimum)
const cercle=$('#cercle');
function compose(){
  const f=cercle.elements,amb=cercle.querySelector('[name=ambiance]:checked'),taille=cercle.querySelector('[name=taille]:checked');
  const mot=f.mot.value.trim(),lettres=[...mot.replace(/[^\p{L}\p{N}]/gu,'')].length;
  const base=+taille.dataset.prix,tricot=lettres?Math.max(6,2*lettres):0;
  $('#cercle-apercu').src=amb.dataset.img;
  $('#cercle-prix').textContent='Prix estimé : '+euros(base+tricot);
  const detail=tricot?'Cercle '+euros(base)+' + tricotin « '+mot+' » '+euros(tricot)+'. Confirmé par devis.':'Confirmé par devis.';
  $('#cercle-detail').textContent=detail;
  return 'Bonjour, je souhaite un cercle fleuri personnalisé :\n- Ambiance : '+amb.value+'\n- Taille : '+taille.value+(mot?'\n- Mot en tricotin : '+mot:'')+'\nPrix estimé : '+euros(base+tricot)+'\n\n';
}
cercle.addEventListener('input',compose);
cercle.addEventListener('submit',e=>{e.preventDefault();const m=$('#message');m.value=compose();$('#contact').scrollIntoView();m.focus({preventScroll:true})});
compose();

// Formulaire
const form=$('#form'),etat=$('#etat');
form.addEventListener('submit',e=>{
  e.preventDefault();let faux=null;
  for(const c of [form.nom,form.email,form.message]){const ko=!c.checkValidity();c.setAttribute('aria-invalid',ko);if(ko&&!faux)faux=c}
  if(faux){etat.textContent=faux===form.email&&faux.value?'Vérifiez votre adresse email, elle semble incomplète.':'Il manque une information : complétez le champ encadré en rouge.';faux.focus();return}
  if(!REGLAGES.email){etat.textContent='Votre message n\'a pas été envoyé : le formulaire ouvrira très bientôt. Gardez une copie de votre texte.';return}
  location.href='mailto:'+REGLAGES.email+'?subject='+encodeURIComponent('Demande de '+form.nom.value)+'&body='+encodeURIComponent(form.message.value+'\n\n'+form.nom.value+'\n'+form.email.value);
  etat.textContent='Votre logiciel de messagerie s\'ouvre avec le message prêt à envoyer.'});

// Assistant de discussion (n8n)
const CHAT_URL='https://n8n-nrog.srv1999096.hstgr.cloud/webhook/d01a1ea6-f143-4bda-9cb3-f4aacb5231c4/chat';
let sid=String(Date.now())+Math.random();
try{sid=localStorage.getItem('agde_sid')||sid;localStorage.setItem('agde_sid',sid)}catch(e){}
const panel=el('div','chat');panel.setAttribute('role','dialog');panel.setAttribute('aria-label','Discussion avec l\'atelier');
panel.innerHTML='<div class="chat-head"><b>Parlons de votre projet</b><button class="chat-x" type="button" aria-label="Fermer">&times;</button></div><div class="chat-log" aria-live="polite"></div><form class="chat-form"><input name="m" aria-label="Votre message" placeholder="Votre message" autocomplete="off" maxlength="600" required><button type="submit">Envoyer</button></form><p class="chat-note">Assistant automatisé (IA). Vos messages servent à répondre à votre demande. <a href="confidentialite.html" target="_blank">Confidentialité</a></p>';
document.body.append(panel);
const log=panel.querySelector('.chat-log'),cf=panel.querySelector('form'),envoi=cf.querySelector('button');let origine=null;
const dire=(t,c)=>{const d=el('div','msg '+c,t);log.append(d);log.scrollTop=log.scrollHeight;return d};
const fermer=()=>{if(!panel.classList.contains('open'))return;panel.classList.remove('open');origine&&origine.focus()};
document.querySelectorAll('[data-chat]').forEach(b=>b.addEventListener('click',()=>{
  if(panel.classList.contains('open'))return fermer();
  origine=b;panel.classList.add('open');if(!log.children.length)dire('Bonjour ! Parlez-moi de votre projet : une composition florale, des lingettes ou une création sur mesure ?','bot');cf.m.focus()}));
panel.querySelector('.chat-x').addEventListener('click',fermer);
addEventListener('keydown',e=>{if(e.key==='Escape'){fermer();basculer(false)}});
cf.addEventListener('submit',async e=>{
  e.preventDefault();const t=cf.m.value.trim();if(!t)return;dire(t,'me');cf.m.value='';envoi.disabled=true;const w=dire('…','bot');
  try{const r=await fetch(CHAT_URL,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'sendMessage',sessionId:sid,chatInput:t})});
    if(!r.ok)throw 0;const d=await r.json();if(!d.output)throw 0;w.textContent=d.output}
  catch(err){w.textContent='L\'assistant n\'est pas disponible pour le moment. Votre message n\'a pas été transmis.'}
  envoi.disabled=false;log.scrollTop=log.scrollHeight;cf.m.focus()});
