# À lancer dans l'éditeur Unreal : crée /Game/Glencairn/Comte/Comte_orgue, le Comte assis qui joue.
# Les mains suivent les notes de orgue.json. Repère du maillage : +Y devant, +X à gauche du Comte, Z=0 au sol.
import json, math

data = json.load(open('C:/UnrealProjects/source_jeu/orgue.json'))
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

def inv(q):
    return (-q[0], -q[1], -q[2], q[3])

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

def pos(n):
    return monde[n][1]

def orienter(n, q_monde):
    pq = monde[parent[n]][0] if parent[n] else (0, 0, 0, 1)
    local[n] = (norme(mul(inv(pq), q_monde)), local[n][1])
    calculer()

def tourner(n, r):
    orienter(n, mul(r, monde[n][0]))

local.update(repos)
calculer()
repos_monde = dict(monde)

# ---------------------------------------------------------------- ce que font les mains
notes = data['notes']
N = int(data['duree'] * 30)
par_voix = {v: [n for n in notes if n[3] == v] for v in ('d', 'g', 'p')}

def etat(voix, t):
    """(hauteur visée, appui de 0 à 1, au repos, rang de la note)"""
    liste = par_voix[voix]
    actives = [n for n in liste if n[0] <= t < n[0] + n[1]]
    if actives:
        hauteur = sum(n[2] for n in actives) / len(actives)
    else:
        suivantes = [n for n in liste if n[0] > t]
        hauteur = suivantes[0][2] if suivantes else liste[-1][2]
    frappes = [(math.exp(-(t - n[0]) / 0.11), i) for i, n in enumerate(liste) if 0 <= t - n[0] < 0.4]
    appui, rang = max(frappes) if frappes else (0.0, 0)
    if actives:
        appui = max(appui, 0.45)
    repos_ = not actives and not any(0 < n[0] - t < 0.3 for n in liste)
    return hauteur, appui, repos_, rang

