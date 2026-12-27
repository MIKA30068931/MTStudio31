"""Modélise les voitures et les personnages, puis les exporte en GLB (ville : voir ville.py).

Usage : python construire.py   (module bpy)  ou  blender -b -P construire.py
Toutes les créations sont originales. Avant = axe -Y (devient +Z dans le jeu).
"""
import bpy, bmesh, math, sys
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
        caisse=[(-2.25, .66, .34, .55), (-2.0, .86, .24, .68), (-1.35, .96, .23, .91), (-.6, .9, .23, .88),
                (.4, .89, .23, .93), (1.3, .97, .23, 1.02), (1.9, .93, .28, .98), (2.18, .8, .4, .9)],
        habitacle=[(-.95, .78, .72, .84, .9), (.0, .8, .6, .88, 1.36), (.45, .8, .6, .9, 1.39),
                   (.95, .8, .58, .93, 1.33), (1.8, .76, .64, .96, 1.03)]),
    "mistral": dict(couleur="0f56c9", r=0.41, essieux=(-1.45, 1.35),
        caisse=[(-2.38, .7, .26, .42), (-2.1, .9, .2, .56), (-1.45, 1.02, .2, .93), (-.7, .9, .2, .8),
                (.3, .9, .2, .86), (1.35, 1.05, .22, 1.02), (1.95, .98, .28, .98), (2.28, .84, .4, .88)],
        habitacle=[(-1.0, .74, .68, .76, .82), (-.1, .8, .56, .82, 1.19), (.35, .8, .54, .85, 1.23),
                   (.8, .78, .52, .88, 1.18), (1.75, .66, .56, .96, 1.01)]),
    "bison": dict(couleur="2f5232", r=0.52, essieux=(-1.6, 1.55),
        caisse=[(-2.45, .92, .62, 1.08), (-2.25, 1.02, .5, 1.22), (-1.6, 1.07, .48, 1.27), (-.7, 1.02, .46, 1.28),
                (.9, 1.02, .46, 1.28), (1.55, 1.07, .48, 1.3), (2.25, 1.03, .5, 1.27), (2.45, .96, .62, 1.2)],
        habitacle=[(-1.0, .94, .9, 1.24, 1.3), (-.55, .95, .8, 1.25, 1.95), (.1, .95, .8, 1.26, 2.0),
                   (.75, .95, .8, 1.26, 1.96), (.9, .94, .88, 1.24, 1.32)]),
    # voitures de la circulation : peinture recolorée dans le jeu
    "berline": dict(couleur="c9ccd0", r=0.35, essieux=(-1.42, 1.4),
        caisse=[(-2.38, .7, .34, .66), (-2.1, .87, .24, .82), (-1.42, .92, .22, .93), (-.6, .91, .22, .97),
                (.6, .91, .22, 1.0), (1.4, .92, .22, 1.04), (2.05, .89, .28, 1.02), (2.38, .76, .4, .92)],
        habitacle=[(-1.0, .8, .74, .92, .98), (-.15, .81, .62, .96, 1.42), (.45, .81, .62, .98, 1.47),
                   (1.05, .81, .61, 1.0, 1.42), (1.85, .78, .68, 1.02, 1.08)]),
    "citadine": dict(couleur="c9ccd0", r=0.32, essieux=(-1.2, 1.2),
        caisse=[(-1.92, .68, .34, .7), (-1.68, .82, .24, .86), (-1.2, .86, .22, .96), (-.4, .85, .22, 1.0),
                (.5, .85, .22, 1.03), (1.2, .87, .22, 1.06), (1.7, .84, .28, 1.05), (1.92, .74, .4, .98)],
        habitacle=[(-1.05, .75, .7, .94, 1.0), (-.35, .77, .6, .98, 1.45), (.2, .77, .61, 1.0, 1.52),
                   (1.2, .76, .59, 1.02, 1.46), (1.72, .74, .64, 1.02, 1.1)]),
    "familiale": dict(couleur="c9ccd0", r=0.39, essieux=(-1.42, 1.42),
        caisse=[(-2.32, .8, .42, .86), (-2.08, .93, .32, 1.02), (-1.42, .97, .3, 1.1), (-.5, .95, .3, 1.13),
                (.6, .95, .3, 1.15), (1.42, .97, .3, 1.17), (2.05, .94, .36, 1.15), (2.3, .84, .48, 1.06)],
        habitacle=[(-1.1, .85, .79, 1.08, 1.14), (-.4, .86, .7, 1.1, 1.66), (.3, .86, .71, 1.12, 1.74),
                   (1.5, .85, .69, 1.14, 1.68), (2.1, .83, .74, 1.14, 1.22)]),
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


