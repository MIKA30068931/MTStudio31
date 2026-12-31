# Dessine les trois cartes du jeu Unreal (rez-de-chaussée, étage, domaine) d'après les plans de la première version
# (plans.json : murs, escaliers, pièces et lieux relevés dans le jeu d'origine).
# python3 cartes.py <dossier de sortie>
import json, math, os, random, sys
from PIL import Image, ImageDraw, ImageFont

ici = os.path.dirname(os.path.abspath(__file__))
sortie = sys.argv[1]
os.makedirs(sortie, exist_ok=True)
d = json.load(open(os.path.join(ici, 'plans.json'), encoding='utf-8'))
K = 2  # dessin au double, puis réduit : des traits lisses
SERIF = '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf'
GRAS = '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'
def police(t, gras=False):
    return ImageFont.truetype(GRAS if gras else SERIF, t * K)

class Carte:
    def __init__(s, x0, z0, ppm, l, h, fond):
        s.x0, s.z0, s.ppm, s.l, s.h = x0, z0, ppm * K, l, h
        s.im = Image.new('RGBA', (l * K, h * K), fond)
        s.g = ImageDraw.Draw(s.im, 'RGBA')
    def p(s, x, z):
        return ((x - s.x0) * s.ppm, (z - s.z0) * s.ppm)
    def rect(s, r, **kw):
        a, b = s.p(r[0], r[1]), s.p(r[2], r[3])
        s.g.rectangle([a[0], a[1], max(b[0], a[0] + K), max(b[1], a[1] + K)], **kw)
    def texte(s, x, z, t, taille, couleur, gras=False):
        s.g.text(s.p(x, z), t, font=police(taille, gras), fill=couleur, anchor='mm', stroke_width=2 * K, stroke_fill=(10, 6, 10, 220))
    def cadre(s):
        for k, c in ((2, (170, 128, 62, 255)), (7, (90, 62, 34, 255))):
            s.g.rectangle([k * K, k * K, (s.l - k) * K, (s.h - k) * K], outline=c, width=2 * K)
    def ecrire(s, nom):
        s.cadre()
        s.im.resize((s.l, s.h), Image.LANCZOS).save(os.path.join(sortie, nom), optimize=True)

COURTS = {'crypte': 'Crypte', 'hall': 'Grande Salle', 'biblio': 'Bibliothèque', 'chapelle': 'Chapelle', 'gardes': 'Salle des Gardes',
          'cave': 'Cave', 'cour': 'Cour aux Corneilles', 'cuisine': 'Cuisines', 'cachots': 'Cachots', 'trone': 'Salle du Trône',
          'chambre': 'Chambre du Comte', 'bain': 'Bain de Sang', 'fiancees': 'Fiancées', 'labo': 'Laboratoire', 'portraits': 'Portraits',
          'musique': 'Salon de Musique', 'terrasse': 'Terrasse'}

def chateau(haut, nom, titre):
    c = Carte(-32.0, -29.0, 16, 1024, 832, (14, 10, 16, 235))
    niv = 6.0 if haut else 1.0
    salles = [(k, s) for k, s in d['salles'].items() if s['y'][0] <= niv <= s['y'][1]]
    if haut:  # la Grande Salle vue du balcon
        c.rect(d['salles']['hall']['r'], fill=(26, 18, 24, 255))
    for k, s in salles:
        c.rect(s['r'], fill=(52, 34, 46, 255) if k != 'terrasse' else (36, 44, 58, 255))
    if not haut:  # le gouffre de la cour et la table du banquet
        c.rect(d['gouffre'], fill=(4, 2, 6, 255), outline=(120, 40, 40, 255), width=2 * K)
    c.rect([-0.9, -3.1, 0.9, 5.1], fill=(96, 52, 40, 140 if haut else 255))
    for x0, z0, x1, z1 in d['escaliers']:  # les marches
        z = z0
        while z < z1:
            c.rect([x0, z, x1, min(z + 0.35, z1)], fill=(196, 164, 112, 210))
            z += 0.75
    for m in d['murs']:
        if m['b'] and (m['y'] > 0) == haut:
            c.rect(m['r'], fill=(198, 180, 158, 255))
    for k, s in salles:
        x0, z0, x1, z1 = s['r']
        if k == 'hall':
            z = 6.8
        elif k == 'cour':
            z = -10.8
        else:
            z = (z0 + z1) / 2
        c.texte((x0 + x1) / 2, z, COURTS.get(k, k), 17 if x1 - x0 > 8 else 14, (236, 220, 190, 255))
    c.texte(-23.5, 16.5, titre, 26, (226, 180, 100, 255), True)
    c.texte(-23.5, 19.5, 'Château de Glencairn', 18, (180, 150, 120, 255))
    c.ecrire(nom)

