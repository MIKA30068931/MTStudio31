"""Ville côtière originale : bâtiments en relief, végétation, mobilier et plan."""
import json, math, random, sys
from pathlib import Path
import bpy
from construire import SORTIE, appliquer_modificateurs, exporter, joindre, lisse, mat, vider

BLOC, ROUTE, N = 46, 16, 5
PAS = BLOC + ROUTE
DEMI = (N * PAS + ROUTE) / 2
PLAGE = 58                       # profondeur de la plage, côté +X
TRAVEE, ETAGE, RDC = 3.5, 3.4, 4.2   # doivent suivre le shader des vitres (decor.js)


class Maillage:
    """Accumule des faces par matériau, dans le repère d'une façade (u, z, d)."""

    def __init__(self):
        self.p = {}
        self.repere = ((0, 0), (1, 0), (0, -1))

    def facade(self, k, dx, dy):
        a = k * math.pi / 2
        u = (round(math.cos(a)), round(math.sin(a)))
        n = (u[1], -u[0])
        r = (dy if k % 2 == 0 else dx) / 2
        self.repere = ((n[0] * r, n[1] * r), u, n)
        return dx if k % 2 == 0 else dy

    def pt(self, u, z, d):
        o, U, n = self.repere
        return (o[0] + U[0] * u + n[0] * d, o[1] + U[1] * u + n[1] * d, z)

    def poly(self, m, pts):
        v, f = self.p.setdefault(m, ([], []))
        i = len(v)
        v.extend(self.pt(*q) for q in pts)
        f.append(tuple(range(i, i + len(pts))))

    def quad(self, m, u0, u1, z0, z1, d=0.0):
        self.poly(m, [(u0, z0, d), (u1, z0, d), (u1, z1, d), (u0, z1, d)])

    def boite(self, m, u0, u1, z0, z1, d0, d1, dos=False, dessous=True):
        self.quad(m, u0, u1, z0, z1, d1)
        self.poly(m, [(u0, z0, d0), (u0, z0, d1), (u0, z1, d1), (u0, z1, d0)])
        self.poly(m, [(u1, z0, d1), (u1, z0, d0), (u1, z1, d0), (u1, z1, d1)])
        self.poly(m, [(u0, z1, d1), (u1, z1, d1), (u1, z1, d0), (u0, z1, d0)])
        if dessous:
            self.poly(m, [(u0, z0, d0), (u1, z0, d0), (u1, z0, d1), (u0, z0, d1)])
        if dos:
            self.poly(m, [(u1, z0, d0), (u0, z0, d0), (u0, z1, d0), (u1, z1, d0)])

    def bloc(self, m, x0, x1, y0, y1, z0, z1):
        self.repere = ((0, 0), (1, 0), (0, -1))
        self.boite(m, x0, x1, z0, z1, -y1, -y0, dos=True)

    def fenetre(self, mur, vitre, cadre, u0, u1, z0, z1, a, b, c, d, creux=.28, meneau=True):
        """Pan de mur (u0..u1, z0..z1) percé d'une baie (a..b, c..d) en retrait."""
        self.quad(mur, u0, a, z0, z1)
        self.quad(mur, b, u1, z0, z1)
        self.quad(mur, a, b, z0, c)
        self.quad(mur, a, b, d, z1)
        self.poly(mur, [(a, c, 0), (a, c, -creux), (a, d, -creux), (a, d, 0)][::-1])
        self.poly(mur, [(b, c, -creux), (b, c, 0), (b, d, 0), (b, d, -creux)][::-1])
        self.poly(mur, [(a, c, 0), (b, c, 0), (b, c, -creux), (a, c, -creux)])
        self.poly(mur, [(a, d, -creux), (b, d, -creux), (b, d, 0), (a, d, 0)])
        self.quad(vitre, a, b, c, d, -creux)
        e, f = .06, -creux + .07
        self.boite(cadre, a, a + e, c, d, -creux, f, dessous=False)
        self.boite(cadre, b - e, b, c, d, -creux, f, dessous=False)
        self.boite(cadre, a + e, b - e, c, c + e, -creux, f, dessous=False)
        self.boite(cadre, a + e, b - e, d - e, d, -creux, f)
        if meneau:
            m = (a + b) / 2
            self.boite(cadre, m - .03, m + .03, c, d, -creux, f, dessous=False)

    def objets(self, materiaux):
        for nom, (v, f) in self.p.items():
            me = bpy.data.meshes.new(nom)
            me.from_pydata(v, [], f)
            me.materials.append(materiaux[nom])
            bpy.context.collection.objects.link(bpy.data.objects.new(nom, me))


def materiaux():
    return {
        "mur": mat("mur", "ffffff", .85), "beton": mat("beton", "d9d5cc", .85),
        "vitrage": mat("vitrage", "1a2228", .04), "vitrine": mat("vitrine", "1a2228", .04),
        "cadre": mat("cadre", "26282b", .4, .7), "metal": mat("metal", "8d9297", .45, .8),
        "auvent": mat("auvent", "ffffff", .9), "toit": mat("toit", "6e6b66", .95),
        "enseigne": mat("enseigne", "ffffff", lueur=1), "garde_corps": mat("garde_corps", "9fc4cc", .05),
    }


