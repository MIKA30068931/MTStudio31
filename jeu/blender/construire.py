"""Modélise la ville, les voitures et les pilotes, puis les exporte en GLB.

Usage : python construire.py   (module bpy)  ou  blender -b -P construire.py
Toutes les créations sont originales. Avant = axe -Y (devient +Z dans le jeu).
"""
import bpy, bmesh, json, math, random
from pathlib import Path
from mathutils import Vector

SORTIE = Path(__file__).resolve().parent.parent / "assets"


def vider():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(nom, couleur, rugosite=0.7, metal=0.0, lueur=0.0):
    m = bpy.data.materials.get(nom)
    if m:
        return m
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    rgb = [(int(couleur[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rugosite
    b.inputs["Metallic"].default_value = metal
    if lueur:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = lueur
    return m


def objet(nom, bm, materiau, origine=(0, 0, 0), biseau=0.0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.translate(bm, verts=bm.verts, vec=-Vector(origine))
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(materiau)
    o = bpy.data.objects.new(nom, me)
    o.location = origine
    bpy.context.collection.objects.link(o)
    if biseau:
        mod = o.modifiers.new("biseau", "BEVEL")
        mod.width, mod.segments = biseau, 4
    return o


def boite(nom, centre, taille, materiau, biseau=0.0, origine=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, verts=bm.verts, vec=taille)
    bmesh.ops.translate(bm, verts=bm.verts, vec=centre)
    return objet(nom, bm, materiau, origine or centre, biseau)


def cylindre(nom, centre, rayon, hauteur, materiau, axe="Z", seg=16, rayon2=None, origine=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=rayon,
                          radius2=rayon if rayon2 is None else rayon2, depth=hauteur)
    if axe != "Z":
        from mathutils import Matrix
        bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, "Y" if axe == "X" else "X"))
    bmesh.ops.translate(bm, verts=bm.verts, vec=centre)
    return objet(nom, bm, materiau, origine or centre)


def profil(nom, points, largeur, materiau, biseau=0.06, resserre=0.0):
    """Extrude une silhouette latérale (y, z) sur la largeur ; resserre le haut."""
    bm = bmesh.new()
    zs = [z for _, z in points]
    bas, haut = min(zs), max(zs)

    def demi(z):
        return largeur / 2 - resserre * (z - bas) / (haut - bas)

    g = [bm.verts.new((-demi(z), y, z)) for y, z in points]
    d = [bm.verts.new((demi(z), y, z)) for y, z in points]
    bm.faces.new(g)
    bm.faces.new(d)
    n = len(points)
    for i in range(n):
        bm.faces.new((g[i], g[(i + 1) % n], d[(i + 1) % n], d[i]))
    return objet(nom, bm, materiau, (0, 0, 0), biseau)


def exporter(nom):
    bpy.ops.export_scene.gltf(filepath=str(SORTIE / f"{nom}.glb"), export_format="GLB",
                              export_apply=True, export_yup=True)


# ---------------------------------------------------------------- voitures
# stations de carrosserie : (y, demi-largeur, bas, haut) ; habitacle : (y, demi-base, demi-toit, base, toit)
VOITURES = {
    "buffle": dict(couleur="7c0f1c", r=0.45, essieux=(-1.55, 1.45),
        caisse=[(-2.48, .78, .42, .78), (-2.3, .96, .3, .92), (-1.6, 1.03, .28, 1.0), (-.6, 1.0, .28, 1.02),
                (.5, .99, .28, 1.06), (1.45, 1.06, .28, 1.14), (2.15, 1.0, .32, 1.08), (2.45, .86, .45, .98)],
        habitacle=[(-.75, .86, .8, .98, 1.04), (.05, .86, .66, 1.0, 1.48), (.55, .86, .66, 1.02, 1.52),
                   (1.05, .86, .64, 1.04, 1.47), (1.85, .84, .72, 1.08, 1.13)]),
    "comete": dict(couleur="e86a0c", r=0.39, essieux=(-1.35, 1.3),
        caisse=[(-2.25, .66, .34, .55), (-2.0, .86, .24, .68), (-1.35, .96, .23, .82), (-.6, .9, .23, .88),
                (.4, .89, .23, .93), (1.3, .97, .23, 1.02), (1.9, .93, .28, .98), (2.18, .8, .4, .9)],
        habitacle=[(-.95, .78, .72, .84, .9), (.0, .8, .6, .88, 1.36), (.45, .8, .6, .9, 1.39),
                   (.95, .8, .58, .93, 1.33), (1.8, .76, .64, .96, 1.03)]),
    "mistral": dict(couleur="0f56c9", r=0.41, essieux=(-1.45, 1.35),
        caisse=[(-2.38, .7, .26, .42), (-2.1, .9, .2, .56), (-1.45, 1.02, .2, .82), (-.7, .9, .2, .8),
                (.3, .9, .2, .86), (1.35, 1.05, .22, 1.02), (1.95, .98, .28, .98), (2.28, .84, .4, .88)],
        habitacle=[(-1.0, .74, .68, .76, .82), (-.1, .8, .56, .82, 1.19), (.35, .8, .54, .85, 1.23),
                   (.8, .78, .52, .88, 1.18), (1.75, .66, .56, .96, 1.01)]),
    "bison": dict(couleur="2f5232", r=0.52, essieux=(-1.6, 1.55),
        caisse=[(-2.45, .92, .62, 1.08), (-2.25, 1.02, .5, 1.22), (-1.6, 1.07, .48, 1.27), (-.7, 1.02, .46, 1.28),
                (.9, 1.02, .46, 1.28), (1.55, 1.07, .48, 1.3), (2.25, 1.03, .5, 1.27), (2.45, .96, .62, 1.2)],
        habitacle=[(-1.0, .94, .9, 1.24, 1.3), (-.55, .95, .8, 1.25, 1.95), (.1, .95, .8, 1.26, 2.0),
                   (.75, .95, .8, 1.26, 1.96), (.9, .94, .88, 1.24, 1.32)]),
}


def lisser(stations, n=5):
    """Catmull-Rom entre les stations."""
    out = []
    for i in range(len(stations) - 1):
        p0, p1 = stations[max(i - 1, 0)], stations[i]
        p2, p3 = stations[i + 1], stations[min(i + 2, len(stations) - 1)]
        for k in range(n):
            t = k / n
            out.append(tuple(
                .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - 3 * c + d - a) * t ** 3)
                for a, b, c, d in zip(p0, p1, p2, p3)))
    return out + [stations[-1]]


def lisse(o, angle=38):
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=math.radians(angle))


