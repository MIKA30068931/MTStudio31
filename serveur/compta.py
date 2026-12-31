"""Commandes et comptabilité d'Au Grès des Envies (bibliothèque standard uniquement).
Les données sont dans DATA/compta.db, hors du dépôt. Aucune donnée client ne doit être ajoutée au dépôt."""
import base64, csv, hashlib, hmac, html, io, json, os, re, secrets, sqlite3, time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

DATA = os.environ.get('DATA', '/data')
SITE = os.environ.get('SITE', os.path.join(os.path.dirname(__file__), '..', 'public_html'))
UTILISATEUR = 'beatrice'
REMISE_A_ZERO = '2026-12-31'  # changer cette date remet le mot de passe à zéro, une seule fois, au démarrage
PARIS = ZoneInfo('Europe/Paris')
MODES = ['Virement', 'Carte bancaire', 'Espèces', 'Chèque', 'PayPal', 'Autre']
STATUTS = {'nouvelle': 'Nouvelle', 'confirmee': 'Confirmée', 'payee': 'Payée', 'annulee': 'Annulée'}
SUIVI = {'preparation': 'En préparation', 'a_envoyer': 'À envoyer', 'envoye': 'Envoyé', 'recu': 'Reçu'}
MOIS = ['Janvier', 'Février', 'Mars', 'Avril', 'Mai', 'Juin', 'Juillet', 'Août', 'Septembre', 'Octobre', 'Novembre', 'Décembre']

maintenant = lambda: datetime.now(PARIS)
e = lambda x: html.escape(str(x if x is not None else ''), quote=True)
euros = lambda c: f'{c / 100:,.2f}'.replace(',', ' ').replace('.', ',') + ' €'


def centimes(texte):
    v = float(str(texte).replace(' ', '').replace(',', '.'))
    if not 0 <= v <= 100000:
        raise ValueError('montant')
    return round(v * 100)


def catalogue():
    """Les prix font foi côté serveur : ils sont lus dans le catalogue du site, jamais dans la demande."""
    with open(os.path.join(SITE, 'script.js'), encoding='utf-8') as f:
        js = f.read()
    pieces = {i: (n.replace("\\'", "'"), None if p == 'null' else round(float(p) * 100))
              for i, n, p in re.findall(r"\{id:'([^']+)',famille:'[^']*'.*?nom:'((?:[^'\\]|\\.)*)'.*?prix:(null|[\d.]+)", js, re.S)}
    pieces.update({a['id']: (a['nom'], a['prix']) for a in articles_ajoutes()})
    bloc = js[js.index('const PORT='):js.index('const poids=')]
    ports = {}
    for nom, tranches in re.findall(r"'([^']+)':\{tranches:\[(.*?)\]\]", bloc):
        ports[nom] = {round(float(x) * 100) for x in re.findall(r',([\d.]+)', tranches + ']')}
    return pieces, ports


def articles_ajoutes():
    """Les articles créés par la créatrice dans la gestion, en vente ou retirés."""
    with base() as b:
        return b.execute('SELECT * FROM articles ORDER BY rowid').fetchall()


def retires():
    """Les articles retirés de la boutique, qu'on peut remettre en vente."""
    with base() as b:
        return {l[0] for l in b.execute('SELECT piece FROM retires')}


def familles():
    with open(os.path.join(SITE, 'script.js'), encoding='utf-8') as f:
        liste = re.search(r'const FAMILLES=\[(.*?)\]', f.read(), re.S).group(1)
    with base() as b:
        ajoutees = [l[0] for l in b.execute('SELECT nom FROM categories ORDER BY rowid')]
    return re.findall(r"'([^']+)'", liste) + ajoutees


def ajouter_categorie(nom):
    nom = ' '.join(nom.split())
    if not 0 < len(nom) <= 40 or any(c in nom for c in '|<>"\''):
        raise ValueError('catégorie')
    if nom.casefold() not in {x.casefold() for x in familles()}:
        with base() as b:
            b.execute('INSERT INTO categories VALUES(?)', (nom,))


def familles_des_pieces():
    with open(os.path.join(SITE, 'script.js'), encoding='utf-8') as f:
        d = dict(re.findall(r"\{id:'([^']+)',famille:'([^']*)'", f.read()))
    d.update({a['id']: a['famille'] for a in articles_ajoutes()})
    return d


def modifier_article(f):
    ident, action = f['id'], f['action']
    if ident not in catalogue()[0]:
        raise ValueError('article')
    with base() as b:
        if action == 'retirer':
            b.execute('INSERT OR IGNORE INTO retires VALUES(?,?)', (ident, maintenant().isoformat(timespec='minutes')))
        elif action == 'remettre':
            quantite = f.get('quantite', '')
            if quantite:
                if not 0 <= int(quantite) <= 999:
                    raise ValueError('quantité')
                vendus = b.execute("SELECT COALESCE(SUM(n),0) FROM lignes JOIN ventes ON ventes.id=vente_id WHERE piece=? AND statut!='annulee'", (ident,)).fetchone()[0]
                b.execute('INSERT OR REPLACE INTO stock VALUES(?,?)', (ident, int(quantite) + vendus))
            b.execute('DELETE FROM retires WHERE piece=?', (ident,))
        else:
            prix = centimes(f['prix'])
            if not prix:
                raise ValueError('prix')
            b.execute('UPDATE articles SET prix=? WHERE id=?', (prix, ident))


