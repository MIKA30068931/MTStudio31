"""Transforme les animaux à facettes (Quaternius, CC0) en animaux réalistes.

Pour chaque espèce : corps lissé sans perte de volume, robe peinte par zones
anatomiques, longueur et sens du poil par sommet (attribut _POIL), vrais yeux.
Squelette et animations d'origine conservés.

Usage : python blender/affiner_animaux.py <dossier de travail> [espèce…]
Lit <espèce>.json et écrit <espèce>_affine.json ; voir outils/greffer_animaux.mjs
(npm run animaux enchaîne le tout).
"""
import json, math, os, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.abspath(sys.argv[1])
ECHELLE = {"cerf": 0.38, "biche": 0.36, "loup": 0.33, "renard": 0.21}  # comme ESPECES dans faune.js
TRIANGLES = 9000


def rvb(h):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def pas(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def subdiviser(o, n):
    m = o.modifiers.new("lisse", "SUBSURF")
    m.levels = m.render_levels = n
    m.boundary_smooth = "PRESERVE_CORNERS"
    bpy.context.view_layer.objects.active = o
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0)
        bpy.ops.object.modifier_apply(modifier=m.name)


def coords(me):
    a = np.empty(len(me.vertices) * 3, "f4")
    me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def lisser(me, v, tours):
    """Flou d'une valeur par sommet le long des arêtes."""
    e = np.empty(len(me.edges) * 2, "i4")
    me.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    v = v.astype("f8").reshape(len(me.vertices), -1)
    n = np.zeros(len(v))
    np.add.at(n, e[:, 0], 1); np.add.at(n, e[:, 1], 1)
    for _ in range(tours):
        s = np.zeros_like(v)
        np.add.at(s, e[:, 0], v[e[:, 1]]); np.add.at(s, e[:, 1], v[e[:, 0]])
        v = 0.5 * v + 0.5 * s / np.maximum(n, 1)[:, None]
    return v.squeeze()


def construire(d):
    """Maillage Blender à partir de la surface brute, un groupe de sommets par os."""
    me = bpy.data.meshes.new(d["nom"])
    me.from_pydata(np.array(d["P"]).reshape(-1, 3).tolist(), [], np.array(d["T"]).reshape(-1, 3).tolist())
    for _ in d["matieres"]: me.materials.append(bpy.data.materials.new("m"))
    me.polygons.foreach_set("material_index", d["M"])
    o = bpy.data.objects.new(d["nom"], me); bpy.context.collection.objects.link(o)
    g = [o.vertex_groups.new(name=n) for n, _ in d["os"]]
    J, W = np.array(d["J"]).reshape(-1, 4), np.array(d["W"]).reshape(-1, 4)
    for i in range(len(J)):
        for j, w in zip(J[i], W[i]):
            if w > 0: g[j].add([i], float(w), "ADD")
    return o


def piece(o, sur, matiere, rugosite, C, F=None):
    me = o.data
    me.calc_loop_triangles()
    J, W = [], []
    for v in me.vertices if o.vertex_groups else ():
        g = sorted(((x.weight, x.group) for x in v.groups), reverse=True)[:4]
        t = sum(w for w, _ in g) or 1
        g += [(0, 0)] * (4 - len(g))
        J += [k for _, k in g]; W += [round(w / t, 4) for w, _ in g]
    N = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("normal", N)
    return {"sur": sur, "matiere": matiere, "rugosite": rugosite, "T": [i for t in me.loop_triangles for i in t.vertices],
            "P": np.round(coords(me), 5).ravel().tolist(), "N": np.round(N, 4).tolist(), "J": J, "W": W,
            "C": np.round(np.clip(C, 0, 1), 5).ravel().tolist(), **({"F": np.round(F, 5).ravel().tolist()} if F is not None else {})}