def texte(chaine, taille, x, y, z, rot, materiau, prof=.06):
    c = bpy.data.curves.new("t", "FONT")
    c.body, c.size, c.extrude, c.align_x = chaine, taille, prof, "CENTER"
    c.resolution_u = 3
    o = bpy.data.objects.new("texte", c)
    bpy.context.collection.objects.link(o)
    o.location, o.rotation_euler = (x, y, z), (math.pi / 2, 0, rot)
    c.materials.append(materiau)
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target="MESH")


def rez(b, n, style, larg):
    """Rez-de-chaussée commercial d'une façade."""
    for i in range(n):
        u0 = -larg / 2 + i * TRAVEE
        u1 = u0 + TRAVEE
        b.fenetre("beton", "vitrine", "cadre", u0, u1, 0, RDC, u0 + .22, u1 - .22, .35, 3.25, .4, i % 2 == 0)
        if style == "auvent":
            z, p = 3.5, 1.35
            b.poly("auvent", [(u0 + .1, z - .55, p), (u1 - .1, z - .55, p), (u1 - .1, z, 0), (u0 + .1, z, 0)])
            b.poly("auvent", [(u0 + .1, z, -.01), (u1 - .1, z, -.01), (u1 - .1, z - .58, p - .02), (u0 + .1, z - .58, p - .02)])
            b.quad("auvent", u0 + .1, u1 - .1, z - .8, z - .55, p)
    if style == "dalle":
        b.boite("beton", -larg / 2, larg / 2, 3.5, 3.72, 0, 1.6)
    b.boite("beton", -larg / 2 - .08, larg / 2 + .08, RDC - .2, RDC, 0, .14)


def toiture(b, dx, dy, h, alea):
    b.bloc("toit", -dx / 2 + .3, dx / 2 - .3, -dy / 2 + .3, dy / 2 - .3, h - .2, h)
    for k in range(4):
        larg = b.facade(k, dx, dy)
        b.boite("beton", -larg / 2, larg / 2, h - .2, h + .95, -.3, .1, dos=True)
    b.bloc("mur", -2.2, 2.2, -1.6, 1.8, h, h + 2.7)
    b.bloc("beton", -2.4, 2.4, -1.8, 2.0, h + 2.7, h + 2.9)
    for _ in range(int(dx * dy / 55)):
        x, y = alea.uniform(-dx / 2 + 2, dx / 2 - 2), alea.choice((-1, 1)) * alea.uniform(2.9, dy / 2 - 1.6)
        b.bloc("metal", x - .75, x + .75, y - .5, y + .5, h + .15, h + 1.25)
        b.bloc("cadre", x - .5, x + .5, y - .35, y + .35, h + 1.25, h + 1.32)


def batiment(nom, dx, dy, etages, style, commerce, enseigne=None):
    vider()
    M, b, alea = materiaux(), Maillage(), random.Random(nom)
    h = RDC + etages * ETAGE
    for k in range(4):
        larg = b.facade(k, dx, dy)
        n = round(larg / TRAVEE)
        rez(b, n, commerce, larg)
        for e in range(etages):
            z0 = RDC + e * ETAGE
            z1 = z0 + ETAGE
            for i in range(n):
                u0 = -larg / 2 + i * TRAVEE
                u1 = u0 + TRAVEE
                if style == "riviera":        # enduit, casquettes filantes, angles vitrés
                    b.fenetre("mur", "vitrage", "cadre", u0, u1, z0, z1, u0 + .5, u1 - .5, z0 + .85, z0 + 2.55)
                elif style == "brique":
                    b.fenetre("mur", "vitrage", "cadre", u0, u1, z0, z1, u0 + .95, u1 - .95, z0 + .7, z0 + 2.7, .22)
                    b.boite("beton", u0 + .8, u1 - .8, z0 + .55, z0 + .7, 0, .12)
                    b.boite("beton", u0 + .8, u1 - .8, z0 + 2.7, z0 + 2.95, 0, .06)
                elif style == "balcons":
                    b.fenetre("mur", "vitrage", "cadre", u0, u1, z0, z1, u0 + .2, u1 - .2, z0 + .1, z0 + 2.75, .3)
                elif style == "bureaux":
                    b.fenetre("mur", "vitrage", "cadre", u0, u1, z0, z1, u0 + .001, u1 - .001, z0 + 1.0, z0 + 2.75, .5)
                    b.boite("beton", u0 - .16, u0 + .16, z0, z1, 0, .4)
                else:                          # mur-rideau
                    b.quad("vitrage", u0, u1, z0 + .55, z1, 0)
                    b.quad("cadre", u0, u1, z0, z0 + .55, .02)
                    for q in (0, .5):
                        b.boite("metal", u0 + q * TRAVEE - .04, u0 + q * TRAVEE + .04, z0, z1, 0, .16, dessous=False)
            if style == "riviera":
                b.boite("beton", -larg / 2 - .5, larg / 2 + .5, z0 + 2.62, z0 + 2.76, 0, .55)
                b.boite("beton", -larg / 2 - .06, larg / 2 + .06, z0 + .62, z0 + .74, 0, .07)
            if style == "balcons":
                p = 1.5 if (k % 2 == 0 or e % 2) else .25
                b.boite("beton", -larg / 2 - .02, larg / 2 + .02, z0 - .1, z0 + .1, 0, p)
                if p > 1:
                    b.quad("garde_corps", -larg / 2, larg / 2, z0 + .15, z0 + 1.1, p - .06)
                    b.boite("metal", -larg / 2, larg / 2, z0 + 1.1, z0 + 1.16, p - .1, p - .02)
                    for i in range(0, n + 1, 2):
                        u = max(-larg / 2 + .08, min(larg / 2 - .08, -larg / 2 + i * TRAVEE))
                        b.boite("beton", u - .08, u + .08, z0 + .1, z1 - .1, 0, p - .1, dessous=False)
            if style == "bureaux":
                b.boite("beton", -larg / 2 - .3, larg / 2 + .3, z0 - .12, z0 + .16, 0, .5)
        if style in ("riviera", "brique"):
            b.boite("beton", -larg / 2 - .25, larg / 2 + .25, h - .45, h - .2, 0, .3)
        if style == "verre":
            b.boite("metal", -larg / 2 - .1, larg / 2 + .1, h - .3, h + .3, 0, .2)
    toiture(b, dx, dy, h, alea)
    if style == "riviera":                    # lame verticale en façade
        b.facade(0, dx, dy)
        b.boite("mur", -.45, .45, RDC, h + 3.4, 0, .95, dos=True)
        for z in (h + .9, h + 1.8, h + 2.7):
            b.boite("beton", -1.0, 1.0, z, z + .14, -.1, 1.1, dos=True)
    if style == "verre":
        b.bloc("metal", -dx / 4, dx / 4, -dy / 4, dy / 4, h, h + 4.5)
        b.bloc("metal", -.12, .12, -.12, .12, h + 4.5, h + 15)
    b.objets(M)
    if enseigne:
        texte(enseigne, .75, 0, -dy / 2 - (1.66 if commerce == "dalle" else .2), 3.78, 0, M["enseigne"])
        texte(enseigne, .75, 0, dy / 2 + (1.66 if commerce == "dalle" else .2), 3.78, math.pi, M["enseigne"])
    fusionner()
    exporter(f"bat_{nom}")