doigts = ('Index', 'Middle', 'Ring', 'Pinky')
lisse = {'d': (-20.0, 115.0), 'g': (20.0, 115.0)}
pistes = {n: ([], []) for n in noms}
for image in range(N + 1):
    t = image / 30.0
    local.update(repos)
    mains = {v: etat(v, t) for v in ('d', 'g')}
    force = max(mains['d'][1], mains['g'][1])
    pedale = etat('p', t)[1]
    fin = max(0.0, min(1.0, (t - (data['duree'] - 3.0)) / 1.5))  # les mains se lèvent après le dernier accord
    # bassin posé sur le banc
    local['Hips'] = (repos['Hips'][0], (0.0, 0.0, 65.0))
    calculer()
    # buste : penché vers le clavier, balancement lent
    pencher = 9.0 + 3.0 * math.sin(t * 1.7) + 4.0 * force - 9.0 * fin
    for os_ in ('Spine', 'Spine1', 'Spine2'):
        tourner(os_, autour((1, 0, 0), -pencher / 3))
        tourner(os_, autour((0, 1, 0), 1.3 * math.sin(t * 0.9)))
    # jambes : cuisses à l'horizontale, pieds au pédalier
    for cote, s in (('Left', 1), ('Right', -1)):
        cuisse, jambe, pied = cote + 'UpLeg', cote + 'Leg', cote + 'Foot'
        tourner(cuisse, arc(moins(pos(jambe), pos(cuisse)), (0.06 * s, 1.0, -0.05)))
        leve = 0.14 * pedale if cote == 'Left' else 0.0
        tourner(jambe, arc(moins(pos(pied), pos(jambe)), (0.0, 0.05 + leve, -1.0)))
        orienter(pied, repos_monde[pied][0])
    # bras et mains
    for cote, s, v in (('Left', 1, 'g'), ('Right', -1, 'd')):
        hauteur, appui, au_repos, rang = mains[v]
        ecart = 18.0 + (57.0 - hauteur) * 1.5 if v == 'g' else 18.0 + (hauteur - 69.0) * 1.5
        x = s * max(9.0, min(52.0, ecart))
        z = 117.0 if au_repos else 114.0 - 3.5 * appui
        ax, az = lisse[v]
        lisse[v] = (ax + (x - ax) * 0.22, az + (z - az) * 0.45)
        poignet = (lisse[v][0], 48.0 - 14.0 * fin, lisse[v][1] + 12.0 * fin)
        bras, avant, main = cote + 'Arm', cote + 'ForeArm', cote + 'Hand'
        l1 = long(moins(repos_monde[avant][1], repos_monde[bras][1]))
        l2 = long(moins(repos_monde[main][1], repos_monde[avant][1]))
        epaule = pos(bras)
        vers = moins(poignet, epaule)
        d = min(long(vers), l1 + l2 - 0.5)
        axe = unite(vers)
        a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
        h = math.sqrt(max(0.0, l1 * l1 - a * a))
        pole = (0.8 * s, -0.4, -0.6)
        pole = unite(moins(pole, fois(axe, point(pole, axe))))
        coude = plus(plus(epaule, fois(axe, a)), fois(pole, h))
        tourner(bras, arc(moins(pos(avant), epaule), moins(coude, epaule)))
        index, auriculaire, majeur = cote + 'HandIndex1', cote + 'HandPinky1', cote + 'HandMiddle1'
        l0 = moins(repos_monde[index][1], repos_monde[auriculaire][1])
        travers = (-float(s), 0.0, 0.0)  # l'index du côté du pouce, vers le milieu : paume vers le bas
        r = rotation_entre(moins(repos_monde[main][1], repos_monde[avant][1]), l0, moins(poignet, pos(avant)), travers)
        orienter(avant, mul(r, repos_monde[avant][0]))
        r = rotation_entre(moins(repos_monde[majeur][1], repos_monde[main][1]), l0, (0.0, 1.0, -0.12 - 0.12 * appui), travers)
        orienter(main, mul(r, repos_monde[main][0]))
        for k, doigt in enumerate(doigts):
            frappe = appui if (rang + k) % 4 == 0 else appui * 0.25
            for joint in (1, 2):
                nom = f'{cote}Hand{doigt}{joint}'
                tourner(nom, autour((1, 0, 0), -(4.0 + 16.0 * frappe)))
    # tête penchée sur le clavier, puis relevée au dernier accord
    releve = max(0.0, min(1.0, (t - (data['duree'] - 7.5)) / 2.0))
    nuque = 14.0 + 4.0 * force - 30.0 * releve
    tourner('Neck', autour((1, 0, 0), -nuque * 0.4))
    tourner('Head', autour((1, 0, 0), -nuque * 0.6))
    tourner('Head', autour((0, 0, 1), 5.0 * math.sin(t * 0.8)))
    for n in noms:
        q, p = local[n]
        pistes[n][0].append(unreal.Vector(*p))
        pistes[n][1].append(unreal.Quat(*q))

# ---------------------------------------------------------------- écriture de l'animation
chemin = '/Game/Glencairn/Comte/Comte_orgue'
lib = unreal.EditorAssetLibrary
if lib.does_asset_exist(chemin):
    anim = unreal.load_asset(chemin)
else:
    f = unreal.AnimSequenceFactory()
    f.set_editor_property('target_skeleton', sk.get_editor_property('skeleton'))
    anim = unreal.AssetToolsHelpers.get_asset_tools().create_asset('Comte_orgue', '/Game/Glencairn/Comte', unreal.AnimSequence, f)
c = anim.controller
c.open_bracket(unreal.Text('orgue'), False)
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

# relecture : où sont les mains à quelques instants
relu = {}
for t in (1.0, 14.0, 26.0):
    p_ = P.get_anim_pose_at_time(anim, t, unreal.AnimPoseEvaluationOptions())
    relu[t] = {n: [round(v) for v in (lambda x: (x.x, x.y, x.z))(P.get_bone_pose(p_, n, unreal.AnimPoseSpaces.WORLD).translation)]
               for n in ('Hips', 'LeftHand', 'RightHand', 'Head', 'LeftFoot')}
{'images': N, 'os': len(noms), 'rates': rates, 'relu': relu}
