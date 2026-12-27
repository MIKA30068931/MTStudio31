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
E = 0.8      # épaisseur des murs
MATS = {}
MURS, OBSTACLES, TORCHES = [], [], []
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


PIERRES = [mat(f"pierre{i}", c) for i, c in enumerate(
    [(104, 100, 98), (92, 90, 92), (116, 108, 100), (84, 84, 88)])]
DALLES = [mat(f"dalle{i}", c) for i, c in enumerate(
    [(62, 58, 60), (72, 66, 64), (54, 52, 58)])]
BOIS = mat("bois", (86, 50, 28), 0.7)
BOIS_F = mat("bois_fonce", (48, 28, 20), 0.6)
FER = mat("fer", (58, 58, 66), 0.4, 0.8)
ACIER = mat("acier", (150, 155, 165), 0.3, 0.9)
OR = mat("or", (200, 160, 64), 0.3, 1.0)
ROUGE = mat("velours", (128, 12, 22), 0.9)
SANG = mat("sang", (190, 0, 20), 0.15, 0.0, 1.2)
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
    return Vector((x, -z, y))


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
    mats = []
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
        bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    for o in objs:
        bpy.data.objects.remove(o)
    res = bpy.data.objects.new(nom, me)
    res.location = o0
    bpy.context.scene.collection.objects.link(res)
    return res


def obstacle(x, z, lx, lz, h):
    OBSTACLES.append([round(x - lx / 2, 2), round(z - lz / 2, 2),
                      round(x + lx / 2, 2), round(z + lz / 2, 2), h])


def objet3d(nom, x, y, z, ry=0.0, s=1.0, bloc=None):
    """Place un modèle réaliste ; s = échelle ou (est, haut, sud) ; bloc = emprise au sol."""
    s = list(s) if isinstance(s, (tuple, list)) else [s, s, s]
    OBJETS.append({"id": nom, "p": [x, y, z], "r": round(ry, 3), "s": s})
    if bloc:
        obstacle(x, z, bloc[0], bloc[1], bloc[2])


# ---------------------------------------------------------------- MURS
def troncon(ax, az, bx, bz, y0=0.0, y1=H, collision=True, deco=()):
    """Mur de pierres appareillées entre deux points (axe x ou z)."""
    horiz = az == bz
    a, b = (ax, bx) if horiz else (az, bz)
    fixe = az if horiz else ax
    morceaux = []

    def bloc(c, y, long, haut, ep, m):
        if horiz:
            morceaux.append(boite(c, y, fixe, long, haut, ep, m, biseau=0.035))
        else:
            morceaux.append(boite(fixe, y, c, ep, haut, long, m, biseau=0.035))

    rang, y = 0, y0
    while y < y1 - 0.01:
        haut = min(0.62, y1 - y)
        c = a
        if rang % 2:
            premier = min(0.7, b - c)
            bloc(c + premier / 2, y + haut / 2, premier, haut, E, random.choice(PIERRES))
            c += premier
        while c < b - 0.01:
            long = min(random.uniform(1.1, 1.7), b - c)
            bloc(c + long / 2, y + haut / 2, long, haut,
                 E + random.uniform(-0.05, 0.05), random.choice(PIERRES))
            c += long
        y += haut
        rang += 1
    if y1 >= H:  # créneaux
        c = a + 0.35
        while c < b - 0.6:
            bloc(c + 0.3, y1 + 0.2, 0.6, 0.4, E, PIERRES[1])
            c += 1.4
    nom = f"mur_{len(MURS):02d}"
    milieu = (a + b) / 2
    centre = (milieu, 0, fixe) if horiz else (fixe, 0, milieu)
    joindre(morceaux + list(deco), nom, centre)
    rect = ([a, fixe - E / 2, b, fixe + E / 2] if horiz
            else [fixe - E / 2, a, fixe + E / 2, b])
    MURS.append({"nom": nom, "rect": [round(v, 2) for v in rect],
                 "bloque": collision})


