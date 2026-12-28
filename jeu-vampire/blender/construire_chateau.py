"""Modélise le château de Glencairn et ses personnages, puis exporte le tout.

    python construire_chateau.py [--rendu]        (module pip `bpy`)
    blender -b -P construire_chateau.py -- --rendu (Blender installé)

Sorties : ../assets/chateau.glb, personnages.glb, niveau.json, chateau.blend
Repère du jeu : x vers l'est, z vers le sud, y vers le haut.
Dans Blender, (x, z, hauteur) devient (x, -z, hauteur).
"""
import bpy, bmesh, json, math, os, random, sys
from mathutils import Vector, Matrix

random.seed(31)
ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.join(ICI, "..", "assets")
os.makedirs(SORTIE, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)

H = 5.0      # hauteur des murs
PI_ = math.pi
E = 0.8      # épaisseur des murs
ETAGE = 5.4  # hauteur du plancher de l'étage
DY = 0.0     # décalage vertical de ce qu'on construit : 0 au rez-de-chaussée, ETAGE à l'étage
MERLONS = False  # créneaux : seulement en haut des murs extérieurs
MATS = {}
MURS, OBSTACLES, TORCHES, FLAMMES = [], [], [], []
SALLES_, DALLES_, TABLEAUX = [], [], []  # planchers et toits (x0, z0, x1, z1, bas, haut), tableaux peints par le jeu
OBJETS = []  # modèles réalistes (assets/objets) posés par le jeu


def mat(nom, rgb, rugosite=0.85, metal=0.0, lueur=0.0):
    if nom not in MATS:
        m = bpy.data.materials.new(nom)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        lin = [(c / 255) ** 2.2 for c in rgb]
        b.inputs["Base Color"].default_value = (*lin, 1)
        b.inputs["Roughness"].default_value = rugosite
        b.inputs["Metallic"].default_value = metal
        if lueur:
            b.inputs["Emission Color"].default_value = (*lin, 1)
            b.inputs["Emission Strength"].default_value = lueur
        MATS[nom] = m
    return MATS[nom]


# pierre = moellons des murs ; taille = pierre taillée (angles, arcs, encadrements)
MOELLON = mat("pierre", (104, 100, 98))
PIERRES = [MOELLON] + [mat(f"taille{i}", c) for i, c in enumerate(
    [(112, 108, 106), (128, 120, 112), (100, 100, 104)])]
DALLES = [mat(f"dalle{i}", c) for i, c in enumerate(
    [(62, 58, 60), (72, 66, 64), (54, 52, 58)])]
BOIS = mat("bois", (86, 50, 28), 0.7)
BOIS_F = mat("bois_fonce", (48, 28, 20), 0.6)
FER = mat("fer", (58, 58, 66), 0.4, 0.8)
ACIER = mat("acier", (150, 155, 165), 0.3, 0.9)
OR = mat("or", (200, 160, 64), 0.3, 1.0)
ROUGE = mat("velours", (128, 12, 22), 0.9)
SANG = mat("sang", (150, 0, 14), 0.1, 0.0, 0.25)
SANG_F = mat("sang_sombre", (92, 0, 7), 0.07)  # flaques, bain, filets : sombre et brillant
TAPIS = mat("tapis", (78, 7, 13), 0.95)
TENTURE = mat("tenture", (96, 8, 15), 0.9)
GALON = mat("galon", (150, 112, 46), 0.65, 0.25)
BRONZE = mat("bronze", (74, 54, 28), 0.5, 0.85)
VERT = mat("tartan_vert", (26, 70, 46))
BLEU = mat("tartan_bleu", (24, 34, 72))
JAUNE = mat("tartan_or", (190, 150, 60))
NOIR = mat("noir", (14, 12, 16), 0.6)
PEAU = mat("peau_pale", (214, 208, 214), 0.5)
CHAIR = mat("chair", (196, 140, 108), 0.7)
CIRE = mat("cire", (226, 214, 180), 0.5)
FLAMME = mat("flamme", (255, 150, 40), 1, 0, 6)
YEUX = mat("yeux", (255, 20, 20), 1, 0, 8)
BLANC = mat("croc", (245, 242, 232), 0.3)
VITRAIL = [mat(f"vitrail{i}", c, 0.2, 0, 1.6) for i, c in enumerate(
    [(150, 20, 40), (30, 60, 160), (180, 130, 30), (90, 30, 130)])]
FOURRURE = mat("fourrure", (70, 58, 52), 1)
ROSE = mat("rose", (190, 120, 120))


def objet(nom, bm, materiau, lisse=False):
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(materiau)
    for p in me.polygons:
        p.use_smooth = lisse
    o = bpy.data.objects.new(nom, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def P(x, y, z):
    """Point du repère jeu (y = hauteur) vers Blender."""
    return Vector((x, -z, y + DY))


def boite(x, y, z, lx, ly, lz, m, rz=0.0, biseau=0.0, nom="b"):
    """Boîte centrée en (x,y,z), tailles lx (est), ly (haut), lz (sud)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(lx, lz, ly), verts=bm.verts)
    if biseau:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=biseau,
                        segments=1, affect="EDGES")
    o = objet(nom, bm, m)
    o.location = P(x, y, z)
    o.rotation_euler.z = rz
    return o


def cyl(x, y, z, r, h, m, r2=None, seg=12, nom="c", lisse=False):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r,
                          radius2=r if r2 is None else r2, depth=h)
    o = objet(nom, bm, m, lisse)
    o.location = P(x, y, z)
    return o


def boule(x, y, z, r, m, echelle=(1, 1, 1), nom="s", sub=2):
    """echelle = (est, haut, sud)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    bmesh.ops.scale(bm, vec=(echelle[0], echelle[2], echelle[1]), verts=bm.verts)
    o = objet(nom, bm, m, True)
    o.location = P(x, y, z)
    return o


def poly(points, m, nom="p"):
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(P(*p)) for p in points])
    return objet(nom, bm, m)


def joindre(objs, nom, origine=(0, 0, 0)):
    """Fusionne des objets en un seul, origine placée au point donné."""
    bpy.context.view_layer.update()
    bm = bmesh.new()
    mats, copies = [], []
    o0 = P(*origine)
    for o in objs:
        me = o.data.copy()
        me.transform(Matrix.Translation(-o0) @ o.matrix_world)
        idx = []
        for m in o.data.materials:
            if m not in mats:
                mats.append(m)
            idx.append(mats.index(m))
        for p in me.polygons:
            p.material_index = idx[p.material_index]
        bm.from_mesh(me)
        copies.append(me)
    bpy.data.batch_remove(copies)
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    bpy.data.batch_remove(objs)  # un par un, Blender parcourt toute la scène à chaque fois
    res = bpy.data.objects.new(nom, me)
    res.location = o0
    bpy.context.scene.collection.objects.link(res)
    return res


def obstacle(x, z, lx, lz, h):
    OBSTACLES.append([round(x - lx / 2, 2), round(z - lz / 2, 2),
                      round(x + lx / 2, 2), round(z + lz / 2, 2), round(h + DY, 2), DY])


def objet3d(nom, x, y, z, ry=0.0, s=1.0, bloc=None):
    """Place un modèle réaliste ; s = échelle ou (est, haut, sud) ; bloc = emprise au sol."""
    s = list(s) if isinstance(s, (tuple, list)) else [s, s, s]
    OBJETS.append({"id": nom, "p": [round(x, 3), round(y + DY, 3), round(z, 3)], "r": round(ry, 3), "s": s})
    if bloc:
        obstacle(x, z, bloc[0], bloc[1], bloc[2])


# ---------------------------------------------------------------- OUTILS DE MAÇONNERIE
def prisme(pts, pos, d0, d1, m, nom="pr"):
    """Extrude un contour 2D (u, v) entre les profondeurs d0 et d1 ; pos(u, v, d) -> point du jeu."""
    bm = bmesh.new()
    a = [bm.verts.new(P(*pos(u, v, d0))) for u, v in pts]
    b = [bm.verts.new(P(*pos(u, v, d1))) for u, v in pts]
    n = len(pts)
    bm.faces.new(a)
    bm.faces.new(b)
    for i in range(n):
        bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return objet(nom, bm, m)


def arc_brise(demi, montee, n):
    """Moitié droite d'un arc brisé, de la naissance (demi, 0) à la pointe (0, montee)."""
    cx = (demi * demi - montee * montee) / (2 * demi)
    r, fin = demi - cx, math.atan2(montee, -cx)
    pts = [(cx + r * math.cos(fin * i / n), r * math.sin(fin * i / n)) for i in range(n + 1)]
    pts[-1] = (0.0, montee)
    return pts, (cx, 0.0)


