"""Commandes et comptabilité d'Au Grès des Envies (bibliothèque standard uniquement).
Les données sont dans DATA/compta.db, hors du dépôt. Aucune donnée client ne doit être ajoutée au dépôt."""
import base64, csv, hashlib, hmac, html, io, json, os, re, secrets, sqlite3, time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

DATA = os.environ.get('DATA', '/data')
SITE = os.environ.get('SITE', os.path.join(os.path.dirname(__file__), '..', 'public_html'))
UTILISATEUR = 'beatrice'
ADRESSE_SITE = os.environ.get('ADRESSE_SITE', 'https://augresdesenvies.com')
STRIPE_API = os.environ.get('STRIPE_API', 'https://api.stripe.com/v1/')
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
    bloc = js[js.index('const PORT='):js.index('const poids=')]
    ports = {}
    for nom, tranches in re.findall(r"'([^']+)':\{tranches:\[(.*?)\]\]", bloc):
        ports[nom] = {round(float(x) * 100) for x in re.findall(r',([\d.]+)', tranches + ']')}
    return pieces, ports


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
        CREATE TABLE IF NOT EXISTS stock(piece TEXT PRIMARY KEY, total INTEGER NOT NULL);''')
    with base() as b:
        deja = {c[1] for c in b.execute('PRAGMA table_info(ventes)')}
        if 'stripe' not in deja:
            b.execute("ALTER TABLE ventes ADD COLUMN stripe TEXT NOT NULL DEFAULT ''")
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
    if not client or not adresse:
        raise ValueError('Indiquez votre nom et votre adresse ou point retrait.')
    if not (re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email) or len(re.sub(r'\D', '', tel)) >= 9):
        raise ValueError('Indiquez un email ou un numéro de téléphone valide.')
    lignes = d.get('lignes')
    if transport not in ports or not isinstance(lignes, list) or not 0 < len(lignes) <= 60:
        raise ValueError('Commande incomplète : rechargez la page et recommencez.')
    detail, total, devis, voulu = [], 0, 0, {}
    for l in lignes:
        ident, _, option = str(l.get('cle', ''))[:80].partition('|')
        n = l.get('n')
        if ident not in pieces or not isinstance(n, int) or not 0 < n <= 99:
            raise ValueError('Une pièce du panier n’existe plus : rechargez la page.')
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


# ---------- paiement par carte (Stripe Checkout) ----------
# La clé est saisie dans l'espace de gestion et reste dans DATA : jamais dans le dépôt.
def reglage(cle):
    with base() as b:
        l = b.execute('SELECT valeur FROM reglages WHERE cle=?', (cle,)).fetchone()
    return l[0] if l else ''


def stripe(chemin, champs, cle):
    r = Request(STRIPE_API + chemin, urlencode(champs).encode(), {'Authorization': 'Bearer ' + cle})
    try:
        with urlopen(r, timeout=15) as x:
            return json.load(x)
    except HTTPError as x:
        raise ValueError('Stripe a refusé la demande : ' + json.load(x).get('error', {}).get('message', str(x.code)))


def activer_paiement(cle):
    """Vérifie la clé en déclarant à Stripe l'adresse de confirmation des paiements. Une clé vide désactive."""
    if cle:
        if not re.fullmatch(r'(sk|rk)_(live|test)_[A-Za-z0-9]{10,250}', cle):
            raise ValueError('La clé secrète commence par sk_live_ ou sk_test_.')
        secret = stripe('webhook_endpoints', [('url', ADRESSE_SITE + '/api/stripe'),
                        ('enabled_events[0]', 'checkout.session.completed'),
                        ('enabled_events[1]', 'checkout.session.expired')], cle)['secret']
    with base() as b:
        b.execute("INSERT OR REPLACE INTO reglages VALUES('stripe_cle',?)", (cle,))
        if cle:  # les anciens secrets restent valables pour les paiements déjà commencés
            anciens = reglage('stripe_secrets').split()[-4:]
            b.execute("INSERT OR REPLACE INTO reglages VALUES('stripe_secrets',?)", (' '.join(anciens + [secret]),))


def page_paiement(numero):
    """Adresse de la page de paiement, ou None : sur devis, paiement désactivé ou Stripe injoignable."""
    cle = reglage('stripe_cle')
    with base() as b:
        v = b.execute('SELECT * FROM ventes WHERE id=?', (numero,)).fetchone()
    if not cle or v['sur_devis'] or v['articles'] < 50:
        return None
    champs = [('mode', 'payment'), ('payment_method_types[0]', 'card'), ('locale', 'fr'),
              ('metadata[numero]', numero), ('expires_at', int(time.time()) + 31 * 60),
              ('success_url', ADRESSE_SITE + '/merci.html'), ('cancel_url', ADRESSE_SITE + '/')]
    postes = [(f'Commande n° {numero}', v['articles'])] + ([('Frais de port', v['port'])] if v['port'] else [])
    for i, (nom, montant) in enumerate(postes):
        p = f'line_items[{i}]'
        champs += [(p + '[quantity]', 1), (p + '[price_data][currency]', 'eur'),
                   (p + '[price_data][unit_amount]', montant), (p + '[price_data][product_data][name]', nom)]
    if '@' in (v['email'] or ''):
        champs.append(('customer_email', v['email']))
    try:
        s = stripe('checkout/sessions', champs, cle)
        with base() as b:
            b.execute('UPDATE ventes SET stripe=? WHERE id=?', (s['id'], numero))
        return s['url']
    except (ValueError, KeyError, OSError) as x:
        print('PAIEMENT - commande', numero, ':', x, flush=True)
        return None


def signature_valide(corps, entete):
    champs = [x.partition('=') for x in entete.split(',')]
    t = next((v for k, _, v in champs if k == 't'), '')
    if not t.isdigit() or abs(time.time() - int(t)) > 300:
        return False
    return any(hmac.compare_digest(hmac.new(s.encode(), f'{t}.{corps}'.encode(), hashlib.sha256).hexdigest().encode(), v.encode())
               for s in reglage('stripe_secrets').split() for k, _, v in champs if k == 'v1')


def evenement_stripe(ev):
    """Paiement reçu : commande « Payée ». Page expirée sans paiement : commande annulée, stock libéré."""
    s = ev['data']['object']
    with base() as b:
        if ev['type'] == 'checkout.session.completed' and s.get('payment_status') == 'paid':
            b.execute("UPDATE ventes SET statut='payee',paye_le=?,mode='Carte bancaire' WHERE stripe=? AND statut!='payee' AND articles+port=?",
                      (maintenant().date().isoformat(), s['id'], s['amount_total']))
        elif ev['type'] == 'checkout.session.expired':
            b.execute("UPDATE ventes SET statut='annulee' WHERE stripe=? AND statut='nouvelle'", (s['id'],))


def section_paiement():
    cle = reglage('stripe_cle')
    etat = 'Désactivé.' if not cle else ('Activé en mode TEST : aucun argent n’est encaissé. Annulez ensuite les commandes d’essai.' if '_test_' in cle else 'Activé.')
    return f'''<section><h2>Paiement en ligne par carte</h2><p><b>{etat}</b></p><form method="post" action="/gestion/stripe">