def section_creations():
    pieces, rayons, hors, ajoutes = catalogue()[0], familles_des_pieces(), retires(), {a['id']: a for a in articles_ajoutes()}
    with base() as b:
        stock = etat_stock(b)

    def ligne(i):
        photo = f'<img src="/api/photo/{e(ajoutes[i]["photo"])}.jpg" alt="" style="width:44px;vertical-align:middle"> ' if i in ajoutes else ''
        if i in hors:
            champs = (f'<label>Quantité disponible<input type="number" name="quantite" min="0" max="999" value="{max(1, stock[i][0]) if i in stock else ""}" placeholder="illimité" style="width:7em"></label>'
                      '<button name="action" value="remettre">Remettre en vente</button>')
        else:
            prix = f'<input name="prix" inputmode="decimal" size="5" aria-label="Prix" value="{ajoutes[i]["prix"] / 100:.2f}"> € <button name="action" value="prix">Changer le prix</button> ' if i in ajoutes else ''
            champs = prix + '<button name="action" value="retirer">Retirer de la boutique</button>'
        return (f'<form method="post" action="/gestion/article-modifier" style="border-bottom:1px solid #e4d9c9;padding:6px 0"><input type="hidden" name="id" value="{e(i)}">'
                f'{photo}<b>{e(pieces[i][0])}</b> <span class="s">{e(rayons.get(i, ""))}</span> {champs}</form>')

    en_vente = ''.join(f'<details><summary>{e(f)} ({len(ids)})</summary>{"".join(map(ligne, ids))}</details>'
                       for f in familles() for ids in [[i for i in pieces if rayons.get(i) == f and i not in hors]] if ids)
    archive = ''.join(ligne(i) for i in pieces if i in hors) or '<p class="s">Aucun article retiré.</p>'
    return f'''<section><h2>Mes créations en boutique</h2>{en_vente}</section>
<section><h2>Articles retirés ({len(hors & set(pieces))})</h2><p class="s">Ils sont gardés ici avec leur photo et leur prix. Vous pouvez les remettre en vente à tout moment.</p>{archive}</section>'''


def dossier_photos():
    d = os.path.join(DATA, 'photos')
    os.makedirs(d, exist_ok=True)
    return d


def recevoir_photo(envoi, rang, fin, morceau):
    """La photo arrive en petits morceaux : le serveur web refuse les envois de plus de 32 ko."""
    if not re.fullmatch(r'[0-9a-f]{32}', envoi):
        raise ValueError('photo')
    partiel = os.path.join(dossier_photos(), envoi + '.part')
    deja = os.path.getsize(partiel) if rang and os.path.exists(partiel) else 0
    if rang != deja or deja + len(morceau) > 900_000 or (not rang and not morceau.startswith(b'\xff\xd8\xff')):
        raise ValueError('photo')
    with open(partiel, 'ab' if rang else 'wb') as f:
        f.write(morceau)
    if fin:
        os.replace(partiel, partiel[:-5] + '.jpg')


def ajouter_article(f):
    famille, _, groupe = f.get('famille', '').partition('|')
    nom, desc = texte(f, 'nom', 80), texte(f, 'desc', 200)
    prix, quantite, photo = centimes(f.get('prix', '')), int(f.get('quantite', '')), f.get('photo', '')
    if famille not in familles() or groupe not in ('', 'Grands cercles', 'Petits cercles') or not nom or not prix or not 0 <= quantite <= 999:
        raise ValueError('article')
    if not re.fullmatch(r'[0-9a-f]{32}', photo) or not os.path.exists(os.path.join(dossier_photos(), photo + '.jpg')):
        raise ValueError('photo')
    ident = 'a-' + secrets.token_hex(5)
    with base() as b:
        b.execute('INSERT INTO articles(id,famille,groupe,nom,descr,prix,photo,cree,actif) VALUES(?,?,?,?,?,?,?,?,1)',
                  (ident, famille, groupe, nom, desc, prix, photo, maintenant().isoformat(timespec='minutes')))
        b.execute('INSERT INTO stock VALUES(?,?)', (ident, quantite))


def section_articles():
    choix = ''.join(f'<option value="{e(v)}">{e(n)}</option>' for f in familles() for v, n in
                    ([(f + '|Grands cercles', f + ' – grand cercle'), (f + '|Petits cercles', f + ' – petit cercle')] if f == 'Fleurs séchées' else [(f, f)]))
    return f'''<section><h2>Ajouter un article dans la boutique</h2><form id="art" method="post" action="/gestion/article">
<label>Photo<input type="file" id="fichier" accept="image/*" required></label><input type="hidden" name="photo">
<label>Nom<input name="nom" required maxlength="80"></label><label>Catégorie<select name="famille">{choix}</select></label>
<label>Description<input name="desc" maxlength="200" size="34"></label><label>Prix de vente (€)<input name="prix" required inputmode="decimal" size="6"></label>
<label>Quantité en stock<input type="number" name="quantite" required min="0" max="999" value="1"></label><label>&nbsp;<button>Ajouter à la boutique</button></label>
<p class="s" id="etat" role="status"></p></form>
<form method="post" action="/gestion/categorie"><label>Nouvelle catégorie<input name="nom" required maxlength="40"></label><label>&nbsp;<button>Créer la catégorie</button></label></form>
<p class="s">Une nouvelle catégorie apparaît sur le site dès qu’elle contient un article.</p></section><script>{ENVOI_PHOTO}</script>'''