def interieur(hab, toit):
    """Habitacle visible derrière les vitres : plancher, sièges, volant, conducteur."""
    noir, cuir = mat("habillage", "17181b", .8), mat("cuir", "3a2a22", .6)
    bm = bmesh.new()
    g = [bm.verts.new((-wb * .955, y, b + .1)) for y, wb, wt, b, h in hab[2:-2]]
    d = [bm.verts.new((wb * .955, y, b + .1)) for y, wb, wt, b, h in hab[2:-2]]
    for i in range(len(g) - 1):
        bm.faces.new((g[i], g[i + 1], d[i + 1], d[i]))
    objet("plancher", bm, noir)
    haut = [q for q in hab if q[4] > toit - .1]
    y0, y1, base = haut[0][0], haut[-1][0], haut[0][3]
    ys = y0 + (y1 - y0) * .2               # dossiers avant
    tete = toit - .07
    boite("tableau", (0, y0 - .32, base + .1), (haut[0][1] * 1.7, .3, .12), noir, .04)
    boite("retro_int", (0, y0 + .02, toit - .13), (.2, .03, .06), noir, .01)
    for s in (-1, 1):
        boite("dossier", (s * .36, ys + .16, base + .17), (.46, .14, .42), cuir, .05).rotation_euler.x = -.18
        boite("appui", (s * .36, ys + .22, min(base + .46, tete - .1)), (.25, .09, .17), cuir, .04)
    if hab[-1][0] - y1 > .3 and y1 - ys > .5:
        boite("banquette", (0, y1 - .02, base + .14), (1.25, .14, .3), cuir, .05)
    v = tour("volant", 0, 0, 0, [(-.014, .165), (.014, .165), (.014, .19), (-.014, .19), (-.014, .165)], noir, 28)
    v.location, v.rotation_euler = (.36, y0 - .1, base + .17), (0, 0, math.pi / 2 - .0)
    v.rotation_euler = (0, .45, math.pi / 2)
    ht, peau, habit = min(base + .4, tete - .13), mat("peau", "b98662", .6), mat("habit", "39424f", .9)
    corps = [boule("conducteur", (.36, ys + .02, ht), (.085, .1, .125), peau),
             boule("c", (.36, ys + .045, ht + .035), (.093, .1, .105), mat("cheveux", "20150f", .8)),
             boule("b", (.36, ys + .05, ht - .34), (.23, .13, .24), habit)]
    for s in (-1, 1):
        b = boule("b", (.36 + s * .19, (ys + y0) / 2 - .02, ht - .3), (.05, abs(ys - y0) / 2 + .12, .05), habit)
        corps.append(b)
    joindre(corps).name = "conducteur"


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
    interieur(hab, toit)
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
        px, pl = s * nez[1] * .72, nez[1] * .4
        boite("optique", (px, avant - .005, z_av), (pl, .07, .13), mat("optique", "0c0e12", .12, .3), .03)
        for q in (-.26, .2):                # deux projecteurs cerclés et un filet diurne
            cylindre("cercle", (px + q * pl, avant - .04, z_av + .012), .042, .02, chrome, "Y", 20)
            cylindre("projecteur", (px + q * pl, avant - .047, z_av + .012), .032, .02, mat("phare", "eaf4ff", lueur=2.2), "Y", 20)
        boite(f"phare{s}", (px, avant - .043, z_av - .046), (pl * .86, .012, .012), mat("phare", "eaf4ff", lueur=2.2), .004)
        # poignée de porte
        ym = hab[len(hab) // 2][0] + .12
        w = next(q for q in st if q[0] >= ym)
        boite("poignee", (s * (w[1] * .965 + .008), ym, w[2] + (w[3] - w[2]) * .8), (.03, .17, .028), chrome, .01)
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
    fixes = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith(("roue_", "conducteur"))]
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


