# À lancer dans l'éditeur Unreal : crée /Game/Glencairn/Comte/Comte_bain, le Comte dans la vasque du Bain de Sang.
# Repère du maillage : +Y devant, +X à gauche du Comte, Z=0 sur le plancher de la salle.
# La vasque : fond à 36 cm, sang à 82 cm, margelle à 100 cm ; le bord derrière son dos est à 67 cm.
import math

sk = unreal.load_asset('/Game/Glencairn/Comte/comte/SkeletalMeshes/comte')
idle = unreal.load_asset('/Game/Glencairn/Comte/comte/SkeletalMeshes/comteIdle')
P = unreal.AnimPoseExtensions
pose = P.get_anim_pose_at_time(idle, 0.0, unreal.AnimPoseEvaluationOptions())
noms = [str(n) for n in P.get_bone_names(pose)]
chemins = {n: [str(x) for x in unreal.AnimationLibrary.find_bone_path_to_root(idle, n)] for n in noms}
noms.sort(key=lambda n: len(chemins[n]))
parent = {n: (chemins[n][1] if len(chemins[n]) > 1 else None) for n in noms}
repos = {}
for n in noms:
    t = P.get_bone_pose(pose, n, unreal.AnimPoseSpaces.LOCAL)
    repos[n] = ((t.rotation.x, t.rotation.y, t.rotation.z, t.rotation.w), (t.translation.x, t.translation.y, t.translation.z))

