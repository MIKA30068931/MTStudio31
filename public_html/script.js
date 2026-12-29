// ============ À COMPLÉTER ============
// Tant qu'une valeur est vide, le bouton ou le lien correspondant reste masqué.
const REGLAGES={
  whatsapp:'',   // format international sans + ni espaces, ex : 33612345678
  email:'',      // adresse qui reçoit les demandes du formulaire
  instagram:'',  // adresse complète du compte
  facebook:''
};
// Créations proposées. "prix" accepte par ex. '20 €' ; "famille" doit figurer dans FAMILLES.
const FAMILLES=['Fleurs séchées','Lingettes lavables'];
const CREATIONS=[
  {id:'blanc-rouge',famille:'Fleurs séchées',nom:'Cercle blanc et rouge',desc:'Fougères blanches, lagurus, pommes de pin et ruban de dentelle.',prix:'Sur devis',img:'images/cercle-blanc-rouge.webp'},
  {id:'kraft',famille:'Fleurs séchées',nom:'Cercle kraft',desc:'Tubes en papier kraft, lagurus crème et rouges, touches de jaune.',prix:'Sur devis',img:'images/cercle-kraft.webp'},
  {id:'noir',famille:'Fleurs séchées',nom:'Cercle noir',desc:'Tubes noirs, fleurs corail, fuchsia et mauves.',prix:'Sur devis',img:'images/cercle-noir.webp'},
  {id:'arc-en-ciel',famille:'Lingettes lavables',nom:'Lingette arc-en-ciel',desc:'Une face en tissu imprimé, une face blanche toute douce.',prix:'Sur devis',img:'images/lingette-arc-en-ciel.webp'}
];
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
const qte={},tabs=$('#tabs'),onglets=['Tout voir',...FAMILLES];
const choisies=()=>CREATIONS.filter(p=>qte[p.id]>0);
onglets.forEach((f,i)=>{
  const b=el('button','tab',f);b.type='button';b.id='tab'+i;b.setAttribute('role','tab');b.setAttribute('aria-controls','shop');
  b.addEventListener('click',()=>montrer(i));tabs.append(b)});
tabs.addEventListener('keydown',e=>{const d={ArrowRight:1,ArrowLeft:-1}[e.key];if(!d)return;
  const i=(+document.activeElement.id.slice(3)+d+onglets.length)%onglets.length;montrer(i);tabs.children[i].focus()});
function montrer(i){
  [...tabs.children].forEach((b,j)=>{b.setAttribute('aria-selected',i===j);b.tabIndex=i===j?0:-1});
  $('#shop').setAttribute('aria-labelledby','tab'+i);
  $('#shop').replaceChildren(...CREATIONS.filter(p=>!i||p.famille===onglets[i]).map(carte))}
function carte(p){
  const a=el('li','prod'),im=el('img');im.src=p.img;im.alt=p.nom;im.width=1152;im.height=1536;im.loading='lazy';
  const bas=el('div','bas'),q=el('div','qty'),m=el('button','','−'),n=el('output'),k=el('button','','+');
  m.type=k.type='button';m.setAttribute('aria-label','Retirer : '+p.nom);k.setAttribute('aria-label','Ajouter : '+p.nom);
  const maj=()=>{const v=qte[p.id]||0;n.textContent=v;m.disabled=!v;a.classList.toggle('choisi',v>0)};
  const bouge=d=>{qte[p.id]=Math.min(99,Math.max(0,(qte[p.id]||0)+d));maj();panier()};
  m.addEventListener('click',()=>bouge(-1));k.addEventListener('click',()=>bouge(1));maj();
  q.append(m,n,k);bas.append(el('span','prix',p.prix),q);a.append(im,el('h3','',p.nom),el('p','',p.desc),bas);return a}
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