def mur(ax, az, bx, bz, porte=False):
    if not porte:
        troncon(ax, az, bx, bz)
        return
    horiz = az == bz
    a, b = (ax, bx) if horiz else (az, bz)
    m, d = (a + b) / 2, 1.8
    pt = (lambda c: (c, az)) if horiz else (lambda c: (ax, c))
    troncon(*pt(a), *pt(m - d))
    troncon(*pt(m + d), *pt(b))
    # linteau en ogive au-dessus du passage
    arc = []
    for i in range(9):
        t = -1 + i / 4
        y = 3.0 + 0.9 * (1 - abs(t) ** 1.6)
        c = m + t * d
        if horiz:
            arc.append(boite(c, y, az, 0.5, 0.35, E + 0.15, PIERRES[2], biseau=0.05))
        else:
            arc.append(boite(ax, y, c, E + 0.15, 0.35, 0.5, PIERRES[2], biseau=0.05))
    troncon(*pt(m - d), *pt(m + d), y0=4.0, collision=False, deco=arc)


mur(-30, -27, -12, -27); mur(-12, -27, 12, -27); mur(12, -27, 30, -27)
mur(-30, -9, -12, -9, True); mur(-12, -9, 12, -9, True); mur(12, -9, 30, -9, True)
mur(-30, 9, -12, 9); mur(-12, 9, 12, 9, True); mur(12, 9, 30, 9)
mur(-7, 21, 7, 21); mur(-7, 9, -7, 21); mur(7, 9, 7, 21)
for x in (-30, 30):
    mur(x, -27, x, -9); mur(x, -9, x, 9)
for x in (-12, 12):
    mur(x, -27, x, -9, True); mur(x, -9, x, 9, True)

# tours d'angle à poivrière
for x, z in [(-30, -27), (30, -27), (-30, 9), (30, 9)]:
    cyl(x, 3.4, z, 1.7, 6.8, PIERRES[0], seg=14)
    cyl(x, 7.0, z, 2.0, 0.5, PIERRES[2], seg=14)
    cyl(x, 8.6, z, 2.0, 2.8, BLEU, r2=0.02, seg=14)
    obstacle(x, z, 2.8, 2.8, 9)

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
          (-12, -9, 12, 9), (12, -9, 30, 9), (-7, 9, 7, 21)]:
    dallage(*r)
# cour nord-est : deux corniches et un gouffre
CORNICHES = [[12, -27, 16, -9], [16, -13, 30, -9]]
for c in CORNICHES:
    dallage(*c)
GOUFFRE = [16, -27, 30, -13]
boite(23, -6.2, -20, 14, 0.2, 14, mat("abime", (8, 14, 30), 0.1))
for _ in range(26):
    x, z = random.uniform(17, 29), random.uniform(-26, -14)
    h = random.uniform(1.5, 4.5)
    cyl(x, -6 + h / 2, z, random.uniform(0.3, 0.9), h, PIERRES[3], r2=0.05, seg=6)


# ---------------------------------------------------------------- DÉCOR
def torche(x, z, nx, nz, y=2.7):
    """Torche murale ; (nx,nz) = direction qui s'éloigne du mur."""
    px, pz = x + nx * 0.55, z + nz * 0.55
    boite(x + nx * 0.45, y - 0.25, z + nz * 0.45,
          0.3 if nx else 0.12, 0.12, 0.3 if nz else 0.12, FER)
    cyl(px, y, pz, 0.07, 0.55, BOIS)
    cyl(px, y + 0.45, pz, 0.14, 0.4, FLAMME, r2=0.0, seg=8)
    TORCHES.append([px, y + 0.55, pz])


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


def vitrail(x, z, horiz=True):
    for i in range(3):
        for j in range(5):
            du, y = (i - 1) * 0.55, 1.6 + j * 0.55
            if j == 4 and i != 1:
                continue
            boite(x + (du if horiz else 0), y, z + (0 if horiz else du),
                  0.48 if horiz else 0.08, 0.48, 0.08 if horiz else 0.48,
                  VITRAIL[(i + j * 2) % 4])


def pilier(x, z):
    boite(x, 0.2, z, 1.4, 0.4, 1.4, PIERRES[2], biseau=0.08)
    cyl(x, H / 2, z, 0.5, H - 0.4, PIERRES[0], seg=8)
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


def lustre(x, z, y=4.3):
    objet3d("Chandelier_03", x, y + 1.9, z, 0, 2.1)


# Grande salle : cheminée, trône, piliers, tables, armures, tartans
for x in (-7, 7):
    for z in (-4.5, 4.5):
        pilier(x, z)