def loft(nom, sections, materiaux, choisir):
    """Relie des demi-sections [(x, y, z), ...] (du bas vers le haut), en miroir."""
    bm = bmesh.new()
    anneaux = []
    for demi in sections:
        tour = demi + [(-x, y, z) for x, y, z in reversed(demi[:-1])]
        anneaux.append([bm.verts.new(v) for v in tour])
    n = len(anneaux[0])
    for i in range(len(anneaux) - 1):
        a, b = anneaux[i], anneaux[i + 1]
        for j in range(n):
            f = bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
            f.material_index = choisir(i, min(j, n - 2 - j))
    bm.faces.new(anneaux[0])
    bm.faces.new(anneaux[-1])
    o = objet(nom, bm, materiaux[0])
    for m in materiaux[1:]:
        o.data.materials.append(m)
    lisse(o)
    return o


def tour(nom, x, y, z, profil_xr, materiau, seg=32):
    """Solide de révolution autour d'un axe X : profil [(décalage x, rayon), ...]."""
    bm = bmesh.new()
    anneaux = [[bm.verts.new((x + dx, y + r * math.sin(k * math.tau / seg), z + r * math.cos(k * math.tau / seg)))
                for k in range(seg)] for dx, r in profil_xr]
    for a, b in zip(anneaux, anneaux[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    o = objet(nom, bm, materiau, (x, y, z))
    lisse(o, 45)
    return o


def roue(nom, s, y, r, demi_voie):
    x = s * demi_voie
    gomme = mat("gomme", "121214", .85)
    alu = mat("jante", "b9bec6", .25, 1.0)
    sombre = mat("noir", "0b0b0d", .6)
    pieces = [tour(nom, x, y, r, [(-.17 * s, r * .68), (-.18 * s, r * .9), (-.12 * s, r), (.12 * s, r),
                                  (.18 * s, r * .9), (.17 * s, r * .68)], gomme),
              tour("fond", x, y, r, [(.02 * s, .02), (.03 * s, r * .66)], sombre),
              tour("disque", x, y, r, [(.07 * s, .05), (.08 * s, r * .5)], mat("disque", "6d6f73", .35, 1.0)),
              tour("levre", x, y, r, [(.14 * s, r * .6), (.185 * s, r * .66), (.17 * s, r * .69)], alu),
              tour("moyeu", x, y, r, [(.1 * s, r * .2), (.19 * s, r * .15), (.2 * s, .01)], alu, 16)]
    for k in range(7):
        a = k * math.tau / 7
        b = boite("rayon", (x + .15 * s, y + math.sin(a) * r * .38, r + math.cos(a) * r * .38),
                  (.035, .055, r * .5), alu, .012, origine=(x + .15 * s, y + math.sin(a) * r * .38, r + math.cos(a) * r * .38))
        b.rotation_euler.x = -a
        pieces.append(b)
    appliquer_modificateurs()
    joindre(pieces)


def voiture(nom, spec):
    vider()
    r, (yav, yar) = spec["r"], spec["essieux"]
    peinture = mat("peinture", spec["couleur"], .28, .65)
    noir = mat("noir", "0b0b0d", .6)
    carbone = mat("carbone", "15161a", .35, .4)
    chrome = mat("chrome", "c8ccd2", .15, 1.0)
    vitre = mat("vitre", "0a121c", .04, .9)
    st = lisser(spec["caisse"])
    sections = []
    for y, w, bas, haut in st:
        h = haut - bas
        sections.append([(0, y, bas), (w * .82, y, bas), (w * .96, y, bas + h * .12), (w, y, bas + h * .45),
                         (w * .985, y, bas + h * .72), (w * .93, y, bas + h * .9), (w * .72, y, haut),
                         (w * .3, y, haut + .025), (0, y, haut + .03)])
    caisse = loft("caisse", sections, [peinture, carbone], lambda i, j: 1 if j < 2 else 0)
    largeur = max(w for _, w, _, _ in st)
    for s in (-1, 1):                       # passages de roue
        for y in (yav, yar):
            outil = cylindre("outil", (s * 1.05, y, r), r + .07, 1.1, noir, "X", 40)
            mod = caisse.modifiers.new("passage", "BOOLEAN")
            mod.object, mod.operation, mod.solver, mod.material_mode = outil, "DIFFERENCE", "EXACT", "TRANSFER"
            bpy.context.view_layer.objects.active = caisse
            bpy.ops.object.modifier_apply(modifier=mod.name)
            bpy.data.objects.remove(outil)
    lisse(caisse)

    hab = lisser(spec["habitacle"])
    toit = max(h for *_, h in hab)
    sections = []
    for y, wb, wt, base, h in hab:
        d = h - base
        sections.append([(0, y, base - .08), (wb, y, base - .04), (wt + (wb - wt) * .12, y, base + d * .86),
                         (wt * .84, y, base + d * .99), (0, y, h + .035)])
    loft("habitacle", sections, [vitre, peinture],
         lambda i, j: 1 if j == 2 or (j == 3 and min(hab[i][4], hab[i + 1][4]) > toit - .09) else 0)
    milieu = len(hab) // 2                  # montant central
    y, wb, wt, base, h = hab[milieu]
    for s in (-1, 1):
        m = boite("montant", (s * (wb + wt) / 2, y, (base + h) / 2 - .02), (.04, .09, h - base - .06), noir, .01)
        m.rotation_euler.y = -s * math.atan2(wb - wt, h - base)

    avant, arriere = st[0][0], st[-1][0]
    nez, cul = st[0], st[-1]
    z_av, z_ar = nez[2] + (nez[3] - nez[2]) * .66, cul[2] + (cul[3] - cul[2]) * .7
    boite("calandre", (0, avant - .015, z_av - .03), (nez[1] * .95, .05, .15), noir, .02)
    for k in range(3):
        boite("lame", (0, avant - .045, z_av - .075 + k * .045), (nez[1] * .9, .012, .012), chrome)
    boite("prise_basse", (0, avant + .01, nez[2] + .03), (nez[1] * 1.3, .1, .13), noir, .03)
    boite("lame_av", (0, avant + .05, nez[2] - .05), (nez[1] * 1.75, .3, .04), carbone, .012)
    boite("diffuseur", (0, arriere - .06, cul[2] - .02), (cul[1] * 1.5, .25, .16), carbone, .03)
    for s in (-1, 1):
        boite(f"phare{s}", (s * nez[1] * .72, avant - .005, z_av), (nez[1] * .36, .07, .1), mat("phare", "eaf4ff", lueur=2.2), .025)
        boite(f"feu{s}", (s * cul[1] * .6, arriere + .005, z_ar), (cul[1] * .55, .06, .07), mat("feu", "ff0a18", lueur=3), .018)
        yr, hr = spec["habitacle"][0][0] + .42, spec["habitacle"][0][3] + .14
        boite("pied_retro", (s * (spec["habitacle"][0][1] + .08), yr, hr - .04), (.22, .05, .04), noir, .01)
        boite(f"retro{s}", (s * (spec["habitacle"][0][1] + .22), yr, hr), (.14, .17, .12), peinture, .045)
        boite("bas_caisse", (s * (largeur - .08), (yav + yar) / 2, spec["caisse"][2][2] + .03),
              (.1, yar - yav - 2 * r - .2, .12), carbone, .03)
        cylindre(f"sortie{s}", (s * .55, arriere - .02, cul[2] + .08), .085, .18, chrome, "Y", 20)
        cylindre("trou", (s * .55, arriere + .075, cul[2] + .08), .062, .01, noir, "Y", 20)
        for cote, y in (("av", yav), ("ar", yar)):
            roue(f"roue_{cote}_{'g' if s > 0 else 'd'}", s, y, r, largeur - .17)
    boite("plaque", (0, arriere + .02, z_ar - .2), (.5, .02, .13), mat("plaque", "e8e8e8", .5))
    if nom == "buffle":
        boite("compresseur", (0, -1.3, 1.1), (.55, .66, .2), chrome, .07)
        for x in (-.15, .15):
            cylindre("trompe", (x, -1.48, 1.25), .1, .14, chrome, "Y", 20)
    if nom == "comete":
        boite("aileron", (0, 2.0, 1.32), (1.75, .34, .045), carbone, .018)
        for s in (-1, 1):
            boite("derive", (s * .88, 2.0, 1.32), (.035, .38, .16), carbone, .012)
            boite(f"montant{s}", (s * .55, 1.98, 1.15), (.05, .14, .34), noir, .012)
    if nom == "mistral":
        boite("becquet", (0, 2.18, 1.02), (1.6, .2, .06), carbone, .025)
    if nom == "bison":
        for s in (-1, 1):
            boite(f"arceau{s}", (s * .82, 1.15, 1.65), (.09, .09, .75), noir, .03)
            boite("marchepied", (s * 1.08, 0, .46), (.18, 1.9, .06), noir, .02)
        boite("rampe", (0, 1.15, 2.04), (1.73, .12, .1), noir, .03)
        for x in (-.55, -.18, .18, .55):
            boite(f"spot{x}", (x, 1.08, 2.05), (.22, .06, .12), mat("phare", "eaf4ff", lueur=2.2), .02)
    appliquer_modificateurs()
    fixes = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith("roue_")]
    bpy.context.view_layer.update()
    joindre(fixes).name = "carrosserie"
    exporter(f"voiture_{nom}")


def joindre(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    return objs[0]


def appliquer_modificateurs():
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and o.modifiers:
            bpy.context.view_layer.objects.active = o
            for m in list(o.modifiers):
                bpy.ops.object.modifier_apply(modifier=m.name)


# ---------------------------------------------------------------- pilotes
PILOTES = {
    # nom : (peau, haut, pantalon, cheveux, style, carrure)
    "rafa": ("b97c52", "d8d8d8", "2b3a55", "1c120c", "court", 1.15),
    "ines": ("c98e66", "c2185b", "1d1d22", "2a140a", "queue", .9),
    "tao": ("e0b088", "f2b705", "3d3f45", "08080a", "casquette", .95),
    "jo": ("6b4129", "1f8a70", "6e6251", "0d0806", "afro", 1.05),
}


def pilote(nom, spec):
    peau_c, haut_c, bas_c, chev_c, style, k = spec
    vider()
    peau, haut = mat("peau", peau_c, .6), mat("haut", haut_c, .8)
    bas, chev = mat("bas", bas_c, .9), mat("cheveux", chev_c, .9)
    chaussure = mat("chaussure", "17171a", .5)
    boite("torse", (0, 0, 1.22), (.5 * k, .28, .6), haut, .1)
    boite("bassin", (0, 0, .9), (.42 * k, .26, .16), bas, .05)
    boite("cou", (0, 0, 1.56), (.13, .13, .12), peau, .03)
    boite("tete", (0, 0, 1.75), (.29, .28, .32), peau, .12)
    for s in (-1, 1):
        boite(f"oeil{s}", (s * .065, -.142, 1.78), (.045, .012, .03), chaussure)
        cote = "g" if s > 0 else "d"
        x = s * (.25 * k + .09)
        epaule = (x, 0, 1.46)
        bras = boite(f"bras_{cote}", (x, 0, 1.31), (.15 * k, .17, .34), haut, .06, epaule)
        av = boite("av", (x, 0, 1.0), (.12 * k, .13, .32), peau, .05)
        main = boite("m", (x, 0, .8), (.1, .11, .12), peau, .04)
        appliquer_modificateurs()
        joindre([bras, av, main])
        hanche = (s * .12 * k, 0, .9)
        jambe = boite(f"jambe_{cote}", (s * .12 * k, 0, .5), (.19 * k, .21, .8), bas, .06, hanche)
        pied = boite("p", (s * .12 * k, -.05, .06), (.2 * k, .34, .12), chaussure, .04)
        appliquer_modificateurs()
        joindre([jambe, pied])
    if style == "court":
        boite("coupe", (0, .02, 1.9), (.31, .27, .07), chev, .03)
    elif style == "queue":
        boite("coupe", (0, .03, 1.9), (.33, .3, .11), chev, .05)
        boite("queue", (0, .2, 1.68), (.13, .12, .4), chev, .06)
    elif style == "casquette":
        boite("calotte", (0, 0, 1.91), (.32, .31, .11), mat("casquette", "c62828", .8), .05)
        boite("visiere", (0, -.22, 1.87), (.24, .18, .03), mat("casquette", "c62828", .8), .01)
    else:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=.23)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0, .06, 1.93))
        objet("coupe", bm, chev)
    appliquer_modificateurs()
    for o in bpy.context.scene.objects:
        lisse(o, 55)
    exporter(f"pilote_{nom}")