def traiter(nom):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src = json.load(open(f"{SORTIE}/{nom}.json"))
    dc = next(d for d in src if "Horns" not in d["nom"])
    db = next((d for d in src if "Horns" in d["nom"]), None)
    corps = construire(dc)
    me = corps.data
    U = 1 / (ECHELLE[nom] * dc["unite"])  # unités du maillage pour un mètre

    # --- soudure et lissage sans perte de volume
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.join_triangles(bm, faces=bm.faces, angle_face_threshold=0.7, angle_shape_threshold=1.0, cmp_materials=True)
    noms = dc["matieres"]
    print(nom, "matériaux", noms)
    yeux = [i for i, n in enumerate(noms) if n.startswith("Eye") and "Black" in n]
    # centre des yeux d'origine, avant de peindre par-dessus
    M = {}
    for f in bm.faces:
        M.setdefault(f.material_index, []).append((f.calc_center_median().copy(), f.calc_area(), f.normal.copy()))
    bm.to_mesh(me); bm.free()

    masques = {}
    for i, n in enumerate(noms):
        v = np.zeros(len(me.vertices)); k = np.zeros(len(me.vertices))
        for p in me.polygons:
            for s in p.vertices:
                k[s] += 1; v[s] += p.material_index == i
        a = me.attributes.new(f"m{i}", "FLOAT", "POINT")
        a.data.foreach_set("value", (v / np.maximum(k, 1)).astype("f4"))

    avant = coords(me).copy()
    temoin = corps.copy(); temoin.data = me.copy(); bpy.context.collection.objects.link(temoin)
    subdiviser(temoin, 1)
    apres = coords(temoin.data)[:len(avant)]
    me.vertices.foreach_set("co", (avant + 0.75 * (avant - apres)).ravel())
    bpy.data.objects.remove(temoin)
    subdiviser(corps, 2)
    d = corps.modifiers.new("alleger", "DECIMATE")
    me.calc_loop_triangles()
    d.ratio = min(1, TRIANGLES / len(me.loop_triangles))
    with bpy.context.temp_override(object=corps, active_object=corps):
        bpy.ops.object.modifier_move_to_index(modifier=d.name, index=0)
        bpy.ops.object.modifier_apply(modifier=d.name)
    me = corps.data
    for p in me.polygons: p.use_smooth = True
    for i, _ in enumerate(noms):
        a = np.empty(len(me.vertices), "f4"); me.attributes[f"m{i}"].data.foreach_get("value", a)
        masques[noms[i]] = a
        me.attributes.remove(me.attributes[f"m{i}"])

    # --- repère anatomique tiré du squelette
    os_ = {n: Vector(p) for n, p in dc["os"]}
    tete = lambda b: os_[b]
    P = coords(me)
    N = np.empty(len(P) * 3, "f4"); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3)
    haut = np.array((tete("Neck1") - tete("FrontLowerLeg.L")).normalized())
    axes = np.eye(3); haut = axes[np.argmax(np.abs(haut))] * np.sign(haut[np.argmax(np.abs(haut))])
    av = np.array(tete("Head") - tete("Tail1")); av -= haut * (av @ haut)
    av = axes[np.argmax(np.abs(av))] * np.sign(av[np.argmax(np.abs(av))])
    cote = np.cross(haut, av)
    z = P @ haut; z0 = z.min(); y = P @ av; x = P @ cote
    dos = np.array(tete("Torso2")) @ haut
    H = (z - z0) / (dos - z0)  # 0 au sol, 1 au niveau du dos

    groupes = {g.index: g.name for g in corps.vertex_groups}
    W = {}
    for v in me.vertices:
        for g in v.groups:
            W.setdefault(groupes[g.group], np.zeros(len(P)))[v.index] = g.weight
    zero = np.zeros(len(P))
    somme = lambda *p: np.clip(sum((w for n, w in W.items() if n.startswith(p)), zero), 0, 1)
    f_tete, f_oreille = somme("Head", "Ear"), somme("Ear")
    f_cou, f_queue = somme("Neck"), somme("Tail")
    f_bas = somme("FrontLowerLeg", "BackLowerLeg", "FF", "FFB", "IK")
    f_patte = np.clip(somme("FrontUpperLeg", "BackUpperLeg", "BackLeg") + f_bas, 0, 1)
    f_corps = np.clip(1 - f_tete - f_cou - f_queue - f_patte, 0, 1)
    nh = N @ haut; nav = N @ av
    if not f_oreille.any():  # le cerf n'a pas d'os d'oreille : tout ce qui déborde du crâne
        crane = np.array(tete("Head"))
        f_oreille = f_tete * pas(0.09 * U, 0.13 * U, np.abs(x - crane @ cote))
    museau = (P[f_tete > 0.6] @ av).max()
    k_nez = pas(museau - 0.20 * U * (1 if nom in ("cerf", "biche") else 0.8), museau, y) * (f_tete > 0.3)
    dessous = pas(0.15, -0.6, nh); dessus = pas(0.25, 0.9, nh)

    # --- robe
    def melange(c, autre, k):
        k = np.clip(k, 0, 1)[:, None]
        return c * (1 - k) + rvb(autre) * k
    m = lambda *n: np.clip(sum((masques[k] for k in masques if k in n), zero), 0, 1)
    fesse = pas(0.35, 0.9, -nav) * f_corps * pas(0.62, 0.78, H)
    c = np.tile(rvb({"cerf": "644529", "biche": "865733", "loup": "5f5850", "renard": "965026"}[nom]), (len(P), 1))
    if nom in ("cerf", "biche"):
        cerf = nom == "cerf"
        sabots = m("Material.011", "Material.010") * (H < 0.12) if cerf else m("Hooves")
        c = melange(c, "4e3422" if cerf else "643f25", dessus * f_corps)
        c = melange(c, "94795a" if cerf else "ae9068", dessous * f_corps * pas(0.45, 0.6, H))
        c = melange(c, "c9ad82" if cerf else "d8c09a", fesse * 0.95)
        c = melange(c, "4a3526" if cerf else "7b5232", f_cou * (0.9 if cerf else 0.5))
        c = melange(c, "7a6350" if cerf else "a98c68", f_cou * pas(0.2, 0.9, nav - nh) * 0.7)
        c = melange(c, "543c29" if cerf else "76502f", f_patte * 0.7)
        c = melange(c, "3f2c1f" if cerf else "5e4028", f_bas * 0.8)
        c = melange(c, "6b4d36" if cerf else "80573a", f_tete)
        c = melange(c, "a39179", f_tete * dessous * 0.85)
        c = melange(c, "3a2a20", k_nez * 0.65 * (1 - dessous))
        c = melange(c, "b8a58a", f_oreille * pas(0.1, 0.8, nav))
        nez = pas(museau - (0.03 if cerf else 0.02) * U, museau - (0.018 if cerf else 0.01) * U, y) * pas(-0.75, -0.3, nh) * (f_tete > 0.3)
        L = 0.022 * f_corps + 0.016 * f_patte + 0.007 * f_bas + 0.010 * f_tete + 0.05 * f_queue
        L += f_cou * ((0.045 + 0.06 * pas(0.3, -0.5, nh)) if cerf else 0.022) + dessous * f_corps * 0.012 + fesse * 0.012
    elif nom == "loup":
        selle = pas(0.0, 0.75, nh) * np.clip(f_corps + f_cou, 0, 1)
        sabots = zero
        c = melange(c, "2b2825", selle * 0.9)
        c = melange(c, "a1957f", dessous * np.clip(f_corps + f_cou, 0, 1) * 0.9)
        c = melange(c, "7a6d5b", f_patte * 0.75)
        c = melange(c, "80735f", f_bas * 0.8)
        c = melange(c, "4c4640", f_queue * 0.8)
        c = melange(c, "6e6153", f_tete)
        c = melange(c, "a89b87", f_tete * pas(0.35, -0.35, nh) * 0.9)
        c = melange(c, "5e4c3d", k_nez * dessus * 0.7)
        c = melange(c, "57493d", f_oreille * 0.8)
        c = melange(c, "a5947f", f_oreille * pas(0.1, 0.8, nav))
        nez = pas(museau - 0.03 * U, museau - 0.018 * U, y) * pas(-0.7, -0.2, nh) * (f_tete > 0.3)
        L = 0.045 * f_corps + 0.022 * f_patte + 0.010 * f_bas + 0.022 * f_tete + 0.075 * f_queue + 0.085 * f_cou
    else:
        clair = lisser(me, m("Main_Light"), 3)
        sabots = zero
        c = melange(c, "74391b", dessus * np.clip(f_corps + f_cou, 0, 1) * 0.7)
        c = melange(c, "cfc3b2", dessous * np.clip(f_corps + f_cou, 0, 1) * 0.9)
        c = melange(c, "934c24", f_patte * 0.6)
        c = melange(c, "1a1411", f_bas * pas(0.55, 0.36, H))
        c = melange(c, "7d4020", f_queue * 0.7)
        c = melange(c, "96522a", f_tete)
        c = melange(c, "ddd4c6", clair * np.clip(f_tete + f_cou + f_queue, 0, 1))
        c = melange(c, "1d1613", f_oreille * pas(0.3, -0.4, nav) * 0.95)
        c = melange(c, "c9bba8", f_oreille * pas(0.1, 0.8, nav))
        nez = pas(museau - 0.024 * U, museau - 0.013 * U, y) * pas(-0.7, -0.2, nh) * (f_tete > 0.3)
        L = 0.028 * f_corps + 0.014 * f_patte + 0.007 * f_bas + 0.013 * f_tete + 0.065 * f_queue + 0.040 * f_cou
    c = lisser(me, c, 5)
    L = lisser(me, L, 8)
    L *= 1 - 0.75 * f_oreille
    L *= 1 - 0.7 * k_nez
    c = melange(c, "14100d", nez); L *= 1 - nez
    sabots = np.clip(sabots * 1.5, 0, 1)
    c = melange(c, "1a130e", sabots); L *= 1 - sabots
    grain = np.array([math.sin(p[0] * 9 + 3 * math.sin(p[1] * 5)) * math.sin(p[2] * 8 + p[1] * 3) for p in P / U * 3])
    c = c * (1 + 0.10 * grain[:, None])

    # --- sens du poil : vers l'arrière et le bas, couché sur la peau
    s = -av[None] * (1 - 0.75 * f_patte[:, None]) - haut[None] * (0.30 + 1.2 * f_patte[:, None] + 0.5 * f_cou[:, None])
    q = np.array((tete("Tail3") - tete("Tail1")).normalized())
    s = s * (1 - f_queue[:, None]) + q[None] * f_queue[:, None] * 1.3
    if f_oreille.any(): s = s * (1 - f_oreille[:, None]) + haut[None] * f_oreille[:, None]
    s -= N * np.sum(s * N, 1)[:, None]
    s = lisser(me, s, 4)
    s /= np.maximum(np.linalg.norm(s, axis=1), 1e-4)[:, None]
    poil = s * np.maximum(L, 0)[:, None] * U

    # --- yeux : deux globes brillants à la place des facettes noires
    idx = {"cerf": [i for i, n in enumerate(noms) if n == "Material.011"], "biche": yeux, "loup": yeux,
           "renard": [i for i, n in enumerate(noms) if n == "Black"]}[nom]
    crane = np.array(tete("Head"))
    r = {"cerf": 0.021, "biche": 0.021, "loup": 0.0135, "renard": 0.0105}[nom] * U
    faces = [t for i in idx for t in M.get(i, [])]
    if nom in ("cerf", "renard"):  # même matière que les sabots / la truffe : on garde ce qui est sur les côtés du crâne
        faces = [t for t in faces if abs((np.array(t[0]) - crane) @ cote) > 0.015 * U and np.array(t[0]) @ haut > crane @ haut - 0.05 * U
                 and np.array(t[0]) @ av < museau - 0.06 * U and np.array(t[0]) @ av > crane @ av]
    iris = {"loup": "b5822a", "renard": "a8691c"}.get(nom)
    bm = bmesh.new(); trouves = []; regard = []
    for sg in (-1, 1):
        l = [t for t in faces if (np.array(t[0]) - crane) @ cote * sg > 0]
        if not l: continue
        A = sum(t[1] for t in l)
        ce = sum((np.array(t[0]) * t[1] for t in l), np.zeros(3)) / A
        nn = sum((np.array(t[2]) * t[1] for t in l), np.zeros(3)); nn /= np.linalg.norm(nn)
        ce -= nn * r * 0.45
        trouves.append(np.round(ce / U, 3).tolist())
        k0 = len(bm.verts)
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=r, matrix=Matrix.Translation(Vector(ce)) @ Vector(nn).to_track_quat("Z", "Y").to_matrix().to_4x4())
        bm.verts.ensure_lookup_table()
        for v in bm.verts[k0:]:  # pupille, iris, blanc sombre
            f = float((np.array(v.co) - ce) @ nn) / r
            regard.append(rvb("050403") if f > (0.9 if iris else 0.6) else rvb(iris or "2a180c") if f > 0.55 else rvb("120b07"))
        # peau sombre et rase autour de l'œil
        dd = np.linalg.norm(P - ce, axis=1)
        k = pas(2.3 * r, 1.1 * r, dd)
        c = melange(c, "1c140f", k * 0.85); poil *= (1 - pas(2.6 * r, 1.3 * r, dd))[:, None]
    print(nom, "yeux", trouves, "faces", len(faces), {noms[k]: len(v) for k, v in M.items()})
    mo = bpy.data.meshes.new("yeux"); bm.to_mesh(mo); bm.free()
    for p in mo.polygons: p.use_smooth = True
    oe = bpy.data.objects.new("yeux", mo); bpy.context.collection.objects.link(oe)
    for n, _ in dc["os"]: oe.vertex_groups.new(name=n)
    oe.vertex_groups["Head"].add(range(len(mo.vertices)), 1, "REPLACE")
    sortie = [piece(corps, dc["nom"], "poil", 0.95, c, poil),
              piece(oe, dc["nom"], "oeil", 0.08, np.array(regard))]

    sortie[0]["unite"] = dc["unite"] * ECHELLE[nom]  # mètres par unité
    if db:
        bois = construire(db); mb = bois.data
        bm = bmesh.new(); bm.from_mesh(mb)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005); bm.to_mesh(mb); bm.free()
        subdiviser(bois, 1); mb = bois.data
        B = coords(mb)
        # les andouillers partent de deux meules proches du plan de symétrie : on s'éclaircit en s'en éloignant
        cx = B.mean(0); etendue = np.ptp(B, 0); lat = int(np.argmin(np.abs(cx) / etendue))
        t = np.abs(B[:, lat]) / np.abs(B[:, lat]).max()
        g = np.array([math.sin(p[0] * 41 + 2 * math.sin(p[2] * 23)) * math.sin(p[1] * 47) for p in B])
        cb = rvb("4a3625")[None] * (1 - t[:, None]) + rvb("b39c78")[None] * t[:, None]
        cb = cb * (1 + 0.25 * g[:, None])
        for p in mb.polygons: p.use_smooth = True
        sortie.append(piece(bois, db["nom"], "bois", 0.6, cb))

    me.calc_loop_triangles()
    print(nom, "sommets", len(me.vertices), "triangles", len(me.loop_triangles), "poil max", round(float(np.linalg.norm(poil, axis=1).max() / U), 3), "m")
    json.dump(sortie, open(f"{SORTIE}/{nom}_affine.json", "w"))


for n in sys.argv[2:] or ECHELLE:
    traiter(n)