# ---------------------------------------------------------------- quaternions et vecteurs
def mul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)
def inv(q): return (-q[0], -q[1], -q[2], q[3])
def plus(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def moins(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def fois(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def point(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def croix(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def long(a): return math.sqrt(point(a, a))
def unite(a): return fois(a, 1.0 / max(long(a), 1e-9))
def tourne(q, v):
    u = q[:3]
    t = fois(croix(u, v), 2.0)
    return plus(plus(v, fois(t, q[3])), croix(u, t))
def norme(q):
    k = 1.0 / math.sqrt(sum(c * c for c in q))
    return tuple(c * k for c in q)
def arc(a, b):
    a, b = unite(a), unite(b)
    c = croix(a, b)
    return norme((c[0], c[1], c[2], 1.0 + point(a, b)))
def autour(axe, degres):
    a = unite(axe)
    s = math.sin(math.radians(degres) / 2)
    return (a[0] * s, a[1] * s, a[2] * s, math.cos(math.radians(degres) / 2))
def repere(f, l):
    a = unite(f)
    b = unite(moins(l, fois(a, point(l, a))))
    return a, b, croix(a, b)
def rotation_entre(f0, l0, f1, l1):
    A, B = repere(f0, l0), repere(f1, l1)
    m = [[sum(B[k][i] * A[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    tr = m[0][0] + m[1][1] + m[2][2]
    if tr > 0:
        s = math.sqrt(tr + 1) * 2
        q = ((m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, s / 4)
    else:
        i = max(range(3), key=lambda k: m[k][k])
        j, k = (i + 1) % 3, (i + 2) % 3
        s = math.sqrt(1 + m[i][i] - m[j][j] - m[k][k]) * 2
        q = [0, 0, 0, (m[k][j] - m[j][k]) / s]
        q[i], q[j], q[k] = s / 4, (m[j][i] + m[i][j]) / s, (m[k][i] + m[i][k]) / s
    return norme(tuple(q))

# ---------------------------------------------------------------- squelette
local, monde = {}, {}
def calculer():
    for n in noms:
        q, p = local[n]
        if parent[n]:
            pq, pp = monde[parent[n]]
            monde[n] = (mul(pq, q), plus(pp, tourne(pq, p)))
        else:
            monde[n] = (q, p)
def pos(n): return monde[n][1]
def orienter(n, q_monde):
    pq = monde[parent[n]][0] if parent[n] else (0, 0, 0, 1)
    local[n] = (norme(mul(inv(pq), q_monde)), local[n][1])
    calculer()
def tourner(n, r):
    orienter(n, mul(r, monde[n][0]))
local.update(repos)
calculer()
repos_monde = dict(monde)

# ---------------------------------------------------------------- le déroulé
def courbe(cles, t):
    """cles : [(instant, valeur ou triplet)], reliées en douceur."""
    if t <= cles[0][0]:
        return cles[0][1]
    for (t0, v0), (t1, v1) in zip(cles, cles[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0)
            k = k * k * (3 - 2 * k)
            if isinstance(v0, tuple):
                return tuple(a + (b - a) * k for a, b in zip(v0, v1))
            return v0 + (v1 - v0) * k
    return cles[-1][1]

DUREE = 16.0
# bassin (avant, hauteur) : assis au fond, glisse sous la surface vers 10 s, remonte
BASSIN = [(0, (0.0, 46.0)), (9.4, (0.0, 46.0)), (10.6, (42.0, 24.0)), (11.6, (42.0, 23.0)), (12.8, (-2.0, 49.0)), (14.5, (0.0, 46.0))]
RECUL = [(0, 17.0), (3.5, 17.0), (4.6, 8.0), (7.2, 6.0), (8.4, -4.0), (9.4, 14.0), (10.6, 62.0), (11.6, 64.0), (12.8, 4.0), (14.8, 17.0)]  # buste en arrière
NUQUE = [(0, -16.0), (2.6, -20.0), (4.4, 16.0), (6.8, 18.0), (7.8, 26.0), (8.7, -28.0), (9.5, -8.0), (10.8, -4.0), (12.2, 2.0), (13.0, -34.0),
         (14.2, -24.0), (15.4, -2.0)]                                                                                         # tête penchée en avant
# les mains : où (x vers le côté, y devant, z), doigts vers, côté de l'index, doigts repliés
BORD = ((70.0, -36.0, 103.0), (0.85, -0.35, -0.35), (0.0, 1.0, 0.0), 14.0)
VUE = ((9.0, 20.0, 122.0), (0.15, 0.9, 0.35), (1.0, 0.0, 0.0), 22.0)
CREUX = ((7.0, 14.0, 104.0), (-0.5, 0.8, 0.1), (1.0, 0.0, 0.0), 40.0)
VISAGE = ((6.0, -1.0, 121.0), (-0.35, -0.2, 0.9), (1.0, 0.0, 0.0), 30.0)
FOND = ((27.0, 24.0, 55.0), (0.0, 1.0, -0.2), (-1.0, 0.0, 0.0), 10.0)
CHEVEUX = ((13.0, -30.0, 138.0), (-0.3, -0.9, 0.2), (0.0, 0.3, 1.0), 20.0)
MAINS = {
    'Right': [(0, BORD), (3.4, BORD), (4.8, VUE), (6.9, VUE), (7.6, CREUX), (8.5, VISAGE), (9.2, VISAGE), (10.4, FOND), (11.8, FOND),
              (13.0, CHEVEUX), (14.0, CHEVEUX), (15.4, BORD)],
    'Left': [(0, BORD), (6.6, BORD), (7.6, CREUX), (8.5, VISAGE), (9.2, VISAGE), (10.4, FOND), (11.8, FOND), (13.0, CHEVEUX), (14.0, CHEVEUX),
             (15.4, BORD)],
}
doigts = ('Index', 'Middle', 'Ring', 'Pinky')

N = int(DUREE * 30)
pistes = {n: ([], []) for n in noms}
for image in range(N + 1):
    t = image / 30.0
    local.update(repos)
    avant_, haut = courbe(BASSIN, t)
    local['Hips'] = (repos['Hips'][0], (0.0, avant_, haut))
    calculer()
    souffle = math.sin(t * 1.9)
    recul = courbe(RECUL, t) + 1.2 * souffle
    tourner('Hips', autour((1, 0, 0), recul * 0.4))
    for os_ in ('Spine', 'Spine1', 'Spine2'):
        tourner(os_, autour((1, 0, 0), recul * 0.2))
        tourner(os_, autour((0, 1, 0), 0.8 * math.sin(t * 0.8)))
    # jambes allongées sous la surface
    for cote, s in (('Left', 1), ('Right', -1)):
        cuisse, jambe, pied = cote + 'UpLeg', cote + 'Leg', cote + 'Foot'
        tourner(cuisse, arc(moins(pos(jambe), pos(cuisse)), (0.12 * s, 1.0, 0.12)))
        tourner(jambe, arc(moins(pos(pied), pos(jambe)), (-0.02 * s, 1.0, -0.22)))
    # bras et mains
    for cote, s in (('Left', 1), ('Right', -1)):
        cles = MAINS[cote]
        ou = courbe([(k, v[0]) for k, v in cles], t)
        vers_doigts = courbe([(k, v[1]) for k, v in cles], t)
        index = courbe([(k, v[2]) for k, v in cles], t)
        repli = courbe([(k, v[3]) for k, v in cles], t)
        poignet = (s * ou[0], ou[1], ou[2] + 0.6 * souffle)
        bras, avant, main = cote + 'Arm', cote + 'ForeArm', cote + 'Hand'
        l1 = long(moins(repos_monde[avant][1], repos_monde[bras][1]))
        l2 = long(moins(repos_monde[main][1], repos_monde[avant][1]))
        epaule = pos(bras)
        vers = moins(poignet, epaule)
        d = max(abs(l1 - l2) + 1.0, min(long(vers), l1 + l2 - 0.5))
        axe = unite(vers)
        a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
        h = math.sqrt(max(0.0, l1 * l1 - a * a))
        pole = unite((0.9 * s, -0.4, -0.45))
        pole = unite(moins(pole, fois(axe, point(pole, axe))))
        coude = plus(plus(epaule, fois(axe, a)), fois(pole, h))
        tourner(bras, arc(moins(pos(avant), epaule), moins(coude, epaule)))
        i1, o1, m1 = cote + 'HandIndex1', cote + 'HandPinky1', cote + 'HandMiddle1'
        l0 = moins(repos_monde[i1][1], repos_monde[o1][1])
        travers = (s * index[0], index[1], index[2])
        cible = moins(plus(epaule, fois(axe, d)), pos(avant))
        r = rotation_entre(moins(repos_monde[main][1], repos_monde[avant][1]), l0, cible, travers)
        orienter(avant, mul(r, repos_monde[avant][0]))
        r = rotation_entre(moins(repos_monde[m1][1], repos_monde[main][1]), l0, (s * vers_doigts[0], vers_doigts[1], vers_doigts[2]), travers)
        orienter(main, mul(r, repos_monde[main][0]))
        for doigt in doigts:
            for joint in (1, 2):
                nom = f'{cote}Hand{doigt}{joint}'
                if nom in local:
                    tourner(nom, autour((1, 0, 0), -repli))
    nuque = courbe(NUQUE, t)
    tourner('Neck', autour((1, 0, 0), -nuque * 0.4))
    tourner('Head', autour((1, 0, 0), -nuque * 0.6))
    tourner('Head', autour((0, 0, 1), 4.0 * math.sin(t * 0.7)))
    for n in noms:
        q, p = local[n]
        pistes[n][0].append(unreal.Vector(*p))
        pistes[n][1].append(unreal.Quat(*q))

# ---------------------------------------------------------------- écriture de l'animation
chemin = '/Game/Glencairn/Comte/Comte_bain'
lib = unreal.EditorAssetLibrary
if lib.does_asset_exist(chemin):
    anim = unreal.load_asset(chemin)
else:
    f = unreal.AnimSequenceFactory()
    f.set_editor_property('target_skeleton', sk.get_editor_property('skeleton'))
    anim = unreal.AssetToolsHelpers.get_asset_tools().create_asset('Comte_bain', '/Game/Glencairn/Comte', unreal.AnimSequence, f)
c = anim.controller
c.open_bracket(unreal.Text('bain'), False)
c.remove_all_bone_tracks(False)
c.set_frame_rate(unreal.FrameRate(30, 1), False)
c.set_number_of_frames(unreal.FrameNumber(N), False)
rates = []
un = [unreal.Vector(1, 1, 1)] * (N + 1)
for n in noms:
    if not c.add_bone_curve(n, False) or not c.set_bone_track_keys(n, pistes[n][0], pistes[n][1], un, False):
        rates.append(n)
c.close_bracket(False)
lib.save_loaded_asset(anim, False)

# relecture : la tête et les mains à quelques instants
relu = {}
for t in (1.0, 5.5, 8.6, 11.0, 13.2):
    p_ = P.get_anim_pose_at_time(anim, t, unreal.AnimPoseEvaluationOptions())
    relu[t] = {n: [round(v) for v in (lambda x: (x.x, x.y, x.z))(P.get_bone_pose(p_, n, unreal.AnimPoseSpaces.WORLD).translation)]
               for n in ('Hips', 'Head', 'LeftHand', 'RightHand')}
{'images': N, 'os': len(noms), 'rates': rates, 'relu': relu}