def fusionner():
    par = {}
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and o.data.materials:
            par.setdefault(o.data.materials[0].name, []).append(o)
    for nom, objs in par.items():
        o = joindre(objs) if len(objs) > 1 else objs[0]
        o.name = nom


BATIMENTS = {
    # nom : (dx, dy, étages, style, commerce, enseigne)
    "azur": (14, 14, 5, "riviera", "dalle", "HÔTEL LAGUNE"),
    "corail": (21, 14, 3, "riviera", "auvent", "CORAIL"),
    "briques": (14, 14, 6, "brique", "auvent", "CAFÉ SOLEDAD"),
    "atelier": (21, 14, 4, "brique", "auvent", "MARCHÉ DU PORT"),
    "vigie": (14, 14, 13, "balcons", "dalle", None),
    "terrasses": (21, 14, 8, "balcons", "dalle", "LES TERRASSES"),
    "bureaux": (14, 14, 9, "bureaux", "dalle", None),
    "siege": (21, 14, 7, "bureaux", "dalle", "BANQUE MARINA"),
    "prisme": (21, 21, 24, "verre", "dalle", None),
    "miroir": (21, 21, 17, "verre", "dalle", None),
}


# ---------------------------------------------------------------- végétation
def maille(nom, v, f, m):
    me = bpy.data.meshes.new(nom)
    me.from_pydata(v, [], f)
    me.materials.append(m)
    o = bpy.data.objects.new(nom, me)
    bpy.context.collection.objects.link(o)
    return o