def claveaux(pos, demi, naissance, montee, ep, d0, d1, m, n=7):
    """Les pierres en coin qui forment l'arc."""
    arc, (cx, _) = arc_brise(demi, montee, n)
    res = []
    for s in (1, -1):
        for i in range(n):
            coin = []
            for (u, v), k in ((arc[i], 0), (arc[i + 1], 0), (arc[i + 1], 1), (arc[i], 1)):
                du, dv = u - cx, v
                l = math.hypot(du, dv)
                e = ep * k * (1.12 if i % 2 else 1.0)
                coin.append((s * max(0.0, u + du / l * e), naissance + v + dv / l * e))
            joint = 0.006 * (i % 2)
            res.append(prisme(coin, pos, d0 - joint, d1 + joint, m))
    return res


# ---------------------------------------------------------------- MURS
def outils_mur(ax, az, bx, bz):
    horiz = az == bz
    a, b = (ax, bx) if horiz else (az, bz)
    fixe = az if horiz else ax

    def pos(c, y, d=0.0):  # c = le long du mur, d = à travers
        return (c, y, fixe + d) if horiz else (fixe + d, y, c)

    def bloc(c, y, long, haut, ep, m, biseau=0.03, d=0.0):
        x, yy, z = pos(c, y, d)
        return (boite(x, yy, z, long, haut, ep, m, biseau=biseau) if horiz
                else boite(x, yy, z, ep, haut, long, m, biseau=biseau))

    return horiz, a, b, fixe, pos, bloc


def couronnement(a, b, bloc):
    """Corniche en pierre taillée et créneaux."""
    c = a
    while c < b - 0.01:
        long = min(random.uniform(0.9, 1.5), b - c)
        bloc(c + long / 2, H - 0.09, long - 0.015, 0.18, E + 0.2, PIERRES[1])
        c += long
    if not MERLONS:
        return []
    res, c = [], a + 0.3
    while c < b - 0.7:
        res.append(bloc(c + 0.35, H + 0.24, 0.7, 0.48, E - 0.06, MOELLON, 0.02))
        res.append(bloc(c + 0.35, H + 0.54, 0.84, 0.12, E + 0.08, PIERRES[2], 0.04))
        c += 1.45
    return res


def enregistrer(avant, centre, rect, collision):
    nom = f"mur_{len(MURS):02d}"
    joindre([o for o in bpy.context.scene.collection.objects if o not in avant], nom, centre)
    MURS.append({"nom": nom, "rect": [round(v, 2) for v in rect], "bloque": collision, "y": DY, "m": MERLONS})


def troncon(ax, az, bx, bz):
    """Mur plein : moellons, soubassement, corniche, chaînes d'angle et créneaux."""
    avant = set(bpy.context.scene.collection.objects)
    horiz, a, b, fixe, pos, bloc = outils_mur(ax, az, bx, bz)
    bloc((a + b) / 2, H / 2, b - a, H, E, MOELLON, 0)
    c = a
    while c < b - 0.01:  # soubassement
        long = min(random.uniform(0.8, 1.4), b - c)
        bloc(c + long / 2, 0.2, long - 0.02, 0.4, E + 0.16, PIERRES[3], 0.05)
        c += long
    for bout, sens in ((a, 1), (b, -1)):  # chaînes d'angle harpées
        for r in range(10):
            long = 0.62 if r % 2 else 0.38
            bloc(bout + sens * long / 2, 0.4 + r * 0.45 + 0.22, long, 0.43,
                 E + 0.09 + 0.012 * (r % 2), PIERRES[1 + r % 2], 0.035)
    couronnement(a, b, bloc)
    milieu = (a + b) / 2
    centre = (milieu, 0, fixe) if horiz else (fixe, 0, milieu)
    rect = ([a, fixe - E / 2, b, fixe + E / 2] if horiz else [fixe - E / 2, a, fixe + E / 2, b])
    enregistrer(avant, centre, rect, True)


def mur(ax, az, bx, bz, porte=False):
    if not porte:
        troncon(ax, az, bx, bz)
        return
    horiz, a, b, fixe, pos, bloc = outils_mur(ax, az, bx, bz)
    m, d = (a + b) / 2, 1.8
    pt = (lambda c: (c, az)) if horiz else (lambda c: (ax, c))
    troncon(*pt(a), *pt(m - d))
    troncon(*pt(m + d), *pt(b))
    # passage en arc brisé : tympan plein au-dessus, claveaux autour
    avant = set(bpy.context.scene.collection.objects)
    naissance, montee = 2.4, 2.0
    arc, _ = arc_brise(d, montee, 10)
    contour = ([(-u, naissance + v) for u, v in arc] +
               [(u, naissance + v) for u, v in arc[-2::-1]] + [(d, H), (-d, H)])
    prisme(contour, lambda u, v, p: pos(m + u, v, p), -E / 2, E / 2, MOELLON)
    claveaux(lambda u, v, p: pos(m + u, v, p), d, naissance, montee, 0.36,
             -E / 2 - 0.07, E / 2 + 0.07, PIERRES[2])
    for s in (-1, 1):  # impostes
        bloc(m + s * (d + 0.08), naissance - 0.09, 0.44, 0.18, E + 0.2, PIERRES[1], 0.04)
    couronnement(m - d, m + d, bloc)
    centre = (m, 0, fixe) if horiz else (fixe, 0, m)
    rect = ([m - d, fixe - E / 2, m + d, fixe + E / 2] if horiz
            else [fixe - E / 2, m - d, fixe + E / 2, m + d])
    enregistrer(avant, centre, rect, False)


mur(-30, -27, -12, -27); mur(-12, -27, 12, -27)
mur(-30, -9, -12, -9, True); mur(-12, -9, 12, -9, True); mur(12, -9, 30, -9, True)
mur(-30, 9, -19, 9); mur(-19, 9, -12, 9, True)  # la bibliothèque donne sur la cuisine
mur(-12, 9, 12, 9, True); mur(12, 9, 30, 9)
mur(-7, 21, 7, 21, True); mur(-7, 9, -7, 21, True); mur(7, 9, 7, 21, True)
mur(-19, 21, -7, 21); mur(7, 21, 19, 21); mur(-19, 9, -19, 21); mur(19, 9, 19, 21)
mur(-30, -27, -30, -9); mur(-30, -9, -30, 9, True)  # grande porte à l'ouest
mur(30, -9, 30, 9)
for x in (-12, 12):
    mur(x, -27, x, -9, True); mur(x, -9, x, 9, True)
MERLONS = True  # la cour reste à ciel ouvert
mur(12, -27, 30, -27); mur(30, -27, 30, -9)
MERLONS = False

# tours d'angle à poivrière
for x, z in [(-30, -27), (30, -27), (-30, 9), (30, 9), (-19, 21), (19, 21)]:
    h = 11.5 if abs(z) != 21 else 8.4
    cyl(x, h / 2, z, 1.7, h, PIERRES[0], seg=14)
    cyl(x, h + 0.2, z, 2.0, 0.5, PIERRES[2], seg=14)
    cyl(x, h + 2.4, z, 2.05, 4.0, BLEU, r2=0.02, seg=14)
    for k in range(4):  # meurtrières éclairées
        a = k * math.pi / 2 + 0.5
        boite(x + math.sin(a) * 1.68, h - 1.6, z + math.cos(a) * 1.68, 0.16, 0.9, 0.16, FLAMME, rz=a)
    obstacle(x, z, 2.8, 2.8, h + 2)

# ---------------------------------------------------------------- SOLS
def dallage(x0, z0, x1, z1, taille=1.5, fosse=False):
    x = x0
    while x < x1 - 0.01:
        lx = min(taille, x1 - x)
        z = z0
        while z < z1 - 0.01:
            lz = min(taille, z1 - z)
            boite(x + lx / 2, -0.15 + random.uniform(-0.015, 0.015), z + lz / 2,
                  lx - 0.04, 0.3, lz - 0.04, random.choice(DALLES))
            z += lz
        x += lx


for r in [(-30, -27, -12, -9), (-12, -27, 12, -9), (-30, -9, -12, 9),
          (-12, -9, 12, 9), (12, -9, 30, 9), (-19, 9, -7, 21), (-7, 9, 7, 21), (7, 9, 19, 21)]:
    dallage(*r)
# cour nord-est : deux corniches et un gouffre
CORNICHES = [[12, -27, 16, -9], [16, -13, 30, -9]]
for c in CORNICHES:
    dallage(*c)
GOUFFRE = [16, -27, 30, -13]
boite(23, -6.2, -20, 14, 0.2, 14, mat("abime", (8, 14, 30), 0.1))
for x in (15.9, 30.1):  # parois
    boite(x, -3.25, -20, 0.2, 6.3, 14.4, MOELLON)
for z in (-27.1, -12.9):
    boite(23, -3.25, z, 14.4, 6.3, 0.2, MOELLON)