boite(-7.2, 1.4, -8.35, 3.6, 2.8, 0.7, PIERRES[3], biseau=0.1)
boite(-7.2, 0.95, -8.0, 2.4, 1.8, 0.1, NOIR)
boite(-7.2, 2.95, -8.2, 4.1, 0.3, 1.0, PIERRES[2], biseau=0.06)
for dx in (-0.7, -0.25, 0.2, 0.65):
    cyl(-7.2 + dx, 0.55, -7.9, 0.22, random.uniform(0.7, 1.2), FLAMME, r2=0.0, seg=7)
    cyl(-7.2 + dx * 0.6, 0.16, -7.85, 0.12, 0.9, BOIS_F).rotation_euler.y = 1.4
obstacle(-7.2, -8.2, 3.8, 1.1, 3)
TORCHES.append([-7.2, 1.2, -7.4])
# tête de cerf
boite(-7.2, 4.0, -8.5, 0.9, 1.0, 0.12, BOIS_F, biseau=0.2)
boule(-7.2, 4.0, -8.25, 0.25, FOURRURE, (1, 1.2, 1.2))
for s in (-1, 1):
    for dx, dy, ang in [(0.3, 0.35, 0.8), (0.6, 0.6, 0.5), (0.55, 0.9, -0.1), (0.85, 0.75, 0.9)]:
        cyl(-7.2 + s * dx, 4.0 + dy, -8.25, 0.04, 0.5, CIRE, seg=6).rotation_euler.y = s * ang
table(-3.0, 2.6, 4.5, 1.4)
table(3.0, 2.6, 4.5, 1.4)
boite(0, 0.01, 0, 2.6, 0.04, 17, ROUGE)
for s in (-1, 1):
    boite(s * 1.15, 0.015, 0, 0.08, 0.04, 17, OR)
for x, z in [(-10.8, -7.6), (10.8, -7.6), (-10.8, 7.6), (10.8, 7.6)]:
    armure(x, z, 0 if z < 0 else math.pi)
banniere(5.5, -8.52); banniere(8.6, -8.52); banniere(-8, 8.52); banniere(8, 8.52)
banniere(-3.5, -8.52); banniere(3.5, -8.52)
for x, z, nx, nz in [(-11.6, -4, 1, 0), (-11.6, 4, 1, 0), (11.6, -4, -1, 0), (11.6, 4, -1, 0),
                     (-4, 8.6, 0, -1), (4, 8.6, 0, -1)]:
    torche(x, z, nx, nz)
lustre(0, -2); lustre(0, 5)

# Crypte : cercueil, tombeaux, bougies
CERCUEIL = [0, 18]
boite(0, 0.2, 18, 3.0, 0.4, 4.0, PIERRES[2], biseau=0.08)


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
hexa(1.05, 0.06, 0.82, ROUGE)
obstacle(0, 18, 1.6, 2.9, 1.1)
for x in (-1.9, 1.9):
    for z in (16.4, 19.6):
        cyl(x, 0.7, z, 0.06, 1.4, FER)
        cyl(x, 1.55, z, 0.09, 0.3, CIRE)
        cyl(x, 1.82, z, 0.08, 0.24, FLAMME, r2=0.0, seg=6)
        obstacle(x, z, 0.3, 0.3, 1.8)
for x in (-5.2, 5.2):
    for z in (12.5, 17.5):
        boite(x, 0.5, z, 1.4, 1.0, 2.6, PIERRES[1], biseau=0.1)
        boite(x, 1.12, z, 1.6, 0.24, 2.8, PIERRES[2], biseau=0.08)
        boite(x, 1.28, z, 0.2, 0.1, 1.6, PIERRES[3])
        boite(x, 1.29, z - 0.3, 0.8, 0.1, 0.2, PIERRES[3])
        obstacle(x, z, 1.6, 2.8, 1.3)
torche(-6.6, 15, 1, 0); torche(6.6, 15, -1, 0)

# Bibliothèque (ouest)
for x in (-27, -23, -19, -15):
    bibliotheque(x, -8.2); bibliotheque(x, 8.2)
for x in (-25.5, -16.5):
    for z in (-3.6, 3.6):
        bibliotheque(x, z, True, 3.2)