def palmier(nom, haut, courbe, palmes, graine, leger=False):
    vider()
    alea = random.Random(graine)
    v, f = [], []
    anneaux, seg = (6, 5) if leger else (26, 9)
    for i in range(anneaux):                  # tronc annelé
        t = i / (anneaux - 1)
        r = (.24 - .1 * t + .12 * math.exp(-t * 14)) * (1.07 if i % 2 else .95)
        for k in range(seg):
            a = k * math.tau / seg
            v.append((courbe * t * t + r * math.cos(a), r * math.sin(a), t * haut))
    for i in range(anneaux - 1):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg
            f.append((a, b, b + seg, a + seg))
    lisse(maille("tronc", v, f, mat("tronc", "8c7a66", .95)), 80)
    v, f, vs, fs = [], [], [], []
    for p in range(palmes):
        az = p * 2.39996 + alea.uniform(-.2, .2)
        jeune = p / palmes                    # 0 = palme basse, 1 = palme dressée
        elev = -.25 + 1.5 * jeune + alea.uniform(-.12, .12)
        long = alea.uniform(2.9, 3.6) * (1 - .22 * jeune)
        x = y = 0
        V, F = (vs, fs) if jeune < .16 else (v, f)
        cote = (-math.sin(az), math.cos(az))
        pts, e = [], elev
        for i in range(21):
            pts.append((x, y, e))
            x += math.cos(e) * long / 20
            y += math.sin(e) * long / 20
            e -= (.034 + .012 * (1 - jeune)) * (1 + i * .1)

        def monde(d, z, lat):
            return (courbe + math.cos(az) * d + cote[0] * lat, math.sin(az) * d + cote[1] * lat, haut + z - .05)
        for i in range(20):
            (d0, z0, _), (d1, z1, e1) = pts[i], pts[i + 1]
            n = len(V)                        # nervure
            V += [monde(d0, z0, -.025), monde(d0, z0, .025), monde(d1, z1, .02), monde(d1, z1, -.02)]
            F.append((n, n + 1, n + 2, n + 3))
            if i < 2 or (leger and i % 2):
                continue
            t = i / 19
            lf = .82 * math.sin(math.pi * min(1, t * .8 + .17)) ** .6
            for s in (-1, 1):
                for q in (0,) if leger else (0, .5):   # folioles tombantes
                    d, z = d0 + (d1 - d0) * q, z0 + (z1 - z0) * q
                    chute = lf * (.38 + .45 * alea.random())
                    n = len(V)
                    V += [monde(d, z, s * .02), monde(d + (.13 if leger else .034), z, s * .02),
                          monde(d + lf * .36, z + .04 - chute * .22, s * lf * .52),
                          monde(d + lf * .62, z - chute, s * lf * .84)]
                    F += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    maille("palme", v, f, mat("feuille", "4f7a34", .55))
    maille("palme_seche", vs, fs, mat("feuille_seche", "a08355", .9))
    exporter(nom)


# ---------------------------------------------------------------- mobilier
def mobilier():
    acier, blanc = lambda: mat("acier", "3a3f44", .45, .7), lambda: mat("blanc", "ece8df", .8)

    def cyl(b, m, x, y, z0, z1, r, seg=10):
        v, f = b.p.setdefault(m, ([], []))
        i = len(v)
        for z in (z0, z1):
            v.extend((x + r * math.cos(k * math.tau / seg), y + r * math.sin(k * math.tau / seg), z) for k in range(seg))
        f.extend((i + k, i + (k + 1) % seg, i + seg + (k + 1) % seg, i + seg + k) for k in range(seg))
        f.append(tuple(range(i + seg, i + 2 * seg)))

    vider()                                   # lampadaire à crosse, bras vers -Y
    b = Maillage()
    cyl(b, "acier", 0, 0, 0, .5, .16)
    cyl(b, "acier", 0, 0, .5, 7.6, .075)
    b.bloc("acier", -.04, .04, -2.5, 0, 7.5, 7.6)
    b.bloc("acier", -.17, .17, -3.0, -2.2, 7.47, 7.6)
    b.bloc("lumiere", -.13, .13, -2.95, -2.25, 7.43, 7.47)
    b.objets({"acier": acier(), "lumiere": mat("lumiere", "ffe3b0", lueur=1)})
    exporter("lampadaire")

    vider()                                   # feu tricolore, potence vers -X
    b = Maillage()
    cyl(b, "acier", 0, 0, 0, 6.2, .1)
    b.bloc("acier", -5.2, 0, -.06, .06, 5.9, 6.03)
    couleurs = {"rouge": "ff2a1a", "orange": "ffa114", "vert": "22ff88"}
    for x in (-4.8, -.35):
        z = 5.0 if x < -1 else 2.7
        b.bloc("acier", x - .2, x + .2, -.14, .16, z - .1, z + 1.05)
        for i, c in enumerate(("vert", "orange", "rouge")):
            b.repere = ((x, -.15), (1, 0), (0, -1))
            zc = z + .15 + i * .32
            b.poly(c, [(.12 * math.cos(q * math.tau / 12), zc + .12 * math.sin(q * math.tau / 12), 0) for q in range(12)])
    b.objets({"acier": acier(), **{c: mat(c, h, lueur=1) for c, h in couleurs.items()}})
    exporter("feu_tricolore")

    vider()                                   # banc, face vers -Y
    b = Maillage()
    for x in (-.8, .8):
        b.bloc("acier", x - .03, x + .03, -.25, .25, 0, .42)
        b.bloc("acier", x - .03, x + .03, .2, .26, .4, .88)
    for k in range(5):
        b.bloc("bois", -1, 1, -.27 + k * .1, -.19 + k * .1, .42, .46)
    for k in range(3):
        b.bloc("bois", -1, 1, .18, .21, .54 + k * .12, .63 + k * .12)
    b.objets({"acier": acier(), "bois": mat("bois", "8a5a36", .7)})
    exporter("banc")

    vider()                                   # parasol et transats
    b = Maillage()
    cyl(b, "blanc", 0, 0, 0, 2.5, .03, 6)
    v, f = b.p.setdefault("toile", ([], []))
    v.append((0, 0, 2.6))
    v.extend((1.5 * math.cos(k * math.tau / 8), 1.5 * math.sin(k * math.tau / 8), 2.1) for k in range(8))
    f.extend((0, 1 + k, 1 + (k + 1) % 8) for k in range(8))
    for x in (-.95, .95):
        b.bloc("blanc", x - .33, x + .33, -1.2, .4, .28, .36)
        b.repere = ((x, 0), (1, 0), (0, -1))
        b.poly("blanc", [(-.33, .32, -.4), (.33, .32, -.4), (.33, .95, -.95), (-.33, .95, -.95)])
        b.poly("blanc", [(-.33, .95, -.98), (.33, .95, -.98), (.33, .32, -.43), (-.33, .32, -.43)])
        for y in (-1.1, .3):
            b.bloc("blanc", x - .3, x + .3, y - .03, y + .03, 0, .3)
    b.objets({"blanc": blanc(), "toile": mat("toile", "ffffff", .9)})
    exporter("parasol")

    vider()                                   # poste de surveillance de plage
    b = Maillage()
    for x in (-1.3, 1.3):
        for y in (-1.3, 1.3):
            b.bloc("blanc", x - .09, x + .09, y - .09, y + .09, 0, 1.6)
    b.bloc("blanc", -2, 2, -2.3, 2, 1.6, 1.75)
    b.bloc("cabine", -1.4, 1.4, -1.0, 1.6, 1.75, 2.75)
    for x in (-1.35, 1.35):
        for y in (-.95, 1.55):
            b.bloc("blanc", x - .06, x + .06, y - .06, y + .06, 2.75, 3.9)
    b.bloc("toile", -1.9, 1.9, -1.6, 2.1, 3.9, 4.05)
    b.bloc("blanc", -1.2, 1.2, -.9, 1.5, 4.05, 4.25)
    for i in range(8):
        b.bloc("blanc", -.6, .6, -2.4 - i * .34, -2.1 - i * .34, 1.5 - i * .2, 1.6 - i * .2)
    b.objets({"blanc": blanc(), "cabine": mat("cabine", "49b6b0", .7), "toile": mat("toile", "f2795b", .8)})
    exporter("poste_plage")