# ---------------------------------------------------------------- pilotes et passants
PILOTES = {
    # nom : (peau, haut, pantalon, cheveux, coiffure, carrure, tenue)
    "rafa": ("b97c52", "d8d8d8", "2b3a55", "1c120c", "court", 1.08, "pantalon"),
    "ines": ("c98e66", "a81f4d", "1d1d22", "2a140a", "queue", .9, "pantalon"),
    "tao": ("e0b088", "e0a80a", "3d3f45", "08080a", "casquette", .95, "pantalon"),
    "jo": ("6b4129", "1f8a70", "6e6251", "0d0806", "afro", 1.02, "pantalon"),
    "passant1": ("d9a37c", "f0ede4", "7a94ad", "4a3020", "court", 1.0, "short"),
    "passant2": ("8a5a3b", "e58a6b", "efe6d2", "120b07", "long", .88, "short"),
    "passant3": ("e3b592", "5c7fa3", "c2ab84", "8a8580", "court", 1.1, "short"),
    "passant4": ("5a3724", "f3d36b", "2f3b52", "0d0806", "afro", .92, "pantalon"),
}


def galbe(nom, sections, materiau, seg=18):
    """Peau tendue sur des ellipses (cx, cy, z, rayon x, rayon y)."""
    st = lisser(sections, 4)
    bm = bmesh.new()
    an = [[bm.verts.new((cx + rx * math.cos(k * math.tau / seg), cy + ry * math.sin(k * math.tau / seg), z))
           for k in range(seg)] for cx, cy, z, rx, ry in st]
    for a, b in zip(an, an[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bm.faces.new(an[0])
    bm.faces.new(an[-1])
    o = objet(nom, bm, materiau)
    lisse(o, 70)
    return o


def pivot(o, p):
    p = Vector(p)
    for v in o.data.vertices:
        v.co -= p
    o.location = p


def boule(nom, centre, rayons, materiau):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=1)
    bmesh.ops.scale(bm, verts=bm.verts, vec=rayons)
    bmesh.ops.translate(bm, verts=bm.verts, vec=centre)
    o = objet(nom, bm, materiau)
    lisse(o, 80)
    return o


def pilote(nom, spec):
    peau_c, haut_c, bas_c, chev_c, coiffure, k, tenue = spec
    vider()
    peau, haut = mat("peau", peau_c, .55), mat("haut", haut_c, .85)
    bas, chev = mat("bas", bas_c, .9), mat("cheveux", chev_c, .75)
    chaussure, blanc = mat("chaussure", "e4e1da", .6), mat("blanc_oeil", "f4f1ec", .3)
    fonce = mat("fonce", "1a1310", .4)
    corps = [
        galbe("torse", [(0, 0, .93, .165 * k, .115), (0, 0, 1.05, .15 * k, .108), (0, -.01, 1.2, .172 * k, .12),
                        (0, -.005, 1.34, .195 * k, .122), (0, 0, 1.43, .175 * k, .1), (0, .01, 1.485, .075, .07)], haut, 22),
        galbe("bassin", [(0, .005, .8, .15 * k, .11), (0, .01, .88, .172 * k, .125), (0, 0, .97, .158 * k, .115)], bas, 22),
        galbe("cou", [(0, .012, 1.44, .06, .062), (0, .008, 1.52, .053, .056), (0, 0, 1.58, .056, .06)], peau),
        galbe("tete", [(0, -.028, 1.545, .028, .034), (0, -.022, 1.565, .05, .062), (0, -.012, 1.61, .066, .083),
                       (0, -.004, 1.665, .074, .094), (0, .002, 1.72, .077, .098), (0, .008, 1.77, .067, .086),
                       (0, .012, 1.8, .03, .04)], peau, 24),
        boule("nez", (0, -.1, 1.655), (.012, .02, .022), peau),
        boite("bouche", (0, -.089, 1.603), (.042, .008, .009), mat("levres", "8c4a40", .5), .003),
    ]
    for s in (-1, 1):
        corps += [boule("oeil", (s * .031, -.084, 1.682), (.013, .008, .008), blanc),
                  boule("iris", (s * .031, -.0905, 1.682), (.006, .004, .006), fonce),
                  boite("sourcil", (s * .032, -.092, 1.702), (.032, .008, .006), chev, .002),
                  boule("oreille", (s * .078, .008, 1.665), (.01, .02, .028), peau)]
    if coiffure == "afro":
        corps.append(boule("coupe", (0, .035, 1.745), (.125, .125, .115), chev))
    else:
        corps.append(boule("coupe", (0, .024, 1.722), (.086, .1, .096), chev))
    if coiffure == "queue":
        corps.append(galbe("queue", [(0, .12, 1.76, .02, .02), (0, .16, 1.7, .035, .03), (0, .15, 1.58, .03, .025), (0, .13, 1.46, .008, .008)], chev))
    if coiffure == "long":
        corps.append(galbe("meches", [(0, .05, 1.74, .085, .07), (0, .06, 1.62, .092, .06), (0, .065, 1.48, .1, .045), (0, .07, 1.36, .07, .02)], chev))
    if coiffure == "casquette":
        rouge = mat("casquette", "a92a22", .8)
        corps += [boule("calotte", (0, .012, 1.745), (.092, .108, .08), rouge),
                  boite("visiere", (0, -.125, 1.745), (.14, .11, .012), rouge, .005)]
    appliquer_modificateurs()
    joindre(corps).name = "corps"
    for s in (-1, 1):
        c, x, h = "g" if s > 0 else "d", s * .215 * k, s * .088 * k
        bras = galbe(f"bras_{c}", [(x - s * .03, 0, 1.44, .035, .045), (x, 0, 1.4, .056, .06), (x + s * .012, 0, 1.3, .052, .056), (x + s * .02, 0, 1.2, .053, .055)], haut)
        coude = galbe("c", [(x + s * .02, 0, 1.23, .04, .042), (x + s * .025, 0, 1.13, .036, .038)], peau)
        joindre([bras, coude])
        pivot(bras, (x, 0, 1.41))
        av = galbe(f"avant_bras_{c}", [(x + s * .025, 0, 1.16, .034, .036), (x + s * .027, -.005, 1.06, .037, .04), (x + s * .03, -.012, .92, .025, .029)], peau)
        main = galbe("m", [(x + s * .03, -.012, .93, .022, .027), (x + s * .03, -.016, .87, .021, .042), (x + s * .027, -.022, .8, .017, .036), (x + s * .024, -.028, .745, .01, .02)], peau)
        joindre([av, main])
        pivot(av, (x + s * .025, 0, 1.14))
        court = tenue == "short"
        jambe = galbe(f"jambe_{c}", [(h, 0, .9, .083 * k, .1), (h, 0, .78, .084 * k, .093), (h, 0, .62, .07, .076), (h, 0, .5, .072 if court else .06, .076 if court else .064)], bas)
        genou = galbe("c", [(h, 0, .56, .05, .054), (h, 0, .46, .048, .05)], peau if court else bas)
        joindre([jambe, genou])
        pivot(jambe, (h, 0, .88))
        mol = peau if court else bas
        tibia = galbe(f"tibia_{c}", [(h, 0, .5, .049, .052), (h, .012, .38, .05, .058), (h, .008, .22, .04 if court else .052, .044 if court else .058), (h, .008, .09, .032 if court else .055, .038 if court else .06)], mol)
        pied = galbe("p", [(h, .01, .1, .038, .05), (h, -.005, .075, .043, .08), (h, -.03, .045, .048, .118), (h, -.035, .0, .05, .128)], chaussure)
        joindre([tibia, pied])
        pivot(tibia, (h, 0, .48))
        for enfant, parent in ((av, bras), (tibia, jambe)):
            enfant.location -= parent.location
            enfant.parent = parent
    exporter(f"pilote_{nom}")


if __name__ == "__main__":                    # python construire.py [voitures|pilotes]
    quoi = sys.argv[1] if len(sys.argv) > 1 else "tout"
    SORTIE.mkdir(exist_ok=True)
    if quoi in ("voitures", "tout"):
        for nom, spec in VOITURES.items():
            voiture(nom, spec)
            print("voiture", nom)
    if quoi in ("pilotes", "tout"):
        for nom, spec in PILOTES.items():
            pilote(nom, spec)
            print("pilote", nom)