def domaine(nom):
    c = Carte(-128.0, -135.0, 4, 1024, 1024, (16, 27, 20, 235))
    alea = random.Random(4242)
    for _ in range(2600):  # la forêt
        x, z = alea.uniform(-122, 122), alea.uniform(-129, 115)
        u, v = c.p(x, z)
        r = alea.uniform(2.0, 4.6) * K
        c.g.polygon([(u, v - r * 1.4), (u - r, v + r * 0.8), (u + r, v + r * 0.8)], fill=(26, alea.randint(52, 70), 36, 230))
    # le loch
    bord = []
    for i in range(120):
        t = i / 120 * 2 * math.pi
        rho = 1.2 / (1 + 0.12 * math.sin(3 * t + 1) + 0.07 * math.sin(5 * t))
        bord.append(c.p(-74 + 17 * rho * math.cos(t), -42 + 14 * rho * math.sin(t)))
    c.g.polygon(bord, fill=(28, 52, 82, 255), outline=(80, 120, 160, 255))
    sentiers = [[(0, 21), (0, 36), (-24, 42), (-44, 30), (-46, 0), (-46, -34), (-24, -42), (0, -40), (0, -49)],
                [(-30, 0), (-46, 0), (-70, -8), (-98, 4)], [(0, 36), (22, 48), (30, 78), (14, 98)],
                [(0, -40), (34, -42), (52, -20), (50, 14), (22, 48)], [(22, 48), (36, 53), (46, 54)],
                [(30, 78), (70, 82), (70, 74)], [(-44, 30), (-52, 52), (-60, 62)]]
    for s in sentiers:
        c.g.line([c.p(*q) for q in s], fill=(150, 122, 84, 255), width=5 * K, joint='curve')
    c.rect([-19, -57, 19, -50], fill=(92, 74, 100, 255))  # la cathédrale
    c.rect([-7, -86, 7, -56], fill=(92, 74, 100, 255))
    for z in range(-70, -46, 4):  # le vieux cimetière
        for x in (-15, -11, 11, 15):
            c.rect([x - 0.4, z - 0.7, x + 0.4, z + 0.7], fill=(120, 120, 128, 220))
    for r in ([-30, -27, 30, 9], [-19, 9, 19, 21]):  # le château
        c.rect(r, fill=(62, 46, 62, 255))
    for m in d['murs']:
        if m['b'] and not m['y']:
            c.rect(m['r'], fill=(196, 178, 156, 255))
    village, camp, pont = d['sites']
    c.rect(village['zone'], fill=(62, 52, 44, 210))
    c.rect(camp['zone'], fill=(66, 50, 34, 190))
    for site in (village, camp, pont):
        for o in site['rects']:
            r = o['r']
            if o['h'] > 2.6 and not o['b']:
                c.rect(r, fill=(150, 128, 112, 255))
            elif o['h'] > 0.9 and not o['b']:
                c.rect(r, fill=(120, 96, 74, 220))
    c.rect([-100, -52.4, -50, -49.6], fill=(140, 130, 120, 255))  # le pont en ruine
    for x in (-84, -70):
        c.rect([x - 1.2, -52.4, x + 1.2, -49.6], fill=(28, 52, 82, 255))
    u, v = c.p(-74, 63)
    c.g.ellipse([u - 4 * K, v - 4 * K, u + 4 * K, v + 4 * K], fill=(255, 150, 40, 255))  # le feu du camp
    for x, z, t, taille in ((0, 14.5, 'Château', 26), (0, -92, 'Cathédrale', 20), (70, 29, 'Kilbrae', 24),
                            (-74, 45, 'Camp des chasseurs', 20), (-74, -30, 'Le Loch', 20), (-75, -59, 'Pont en ruine', 17)):
        c.texte(x, z, t, taille, (238, 222, 190, 255), True)
    c.texte(72, -118, 'Domaine de Glencairn', 30, (226, 180, 100, 255), True)
    c.texte(112, -92, 'N', 24, (226, 180, 100, 255), True)
    c.g.polygon([c.p(112, -108), c.p(109, -97), c.p(115, -97)], fill=(226, 180, 100, 255))
    c.ecrire(nom)

chateau(False, 'carte_rez.png', 'Rez-de-chaussée')
chateau(True, 'carte_etage.png', 'Étage')
domaine('carte_domaine.png')
print('cartes écrites dans', sortie)