# ---------------------------------------------------------------- ville
BLOC, ROUTE, N = 46, 16, 5          # côté d'un pâté, largeur de rue, pâtés par côté
PAS = BLOC + ROUTE
DEMI = (N * PAS + ROUTE) / 2


def ville():
    vider()
    random.seed(31)
    lampes = []
    obstacles = []                   # [x, z, demi-largeur, demi-profondeur] repère du jeu
    bitume = mat("bitume", "33353b", .9)
    trottoir = mat("trottoir", "8d8a86", .95)
    jaune, blanc = mat("ligne_jaune", "e8b923", .7), mat("ligne_blanche", "e6e6e6", .7)
    facades = [mat(f"facade{i}", c, .85) for i, c in enumerate(
        ["9a4f3f", "c9b79c", "4f6272", "7d7f86", "b5754a", "5b4a63"])]
    fen_on = mat("fenetre_allumee", "ffd27a", lueur=1.6)
    fen_off = mat("fenetre", "1b2838", .15, .5)
    neons = [mat(f"neon{i}", c, lueur=3) for i, c in enumerate(["ff2bd6", "22e5ff", "ff8a1e"])]
    boite("sol", (0, 0, -.25), (DEMI * 2, DEMI * 2, .5), bitume)

    def obstacle(x, y, dx, dy):
        obstacles.append([round(x, 2), round(-y, 2), round(dx, 2), round(dy, 2)])

    centres = [-DEMI + ROUTE + BLOC / 2 + i * PAS for i in range(N)]
    rues = [-DEMI + ROUTE / 2 + i * PAS for i in range(N + 1)]

    for rx in rues:                  # marquage au sol
        t = -DEMI + 2
        while t < DEMI - 2:
            if all(abs(t - r) > ROUTE / 2 + 1 for r in rues):
                boite("l", (rx, t, .012), (.22, 2.4, .01), jaune)
                boite("l", (t, rx, .012), (2.4, .22, .01), jaune)
            t += 4.5
        for ry in rues:              # passages piétons
            for k in range(-3, 4):
                for s in (-1, 1):
                    boite("z", (rx + k * 1.9, ry + s * 10, .011), (.8, 2.6, .01), blanc)
                    boite("z", (rx + s * 10, ry + k * 1.9, .011), (2.6, .8, .01), blanc)

    def immeuble(x, y, dx, dy, h):
        boite("imm", (x, y, h / 2), (dx, dy, h), random.choice(facades))
        boite("corniche", (x, y, h + .2), (dx + .5, dy + .5, .4), trottoir)
        obstacle(x, y, dx / 2, dy / 2)
        z = 4.2
        while z < h - 1.5:
            for face in range(4):
                long = dx if face < 2 else dy
                n = int((long - 2) // 2.6)
                for i in range(n):
                    u = (i - (n - 1) / 2) * 2.6
                    m = fen_on if random.random() < .28 else fen_off
                    s = -1 if face % 2 else 1
                    if face < 2:
                        boite("f", (x + u, y + s * (dy / 2 + .03), z), (1.3, .06, 1.5), m)
                    else:
                        boite("f", (x + s * (dx / 2 + .03), y + u, z), (.06, 1.3, 1.5), m)
            z += 3.2
        neon, s = random.choice(neons), random.choice((-1, 1))
        boite("enseigne", (x, y + s * (dy / 2 + .12), 3.1), (dx * .55, .16, .55), neon)
        boite("vitrine", (x, y + s * (dy / 2 + .05), 1.4), (dx * .7, .1, 2.3), fen_off)

    def palmier(x, y):
        h = random.uniform(5.5, 8)
        cylindre("tronc", (x, y, h / 2), .28, h, mat("tronc", "7a5532"), seg=8, rayon2=.18)
        feuille = mat("feuille", "2f8f46", .8)
        for k in range(7):
            a = k * math.tau / 7
            f = boite("feuille", (x + math.cos(a) * 1.25, y + math.sin(a) * 1.25, h - .1), (2.6, .55, .08), feuille)
            f.rotation_euler = (0, .35, a)
        obstacle(x, y, .3, .3)

    def lampadaire(x, y):
        metal = mat("metal", "2a2d33", .4, .8)
        cylindre("mat", (x, y, 2.8), .12, 5.6, metal, seg=8)
        boite("lampe", (x, y, 5.7), (.7, .7, .25), mat("lumiere", "ffe3a3", lueur=4), .06)
        obstacle(x, y, .15, .15)

    for i, cx in enumerate(centres):
        for j, cy in enumerate(centres):
            boite("trottoir", (cx, cy, .06), (BLOC, BLOC, .12), trottoir)
            b = BLOC / 2 - 1.2
            for s in (-1, 1):
                for t in (-1, 1):
                    lampadaire(cx + s * b, cy + t * b)
                    lampes.append([round(cx + s * (b + .8), 2), round(-(cy + t * (b + .8)), 2)])
                if (i, j) != (2, 2):
                    palmier(cx + s * b, cy)
                    palmier(cx, cy + s * b)
            if (i, j) == (2, 2):     # place centrale : le garage
                mur = mat("garage", "37474f", .7)
                for nom, c, d in (("fond", (cx, cy + 13, 3), (22, 1, 6)),
                                  ("cote_g", (cx - 11, cy + 7, 3), (1, 13, 6)),
                                  ("cote_d", (cx + 11, cy + 7, 3), (1, 13, 6))):
                    boite(nom, c, d, mur)
                    obstacle(c[0], c[1], d[0] / 2, d[1] / 2)
                boite("auvent", (cx, cy + 7, 6.2), (23, 13.5, .4), mur)
                boite("enseigne_garage", (cx, cy + .2, 6.9), (9, .3, .45), mat("neon_garage", "ff8a1e", lueur=1.2))
                continue
            for s in (-1, 1):
                for t in (-1, 1):
                    dx, dy = random.uniform(12, 16), random.uniform(12, 16)
                    immeuble(cx + s * 10, cy + t * 10, dx, dy, random.uniform(7, 24 if (i + j) % 3 else 34))

    for s in (-1, 1):                # murets de bord de carte
        beton = mat("muret", "b9b4ab")
        boite("muret", (s * DEMI, 0, .7), (1, DEMI * 2, 1.4), beton)
        boite("muret", (0, s * DEMI, .7), (DEMI * 2, 1, 1.4), beton)
        obstacle(s * DEMI, 0, .5, DEMI)
        obstacle(0, s * DEMI, DEMI, .5)

    # fusion par matériau : très peu d'appels de dessin dans le navigateur
    par_mat = {}
    bpy.context.view_layer.update()
    for o in bpy.context.scene.objects:
        par_mat.setdefault(o.data.materials[0].name, []).append(o)
    for nom, objs in par_mat.items():
        appliquer = [o for o in objs if o.modifiers]
        for o in appliquer:
            o.modifiers.clear()
        joindre(objs).name = f"ville_{nom}"
    exporter("ville")
    (SORTIE / "ville.json").write_text(json.dumps(
        {"demi": DEMI, "rues": [round(r, 2) for r in rues], "bloc": BLOC, "route": ROUTE,
         "obstacles": obstacles, "lampes": lampes}))


if __name__ == "__main__":
    SORTIE.mkdir(exist_ok=True)
    for nom, spec in VOITURES.items():
        voiture(nom, spec)
        print("voiture", nom)
    for nom, spec in PILOTES.items():
        pilote(nom, spec)
        print("pilote", nom)
    ville()
    print("ville ok")