for _ in range(26):
    x, z = random.uniform(17, 29), random.uniform(-26, -14)
    h = random.uniform(1.5, 4.5)
    cyl(x, -6 + h / 2, z, random.uniform(0.3, 0.9), h, PIERRES[3], r2=0.05, seg=6)


# ---------------------------------------------------------------- DÉCOR
def clore(nom):
    """Fusionne tout ce qui vient d'être posé en un seul décor de pièce, pour que le jeu n'affiche que ce qui est en vue."""
    neufs = [o for o in bpy.context.scene.collection.objects if not o.name.startswith(("mur_", "z_"))]
    if neufs:
        garde = globals()["DY"]
        globals()["DY"] = 0.0
        joindre(neufs, "z_" + nom)
        globals()["DY"] = garde


clore("sols")


def flamme(x, y, z, h):
    """Flamme animée par le jeu ; (x, y, z) = sa base."""
    FLAMMES.append([round(x, 3), round(y + DY, 3), round(z, 3), round(h, 3)])


def torche(x, z, nx, nz, y=2.7):
    """Torche murale ; (nx,nz) = direction qui s'éloigne du mur."""
    px, pz = x + nx * 0.55, z + nz * 0.55
    boite(x + nx * 0.42, y - 0.18, z + nz * 0.42,
          0.05 if nx else 0.22, 0.5, 0.05 if nz else 0.22, FER, biseau=0.015)
    for dy in (-0.32, -0.02):
        boite(x + nx * 0.49, y + dy, z + nz * 0.49,
              0.16 if nx else 0.045, 0.045, 0.16 if nz else 0.045, FER)
        cyl(px, y + dy, pz, 0.085, 0.05, FER, seg=10)
    cyl(px, y - 0.06, pz, 0.045, 0.66, BOIS_F, r2=0.062, seg=8)
    cyl(px, y + 0.33, pz, 0.075, 0.18, NOIR, r2=0.11, seg=10)
    cyl(px, y + 0.41, pz, 0.116, 0.035, FER, seg=10)
    flamme(px, y + 0.38, pz, 0.55)
    TORCHES.append([round(px, 2), round(y + 0.55 + DY, 2), round(pz, 2)])


def banniere(x, z, horiz=True, y=3.0, larg=1.6, haut=2.6):
    """Bannière à motif tartan, plaquée sur un mur."""
    def bande(du, dy, lu, lh, m, ep):
        boite(x + (du if horiz else 0), y + dy, z + (0 if horiz else du),
              lu if horiz else ep, lh, ep if horiz else lu, m)
    bande(0, 0, larg, haut, VERT, 0.05)
    for du in (-0.45, 0.45):
        bande(du, 0, 0.28, haut, BLEU, 0.07)
    for dy in (-0.75, 0.15, 0.95):
        bande(0, dy, larg, 0.28, BLEU, 0.08)
    bande(0, 0, 0.06, haut, ROUGE, 0.1)
    for dy in (-0.3, 0.55):
        bande(0, dy, larg, 0.06, JAUNE, 0.1)
    bande(0, haut / 2 + 0.08, larg + 0.35, 0.1, OR, 0.14)


def pilier(x, z, H=5.0):
    boite(x, 0.2, z, 1.4, 0.4, 1.4, PIERRES[2], biseau=0.08)
    cyl(x, 0.55, z, 0.62, 0.3, PIERRES[1], r2=0.5, seg=16)
    cyl(x, H / 2, z, 0.44, H - 0.4, PIERRES[1], seg=16, lisse=False)
    for dx, dz in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        cyl(x + dx * 0.44, H / 2, z + dz * 0.44, 0.14, H - 0.6, PIERRES[2], seg=10)
    cyl(x, H - 0.48, z, 0.5, 0.36, PIERRES[2], r2=0.68, seg=16)
    boite(x, H - 0.15, z, 1.4, 0.3, 1.4, PIERRES[2], biseau=0.08)
    obstacle(x, z, 1.1, 1.1, H)


def armure(x, z, ry=0.0):
    boite(x, 0.25, z, 1.3, 0.5, 1.0, PIERRES[2], biseau=0.08)
    objet3d("gothic_statue", x, 0.5, z, ry, 0.95)
    obstacle(x, z, 1.4, 1.1, 2.5)


def bibliotheque(x, z, horiz=True, larg=3.0):
    lx, lz = (larg, 0.6) if horiz else (0.6, larg)
    boite(x, 1.7, z, lx, 3.4, lz, BOIS_F, biseau=0.05)
    livres = [ROUGE, VERT, BLEU, BOIS, JAUNE, NOIR]
    for face in (-1, 1):
        for e in range(4):
            u = -larg / 2 + 0.15
            while u < larg / 2 - 0.2:
                e_l = random.uniform(0.08, 0.2)
                h = random.uniform(0.45, 0.68)
                m = random.choice(livres)
                y = 0.25 + e * 0.8 + h / 2
                if horiz:
                    boite(x + u, y, z + face * 0.32, e_l - 0.02, h, 0.06, m)
                else:
                    boite(x + face * 0.32, y, z + u, 0.06, h, e_l - 0.02, m)
                u += e_l
    obstacle(x, z, lx + 0.1, lz + 0.2, 3.4)


def table(x, z, lx, lz):
    boite(x, 0.95, z, lx, 0.14, lz, BOIS, biseau=0.03)
    for dx in (-1, 1):
        for dz in (-1, 1):
            boite(x + dx * (lx / 2 - 0.2), 0.45, z + dz * (lz / 2 - 0.2),
                  0.18, 0.9, 0.18, BOIS_F)
    boite(x, 1.03, z, lx * 0.96, 0.02, lz * 0.4, ROUGE)
    objet3d("brass_goblets", x - lx / 4, 1.04, z, 0.4, 1.2)
    objet3d("brass_goblets", x + lx / 4, 1.04, z, 2.6, 1.2)
    objet3d("brass_candleholders", x, 1.04, z, 0, 0.85)
    for u in (-lx / 4, lx / 4):
        objet3d("dining_chair_02", x + u, 0, z - lz / 2 - 0.3, 0, 1.3)
        objet3d("dining_chair_02", x + u, 0, z + lz / 2 + 0.3, math.pi, 1.3)
    obstacle(x, z, lx, lz + 1.0, 1.1)


def tonneau(x, z, y=0.0):
    objet3d("wine_barrel_01", x, y, z, random.random() * 6.28, 1.6)
    if y == 0:
        obstacle(x, z, 1.15, 1.15, 1.4)


def lustre(x, z, y=4.95):
    """Suspendu à la poutre : y = point d'accroche."""
    objet3d("Chandelier_03", x, y, z, 0, 1.75)


# Grande salle : cheminée, trône, piliers, tables, armures, tartans
for x in (-7, 7):
    pilier(x, -4.9)          # porte le balcon
    pilier(x, 4.5, H=10.2)   # monte jusqu'à la charpente
BRAISE = mat("braise", (255, 70, 10), 1, 0, 3)


def cheminee(X, Z):
    """Grande cheminée adossée à un mur nord ; Z = face du mur."""
    def foyer(u, v, d):
        return (X + u, v, Z + d)


    boite(X, 1.05, Z + 0.05, 2.3, 2.1, 0.1, mat("suie", (10, 8, 8), 1))
    for s in (-1, 1):
        for r in range(4):
            boite(X + s * 1.45, r * 0.42 + 0.21, Z + 0.4, 0.56 + 0.06 * (r % 2), 0.41, 0.8,
                  PIERRES[1 + r % 2], biseau=0.04)
        boite(X + s * 1.45, 0.11, Z + 0.45, 0.74, 0.22, 0.92, PIERRES[3], biseau=0.04)
    claveaux(foyer, 1.17, 1.68, 0.62, 0.34, 0.0, 0.8, PIERRES[2], n=5)
    arc_f, _ = arc_brise(1.17, 0.62, 8)
    prisme([(-u, 1.68 + v) for u, v in arc_f] + [(u, 1.68 + v) for u, v in arc_f[-2::-1]] +
           [(1.7, 1.68), (1.7, 2.75), (-1.7, 2.75), (-1.7, 1.68)], foyer, 0.0, 0.62, MOELLON)
    boite(X, 2.86, Z + 0.48, 4.0, 0.22, 1.05, PIERRES[2], biseau=0.07)
    boite(X, 3.02, Z + 0.42, 3.7, 0.12, 0.92, PIERRES[1], biseau=0.04)
    boite(X, 0.04, Z + 0.75, 3.4, 0.08, 1.5, PIERRES[3], biseau=0.02)
    for _ in range(34):
        boule(X + random.uniform(-0.85, 0.85), 0.11, Z + 0.5 + random.uniform(-0.25, 0.3),
              random.uniform(0.04, 0.09), BRAISE if random.random() < 0.55 else NOIR, (1, 0.5, 1), sub=1)
    for dx, dz, ang, y in [(-0.35, Z + 0.55, 0.35, 0.2), (0.3, Z + 0.48, -0.45, 0.22), (0, Z + 0.65, 0.08, 0.33)]:
        b_ = cyl(X + dx, y, dz, 0.11, 1.15, BOIS_F, seg=9)
        b_.rotation_euler = (0, math.pi / 2, ang)
    for s in (-1, 1):  # chenets
        boite(X + s * 0.75, 0.3, Z + 0.88, 0.07, 0.6, 0.07, FER)
        boite(X + s * 0.75, 0.17, Z + 0.6, 0.06, 0.06, 0.6, FER)
        boule(X + s * 0.75, 0.66, Z + 0.88, 0.08, FER)
    for dx, dz, h in [(-0.55, Z + 0.5, 0.75), (-0.2, Z + 0.6, 1.15), (0.12, Z + 0.45, 1.3), (0.42, Z + 0.58, 0.9),
                      (0.68, Z + 0.48, 0.6), (-0.05, Z + 0.7, 0.7), (0.25, Z + 0.68, 0.55), (-0.4, Z + 0.65, 0.5)]:
        flamme(X + dx, 0.18, dz, h)
    obstacle(X, Z + 0.6, 3.7, 1.4, 3)
    TORCHES.append([X, round(1.2 + DY, 2), Z + 1.2])