# La photo est réduite dans le navigateur (carré, fond crème, sans rien couper), puis envoyée en morceaux
ENVOI_PHOTO = '''document.getElementById('art').addEventListener('submit',async e=>{
e.preventDefault();const f=e.target,etat=document.getElementById('etat'),b=f.querySelector('button');b.disabled=true;etat.textContent='Envoi de la photo…';
try{const img=await createImageBitmap(document.getElementById('fichier').files[0]),c=document.createElement('canvas'),t=Math.min(1100,Math.max(img.width,img.height)),k=t/Math.max(img.width,img.height);
c.width=c.height=t;const x=c.getContext('2d');x.fillStyle='#f5f0e8';x.fillRect(0,0,t,t);x.drawImage(img,(t-img.width*k)/2,(t-img.height*k)/2,img.width*k,img.height*k);
const photo=await new Promise(ok=>c.toBlob(ok,'image/jpeg',.82)),id=Array.from(crypto.getRandomValues(new Uint8Array(16)),n=>n.toString(16).padStart(2,'0')).join('');
for(let i=0;i<photo.size;i+=18000){const r=await fetch('/gestion/photo',{method:'POST',headers:{'Content-Type':'application/octet-stream','X-Envoi':id,'X-Rang':i,'X-Fin':i+18000>=photo.size?'1':''},body:photo.slice(i,i+18000)});if(!r.ok)throw 0}
f.photo.value=id;f.submit()}catch(x){etat.textContent='La photo n’a pas pu être envoyée. Essayez avec une image JPG ou PNG.';b.disabled=false}})'''


def stock_initial():
    """Quantités de départ, lues dans les règles du site. Les pièces absentes ne sont pas limitées."""
    with open(os.path.join(SITE, 'script.js'), encoding='utf-8') as f:
        js = f.read()
    familles = {k: int(v) for k, v in re.findall(r"'([^']+)':(\d+)", re.search(r'const STOCK_FAMILLE=\{(.*?)\}', js).group(1))}
    lot = int(re.search(r'const STOCK_LOT=(\d+)', js).group(1))
    depart = {}
    for i, f in re.findall(r"\{id:'([^']+)',famille:'([^']*)'", js):
        q = lot if i.startswith('lot-') else familles.get(f)
        if q is not None:
            depart[i] = q
    return depart


def etat_stock(b):
    """Pour chaque pièce limitée : (restant, déjà vendu ou réservé). Une commande annulée libère ses pièces."""
    totaux = stock_initial()
    totaux.update(b.execute('SELECT piece,total FROM stock'))
    vendus = dict(b.execute("SELECT piece,SUM(n) FROM lignes JOIN ventes ON ventes.id=vente_id WHERE statut!='annulee' GROUP BY piece"))
    return {i: (max(0, t - vendus.get(i, 0)), vendus.get(i, 0)) for i, t in totaux.items()}


class Rupture(ValueError):
    pass


def base():
    b = sqlite3.connect(os.path.join(DATA, 'compta.db'), timeout=10)
    b.row_factory = sqlite3.Row
    return b


def initialiser():
    os.makedirs(DATA, exist_ok=True)
    with base() as b:
        b.executescript('''
        CREATE TABLE IF NOT EXISTS ventes(
          id INTEGER PRIMARY KEY AUTOINCREMENT, cree TEXT NOT NULL, source TEXT NOT NULL,
          client TEXT NOT NULL, email TEXT, telephone TEXT, adresse TEXT, transport TEXT,
          detail TEXT NOT NULL, articles INTEGER NOT NULL, port INTEGER NOT NULL, sur_devis INTEGER NOT NULL DEFAULT 0,
          statut TEXT NOT NULL, paye_le TEXT, mode TEXT);
        CREATE TABLE IF NOT EXISTS reglages(cle TEXT PRIMARY KEY, valeur TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS lignes(vente_id INTEGER NOT NULL, piece TEXT NOT NULL, n INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS stock(piece TEXT PRIMARY KEY, total INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS articles(id TEXT PRIMARY KEY, famille TEXT NOT NULL, groupe TEXT NOT NULL, nom TEXT NOT NULL,
          descr TEXT NOT NULL, prix INTEGER NOT NULL, photo TEXT NOT NULL, cree TEXT NOT NULL, actif INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS categories(nom TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS retires(piece TEXT PRIMARY KEY, le TEXT NOT NULL);
        INSERT OR IGNORE INTO retires SELECT id,cree FROM articles WHERE actif=0;
        UPDATE articles SET actif=1;''')
    with base() as b:
        deja = {c[1] for c in b.execute('PRAGMA table_info(ventes)')}
        if 'suivi' not in deja:
            b.execute("ALTER TABLE ventes ADD COLUMN suivi TEXT NOT NULL DEFAULT 'preparation'")
            b.execute("ALTER TABLE ventes ADD COLUMN colis TEXT NOT NULL DEFAULT ''")
            b.execute("UPDATE ventes SET suivi='recu' WHERE source='manuel'")
    os.chmod(os.path.join(DATA, 'compta.db'), 0o600)
    # Commandes jamais payées : supprimées au bout de 3 ans (voir la politique de confidentialité)
    with base() as b:
        b.execute("DELETE FROM ventes WHERE statut!='payee' AND cree<?", (str(maintenant().year - 3) + maintenant().isoformat()[4:10],))