LUTRIN = [-21, 0]
cyl(-21, 0.6, 0, 0.2, 1.2, BOIS_F)
boite(-21, 1.28, 0, 1.1, 0.12, 0.8, BOIS, biseau=0.03)
boite(-21, 1.38, 0, 0.9, 0.08, 0.6, ROUGE)
boite(-21, 1.43, 0, 0.8, 0.03, 0.52, CIRE)
obstacle(-21, 0, 1.1, 0.8, 1.4)
CANDELABRES = [[-26.5, 0], [-21, -5.5], [-15.5, 0], [-21, 5.5]]
for x, z in CANDELABRES:
    cyl(x, 0.08, z, 0.45, 0.16, OR, seg=10)
    cyl(x, 0.95, z, 0.06, 1.7, OR)
    boite(x, 1.75, z, 0.9, 0.07, 0.07, OR)
    for dx in (-0.4, 0, 0.4):
        cyl(x + dx, 1.95, z, 0.06, 0.32, CIRE, seg=8)
    obstacle(x, z, 0.7, 0.7, 2.2)
torche(-29.6, -4, 1, 0); torche(-29.6, 4, 1, 0)

# Chapelle (est)
for x in (16.5, 19.5, 22.5):
    for z in (-5.2, 5.2):
        boite(x, 0.5, z, 0.7, 0.18, 4.2, BOIS, biseau=0.03)
        boite(x - 0.35, 0.95, z, 0.14, 0.9, 4.2, BOIS_F, biseau=0.03)
        for dz in (-2.1, 2.1):
            boite(x, 0.55, z + dz, 0.8, 1.1, 0.12, BOIS_F, biseau=0.03)
        obstacle(x, z, 0.9, 4.3, 1.4)
boite(14.8, 0.02, 0, 5.0, 0.04, 2.2, ROUGE)
boite(23.6, 0.02, 0, 12.4, 0.04, 2.2, ROUGE)
boite(28.2, 0.7, 0, 1.4, 1.4, 3.4, PIERRES[2], biseau=0.1)
boite(28.2, 1.43, 0, 1.5, 0.08, 3.6, ROUGE)
obstacle(28.2, 0, 1.5, 3.6, 1.5)
RELIQUE = [26.6, 0]
boite(29.5, 3.4, 0, 0.1, 2.0, 0.22, OR); boite(29.5, 3.9, 0, 0.1, 0.22, 1.1, OR)
for z in (-5.5, 5.5):
    vitrail(29.55, z, horiz=False)
for x in (16, 21, 26):
    vitrail(x, -8.55); vitrail(x, 8.55)
torche(29.6, -2.8, -1, 0); torche(29.6, 2.8, -1, 0); torche(12.4, -4, 1, 0)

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

# Salle des gardes (nord)
for x, z in [(-6, -21), (6, -21), (-6, -14.5), (6, -14.5), (0, -18)]:
    pilier(x, z)
table(0, -23.5, 4.0, 1.4)
for x in (-9.5, -3.2, 3.2, 9.5):
    armure(x, -26.0)
for x in (-6.4, 0, 6.4):
    banniere(x, -26.52)
torche(-11.6, -22, 1, 0); torche(11.6, -22, -1, 0); torche(-11.6, -13, 1, 0); torche(11.6, -13, -1, 0)

# Cour aux corneilles (nord-est)
torche(12.4, -23, 1, 0); torche(29.6, -11, -1, 0)

# ---------------------------------------------------------------- GOTHIQUE
LUEUR = mat("vitre_rouge", (230, 34, 30), 0.3, 0, 1.7)
RESEAU = mat("reseau", (38, 30, 40), 0.7)
ARDOISE = mat("ardoise", (38, 34, 58), 0.55, 0.2)
FACADE = mat("facade", (78, 68, 86), 0.9)