cheminee(-7.2, -8.6)
# tête de cerf
boite(-7.2, 4.0, -8.5, 0.9, 1.0, 0.12, BOIS_F, biseau=0.2)
boule(-7.2, 4.0, -8.25, 0.25, FOURRURE, (1, 1.2, 1.2))
for s in (-1, 1):
    for dx, dy, ang in [(0.3, 0.35, 0.8), (0.6, 0.6, 0.5), (0.55, 0.9, -0.1), (0.85, 0.75, 0.9)]:
        cyl(-7.2 + s * dx, 4.0 + dy, -8.25, 0.04, 0.5, CIRE, seg=6).rotation_euler.y = s * ang
boite(0, 0.01, 0, 2.6, 0.04, 17, TAPIS)
for s in (-1, 1):
    boite(s * 1.15, 0.015, 0, 0.08, 0.04, 17, OR)
for x, z in [(-10.8, -7.6), (10.8, -7.6), (-6.4, 7.8), (6.4, 7.8)]:
    armure(x, z, 0 if z < 0 else math.pi)
banniere(5.5, -8.52); banniere(8.6, -8.52); 
banniere(-3.5, -8.52); banniere(3.5, -8.52)
for x, z, nx, nz in [(-11.6, -4, 1, 0), (11.6, -4, -1, 0),
                     (-4, 8.6, 0, -1), (4, 8.6, 0, -1)]:
    torche(x, z, nx, nz)
exec(open(os.path.join(ICI, "grande_salle.py")).read())
clore("hall")

# Crypte : cercueil, tombeaux, bougies
CERCUEIL = [0, 18]
boite(0, 0.2, 18, 2.0, 0.4, 3.1, PIERRES[2], biseau=0.08)