<label>Clé secrète Stripe<input type="password" name="cle" autocomplete="off" maxlength="260" size="34"></label><label>&nbsp;<button>Enregistrer</button></label></form>
<p class="s">Champ vide puis « Enregistrer » : le paiement est désactivé. Ne communiquez cette clé à personne.</p></section>'''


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


def page_gestion(annee, message):
    with base() as b:
        ventes = b.execute('SELECT * FROM ventes ORDER BY id DESC').fetchall()
    payees = [v for v in ventes if v['statut'] == 'payee' and v['paye_le'].startswith(str(annee))]
    lignes = ''
    for i, nom in enumerate(MOIS, 1):
        m = [v for v in payees if int(v['paye_le'][5:7]) == i]
        a, p = sum(v['articles'] for v in m), sum(v['port'] for v in m)
        lignes += f'<tr><td>{nom}</td><td>{len(m)}</td><td>{euros(a)}</td><td>{euros(p)}</td><td><b>{euros(a + p)}</b></td></tr>'
    a, p = sum(v['articles'] for v in payees), sum(v['port'] for v in payees)
    attente = [v for v in ventes if v['statut'] in ('nouvelle', 'confirmee')]
    annees = sorted({maintenant().year, annee} | {int(v['paye_le'][:4]) for v in ventes if v['paye_le']}, reverse=True)
    autres = [v for v in ventes if v['statut'] in ('payee', 'annulee')][:50]
    return f'''<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Gestion – Au Grès des Envies</title><style>{STYLE}</style><main>
