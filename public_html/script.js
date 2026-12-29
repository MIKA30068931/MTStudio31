// ============ À COMPLÉTER ============
// Tant qu'une valeur est vide, le bouton ou le lien correspondant reste masqué.
const REGLAGES={
  whatsapp:'',   // format international sans + ni espaces, ex : 33612345678
  email:'',      // adresse qui reçoit les demandes du formulaire
  instagram:'',  // adresse complète du compte
  facebook:''
};
// Créations proposées. Noms et descriptions d'exemple, à remplacer.
// Pour une vraie photo : la déposer dans images/ et changer "img". "prix" accepte par ex. 'À partir de 25 €'.
const CATALOGUE={
 'Décoration florale':{texte:'Bouquets, couronnes et compositions en tissu et matières durables. Des fleurs toute l\'année, sans arrosage.',pieces:[
  {id:'f1',nom:'Bouquet de fleurs en tissu',desc:'Une composition aux couleurs de votre choix.',prix:'Sur devis',img:'images/f1.webp'},
  {id:'f2',nom:'Couronne florale',desc:'Pour la porte, la table ou une occasion spéciale.',prix:'Sur devis',img:'images/f2.webp'},
  {id:'f3',nom:'Fleur à la tige',desc:'Seule dans un soliflore, ou à offrir.',prix:'Sur devis',img:'images/f3.webp'}]},
 'Lingettes lavables':{texte:'Démaquillantes, pour bébé ou pour la cuisine : elles se lavent et se réutilisent.',pieces:[
  {id:'l1',nom:'Lingettes démaquillantes',desc:'En lot, lavables en machine.',prix:'Sur devis',img:'images/l1.webp'},
  {id:'l2',nom:'Lingettes bébé',desc:'Toutes douces, pour les peaux délicates.',prix:'Sur devis',img:'images/l2.webp'},
  {id:'l3',nom:'Essuie-tout lavable',desc:'Pour remplacer le papier à la cuisine.',prix:'Sur devis',img:'images/l3.webp'}]},
 'Accessoires':{texte:'Pochettes, chouchous, tote bags, coussins, tours de lit… de petits objets utiles et jolis.',pieces:[
  {id:'a1',nom:'Pochette zippée',desc:'À choisir parmi mes tissus.',prix:'Sur devis',img:'images/a1.webp'},
  {id:'a2',nom:'Chouchou',desc:'Tissus fleuris ou unis, à l\'unité ou en lot.',prix:'Sur devis',img:'images/a2.webp'},
  {id:'a3',nom:'Tote bag',desc:'Un sac cousu main, à fleurir selon vos goûts.',prix:'Sur devis',img:'images/a3.webp'}]}
};
// =====================================

const $=s=>document.querySelector(s);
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
const familles=Object.keys(CATALOGUE),qte={},tabs=$('#tabs');
const pieces=familles.flatMap(f=>CATALOGUE[f].pieces);
const choisies=()=>pieces.filter(p=>qte[p.id]>0);
familles.forEach((f,i)=>{
  const b=el('button','tab',f);b.type='button';b.id='tab'+i;b.setAttribute('role','tab');b.setAttribute('aria-controls','shop');
  b.addEventListener('click',()=>montrer(i));tabs.append(b)});
tabs.addEventListener('keydown',e=>{const d={ArrowRight:1,ArrowLeft:-1}[e.key];if(!d)return;
  const i=(+document.activeElement.id.slice(3)+d+familles.length)%familles.length;montrer(i);tabs.children[i].focus()});
function montrer(i){
  [...tabs.children].forEach((b,j)=>{b.setAttribute('aria-selected',i===j);b.tabIndex=i===j?0:-1});
  $('#shop').setAttribute('aria-labelledby','tab'+i);
  $('#famille').textContent=CATALOGUE[familles[i]].texte;
  $('#grille').replaceChildren(...CATALOGUE[familles[i]].pieces.map(carte))}