def hexa(y, h, ech, m):
    contour = [(-0.35, -1.3), (0.35, -1.3), (0.72, -0.55), (0.42, 1.4),
               (-0.42, 1.4), (-0.72, -0.55)]
    bm = bmesh.new()
    bas = [bm.verts.new(P(x * ech, 0, z * ech)) for x, z in contour]
    haut = [bm.verts.new(P(x * ech, h, z * ech)) for x, z in contour]
    bm.faces.new(bas); bm.faces.new(haut)
    for i in range(6):
        bm.faces.new((bas[i], bas[(i + 1) % 6], haut[(i + 1) % 6], haut[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = objet("cercueil", bm, m)
    o.location = P(0, y, 18)


hexa(0.4, 0.65, 1.0, BOIS_F)
hexa(1.05, 0.06, 0.82, SANG_F)
obstacle(0, 18, 1.6, 2.9, 1.1)
for x in (-2.6, 2.6):
    for z in (16.4, 19.2):
        cyl(x, 0.7, z, 0.06, 1.4, FER)
        cyl(x, 1.55, z, 0.09, 0.3, CIRE)
        flamme(x, 1.69, z, 0.22)
        obstacle(x, z, 0.3, 0.3, 1.8)
for x in (-5.2, 5.2):
    for z in (12.5, 17.5):
        boite(x, 0.5, z, 1.4, 1.0, 2.6, PIERRES[1], biseau=0.1)
        boite(x, 1.12, z, 1.6, 0.24, 2.8, PIERRES[2], biseau=0.08)
        boite(x, 1.28, z, 0.2, 0.1, 1.6, PIERRES[3])
        boite(x, 1.29, z - 0.3, 0.8, 0.1, 0.2, PIERRES[3])
        obstacle(x, z, 1.6, 2.8, 1.3)
torche(-6.6, 10.6, 1, 0); torche(6.6, 10.6, -1, 0); torche(-6.6, 20, 1, 0); torche(6.6, 20, -1, 0)
clore("crypte")

# Bibliothèque (ouest)
for x in (-27, -23, -19, -15):
    bibliotheque(x, -8.2)
    if x != -15:  # passage vers la cuisine
        bibliotheque(x, 8.2)
for x in (-25.5, -16.5):
    for z in (-3.6, 3.6):
        bibliotheque(x, z, True, 3.2)
LUTRIN = [-21, 0]
cyl(-21, 0.6, 0, 0.2, 1.2, BOIS_F)
boite(-21, 1.28, 0, 1.1, 0.12, 0.8, BOIS, biseau=0.03)
boite(-21, 1.38, 0, 0.9, 0.08, 0.6, TAPIS)
boite(-21, 1.43, 0, 0.8, 0.03, 0.52, CIRE)
obstacle(-21, 0, 1.1, 0.8, 1.4)
CANDELABRES = [[-26.5, 0], [-21, -5.5], [-15.5, 0], [-21, 5.5]]
for x, z in CANDELABRES:
    cyl(x, 0.08, z, 0.45, 0.16, OR, seg=10)
    cyl(x, 0.95, z, 0.06, 1.7, OR)
    boite(x, 1.75, z, 0.9, 0.07, 0.07, OR)
    for dx in (-0.4, 0, 0.4):
        cyl(x + dx, 1.95, z, 0.06, 0.32, CIRE, seg=8)
        flamme(x + dx, 2.1, z, 0.17)
    obstacle(x, z, 0.7, 0.7, 2.2)
torche(-29.6, -4, 1, 0); torche(-29.6, 4, 1, 0)
clore("biblio")

# Chapelle (est)
for x in (16.5, 19.5, 22.5):
    for z in (-5.2, 5.2):
        boite(x, 0.5, z, 0.7, 0.18, 4.2, BOIS, biseau=0.03)
        boite(x - 0.35, 0.95, z, 0.14, 0.9, 4.2, BOIS_F, biseau=0.03)
        for dz in (-2.1, 2.1):
            boite(x, 0.55, z + dz, 0.8, 1.1, 0.12, BOIS_F, biseau=0.03)
        obstacle(x, z, 0.9, 4.3, 1.4)
boite(14.8, 0.02, 0, 5.0, 0.04, 2.2, TAPIS)
boite(23.6, 0.02, 0, 12.4, 0.04, 2.2, TAPIS)
boite(28.2, 0.7, 0, 1.4, 1.4, 3.4, PIERRES[2], biseau=0.1)
boite(28.2, 1.43, 0, 1.5, 0.08, 3.6, TAPIS)
obstacle(28.2, 0, 1.5, 3.6, 1.5)
RELIQUE = [26.6, 0]
boite(29.5, 3.4, 0, 0.1, 2.0, 0.22, OR); boite(29.5, 3.9, 0, 0.1, 0.22, 1.1, OR)
torche(29.6, -2.8, -1, 0); torche(29.6, 2.8, -1, 0); torche(12.4, -4, 1, 0)
clore("chapelle")

# Cave à sang (nord-ouest)
for x in (-28.6, -27.2):
    for z in (-25.6, -24.2, -22.8):
        tonneau(x, z)
tonneau(-28.6, -24.9, 1.4); tonneau(-28.6, -23.5, 1.4)
for x, z in [(-14, -25.6), (-15.4, -25.6), (-14, -24.2), (-28.4, -11), (-22, -19), (-20.6, -19),
             (-21.3, -17.8), (-17, -12.5)]:
    tonneau(x, z)
for x, z in [(-24, -13.5), (-17, -22), (-25.5, -19.5)]:
    objet3d("wooden_crate_02", x, 0, z, random.random() * 6.28, (2.2, 2.4, 1.0))
    obstacle(x, z, 1.25, 1.25, 1.1)
torche(-29.6, -18, 1, 0); torche(-21, -26.6, 0, 1)
clore("cave")

# Salle des gardes (nord)
for x, z in [(-6, -21), (6, -21), (-6, -14.5), (6, -14.5), (0, -18)]:
    pilier(x, z)
table(0, -23.5, 4.0, 1.4)
for x in (-9.5, -3.2, 3.2, 9.5):
    armure(x, -26.0)
for x in (-6.4, 0, 6.4):
    banniere(x, -26.52)
torche(-11.6, -22, 1, 0); torche(11.6, -22, -1, 0); torche(-11.6, -13, 1, 0); torche(11.6, -13, -1, 0)
clore("gardes")

# Cour aux corneilles (nord-est)
torche(12.4, -23, 1, 0); torche(29.6, -11, -1, 0)
clore("cour")

# ---------------------------------------------------------------- MOBILIER
PI = math.pi
# grande salle
objet3d("ornate_mirror_01", -11.52, 2.4, -6, PI / 2, 2.6)
objet3d("vintage_grandfather_clock_01", 11.3, 0, -6, -PI / 2, 1.2, (0.7, 1.0, 2.6))
# crypte
for s in (-1, 1):
    objet3d("treasure_chest", s * 5.6, 0, 20, PI, 1.2, (1.3, 0.8, 0.9))
    armure(s * 3.7, 19.9, PI)
# bibliothèque
objet3d("vintage_grandfather_clock_01", -12.7, 0, -5.5, -PI / 2, 1.2, (0.7, 1.0, 2.6))
objet3d("GothicCabinet_01", -12.95, 0, 5.5, -PI / 2, 1.2, (1.5, 2.2, 2.8))
for z in (-6.2, 6.2):
    objet3d("lion_head", -29.1, 0.9, z, PI / 2, 2.0)
    boite(-29.1, 0.45, z, 0.8, 0.9, 0.8, PIERRES[2], biseau=0.06)
    obstacle(-29.1, z, 0.9, 0.9, 1.6)
# salle des gardes
for x in (-1.7, 1.7):
    objet3d("kite_shield", x, 3.4, -26.45, 0, 1.3)
for z in (-18, -15.5):
    if z != -18:  # z = -18 est le passage
        objet3d("kite_shield", -11.5, 3.2, z, PI / 2, 1.3)
        objet3d("kite_shield", 11.5, 3.2, z, -PI / 2, 1.3)
# chapelle
for z in (-1.2, 1.2):
    objet3d("brass_candleholders", 28.2, 1.47, z, -PI / 2, 1.1)
for z in (-3.6, 3.6):
    armure(28.6, z, -PI / 2)
# cave
objet3d("treasure_chest", -19, 0, -26, 0, 1.3, (1.4, 0.8, 1.4))


# ---------------------------------------------------------------- SORTIES
def herse(x, z, horiz=True):
    """Herse relevée dans l'arc d'une porte, pointes vers le bas."""
    for i in range(-5, 6):
        c = i * 0.3
        px, pz = (x + c, z) if horiz else (x, z + c)
        boite(px, 3.85, pz, 0.07, 1.3, 0.07, FER)
        cyl(px, 3.14, pz, 0.0, 0.14, FER, r2=0.05, seg=4)
    for y in (3.45, 3.85, 4.2):
        boite(x, y, z, 3.4 if horiz else 0.08, 0.07, 0.08 if horiz else 3.4, FER)


herse(0, 21)
herse(-30, 0, horiz=False)
for x in (-2.75, 2.75):
    torche(x, 21.4, 0, 1)
for z in (-2.75, 2.75):
    torche(-30.4, z, -1, 0)

# ---------------------------------------------------------------- GOTHIQUE
LUEUR = mat("verre_rouge", (230, 34, 30), 0.25, 0, 1.7)
VITRAUX = mat("verre_vitrail", (90, 70, 170), 0.25, 0, 1.6)
RESEAU = mat("reseau", (38, 30, 40), 0.7)
ARDOISE = mat("ardoise", (38, 34, 58), 0.55, 0.2)
FACADE = mat("facade", (78, 68, 86), 0.9)
ENCADREMENT = mat("facade_taille", (104, 92, 108), 0.85)


def ogive(x, y, z, larg, haut, axe="z", sens=1, m=None, pierre=None):
    """Fenêtre en arc brisé posée sur un mur ; axe = normale, sens = vers où elle regarde."""
    def pos(u, v, d):
        return (x + u, y + v, z + d * sens) if axe == "z" else (x + d * sens, y + v, z + u)
    pierre = pierre or PIERRES[2]
    l, naissance = larg / 2, haut * 0.6
    montee = haut - naissance
    arc, _ = arc_brise(l, montee, 8)
    contour = ([(-l, 0), (l, 0)] + [(u, naissance + v) for u, v in arc] +
               [(-u, naissance + v) for u, v in arc[-2::-1]])
    poly([pos(u, v, 0.0) for u, v in contour], m or LUEUR)
    bord = max(0.14, larg * 0.14)
    for s in (-1, 1):  # piédroits harpés
        n = max(3, round(naissance / 0.42))
        for r in range(n):
            e = bord * (1.45 if r % 2 else 1.0)
            h = naissance / n
            u0, u1 = s * l, s * (l + e)
            prisme([(u0, r * h + 0.008), (u1, r * h + 0.008), (u1, (r + 1) * h - 0.008),
                    (u0, (r + 1) * h - 0.008)], pos, -0.04, 0.2, pierre)
    claveaux(pos, l, naissance, montee, bord * 1.2, -0.04, 0.2, pierre, n=5)
    appui = [(-l - bord * 1.7, -bord), (l + bord * 1.7, -bord), (l + bord * 1.7, 0.02), (-l - bord * 1.7, 0.02)]
    prisme(appui, pos, -0.04, 0.34, pierre)
    # remplage : meneau, deux lancettes et un oculus
    e = max(0.035, larg * 0.035)
    prisme([(-e, 0), (e, 0), (e, naissance), (-e, naissance)], pos, 0.01, 0.1, pierre)
    sous = l / 2
    for c in (-sous, sous):
        claveaux(lambda u, v, d, c=c: pos(c + u, v, d), sous - e, naissance - sous * 0.55,
                 sous * 1.25, e * 1.6, 0.01, 0.09, pierre, n=4)
    rr, yo = min(montee * 0.24, l * 0.34), naissance + montee * 0.47
    for i in range(12):
        a0, a1 = i / 12 * math.tau, (i + 1) / 12 * math.tau
        prisme([(rr * math.cos(a0), yo + rr * math.sin(a0)), (rr * math.cos(a1), yo + rr * math.sin(a1)),
                ((rr + e * 1.5) * math.cos(a1), yo + (rr + e * 1.5) * math.sin(a1)),
                ((rr + e * 1.5) * math.cos(a0), yo + (rr + e * 1.5) * math.sin(a0))], pos, 0.01, 0.09, pierre)


def rosace(x, y, z, r):
    cercle = [(x + r * math.cos(i / 24 * math.tau), y + r * math.sin(i / 24 * math.tau), z) for i in range(24)]
    poly(cercle, LUEUR)
    for i in range(12):
        a = i / 12 * math.tau
        boite(x + math.cos(a) * r / 2, y + math.sin(a) * r / 2, z + 0.05, r, 0.07, 0.05, RESEAU).rotation_euler.y = -a
    for rr in (r, r * 0.55, r * 0.2):
        for i in range(24):
            a = (i + 0.5) / 24 * math.tau
            boite(x + rr * math.cos(a), y + rr * math.sin(a), z + 0.07, rr * 0.28, 0.12, 0.08,
                  RESEAU).rotation_euler.y = -(a + math.pi / 2)


def fleche(x, z, base, r, h, fenetres=3):
    cyl(x, base / 2, z, r, base, FACADE, seg=8)
    cyl(x, base + 0.3, z, r * 1.18, 0.6, ARDOISE, seg=8)
    cyl(x, base + 0.6 + h / 2, z, r * 1.05, h, ARDOISE, r2=0.03, seg=8)
    cyl(x, base + h + 1.2, z, 0.06, 1.4, FER, seg=4)
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        cyl(x + r * math.cos(a), base + 1.6, z + r * math.sin(a), r * 0.2, 2.6, ARDOISE, r2=0.0, seg=6)
    for k in range(fenetres):
        ogive(x, base - 3.2 - k * 4.2, z + r * 0.93 + 0.03, r * 0.55, 2.4, pierre=ENCADREMENT)


def cathedrale():
    """Grande façade néogothique, centrée sur l'origine, tournée vers le sud."""
    avant = set(bpy.context.scene.collection.objects)
    boite(0, 8, -2, 17, 16, 4, FACADE)
    poly([(-8.5, 16, 0.02), (8.5, 16, 0.02), (0, 25, 0.02)], FACADE)
    for s in (-1, 1):
        boite(s * 4.3, 20.6, 0.15, 12.6, 0.45, 0.4, ARDOISE).rotation_euler.y = s * math.atan2(9, 8.5)
    rosace(0, 12.2, 0.1, 2.7)
    ogive(0, 0, 0.08, 3.4, 6.5, pierre=ENCADREMENT)
    ogive(0, 17.0, 0.08, 1.6, 4.2, pierre=ENCADREMENT)
    for x in (-5.6, -3.2, 3.2, 5.6):
        ogive(x, 2.0, 0.08, 1.5, 5.6, pierre=ENCADREMENT)
    for x in (-5.4, 5.4):
        ogive(x, 9.4, 0.08, 1.9, 5.2, pierre=ENCADREMENT)
    for x in (-8.2, -6.6, -2.1, 2.1, 6.6, 8.2):
        boite(x, 7, 0.45, 0.55, 14, 0.9, FACADE, biseau=0.08)
        cyl(x, 15.6, 0.45, 0.42, 3.2, ARDOISE, r2=0.0, seg=6)
    for s in (-1, 1):
        fleche(s * 10.6, -1.0, 21, 2.3, 13)
        fleche(s * 17.5, -3.5, 13, 1.9, 8, 2)
        boite(s * 14, 5, -4, 6, 10, 3, FACADE)
        poly([(s * 11, 10, -2.45), (s * 17, 10, -2.45), (s * 14, 14, -2.45)][::s], ARDOISE)
        for x in (12.6, 14, 15.4):
            ogive(s * x, 2.6, -2.45, 0.85, 4.6, pierre=ENCADREMENT)
    fleche(0, -7, 24, 1.8, 14, 1)
    boite(0, 6.5, -16, 11, 13, 25, FACADE)
    prisme([(-6.2, 12.8), (6.2, 12.8), (0, 20)], lambda u, v, d: (u, v, d), -29, -3.5, ARDOISE)
    cyl(0, 6.5, -28.5, 5.5, 13, FACADE, seg=10)
    cyl(0, 15.4, -28.5, 6.1, 5, ARDOISE, r2=0.05, seg=10)
    for s in (-1, 1):
        for z in (-8.5, -13.5, -18.5, -23.5):
            ogive(s * 5.54, 2.2, z, 1.7, 7.5, "x", s, pierre=ENCADREMENT)
        for z in (-6, -11, -16, -21, -26):
            boite(s * 6.2, 5, z, 1.5, 10, 0.8, FACADE, biseau=0.08)
            cyl(s * 6.5, 11.2, z, 0.45, 2.6, ARDOISE, r2=0.0, seg=6)
    neufs = [o for o in bpy.context.scene.collection.objects if o not in avant]
    return joindre(neufs, "cathedrale")


# vitraux de la chapelle
for z in (-5.7, 5.7):
    ogive(29.57, 1.3, z, 1.4, 3.1, "x", -1, m=VITRAUX)
for x in (16, 21, 26):
    if x != 21:  # au nord, x = 21 est le passage
        ogive(x, 1.3, -8.57, 1.4, 3.1, m=VITRAUX)
    ogive(x, 1.3, 8.57, 1.4, 3.1, sens=-1, m=VITRAUX)
# fenêtres gothiques sur les faces intérieures
for x in (-9.6, 9.6):
    ogive(x, 1.3, -8.55, 1.2, 3.3)
for x in (-9.5, -3.2, 3.2, 9.5):
    ogive(x, 1.6, -26.57, 1.5, 3.1)
for x in (-25, -17):
    ogive(x, 1.6, -26.57, 1.4, 3.0)
for x in (17, 25):
    ogive(x, 1.6, -26.57, 1.4, 3.0)
for z in (-22, -14):
    ogive(-29.57, 1.6, z, 1.4, 3.0, "x", 1)
    ogive(29.57, 1.6, z, 1.4, 3.0, "x", -1)

clore("divers")
exec(open(os.path.join(ICI, "pieces.py")).read())
DY = 0.0

# murs regroupés par étage et par aile : le jeu les dessine en quelques appels
groupes = {}
for o in [o for o in bpy.context.scene.collection.objects if o.name.startswith("mur_")]:
    c = sum((o.matrix_world @ Vector(v) for v in o.bound_box), Vector()) / 8
    aile = "o" if c.x < -12.3 else "e" if c.x > 12.3 else "n" if -c.y < -9.3 else "c"
    groupes.setdefault(f"murs_{1 if c.z > ETAGE else 0}{aile}", []).append(o)
bpy.context.view_layer.update()
for nom, objs in groupes.items():
    joindre(objs, nom)

# fusion du décor fixe (tout ce qui n'est pas un mur) pour alléger le rendu
reste = [o for o in bpy.context.scene.collection.objects if not o.name.startswith(("murs_", "z_"))]
assert not reste, "décor oublié"
cathedrale()
decor_objs = [o for o in bpy.context.scene.collection.objects if o.name != "cathedrale"]
cath = [bpy.data.objects["cathedrale"]]


# ---------------------------------------------------------------- PERSONNAGES
def racine(nom):
    o = bpy.data.objects.new(nom, None)
    bpy.context.scene.collection.objects.link(o)
    return o


pivot_de = {}


def membre(parent, nom, pivot, morceaux):
    o = joindre(morceaux, nom, pivot)
    o.location -= P(*pivot_de.get(parent.name, (0, 0, 0)))  # position relative au parent
    pivot_de[o.name] = pivot
    o.parent = parent
    return o


def loft(sections, m, seg=16, nom="l"):
    """Surface lisse : sections (x, y, z, demi-largeur, demi-profondeur)."""
    bm = bmesh.new()
    anneaux = []
    for x, y, z, rx, rz in sections:
        anneaux.append([bm.verts.new(P(x + rx * math.cos(i / seg * math.tau), y,
                                       z + rz * math.sin(i / seg * math.tau))) for i in range(seg)])
    for a, b in zip(anneaux, anneaux[1:]):
        for i in range(seg):
            bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bm.faces.new(anneaux[0])
    bm.faces.new(anneaux[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return objet(nom, bm, m, True)


def tete_sculptee(y, peau):
    """Crâne déformé : mâchoire fine, orbites creusées, arcade et menton."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    for v in bm.verts:
        x, av, h = v.co.x, v.co.y, v.co.z       # av > 0 : vers l'avant du visage (-z jeu)
        larg, prof, haut = 0.118, 0.132, 0.158
        if h < 0:
            larg *= 1 + 0.42 * h
            prof *= 1 + 0.18 * h
        px, pav, ph = x * larg, av * prof, h * haut
        if av > 0.55:
            for s in (-1, 1):
                d = math.hypot(x - s * 0.36, h - 0.08)
                if d < 0.27:
                    pav -= 0.024 * (1 - d / 0.27)
            if 0.18 < h < 0.34:
                pav += 0.008
            if h < -0.72:
                pav += 0.012
        v.co = Vector((px, pav, ph))
    o = objet("crane", bm, peau, True)
    o.location = P(0, y, 0)
    return o


def vampire():
    """Comte élancé : long manteau, gilet de velours, cheveux longs, cape."""
    r = racine("vampire")
    cuir = mat("cuir", (40, 34, 44), 0.4)
    manteau = mat("manteau", (44, 30, 54), 0.5)
    gilet = mat("gilet", (96, 8, 24), 0.55)
    cheveux = mat("cheveux", (18, 14, 20), 0.35)
    for s, n, nt in ((-1, "jambe_g", "tibia_g"), (1, "jambe_d", "tibia_d")):
        x = s * 0.11
        cuisse = membre(r, n, (x, 1.02, 0), [
            loft([(x, 1.06, 0, 0.095, 0.11), (x, 0.82, 0, 0.088, 0.096), (x, 0.55, 0, 0.062, 0.068)], cuir)])
        membre(cuisse, nt, (x, 0.55, 0), [
            loft([(x, 0.56, 0, 0.064, 0.07), (x, 0.44, 0, 0.074, 0.084), (x, 0.40, 0, 0.066, 0.072),
                  (x, 0.12, 0, 0.05, 0.056), (x, 0.06, 0, 0.058, 0.07)], cuir),
            loft([(x, 0.0, -0.05, 0.072, 0.15), (x, 0.06, -0.05, 0.072, 0.145), (x, 0.11, -0.01, 0.055, 0.08)], BOIS_F),
            loft([(x, 0.43, 0, 0.084, 0.092), (x, 0.49, 0, 0.082, 0.09)], cuir),
            boite(x, 0.3, -0.066, 0.07, 0.03, 0.02, ACIER)])
        cuisse.parent = r
    membre(r, "torse", (0, 1.05, 0), [
        loft([(0, 0.98, 0, 0.17, 0.125), (0, 1.12, 0, 0.14, 0.10), (0, 1.3, -0.005, 0.175, 0.12),
              (0, 1.48, -0.01, 0.235, 0.135), (0, 1.58, 0, 0.24, 0.11), (0, 1.64, 0, 0.12, 0.08)], manteau),
        loft([(0, 1.06, -0.07, 0.085, 0.045), (0, 1.3, -0.085, 0.085, 0.048), (0, 1.5, -0.1, 0.09, 0.05)], gilet),
        loft([(0, 1.36, -0.135, 0.018, 0.012), (0, 1.5, -0.15, 0.055, 0.022), (0, 1.57, -0.12, 0.05, 0.02)], BLANC),
        boule(0, 1.555, -0.14, 0.022, SANG),
        loft([(0, 1.02, 0, 0.178, 0.132), (0, 1.09, 0, 0.158, 0.116)], BOIS_F),
        boite(0, 1.055, -0.13, 0.08, 0.055, 0.02, OR)] +
        [boule(0, 1.14 + i * 0.075, -0.128 - i * 0.004, 0.012, OR) for i in range(4)])
    for s, n, na in ((-1, "bras_g", "avbras_g"), (1, "bras_d", "avbras_d")):
        x = s * 0.27
        bras = membre(r, n, (x, 1.54, 0), [
            boule(s * 0.245, 1.545, 0, 0.088, manteau),
            loft([(x, 1.54, 0, 0.07, 0.072), (s * 0.3, 1.38, 0, 0.056, 0.058), (s * 0.32, 1.24, 0, 0.047, 0.049)], manteau)])
        doigts = [loft([(s * 0.35 + dx, 0.87, -0.015, 0.012, 0.014), (s * 0.35 + dx * 1.4, 0.79, -0.03, 0.005, 0.006)], PEAU, 6)
                  for dx in (-0.025, 0, 0.025)]
        membre(bras, na, (s * 0.32, 1.24, 0), [
            loft([(s * 0.32, 1.25, 0, 0.05, 0.052), (s * 0.335, 1.1, 0, 0.052, 0.056), (s * 0.345, 0.98, -0.005, 0.06, 0.062)], manteau),
            loft([(s * 0.345, 0.985, -0.005, 0.066, 0.068), (s * 0.346, 0.95, -0.005, 0.064, 0.066)], gilet),
            loft([(s * 0.347, 0.95, -0.008, 0.03, 0.026), (s * 0.35, 0.87, -0.015, 0.04, 0.026)], PEAU)] + doigts)
    visage = [tete_sculptee(1.785, PEAU),
              loft([(0, 1.6, 0.005, 0.058, 0.062), (0, 1.69, 0, 0.052, 0.056)], PEAU),
              loft([(0, 1.805, -0.124, 0.008, 0.008), (0, 1.755, -0.14, 0.016, 0.018), (0, 1.742, -0.128, 0.018, 0.01)], PEAU, 8),
              boule(0, 1.702, -0.107, 0.028, mat("levres", (120, 30, 44), 0.35), (1.3, 0.35, 0.6))]
    for s in (-1, 1):
        visage += [boule(s * 0.044, 1.797, -0.104, 0.017, BLANC),
                   boule(s * 0.044, 1.797, -0.119, 0.0085, YEUX),
                   boite(s * 0.05, 1.828, -0.122, 0.058, 0.01, 0.014, cheveux, rz=s * 0.22),
                   cyl(s * 0.018, 1.688, -0.119, 0.006, 0.022, BLANC, r2=0.0, seg=5),
                   loft([(s * 0.112, 1.76, 0.01, 0.012, 0.022), (s * 0.128, 1.8, 0.015, 0.01, 0.018),
                         (s * 0.14, 1.85, 0.035, 0.002, 0.003)], PEAU, 8)]
        visage[-3].rotation_euler.x = math.pi
    # chevelure longue plaquée vers l'arrière
    visage += [loft([(0, 1.955, 0.0, 0.03, 0.035), (0, 1.935, 0.008, 0.1, 0.115), (0, 1.885, 0.022, 0.128, 0.132),
                     (0, 1.8, 0.055, 0.132, 0.105), (0, 1.69, 0.085, 0.13, 0.072), (0, 1.56, 0.12, 0.135, 0.045),
                     (0, 1.45, 0.14, 0.085, 0.022)], cheveux, 20),
               cyl(0, 1.9, -0.11, 0.04, 0.07, cheveux, r2=0.0, seg=4)]
    visage[-1].rotation_euler.x = math.pi
    for s in (-1, 1):
        visage.append(loft([(s * 0.105, 1.87, -0.035, 0.028, 0.045), (s * 0.13, 1.74, -0.005, 0.022, 0.035),
                            (s * 0.14, 1.56, -0.02, 0.012, 0.018)], cheveux, 8))
    membre(r, "tete", (0, 1.66, 0), visage)

    def voile(nom, parent, pivot, rangs, plis, ouverture=0.0):
        """Tissu : extérieur sombre, doublure rouge."""
        faces = []
        for m, ecart in ((manteau, 0.0), (gilet, -0.012)):
            pts = []
            for j, (y, larg, prof) in enumerate(rangs):
                ligne = []
                for i in range(17):
                    t = i / 16 * 2 - 1
                    pli = plis * math.cos(i * math.pi / 1.6) * j / len(rangs)
                    ligne.append((t * larg, y, prof - ouverture * t * t * (1 + j) + pli + ecart))
                pts.append(ligne)
            for j in range(len(rangs) - 1):
                for i in range(16):
                    q = [pts[j][i], pts[j][i + 1], pts[j + 1][i + 1], pts[j + 1][i]]
                    faces.append(poly(q if m is manteau else q[::-1], m))
        membre(parent, nom, pivot, faces)

    voile("col", r, (0, 1.6, 0), [(1.6, 0.17, 0.11), (1.72, 0.2, 0.14), (1.84, 0.23, 0.15)], 0.0, 0.04)
    voile("cape", r, (0, 1.58, 0.14), [(1.58, 0.25, 0.15), (1.3, 0.31, 0.22), (1.0, 0.37, 0.27),
                                       (0.65, 0.45, 0.34), (0.3, 0.53, 0.42), (0.1, 0.57, 0.47)], 0.05, 0.022)


def chasseur():
    """Chasseur de vampires en kilt, pieu et lanterne."""
    r = racine("chasseur")
    for s, n in ((-1, "jambe_g"), (1, "jambe_d")):
        membre(r, n, (s * 0.18, 0.9, 0), [
            cyl(s * 0.18, 0.7, 0, 0.1, 0.4, CHAIR),
            cyl(s * 0.18, 0.32, 0, 0.11, 0.45, CIRE),
            boite(s * 0.18, 0.08, -0.07, 0.22, 0.16, 0.4, BOIS_F, biseau=0.05)])
    corps = [cyl(0, 0.88, 0, 0.45, 0.55, ROUGE, r2=0.3, seg=16)]
    for i in range(16):
        a = i / 16 * math.tau
        corps.append(boite(math.sin(a) * 0.39, 0.88, -math.cos(a) * 0.39, 0.04, 0.54, 0.04,
                           VERT if i % 2 else JAUNE, rz=a))
    corps += [cyl(0, 0.86, 0, 0.415, 0.07, VERT, r2=0.4, seg=16),
              boite(0, 0.9, -0.45, 0.2, 0.26, 0.12, FOURRURE, biseau=0.05),
              cyl(0, 1.48, 0, 0.3, 0.7, BOIS, r2=0.36, seg=10),
              boite(0, 1.5, -0.32, 0.12, 0.85, 0.08, VERT, biseau=0.02),
              boule(0, 2.08, 0, 0.25, CHAIR),
              boule(0, 1.95, -0.13, 0.19, mat("barbe", (170, 76, 34)), (1, 1.1, 0.8)),
              cyl(0, 2.3, 0, 0.3, 0.12, BLEU, seg=12),
              boule(0, 2.4, 0, 0.07, ROUGE)]
    for s in (-1, 1):
        corps += [boule(s * 0.09, 2.11, -0.23, 0.03, NOIR),
                  cyl(s * 0.42, 1.4, -0.05, 0.09, 0.75, BOIS, r2=0.12),
                  boule(s * 0.43, 1.0, -0.05, 0.09, CHAIR)]
    pieu = cyl(0.45, 1.0, -0.3, 0.06, 0.6, CIRE, r2=0.0, seg=6)
    pieu.rotation_euler.x = math.pi / 2
    corps += [pieu,
              boite(-0.45, 0.72, -0.1, 0.24, 0.28, 0.24, mat("lanterne", (255, 190, 80), 1, 0, 3)),
              boite(-0.45, 0.9, -0.1, 0.3, 0.07, 0.3, FER),
              boite(-0.45, 0.55, -0.1, 0.3, 0.07, 0.3, FER)]
    membre(r, "buste", (0, 1.2, 0), corps)


def rat():
    r = racine("rat")
    morceaux = [boule(0, 0.18, 0, 0.18, FOURRURE, (0.85, 0.85, 1.6)),
                boule(0, 0.2, -0.3, 0.11, FOURRURE, (0.9, 0.9, 1.3))]
    for s in (-1, 1):
        morceaux += [boule(s * 0.08, 0.31, -0.27, 0.055, ROSE, (1, 1, 0.3)),
                     boule(s * 0.055, 0.23, -0.4, 0.022, YEUX)]
    queue = cyl(0, 0.13, 0.48, 0.03, 0.55, ROSE, r2=0.005, seg=6)
    queue.rotation_euler.x = -math.pi / 2
    membre(r, "rat_corps", (0, 0, 0), morceaux + [queue])


def chauve_souris():
    r = racine("chauve_souris")
    corps = [boule(0, 0, 0, 0.2, NOIR, (0.8, 0.9, 1.3)), boule(0, 0.1, -0.24, 0.13, NOIR)]
    for s in (-1, 1):
        corps += [cyl(s * 0.08, 0.26, -0.24, 0.05, 0.16, NOIR, r2=0.0, seg=5),
                  boule(s * 0.055, 0.12, -0.36, 0.025, YEUX)]
    membre(r, "cs_corps", (0, 0, 0), corps)
    for s, n in ((-1, "aile_g"), (1, "aile_d")):
        pts = [(s * 0.1, 0, -0.12), (s * 0.55, 0.05, -0.34), (s * 1.05, 0, -0.05),
               (s * 0.82, 0, 0.08), (s * 0.66, 0, 0.3), (s * 0.45, 0, 0.14),
               (s * 0.3, 0, 0.32), (s * 0.1, 0, 0.14)]
        membre(r, n, (s * 0.1, 0, 0), [poly(pts, mat("membrane", (46, 20, 34)))])


def coupe():
    r = racine("coupe")
    membre(r, "coupe_corps", (0, 0, 0), [
        cyl(0, 0.03, 0, 0.18, 0.06, OR), cyl(0, 0.2, 0, 0.04, 0.3, OR),
        cyl(0, 0.46, 0, 0.09, 0.28, OR, r2=0.22), cyl(0, 0.61, 0, 0.19, 0.02, SANG)])


def sceau():
    r = racine("sceau")
    m = [cyl(0, 0, 0, 0.42, 0.1, OR, seg=8), cyl(0, 0, 0, 0.3, 0.14, ROUGE, seg=8),
         boule(0, 0.1, 0, 0.13, SANG)]
    membre(r, "sceau_corps", (0, 0, 0), m)


vampire(); chasseur(); rat(); chauve_souris(); coupe(); sceau()
perso_objs = [o for o in bpy.context.scene.collection.objects if o not in decor_objs + cath]


def exporter(objs, fichier, normales=True):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(SORTIE, fichier), export_format="GLB",
                              use_selection=True, export_yup=True, export_texcoords=False,
                              export_animations=False, export_normals=normales)


bpy.context.view_layer.update()
exporter(decor_objs, "chateau.glb", normales=False)  # ombrage plat côté jeu
sys.path.insert(0, ICI)
from quantifier import quantifier
quantifier(os.path.join(SORTIE, "chateau.glb"))
exporter(perso_objs, "personnages.glb")
exporter(cath, "cathedrale.glb", normales=False)
with open(os.path.join(SORTIE, "niveau.json"), "w") as f:
    manquants = [n for n in os.listdir(os.path.join(SORTIE, "objets"))
                 if n[:-4] not in {o["id"] for o in OBJETS} | {"street_rat"}]
    assert not manquants, f"modèles jamais posés : {manquants}"
    json.dump({"murs": MURS, "obstacles": OBSTACLES, "torches": TORCHES,
               "cercueil": CERCUEIL, "lutrin": LUTRIN, "candelabres": CANDELABRES,
               "relique": RELIQUE, "gouffre": GOUFFRE, "objets": OBJETS, "flammes": FLAMMES, "dalles": DALLES_,
               "tableaux": TABLEAUX, "salles": SALLES_, "escaliers": ESCALIERS, "etage": ETAGE}, f, separators=(",", ":"))


# ---------------------------------------------------------------- SCÈNE .blend
# Personnages posés dans le château, lumières et caméra pour ouvrir/rendre.
def poser(nom, x, y, z, rz=0.0):
    o = bpy.data.objects[nom]
    o.location = P(x, y, z)
    o.rotation_euler.z = rz


poser("vampire", 0, 0, 3.8, math.pi)
bpy.data.objects["cathedrale"].location = P(0, 0, -40)
poser("chasseur", -3, 0, -16, math.pi / 2)
poser("rat", -20, 0, -15, 1)
poser("chauve_souris", 4, 3, -1)
poser("coupe", -0.5, 1.02, 3.4)
poser("sceau", 26.6, 1.6, 0)

ASSETS_MODELES = {}


def importer(chemin):
    avant = set(bpy.context.scene.collection.objects)
    bpy.ops.import_scene.gltf(filepath=chemin)
    return [o for o in bpy.context.scene.collection.objects if o not in avant]


def placer(objs, x, y, z, ry, s):
    pivot = racine("modele")
    pivot.location = P(x, y, z)
    pivot.rotation_euler.z = ry
    pivot.scale = (s[0], s[2], s[1])
    for o in objs:
        if o.parent is None:
            o.parent = pivot


for o in OBJETS:
    if o["id"] not in ASSETS_MODELES:
        ASSETS_MODELES[o["id"]] = importer(os.path.join(SORTIE, "objets", o["id"] + ".glb"))
        copies = ASSETS_MODELES[o["id"]]
    else:
        table_de = {a: a.copy() for a in ASSETS_MODELES[o["id"]]}
        for a, c in table_de.items():
            bpy.context.scene.collection.objects.link(c)
        for a, c in table_de.items():
            c.parent = table_de.get(a.parent)
        copies = list(table_de.values())
    placer(copies, *o["p"], o["r"], o["s"])
for nom in ("vampire", "chasseur", "rat"):
    for o in [bpy.data.objects[nom], *bpy.data.objects[nom].children_recursive]:
        o.hide_render = True
        o.hide_set(True)
placer(importer(os.path.join(SORTIE, "persos", "comte.glb")), 0, 0, 3.8, 0, [1, 1, 1])
placer(importer(os.path.join(SORTIE, "persos", "chasseur.glb")), -3, 0, -16, math.pi / 2, [1, 1, 1])

for i, (x, y, z, h) in enumerate(FLAMMES):  # pour les rendus Blender seulement
    o = boule(x, y + h * 0.36, z, h * 0.2, FLAMME, (1, 2.0, 1), nom=f"flamme{i}")
    for v in o.data.vertices:
        if v.co.z > 0:
            f = v.co.z / (h * 0.4)
            v.co.x *= 1 - 0.7 * f
            v.co.y *= 1 - 0.7 * f
            v.co.z *= 1 + 0.6 * f

sc = bpy.context.scene
monde = bpy.data.worlds.new("nuit")
monde.use_nodes = True
monde.node_tree.nodes["Background"].inputs[0].default_value = (0.012, 0.018, 0.05, 1)
sc.world = monde
for i, (x, y, z) in enumerate(TORCHES):
    l = bpy.data.lights.new(f"feu{i}", "POINT")
    l.color, l.energy, l.shadow_soft_size = (1.0, 0.45, 0.15), 130, 0.2
    o = bpy.data.objects.new(l.name, l)
    o.location = P(x, y + 0.3, z)
    sc.collection.objects.link(o)
lune = bpy.data.lights.new("lune", "SUN")
lune.color, lune.energy = (0.45, 0.55, 1.0), 1.3
o = bpy.data.objects.new("lune", lune)
o.rotation_euler = (math.radians(35), math.radians(25), 0)
sc.collection.objects.link(o)


def camera(pos, cible, focale):
    c = bpy.data.cameras.new("cam")
    c.lens = focale
    o = bpy.data.objects.new("cam", c)
    o.location = P(*pos)
    o.rotation_euler = (P(*cible) - o.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)
    return o


sc.camera = camera((26, 58, 52), (0, 0, -2), 45)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SORTIE, "chateau.blend"), compress=True)

if "--rendu" in sys.argv:
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.view_settings.exposure = 0.6
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    sc.render.filepath = os.path.join(SORTIE, "apercu_chateau.png")
    bpy.ops.render.render(write_still=True)
    sc.camera = camera((3.0, 4.2, 7.9), (-2.5, 1.2, -4), 24)
    sc.render.filepath = os.path.join(SORTIE, "apercu_grande_salle.png")
    bpy.ops.render.render(write_still=True)

print(f"OK : {len(MURS)} murs, {len(OBSTACLES)} obstacles, {len(TORCHES)} torches")