def ogive(x, y, z, larg, haut, axe="z", sens=1, m=None, cadre=True):
    """Fenêtre en arc brisé, plaquée sur un plan ; axe = normale."""
    def pt(u, v, d=0.0):
        return (x + u, y + v, z + d * sens) if axe == "z" else (x + d * sens, y + v, z + u)
    l, naissance = larg / 2, haut * 0.62
    fleche = haut - naissance
    contour = [(-l, 0), (l, 0), (l, naissance)]
    contour += [(l * (1 - t ** 1.6), naissance + fleche * t) for t in (0.3, 0.55, 0.8)]
    contour += [(0, haut)]
    contour += [(-l * (1 - t ** 1.6), naissance + fleche * t) for t in (0.8, 0.55, 0.3)]
    contour += [(-l, naissance)]
    pts = [pt(u, v) for u, v in contour]
    poly(pts if (axe == "z") == (sens > 0) else pts[::-1], m or LUEUR)

    def barre(a, b, e):
        (u0, v0), (u1, v1) = a, b
        n = math.hypot(u1 - u0, v1 - v0) or 1
        du, dv = -(v1 - v0) / n * e, (u1 - u0) / n * e
        q = [pt(u0 + du, v0 + dv, 0.04), pt(u0 - du, v0 - dv, 0.04),
             pt(u1 - du, v1 - dv, 0.04), pt(u1 + du, v1 + dv, 0.04)]
        poly(q if (axe == "z") != (sens > 0) else q[::-1], RESEAU)
    if cadre:
        for i, a in enumerate(contour):
            barre(a, contour[(i + 1) % len(contour)], larg * 0.06)
    barre((0, 0), (0, haut), larg * 0.035)
    barre((-l, naissance), (l, naissance), larg * 0.03)
    barre((-l, naissance * 0.5), (l, naissance * 0.5), larg * 0.025)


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
        ogive(x, base - 3.2 - k * 4.2, z + r * 0.93 + 0.03, r * 0.55, 2.4)


def cathedrale():
    """Grande façade néogothique, centrée sur l'origine, tournée vers le sud."""
    avant = set(bpy.context.scene.collection.objects)
    boite(0, 8, -2, 17, 16, 4, FACADE)
    poly([(-8.5, 16, 0.02), (8.5, 16, 0.02), (0, 25, 0.02)], FACADE)
    for s in (-1, 1):
        boite(s * 4.3, 20.6, 0.15, 12.6, 0.45, 0.4, ARDOISE).rotation_euler.y = s * math.atan2(9, 8.5)
    rosace(0, 12.2, 0.1, 2.7)
    ogive(0, 0, 0.08, 3.4, 6.5)
    ogive(0, 17.0, 0.08, 1.6, 4.2)
    for x in (-5.6, -3.2, 3.2, 5.6):
        ogive(x, 2.0, 0.08, 1.5, 5.6)
    for x in (-5.4, 5.4):
        ogive(x, 9.4, 0.08, 1.9, 5.2)
    for x in (-8.2, -6.6, -2.1, 2.1, 6.6, 8.2):
        boite(x, 7, 0.45, 0.55, 14, 0.9, FACADE, biseau=0.08)
        cyl(x, 15.6, 0.45, 0.42, 3.2, ARDOISE, r2=0.0, seg=6)
    for s in (-1, 1):
        fleche(s * 10.6, -1.0, 21, 2.3, 13)
        fleche(s * 17.5, -3.5, 13, 1.9, 8, 2)
        boite(s * 14, 5, -4, 6, 10, 3, FACADE)
        poly([(s * 11, 10, -2.45), (s * 17, 10, -2.45), (s * 14, 14, -2.45)][::s], ARDOISE)
        for x in (12.6, 14, 15.4):
            ogive(s * x, 2.6, -2.45, 0.85, 4.6)
    fleche(0, -7, 24, 1.8, 14, 1)
    neufs = [o for o in bpy.context.scene.collection.objects if o not in avant]
    return joindre(neufs, "cathedrale")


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

# fusion du décor fixe (tout ce qui n'est pas un mur) pour alléger le rendu
reste = [o for o in bpy.context.scene.collection.objects if not o.name.startswith(("mur_", "lustre_"))]
joindre(reste, "decor")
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
exporter(perso_objs, "personnages.glb")
exporter(cath, "cathedrale.glb", normales=False)
with open(os.path.join(SORTIE, "niveau.json"), "w") as f:
    json.dump({"murs": MURS, "obstacles": OBSTACLES, "torches": TORCHES,
               "cercueil": CERCUEIL, "lutrin": LUTRIN, "candelabres": CANDELABRES,
               "relique": RELIQUE, "gouffre": GOUFFRE, "objets": OBJETS}, f, separators=(",", ":"))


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
poser("coupe", -3, 1.02, 2.6)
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