def scans(source):
    """Objets photogrammétriques Poly Haven (CC0), allégés pour le temps réel."""
    cibles = {"fire_hydrant": 2500, "metal_trash_can": 2500, "planter_box_01": 3000,
              "utility_box_01": 2500, "shrub_03": 5000, "potted_plant_04": 4000, "outdoor_table_chair_set_01": 7000,
              "water_manhole_cover": 800, "concrete_road_barrier_02": 500, "trashbag": 1500}
    for nom, cible in cibles.items():
        vider()
        bpy.ops.import_scene.gltf(filepath=str(Path(source) / nom / f"{nom}.gltf"))
        objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        if nom in ("planter_box_01", "shrub_03", "trashbag", "metal_trash_can", "fire_hydrant", "potted_plant_04", "concrete_road_barrier_02"):   # lots de variantes : la plus grosse
            garde = max(objs, key=lambda o: o.dimensions.x * o.dimensions.y * max(o.dimensions.z, .1))
            objs = [garde]
        for o in list(bpy.context.scene.objects):
            if o not in objs:
                m = o.matrix_world.copy()
                bpy.data.objects.remove(o)
        tris = sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)
        for o in objs:
            if tris > cible:
                mod = o.modifiers.new("d", "DECIMATE")
                mod.ratio = cible / tris
        appliquer_modificateurs()
        if len(objs) > 1:
            joindre(objs)
        o = objs[0]
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        v = o.data.vertices
        lim = [(min(q.co[i] for q in v), max(q.co[i] for q in v)) for i in range(3)]
        cx, cy, bas = sum(lim[0]) / 2, sum(lim[1]) / 2, lim[2][0]
        for q in v:
            q.co.x -= cx
            q.co.y -= cy
            q.co.z -= bas
        o.name = nom
        for im in bpy.data.images:
            if im.size[0] > 512:
                im.scale(512, 512)
                im.pack()
        bpy.ops.export_scene.gltf(filepath=str(SORTIE / f"scan_{nom}.glb"), export_format="GLB",
                                  export_yup=True, export_image_format="JPEG" if nom not in ("shrub_03", "potted_plant_04") else "AUTO")
        print("scan", nom, tris, "->", len(o.data.polygons), [round(b - a, 2) for a, b in lim], flush=True)