<h1>Gestion des ventes</h1>{f'<section><b>{e(message)}</b></section>' if message else ''}
<section><h2>Recettes {annee}</h2><p>{' '.join(f'<a href="/gestion?annee={x}">{x}</a>' for x in annees)}</p>
<div class="defile"><table><tr><th>Mois</th><th>Ventes</th><th>Articles</th><th>Port</th><th>Total encaissé</th></tr>{lignes}
<tr><th>Année</th><th>{len(payees)}</th><th>{euros(a)}</th><th>{euros(p)}</th><th>{euros(a + p)}</th></tr></table></div>
<p class="s">Seules les ventes « Payées » comptent, au mois de la date de paiement.</p>
<a class="b" href="/gestion/export.csv?annee={annee}">Télécharger le livre des recettes {annee}</a></section>
{tableau_suivi(ventes)}
{tableau_stock()}
{section_paiement()}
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
        octets = corps.encode()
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
        if u.path == '/api/paiement':
            return self.envoyer(200, json.dumps({'actif': bool(reglage('stripe_cle'))}), 'application/json')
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
        if chemin == '/api/stripe':  # appelé par Stripe : authentifié par sa signature
            try:
                corps = self.corps()
                if not signature_valide(corps, self.headers.get('Stripe-Signature', '')):
                    return self.envoyer(400, 'Signature refusée.')
                evenement_stripe(json.loads(corps))
            except (ValueError, KeyError, TypeError, AttributeError):
                return self.envoyer(400, 'Message illisible.')
            return self.envoyer(200, 'ok')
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
                return self.envoyer(201, json.dumps({'numero': numero, 'paiement': page_paiement(numero)}), 'application/json')
            if not chemin.startswith('/gestion/'):
                return self.envoyer(404)
            if not self.autorise():
                return
            brut = {k: v[0] for k, v in parse_qs(self.corps(), keep_blank_values=True).items()}
            f = {k: v.strip() for k, v in brut.items()}
            f['mdp'] = brut.get('mdp', '')  # un mot de passe est gardé tel que saisi, espaces compris
            if chemin == '/gestion/stripe':
                activer_paiement(f.get('cle', ''))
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
        except (ValueError, KeyError, TypeError, AttributeError, OSError) as x:
            if chemin == '/api/commande':
                m = str(x) if isinstance(x, ValueError) and not isinstance(x, json.JSONDecodeError) else 'Commande illisible.'
                return self.envoyer(409 if isinstance(x, Rupture) else 400, json.dumps({'erreur': m}), 'application/json')
            self.envoyer(400, e(x) if chemin == '/gestion/stripe' else 'Saisie invalide : revenez en arrière et vérifiez les champs.')


if __name__ == '__main__':
    initialiser()
    mot_de_passe_initial()
    ThreadingHTTPServer(('0.0.0.0', int(os.environ.get('PORT', 8000))), Appli).serve_forever()