# ---------- mot de passe ----------
def empreinte(mdp, sel):
    return hashlib.pbkdf2_hmac('sha256', mdp.encode(), bytes.fromhex(sel), 200_000).hex()


def enregistrer_mdp(mdp):
    sel = secrets.token_hex(16)
    with base() as b:
        b.execute("INSERT OR REPLACE INTO reglages VALUES('mdp',?)", (sel + ':' + empreinte(mdp, sel),))


def mot_de_passe_initial():
    """Créé au premier démarrage et affiché dans le journal du serveur tant qu'il n'a pas été changé."""
    fichier = os.path.join(DATA, 'mot-de-passe-initial.txt')
    with base() as b:
        existe = b.execute("SELECT 1 FROM reglages WHERE cle='mdp'").fetchone()
    if not existe:
        mdp = secrets.token_urlsafe(12)
        with open(os.open(fichier, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w') as f:
            f.write(mdp)
        enregistrer_mdp(mdp)
    if os.path.exists(fichier):
        with open(fichier) as f:
            print(f'GESTION - identifiant : {UTILISATEUR} - mot de passe provisoire : {f.read()}', flush=True)


def mdp_correct(mdp):
    with base() as b:
        sel, attendu = b.execute("SELECT valeur FROM reglages WHERE cle='mdp'").fetchone()[0].split(':')
    return hmac.compare_digest(empreinte(mdp, sel), attendu)


def remise_a_zero():
    with base() as b:
        fait = b.execute("SELECT valeur FROM reglages WHERE cle='remise'").fetchone()
        if not fait or fait[0] != REMISE_A_ZERO:
            b.execute("DELETE FROM reglages WHERE cle='mdp'")
            b.execute("INSERT OR REPLACE INTO reglages VALUES('remise',?)", (REMISE_A_ZERO,))


# ---------- limites anti-abus ----------
compteurs = {}


def trop(cle, maxi, duree):
    t = time.time()
    liste = compteurs[cle] = [x for x in compteurs.get(cle, []) if t - x < duree]
    return len(liste) >= maxi


def noter(cle):
    compteurs.setdefault(cle, []).append(time.time())


# ---------- commande du site ----------
def texte(d, cle, maxi):
    return re.sub(r'[\x00-\x08\x0b-\x1f]', '', str(d.get(cle) or '')).strip()[:maxi]


def commander(d):
    pieces, ports = catalogue()
    client, email, tel = texte(d, 'nom', 80), texte(d, 'email', 120), texte(d, 'telephone', 30)
    adresse, transport = texte(d, 'adresse', 300), texte(d, 'transport', 60)
    rue, cp, ville = texte(d, 'rue', 150), texte(d, 'cp', 5), texte(d, 'ville', 80)
    relais = 'relais' in transport or 'retrait' in transport
    if not client or (relais and not adresse):
        raise ValueError('Indiquez votre nom et votre point retrait.')
    if not rue or not ville or not re.fullmatch(r'\d{5}', cp):
        raise ValueError('Indiquez votre adresse postale complète : rue, code postal et ville.')
    postale = f'{rue}, {cp} {ville}'
    adresse = f'{adresse} · Adresse du client : {postale}' if relais else postale
    if not (re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email) or len(re.sub(r'\D', '', tel)) >= 9):
        raise ValueError('Indiquez un email ou un numéro de téléphone valide.')
    lignes = d.get('lignes')
    if transport not in ports or not isinstance(lignes, list) or not 0 < len(lignes) <= 60:
        raise ValueError('Commande incomplète : rechargez la page et recommencez.')
    detail, total, devis, voulu, hors = [], 0, 0, {}, retires()
    for l in lignes:
        ident, _, option = str(l.get('cle', ''))[:80].partition('|')
        n = l.get('n')
        if ident not in pieces or not isinstance(n, int) or not 0 < n <= 99:
            raise ValueError('Une pièce du panier n’existe plus : rechargez la page.')
        if ident in hors:
            raise ValueError('Une pièce du panier n’est plus en vente : rechargez la page.')
        nom, prix = pieces[ident]
        voulu[ident] = voulu.get(ident, 0) + n
        detail.append(f'{n} × {nom}' + (f' « {option} »' if option else '') + (' (prix à confirmer)' if prix is None else ''))
        total += n * (prix or 0)
        devis |= prix is None
    port = d.get('port')
    port = round(port * 100) if isinstance(port, (int, float)) and 0 <= port < 100 else 0
    if port not in ports[transport]:
        port, devis = 0, 1
    with base() as b:
        b.execute('BEGIN IMMEDIATE')  # vérification et réservation d'un seul bloc : pas de double vente
        stock = etat_stock(b)
        for i, n in voulu.items():
            if i in stock and n > stock[i][0]:
                raise Rupture(f'« {pieces[i][0]} » : ' + ('quantité demandée non disponible.' if stock[i][0] else 'rupture de stock.'))
        numero = b.execute('INSERT INTO ventes(cree,source,client,email,telephone,adresse,transport,detail,articles,port,sur_devis,statut)'
                         " VALUES(?,'site',?,?,?,?,?,?,?,?,?,'nouvelle')",
                         (maintenant().isoformat(timespec='minutes'), client, email, tel, adresse, transport,
                          '\n'.join(detail), total, port, devis)).lastrowid
        b.executemany('INSERT INTO lignes VALUES(?,?,?)', [(numero, i, n) for i, n in voulu.items()])
        return numero


# ---------- espace de gestion ----------
STYLE = '''body{font:16px/1.5 system-ui,sans-serif;background:#f5f0e8;color:#3a332c;margin:0;padding:16px}main{max-width:900px;margin:auto}
h1,h2{font-family:Georgia,serif;font-weight:500}section,article{background:#fff;padding:16px;margin:0 0 16px;border:1px solid #e4d9c9}
table{width:100%;border-collapse:collapse}td,th{padding:6px 4px;border-bottom:1px solid #e4d9c9;text-align:right;white-space:nowrap}td:first-child,th:first-child{text-align:left}
input,select,textarea{font:inherit;padding:8px;border:1px solid #b9ab97;box-sizing:border-box;max-width:100%}label{display:inline-block;margin:0 8px 8px 0;vertical-align:top}label>*{display:block}
button,.b{font:inherit;background:#3a332c;color:#fff;border:0;padding:10px 16px;text-decoration:none;cursor:pointer;display:inline-block}.s{color:#695e52}pre{white-space:pre-wrap;font:inherit;margin:6px 0}
.defile{overflow-x:auto}
.colonnes{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;margin-bottom:16px}.colonnes h3{font-size:1rem;margin:0 0 8px}
.carte{background:#fff;border:1px solid #e4d9c9;padding:10px;margin-bottom:8px;overflow-wrap:anywhere}.carte button,.carte input{display:block;width:100%;margin-top:6px}
.carte .retour{background:none;color:#695e52;text-decoration:underline;padding:4px}'''


def options(valeurs, choisi):
    return ''.join(f'<option value="{e(k)}"{" selected" if k == choisi else ""}>{e(v)}</option>' for k, v in valeurs)


def tableau_suivi(ventes):
    """Une colonne par étape ; le bouton fait passer la commande à l'étape suivante."""
    en_cours = [v for v in reversed(ventes) if v['source'] == 'site' and v['statut'] != 'annulee']
    cles = list(SUIVI)
    colonnes = ''
    for i, (cle, nom) in enumerate(SUIVI.items()):
        ici = [v for v in en_cours if v['suivi'] == cle]
        if cle == 'recu':
            ici = ici[::-1][:10]
        cartes = ''
        for v in ici:
            boutons = ''
            if i < len(cles) - 1:
                colis = f'<input name="colis" placeholder="N° de colis" maxlength="40" value="{e(v["colis"])}">' if cle == 'a_envoyer' else ''
                boutons += f'{colis}<button name="suivi" value="{cles[i + 1]}">→ {SUIVI[cles[i + 1]]}</button>'
            if i:
                boutons += f'<button class="retour" name="suivi" value="{cles[i - 1]}">← retour</button>'
            cartes += f'''<form class="carte" method="post" action="/gestion/suivi"><input type="hidden" name="id" value="{v['id']}">
<b>N° {v['id']} · {e(v['client'])}</b><pre>{e(v['detail'])}</pre><small>{e(v['transport'])}<br>{e(v['adresse'])}{'<br>Colis : ' + e(v['colis']) if v['colis'] else ''}<br>Paiement : {STATUTS[v['statut']]}</small>{boutons}</form>'''
        colonnes += f'<div><h3>{nom} ({len(ici)})</h3>{cartes}</div>'
    return f'<h2>Suivi des colis</h2><div class="colonnes">{colonnes}</div>'


def fiche(v):
    jour = v['paye_le'] or maintenant().date().isoformat()
    contact = ' · '.join(x for x in (v['email'], v['telephone']) if x)
    return f'''<article><b>N° {v['id']} · {e(v['client'])}</b> <span class="s">{e(v['cree'][:10])} · {STATUTS[v['statut']]}</span>
<div class="s">{e(contact)}<br>{e(v['transport'])} {e(v['adresse'])}</div><pre>{e(v['detail'])}</pre>
<form method="post" action="/gestion/vente"><input type="hidden" name="id" value="{v['id']}">
<label>Articles (€)<input name="articles" inputmode="decimal" size="8" value="{v['articles'] / 100:.2f}"></label>
<label>Port (€)<input name="port" inputmode="decimal" size="6" value="{v['port'] / 100:.2f}"></label>
<label>État<select name="statut">{options(STATUTS.items(), v['statut'])}</select></label>
<label>Payée le<input type="date" name="paye_le" value="{e(jour)}"></label>
<label>Moyen<select name="mode">{options([(m, m) for m in MODES], v['mode'])}</select></label>
<label>&nbsp;<button>Enregistrer</button></label>{'<br><small>Prix à vérifier : pièce sur devis ou port non calculé.</small>' if v['sur_devis'] else ''}</form></article>'''


def annees_ajoutees():
    with base() as b:
        l = b.execute("SELECT valeur FROM reglages WHERE cle='annees'").fetchone()
    return {int(x) for x in l[0].split()} if l else set()


def ajouter_annee(annee):
    if not 2026 <= annee <= 2099:
        raise ValueError('année')
    with base() as b:
        b.execute("INSERT OR REPLACE INTO reglages VALUES('annees',?)", (' '.join(map(str, sorted(annees_ajoutees() | {annee}))),))


def page_gestion(annee, message):
    with base() as b:
        ventes = b.execute('SELECT * FROM ventes ORDER BY id DESC').fetchall()
    encaissees = [v for v in ventes if v['statut'] == 'payee']
    payees = [v for v in encaissees if v['paye_le'].startswith(str(annee))]
    avant = [v for v in encaissees if v['paye_le'].startswith(str(annee - 1))]
    total = lambda liste: euros(sum(v['articles'] + v['port'] for v in liste))
    lignes = ''
    for i, nom in enumerate(MOIS, 1):
        m = [v for v in payees if int(v['paye_le'][5:7]) == i]
        a, p = sum(v['articles'] for v in m), sum(v['port'] for v in m)
        lignes += f'<tr><td>{nom}</td><td>{len(m)}</td><td>{euros(a)}</td><td>{euros(p)}</td><td><b>{euros(a + p)}</b></td><td class="s">{total([v for v in avant if int(v['paye_le'][5:7]) == i])}</td></tr>'
    a, p = sum(v['articles'] for v in payees), sum(v['port'] for v in payees)
    attente = [v for v in ventes if v['statut'] in ('nouvelle', 'confirmee')]
    annees = sorted({maintenant().year, annee} | annees_ajoutees() | {int(v['paye_le'][:4]) for v in ventes if v['paye_le']}, reverse=True)
    autres = [v for v in ventes if v['statut'] in ('payee', 'annulee')][:50]
    return f'''<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Gestion – Au Grès des Envies</title><style>{STYLE}</style><main>
<h1>Gestion des ventes</h1>{f'<section><b>{e(message)}</b></section>' if message else ''}
<section><h2>Recettes {annee}</h2><p>{' '.join(f'<a href="/gestion?annee={x}">{x}</a>' for x in annees)}</p>
<div class="defile"><table><tr><th>Mois</th><th>Ventes</th><th>Articles</th><th>Port</th><th>Total encaissé</th><th>Total {annee - 1}</th></tr>{lignes}
<tr><th>Année</th><th>{len(payees)}</th><th>{euros(a)}</th><th>{euros(p)}</th><th>{euros(a + p)}</th><th class="s">{total(avant)}</th></tr></table></div>
<p class="s">Seules les ventes « Payées » comptent, au mois de la date de paiement.</p>
<form method="post" action="/gestion/annee"><input type="hidden" name="annee" value="{annees[0] + 1}"><button>Ajouter l’année {annees[0] + 1}</button></form><br>
<a class="b" href="/gestion/export.csv?annee={annee}">Télécharger le livre des recettes {annee}</a></section>
{tableau_suivi(ventes)}
{tableau_stock()}
{section_articles()}
{section_creations()}
<h2>Paiements à traiter ({len(attente)})</h2>{''.join(map(fiche, attente)) or '<section>Aucune commande en attente.</section>'}
<section><h2>Ajouter une vente faite hors du site</h2><form method="post" action="/gestion/ajout">
<label>Date<input type="date" name="paye_le" required value="{maintenant().date()}"></label><label>Client<input name="client" required maxlength="80"></label>
<label>Pièce de la boutique (pour le stock)<select name="piece"><option value="">Aucune / autre</option>{options([(i, n) for i, (n, _) in catalogue()[0].items()], '')}</select></label><label>Quantité<input type="number" name="n" value="1" min="1" max="99"></label>
<label>Ce qui a été vendu<input name="detail" maxlength="300" placeholder="vide : nom de la pièce"></label><label>Montant (€)<input name="articles" required inputmode="decimal" size="8"></label>
<label>Moyen<select name="mode">{options([(m, m) for m in MODES], 'Espèces')}</select></label><label>&nbsp;<button>Ajouter</button></label></form></section>
<h2>Dernières ventes payées ou annulées</h2>{''.join(map(fiche, autres)) or '<section>Rien pour le moment.</section>'}
<section><h2>Changer le mot de passe</h2><form method="post" action="/gestion/mot-de-passe">
<label>Nouveau mot de passe (10 caractères minimum)<input type="password" name="mdp" minlength="10" required autocomplete="new-password"></label>
<label>&nbsp;<button>Changer</button></label></form></section></main></html>'''


def tableau_stock():
    pieces = catalogue()[0]
    with base() as b:
        stock = etat_stock(b)
    lignes = ''.join(f'<tr><td>{e(nom)}</td><td>{stock[i][1] if i in stock else "–"}</td><td><input type="number" min="0" max="999" name="s_{e(i)}" value="{stock[i][0] if i in stock else ""}" placeholder="illimité" aria-label="Restant : {e(nom)}" style="width:7em">'
                     f'<input type="hidden" name="a_{e(i)}" value="{stock[i][0] if i in stock else ""}"></td></tr>' for i, (nom, _) in pieces.items())
    epuise = [pieces[i][0] for i, (r, _) in stock.items() if not r and i in pieces]
    return f'''<section><h2>Stock</h2><p>{'En rupture : ' + e(', '.join(epuise)) if epuise else 'Aucune pièce en rupture.'}</p>
<details><summary>Voir et corriger les quantités</summary><form method="post" action="/gestion/stock"><div class="defile"><table><tr><th>Pièce</th><th>Vendu</th><th>Restant en vente</th></tr>{lignes}</table></div>
<p class="s">Après une nouvelle fabrication, indiquez le nombre disponible. Case vide : pas de limite automatique.</p><button>Enregistrer le stock</button></form></details></section>'''


def sur(c):
    """Empêche qu'un tableur exécute une formule saisie par un client."""
    return "'" + c if c[:1] in ('=', '+', '-', '@', '\t') else c


def export(annee):
    with base() as b:
        ventes = b.execute("SELECT * FROM ventes WHERE statut='payee' AND paye_le LIKE ? ORDER BY paye_le,id", (f'{annee}-%',)).fetchall()
    s = io.StringIO()
    w = csv.writer(s, delimiter=';')
    w.writerow(['Date d’encaissement', 'N° de vente', 'Client', 'Nature', 'Articles (€)', 'Port (€)', 'Total (€)', 'Mode de règlement'])
    for v in ventes:
        w.writerow([v['paye_le'], v['id'], sur(v['client']), sur(v['detail'].replace('\n', ' + '))]
                   + [f'{x / 100:.2f}'.replace('.', ',') for x in (v['articles'], v['port'], v['articles'] + v['port'])] + [v['mode']])
    return '\ufeff' + s.getvalue()


class Appli(BaseHTTPRequestHandler):
    server_version, sys_version, timeout = 'gestion', '', 20

    def log_message(self, *a):
        pass

    def envoyer(self, code, corps='', type_='text/html; charset=utf-8', entetes=()):
        octets = corps if isinstance(corps, bytes) else corps.encode()
        self.send_response(code)
        for k, v in (('Content-Type', type_), ('Content-Length', str(len(octets))), ('Cache-Control', 'no-store'),
                     ('X-Content-Type-Options', 'nosniff'), ('X-Frame-Options', 'DENY'), ('Referrer-Policy', 'same-origin')) + tuple(entetes):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(octets)

    def ip(self):
        p = [x.strip() for x in self.headers.get('X-Forwarded-For', self.client_address[0]).split(',')]
        return p[-2] if len(p) > 1 else p[0]

    def corps(self):
        n = int(self.headers.get('Content-Length') or 0)
        if not 0 < n <= 20000:
            raise ValueError('Demande trop longue ou vide.')
        return self.rfile.read(n).decode('utf-8')

    def autorise(self):
        if self.headers.get('X-Forwarded-Proto') != 'https':
            self.envoyer(403, 'Utilisez l’adresse sécurisée en https.')
            return False
        cle = 'auth ' + self.ip()
        if trop(cle, 10, 900):
            self.envoyer(429, 'Trop d’essais. Réessayez dans 15 minutes.')
            return False
        a = self.headers.get('Authorization', '')
        if a.startswith('Basic '):
            try:
                qui, _, mdp = base64.b64decode(a[6:]).decode().partition(':')
                if qui == UTILISATEUR and mdp_correct(mdp):
                    return True
            except ValueError:
                pass
            noter(cle)
        self.envoyer(401, 'Identifiant et mot de passe requis.', entetes=(('WWW-Authenticate', 'Basic realm="Gestion", charset="UTF-8"'),))
        return False

    def do_GET(self):
        u = urlsplit(self.path)
        q = parse_qs(u.query)
        if u.path == '/api/stock':
            with base() as b:
                return self.envoyer(200, json.dumps({i: r for i, (r, _) in etat_stock(b).items()}), 'application/json')
        if u.path == '/api/retires':
            return self.envoyer(200, json.dumps(sorted(retires())), 'application/json')
        if u.path == '/api/articles':
            return self.envoyer(200, json.dumps([{'id': a['id'], 'famille': a['famille'], 'groupe': a['groupe'] or None, 'nom': a['nom'], 'desc': a['descr'],
                                'prix': a['prix'] / 100, 'img': f"/api/photo/{a['photo']}.jpg", 'carre': True} for a in articles_ajoutes()]), 'application/json')
        photo = re.fullmatch(r'/api/photo/([0-9a-f]{32}\.jpg)', u.path)
        if photo:
            try:
                with open(os.path.join(dossier_photos(), photo.group(1)), 'rb') as f:
                    return self.envoyer(200, f.read(), 'image/jpeg')
            except FileNotFoundError:
                return self.envoyer(404, 'Photo introuvable.')
        if u.path not in ('/gestion', '/gestion/', '/gestion/export.csv'):
            return self.envoyer(404, 'Page introuvable.')
        if not self.autorise():
            return
        annee = q.get('annee', [''])[0]
        annee = int(annee) if re.fullmatch(r'20\d\d', annee) else maintenant().year
        if u.path.endswith('.csv'):
            return self.envoyer(200, export(annee), 'text/csv; charset=utf-8',
                                (('Content-Disposition', f'attachment; filename="recettes-{annee}.csv"'),))
        self.envoyer(200, page_gestion(annee, q.get('ok', [''])[0] and 'Enregistré.'))

    def do_POST(self):
        chemin = urlsplit(self.path).path
        # même origine exigée : un autre site ne peut pas envoyer de formulaire à notre place
        if urlsplit(self.headers.get('Origin', '')).netloc != self.headers.get('Host'):
            return self.envoyer(403, 'Origine refusée.')
        try:
            if chemin == '/api/commande':
                cle = 'commande ' + self.ip()
                if trop(cle, 5, 600) or trop('commandes', 200, 86400):
                    return self.envoyer(429, json.dumps({'erreur': 'Trop de commandes à la suite. Réessayez plus tard.'}), 'application/json')
                d = json.loads(self.corps())
                if not isinstance(d, dict) or d.get('site'):
                    raise ValueError('Commande refusée.')
                numero = commander(d)
                noter(cle)
                noter('commandes')
                return self.envoyer(201, json.dumps({'numero': numero}), 'application/json')
            if not chemin.startswith('/gestion/'):
                return self.envoyer(404)
            if not self.autorise():
                return
            if chemin == '/gestion/photo':
                n = int(self.headers.get('Content-Length') or 0)
                if not 0 < n <= 20000:
                    raise ValueError('photo')
                recevoir_photo(self.headers.get('X-Envoi', ''), int(self.headers.get('X-Rang', '')), self.headers.get('X-Fin') == '1', self.rfile.read(n))
                return self.envoyer(200, 'ok')
            brut = {k: v[0] for k, v in parse_qs(self.corps(), keep_blank_values=True).items()}
            f = {k: v.strip() for k, v in brut.items()}
            f['mdp'] = brut.get('mdp', '')  # un mot de passe est gardé tel que saisi, espaces compris
            if chemin == '/gestion/article':
                ajouter_article(f)
            elif chemin == '/gestion/article-modifier':
                modifier_article(f)
            elif chemin == '/gestion/categorie':
                ajouter_categorie(f.get('nom', ''))
            elif chemin == '/gestion/annee':
                ajouter_annee(int(f['annee']))
                return self.envoyer(303, entetes=(('Location', f"/gestion?annee={int(f['annee'])}&ok=1"),))
            elif chemin == '/gestion/suivi':
                if f['suivi'] not in SUIVI:
                    raise ValueError('Étape inconnue.')
                with base() as b:
                    b.execute('UPDATE ventes SET suivi=?,colis=COALESCE(?,colis) WHERE id=?',
                              (f['suivi'], f['colis'][:40] if 'colis' in f else None, int(f['id'])))
            elif chemin == '/gestion/stock':
                pieces = catalogue()[0]
                with base() as b:
                    b.execute('BEGIN IMMEDIATE')
                    stock = etat_stock(b)
                    for i in pieces:
                        # seules les cases modifiées sont enregistrées : une commande arrivée entre-temps n'est pas effacée
                        v, avant = f.get('s_' + i, ''), f.get('a_' + i, '')
                        if v == avant:
                            continue
                        if not v:
                            b.execute('DELETE FROM stock WHERE piece=?', (i,))
                        elif 0 <= int(v) <= 999:
                            b.execute('INSERT OR REPLACE INTO stock VALUES(?,?)', (i, int(v) + (stock[i][1] if i in stock else
                                      b.execute("SELECT COALESCE(SUM(n),0) FROM lignes JOIN ventes ON ventes.id=vente_id WHERE piece=? AND statut!='annulee'", (i,)).fetchone()[0])))
            elif chemin == '/gestion/mot-de-passe':
                if len(f.get('mdp', '')) < 10:
                    raise ValueError('10 caractères minimum.')
                enregistrer_mdp(f['mdp'])
                try:
                    os.remove(os.path.join(DATA, 'mot-de-passe-initial.txt'))
                except FileNotFoundError:
                    pass
            elif chemin in ('/gestion/vente', '/gestion/ajout'):
                jour = datetime.strptime(f['paye_le'], '%Y-%m-%d').date().isoformat() if f.get('paye_le') else None
                mode = f['mode'] if f.get('mode') in MODES else 'Autre'
                if chemin == '/gestion/ajout':
                    pieces = catalogue()[0]
                    piece, n = f.get('piece', ''), int(f.get('n') or 1)
                    if (piece and piece not in pieces) or not 0 < n <= 99:
                        raise ValueError('pièce')
                    detail = f.get('detail') or (f'{n} × {pieces[piece][0]}' if piece else '')
                    if not detail:
                        raise ValueError('Indiquez ce qui a été vendu.')
                    with base() as b:
                        numero = b.execute("INSERT INTO ventes(cree,source,client,detail,articles,port,statut,paye_le,mode,suivi) VALUES(?,'manuel',?,?,?,0,'payee',?,?,'recu')",
                                  (maintenant().isoformat(timespec='minutes'), f['client'][:80], detail[:300],
                                   centimes(f['articles']), jour or maintenant().date().isoformat(), mode)).lastrowid
                        if piece:
                            b.execute('INSERT INTO lignes VALUES(?,?,?)', (numero, piece, n))
                else:
                    statut = f['statut']
                    if statut not in STATUTS:
                        raise ValueError('État inconnu.')
                    if statut == 'payee' and not jour:
                        raise ValueError('Indiquez la date de paiement.')
                    with base() as b:
                        b.execute('UPDATE ventes SET articles=?,port=?,statut=?,paye_le=?,mode=? WHERE id=?',
                                  (centimes(f['articles']), centimes(f['port']), statut,
                                   jour if statut == 'payee' else None, mode if statut == 'payee' else None, int(f['id'])))
            else:
                return self.envoyer(404)
            self.envoyer(303, entetes=(('Location', '/gestion?ok=1'),))
        except (ValueError, KeyError, TypeError, AttributeError) as x:
            if chemin == '/api/commande':
                m = str(x) if isinstance(x, ValueError) and not isinstance(x, json.JSONDecodeError) else 'Commande illisible.'
                return self.envoyer(409 if isinstance(x, Rupture) else 400, json.dumps({'erreur': m}), 'application/json')
            self.envoyer(400, 'Saisie invalide : revenez en arrière et vérifiez les champs.')


if __name__ == '__main__':
    initialiser()
    remise_a_zero()
    mot_de_passe_initial()
    ThreadingHTTPServer(('0.0.0.0', int(os.environ.get('PORT', 8000))), Appli).serve_forever()