# ---------------------------------------------------------------- plan (repère du jeu : x, z)
def plan():
    alea = random.Random(77)
    obst, lampes, bats, objs, garees = [], [], [], {}, []
    centres = [-DEMI + ROUTE + BLOC / 2 + i * PAS for i in range(N)]
    rues = [-DEMI + ROUTE / 2 + i * PAS for i in range(N + 1)]

    def pose(nom, x, z, rot=0.0, ech=1.0, r=0.0):
        objs.setdefault(nom, []).append([round(x, 2), round(z, 2), round(rot, 3), round(ech, 3)])
        if r:
            obst.append([round(x, 2), round(z, 2), r, r])

    def bat(nom, x, z, tourne=0):
        dx, dy = BATIMENTS[nom][:2]
        if tourne % 2:
            dx, dy = dy, dx
        bats.append([nom, round(x, 2), round(z, 2), tourne, alea.randrange(8)])
        obst.append([round(x, 2), round(z, 2), dx / 2, dy / 2])

    petits, grands = ["azur", "briques", "vigie", "bureaux", "azur", "briques"], ["corail", "atelier", "terrasses", "siege"]
    parcs = {(1, 3), (3, 1)}
    for i, cx in enumerate(centres):
        for j, cz in enumerate(centres):
            for k in range(4):                # mobilier de trottoir, côté par côté
                a = k * math.pi / 2
                ux, uz, nx, nz = round(math.cos(a)), -round(math.sin(a)), round(math.sin(a)), round(math.cos(a))

                def bord(t, d=22.1):
                    return cx + ux * t + nx * d, cz + uz * t + nz * d
                for t in (-13, 13):
                    x, z = bord(t)
                    pose("lampadaire", x, z, a, 1, .12)
                    lampes.append([round(x + nx * 2.6, 2), round(z + nz * 2.6, 2)])
                garage = (i, j) == (2, 2) and k == 0
                if not garage:
                    for t in (-6.5, 6.5):
                        x, z = bord(t)
                        pose(alea.choice(("palmier_royal", "palmier_penche")), x, z, alea.uniform(0, 6.28), alea.uniform(.85, 1.15), .25)
                    x, z = bord(alea.choice((-16.5, 16.5)))
                    pose("scan_fire_hydrant", x, z, a, 1, .2)
                    x, z = bord(alea.choice((-10, 10)))
                    pose("scan_metal_trash_can", x, z, a, 1, .3)
                    if alea.random() < .5:
                        x, z = bord(0, 21.9)
                        pose("banc", x, z, a, 1, .5)
                    for t in (-15, -9, -3, 3, 9, 15):       # stationnement
                        if alea.random() < .1:
                            x, z = bord(t, 24.35)
                            # sens de circulation à droite : la voiture longe le trottoir
                            garees.append([round(x, 2), round(z, 2), round(a + math.pi / 2, 3)])
                x, z = bord(alea.uniform(-11, 11), 26.5)
                pose("scan_water_manhole_cover", x, z, alea.random() * 6)
            if (i, j) == (2, 2):
                for x, z, dx, dz in ((cx, cz - 13, 11, .5), (cx - 11, cz - 7, .5, 6.5), (cx + 11, cz - 7, .5, 6.5)):
                    obst.append([x, z, dx, dz])
                for s in (-1, 1):
                    pose("scan_utility_box_01", cx + s * 12.6, cz - 6, s * math.pi / 2, 1, .5)
                    for t in (-15, 0):
                        pose("palmier_royal", cx + s * 17, cz + t, alea.random() * 6, 1.1, .25)
                continue
            if (i, j) in parcs:
                for _ in range(16):
                    x, z = alea.uniform(-16, 16), alea.uniform(-16, 16)
                    if min(abs(x), abs(z)) > 3:
                        pose(alea.choice(("palmier_royal", "palmier_penche")), cx + x, cz + z, alea.random() * 6, alea.uniform(.8, 1.25), .25)
                for _ in range(26):
                    x, z = alea.uniform(-16.5, 16.5), alea.uniform(-16.5, 16.5)
                    if min(abs(x), abs(z)) > 2.6:
                        pose("scan_shrub_03", cx + x, cz + z, alea.random() * 6, alea.uniform(2, 4))
                for s in (-1, 1):
                    pose("banc", cx + s * 5, cz + 2.6, 0, 1, .5)
                continue
            forme = (i * 2 + j * 3 + i * j) % 4
            if forme == 0:                    # tour et parvis planté
                bat(alea.choice(("prisme", "miroir")), cx, cz, 0)
                for s in (-1, 1):
                    for t in (-1, 1):
                        pose("palmier_royal", cx + s * 14.5, cz + t * 14.5, alea.random() * 6, 1.2, .25)
                        pose("scan_planter_box_01", cx + s * 14.5, cz + t * 6, math.pi / 2, 1.3, .5)
                        pose("scan_shrub_03", cx + s * 14.5, cz + t * 11, 1, 3)
            elif forme == 1:                  # quatre immeubles
                for s in (-1, 1):
                    for t in (-1, 1):
                        bat(alea.choice(petits), cx + s * 10.5, cz + t * 10.5, 0 if t > 0 else 2)
            else:                             # deux barres et deux plots
                for t in (-1, 1):
                    s = t if forme == 2 else -t
                    bat(alea.choice(grands), cx - s * 7, cz + t * 10.5, 0 if t > 0 else 2)
                    bat(alea.choice(petits), cx + s * 11, cz + t * 10.5, 0 if t > 0 else 2)
            if forme != 0:
                for _ in range(2):            # terrasses de café, sacs et bacs dans l'allée
                    pose("scan_outdoor_table_chair_set_01", cx + alea.uniform(-12, 12), cz + 18.9, 0, 1)
                    pose("scan_potted_plant_04", cx + alea.uniform(-14, 14), cz + alea.choice((-1, 1)) * 18.1, 0, 3.4)
                pose("scan_utility_box_01", cx - 15, cz, 0, 1, .5)
                pose("scan_trashbag", cx - 13, cz + .8, 1, 1)
    # feux : à droite de chaque approche
    feux = []
    for a_, x in enumerate(rues):
        for b_, z in enumerate(rues):
            for fx, fz in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                if abs(x - fx * PAS) > DEMI or abs(z - fz * PAS) > DEMI:
                    continue
                px, pz = x - fx * 9.3 - fz * 9.3, z - fz * 9.3 + fx * 9.3
                feux.append([round(px, 2), round(pz, 2), round(math.atan2(-fx, -fz), 3), 0 if fz else 1])
                obst.append([round(px, 2), round(pz, 2), .12, .12])
    # promenade et plage (+x)
    z = -DEMI + 6
    while z < DEMI - 4:
        pose(alea.choice(("palmier_royal", "palmier_penche")), DEMI + 6.4, z, alea.random() * 6, alea.uniform(.95, 1.3), .25)
        if alea.random() < .6:
            pose("banc", DEMI + 4.2, z + 5, -math.pi / 2, 1, .5)
        z += 10
    for z in (-105, -20, 75):
        pose("poste_plage", DEMI + 30, z, math.pi / 2, 1, 2)
    for _ in range(46):
        x, z = DEMI + alea.uniform(14, 36), alea.uniform(-DEMI + 5, DEMI - 5)
        if min(abs(z - q) for q in (-105, -20, 75)) > 6:
            pose("parasol", x, z, math.pi / 2 + alea.uniform(-.2, .2))
    # ville lointaine, derrière les barrières
    noms = list(BATIMENTS)
    for rang, dist in enumerate((24, 52, 84)):
        for cote in range(3):
            t = -DEMI - 60
            while t < DEMI + (60 if cote == 0 else 0):
                nom = alea.choice(noms if rang else [n for n in noms if n not in ("prisme",)])
                if rang == 2:
                    nom = alea.choice(("prisme", "miroir", "vigie", "bureaux"))
                x, z = ((-DEMI - dist, t), (t, -DEMI - dist), (t, DEMI + dist))[cote]
                bats.append([nom, round(x, 2), round(z, 2), (1, 0, 2)[cote], alea.randrange(8)])
                t += BATIMENTS[nom][0 if cote else 1] + alea.uniform(5, 13) + rang * 9
    t = -DEMI + 2
    while t < DEMI:
        pose("scan_concrete_road_barrier_02", -DEMI, t, math.pi / 2, 1.6)
        for s in (-1, 1):
            pose("scan_concrete_road_barrier_02", t, s * DEMI, 0, 1.6)
        t += 2.6
    fin = DEMI + PLAGE
    obst += [[-DEMI, 0, .5, DEMI], [fin, 0, 1, DEMI + 2]]
    obst += [[PLAGE / 2, s * DEMI, DEMI + PLAGE / 2, .5] for s in (-1, 1)]
    return {"demi": DEMI, "rues": rues, "bloc": BLOC, "route": ROUTE, "plage": PLAGE, "obstacles": obst, "lampes": lampes,
            "batiments": bats, "objets": objs, "feux": feux, "garees": garees, "parcs": [[centres[i], centres[j]] for i, j in parcs]}