function carte(p){
  const a=el('article','prod'),ph=el('div','photo'),im=el('img');im.src=p.img;im.alt='';im.width=im.height=760;ph.append(im);
  const bas=el('div','bas'),q=el('div','qty'),m=el('button','','−'),n=el('output'),k=el('button','','+');
  m.type=k.type='button';m.setAttribute('aria-label','Retirer : '+p.nom);k.setAttribute('aria-label','Ajouter : '+p.nom);
  const maj=()=>{const v=qte[p.id]||0;n.textContent=v;m.disabled=!v;a.classList.toggle('choisi',v>0)};
  const bouge=d=>{qte[p.id]=Math.min(99,Math.max(0,(qte[p.id]||0)+d));maj();panier()};
  m.addEventListener('click',()=>bouge(-1));k.addEventListener('click',()=>bouge(1));maj();
  q.append(m,n,k);bas.append(el('span','prix',p.prix),q);a.append(ph,el('h3','',p.nom),el('p','',p.desc),bas);return a}
const demande=()=>'Bonjour, je souhaite un devis pour :\n'+choisies().map(p=>'- '+qte[p.id]+' × '+p.nom).join('\n')+'\n\n';
function panier(){
  const c=choisies(),t=c.reduce((s,p)=>s+qte[p.id],0),s=t>1?'s':'';
  $('#cart').hidden=!t;document.body.classList.toggle('a-panier',t>0);if(!t)return;
  $('#cart-count').textContent=t+' pièce'+s+' choisie'+s;
  $('#cart-list').textContent=c.map(p=>qte[p.id]+' × '+p.nom).join(', ');
  const w=$('#cart-wa');w.hidden=!REGLAGES.whatsapp;if(REGLAGES.whatsapp)w.href=lienWa(demande())}
$('#cart-quote').addEventListener('click',()=>{const m=$('#message');m.value=demande();$('#contact').scrollIntoView();m.focus({preventScroll:true})});
montrer(0);

// Formulaire
const form=$('#form'),etat=$('#etat');
form.addEventListener('submit',e=>{
  e.preventDefault();let faux=null;
  for(const c of [form.nom,form.email,form.message]){const ko=!c.checkValidity();c.setAttribute('aria-invalid',ko);if(ko&&!faux)faux=c}
  if(faux){etat.textContent=faux===form.email&&faux.value?'Vérifiez votre adresse email, elle semble incomplète.':'Il manque une information : complétez le champ encadré en rouge.';faux.focus();return}
  if(!REGLAGES.email){etat.textContent='Votre message n\'a pas été envoyé : le formulaire ouvrira très bientôt. Gardez une copie de votre texte.';return}
  location.href='mailto:'+REGLAGES.email+'?subject='+encodeURIComponent('Demande de '+form.nom.value)+'&body='+encodeURIComponent(form.message.value+'\n\n'+form.nom.value+'\n'+form.email.value);
  etat.textContent='Votre logiciel de messagerie s\'ouvre avec le message prêt à envoyer.'});

// Fil qui se coud au défilement
const fil=$('.fil');
if(!matchMedia('(prefers-reduced-motion:reduce)').matches){
  let prevu=false,fait=0;
  const coudre=()=>{prevu=false;const r=fil.getBoundingClientRect(),p=fait=Math.min(1,Math.max(fait,(innerHeight*.95-r.top)/(innerHeight*.5)));
    fil.style.setProperty('--p',p);fil.style.setProperty('--a',p>.97?1:0)};
  addEventListener('scroll',()=>{if(!prevu){prevu=true;requestAnimationFrame(coudre)}},{passive:true});addEventListener('resize',coudre);coudre()}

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
  origine=b;panel.classList.add('open');if(!log.children.length)dire('Bonjour ! Parlez-moi de votre projet : fleurs en tissu, lingettes, accessoire ou création sur mesure ?','bot');cf.m.focus()}));
panel.querySelector('.chat-x').addEventListener('click',fermer);
addEventListener('keydown',e=>{if(e.key==='Escape'){fermer();basculer(false)}});
cf.addEventListener('submit',async e=>{
  e.preventDefault();const t=cf.m.value.trim();if(!t)return;dire(t,'me');cf.m.value='';envoi.disabled=true;const w=dire('…','bot');
  try{const r=await fetch(CHAT_URL,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'sendMessage',sessionId:sid,chatInput:t})});
    if(!r.ok)throw 0;const d=await r.json();if(!d.output)throw 0;w.textContent=d.output}
  catch(err){w.textContent='L\'assistant n\'est pas disponible pour le moment. Votre message n\'a pas été transmis.'}
  envoi.disabled=false;log.scrollTop=log.scrollHeight;cf.m.focus()});