def sol(d):
    """Chaussée, trottoirs à angles arrondis, marquages, garage, promenade et plage."""
    vider()
    M = {n: mat(n, c, r) for n, c, r in (("bitume", "55585c", .9), ("trottoir", "b9b4aa", .9), ("bordure", "c9c5bb", .8),
         ("ligne_jaune", "e3a81c", .6), ("ligne_blanche", "e9e7e0", .6), ("herbe", "6f8f4a", 1), ("sable", "e6d3ac", 1),
         ("beton", "c8c3b8", .85), ("lointain", "8d8a80", 1), ("garage", "4a5258", .6))}
    M["enseigne"] = mat("enseigne", "ffb15a", lueur=1)
    M["neon"] = mat("neon", "e9f1ff", lueur=1)
    b = Maillage()

    def plat(m, x0, x1, y0, y1, z):
        v, f = b.p.setdefault(m, ([], []))
        i = len(v)
        v += [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
        f.append((i, i + 1, i + 2, i + 3))

    def dalle(cx, cy, demi, rayon, z, m, cote):
        tour = []
        for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for q in range(7):
                a = k * math.pi / 2 + q * math.pi / 12
                tour.append((cx + sx * (demi - rayon) + rayon * math.cos(a), cy + sy * (demi - rayon) + rayon * math.sin(a)))
        v, f = b.p.setdefault(m, ([], []))
        i, n = len(v), len(tour)
        v += [(x, y, z) for x, y in tour]
        f.append(tuple(range(i, i + n)))
        if cote:
            v, f = b.p.setdefault(cote, ([], []))
            i = len(v)
            v += [(x, y, 0) for x, y in tour] + [(x, y, z) for x, y in tour]
            f += [(i + k, i + (k + 1) % n, i + n + (k + 1) % n, i + n + k) for k in range(n)]

    rues = d["rues"]
    plat("bitume", -DEMI, DEMI, -DEMI, DEMI, 0)
    for x0, x1, y0, y1 in ((-700, -DEMI, -700, 700), (-DEMI, DEMI + 16, DEMI, 700), (-DEMI, DEMI + 16, -700, -DEMI)):
        plat("lointain", x0, x1, y0, y1, -.02)
    centres = [r + PAS / 2 for r in rues[:-1]]
    for cx in centres:
        for cy in centres:
            dalle(cx, cy, BLOC / 2, 4, .14, "bordure", "bordure")
            dalle(cx, cy, BLOC / 2 - .28, 3.75, .145, "trottoir", None)
    for px, pz in d["parcs"]:
        for sx in (-1, 1):
            for sy in (-1, 1):
                dalle(px + sx * 9.5, -pz + sy * 9.5, 8, 2, .2, "herbe", "bordure")
    z = .008
    for r in rues:
        for a, c in zip(rues, rues[1:]):
            t0, t1 = a + 12.5, c - 12.5
            for s in (-1, 1):
                plat("ligne_jaune", r + s * .16 - .06, r + s * .16 + .06, t0, t1, z)
                plat("ligne_jaune", t0, t1, r + s * .16 - .06, r + s * .16 + .06, z)
                t = t0
                while t < t1 - 2:             # bord de stationnement en tirets
                    plat("ligne_blanche", r + s * 5.5 - .05, r + s * 5.5 + .05, t, t + 1.8, z)
                    plat("ligne_blanche", t, t + 1.8, r + s * 5.5 - .05, r + s * 5.5 + .05, z)
                    t += 3.6
            for q in (a, c):                  # lignes d'arrêt
                s = 1 if q == a else -1
                lo, hi = sorted((0, -s * 5.4))
                plat("ligne_blanche", r + lo, r + hi, q + s * 12.3 - .2, q + s * 12.3 + .2, z)
                lo, hi = sorted((0, s * 5.4))
                plat("ligne_blanche", q + s * 12.3 - .2, q + s * 12.3 + .2, r + lo, r + hi, z)
        for q in rues:                        # passages piétons
            for k in range(-6, 7):
                for s in (-1, 1):
                    if abs(q + s * 10) < DEMI - 2:
                        plat("ligne_blanche", r + k * 1.1 - .28, r + k * 1.1 + .28, q + s * 10 - 1.3, q + s * 10 + 1.3, z)
                        plat("ligne_blanche", q + s * 10 - 1.3, q + s * 10 + 1.3, r + k * 1.1 - .28, r + k * 1.1 + .28, z)
    # garage ouvert vers +z (soit -Y ici)
    b.bloc("beton", -11.5, 11.5, 12.5, 13.5, 0, 6)
    for s in (-1, 1):
        b.bloc("beton", s * 11 - .5, s * 11 + .5, .5, 12.6, 0, 6)
        b.bloc("neon", s * 5 - .08, s * 5 + .08, 2, 11, 5.86, 5.95)
        for k in range(3):
            b.bloc("garage", s * 10.45 - .1, s * 10.45 + .1, 2 + k * 3.4, 4.6 + k * 3.4, .2, 2.3)
    b.bloc("garage", -12, 12, -.4, 13.8, 6, 6.5)
    b.bloc("beton", -12, 12, -.6, -.3, 5.7, 7.3)
    for k in range(4):
        b.bloc("garage", -9 + k * 5, -6 + k * 5, 11.9, 12.5, .1, 1.1)
    # promenade, muret, plage en pente
    plat("bordure", DEMI, DEMI + 9, -DEMI, DEMI, .05)
    plat("trottoir", DEMI + .3, DEMI + 9, -DEMI, DEMI, .06)
    v, f = b.p.setdefault("sable", ([], []))
    alea, nx, ny = random.Random(5), 26, 90
    i0 = len(v)
    for i in range(nx + 1):
        for j in range(ny + 1):
            t = i / nx
            x, y = DEMI + 9 + t * (PLAGE + 25), -DEMI - 90 + j * (2 * DEMI + 180) / ny
            haut = .05 if t < .62 else .05 - (t - .62) * 8
            v.append((x, y, haut + (alea.uniform(-.05, .02) if 0 < i else 0)))
    for i in range(nx):
        for j in range(ny):
            a = i0 + i * (ny + 1) + j
            f.append((a, a + ny + 1, a + ny + 2, a + 1))
    b.objets(M)
    texte("GARAGE NITRO", 1.0, 0, -.62, 6.1, 0, M["enseigne"])
    fusionner()
    exporter("ville")


if __name__ == "__main__":
    quoi = sys.argv[1] if len(sys.argv) > 1 else "tout"
    if quoi in ("batiments", "tout"):
        for nom, spec in BATIMENTS.items():
            batiment(nom, *spec)
            print("bat", nom, flush=True)
    if quoi in ("nature", "tout"):
        palmier("palmier_royal", 8.2, .25, 24, 1)
        palmier("palmier_penche", 6.4, 1.3, 21, 2)
        palmier("palmier_royal_loin", 8.2, .25, 20, 1, True)
        palmier("palmier_penche_loin", 6.4, 1.3, 18, 2, True)
        mobilier()
        d = plan()
        sol(d)
        (SORTIE / "ville.json").write_text(json.dumps(d, separators=(",", ":")))
        print("plan", len(d["batiments"]), "bat", {k: len(x) for k, x in d["objets"].items()}, len(d["garees"]), "garées")
    if quoi == "scans":                       # python ville.py scans <dossier des modèles Poly Haven>
        scans(sys.argv[2])
