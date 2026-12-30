"""Les quatre morsures, d'après l'image fournie : la pose du Comte et celle de sa victime, image par image.

    python3 pose.py <dossier des .glb habillés> <morsures.json> [image_par_seconde]

Repère du glb : Y vers le haut, les personnages regardent +Z, leur gauche est +X. La caméra regarde vers -Z :
ce qui est à -X est à gauche de l'écran."""
import json
import struct
import sys
import numpy as np

# ------------------------------------------------------------------ quaternions (x, y, z, w)


def mul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return np.array((aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz))


def inv(q):
    return np.array((-q[0], -q[1], -q[2], q[3]))


def tourne(q, v):
    u = q[:3]
    t = 2.0 * np.cross(u, v)
    return v + q[3] * t + np.cross(u, t)


def unite(a):
    return a / max(np.linalg.norm(a), 1e-9)


def autour(axe, angle):
    a = unite(np.asarray(axe, float))
    s = np.sin(angle / 2)
    return np.array((a[0] * s, a[1] * s, a[2] * s, np.cos(angle / 2)))


def arc(a, b):
    a, b = unite(a), unite(b)
    return unite(np.array((*np.cross(a, b), 1.0 + np.dot(a, b))))


def de_matrice(m):
    tr = np.trace(m)
    if tr > 0:
        s = np.sqrt(tr + 1) * 2
        q = ((m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4)
    else:
        i = int(np.argmax(np.diag(m)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = np.sqrt(1 + m[i, i] - m[j, j] - m[k, k]) * 2
        q = [0, 0, 0, (m[k, j] - m[j, k]) / s]
        q[i], q[j], q[k] = s / 4, (m[j, i] + m[i, j]) / s, (m[k, i] + m[i, k]) / s
    return unite(np.array(q))


def entre_reperes(f0, l0, f1, l1):
    """La rotation qui amène la direction f0 (et le travers l0) sur f1 (et l1)."""
    def repere(f, l):
        a = unite(f)
        b = unite(l - a * np.dot(l, a))
        return np.column_stack((a, b, np.cross(a, b)))
    return de_matrice(repere(f1, l1) @ repere(f0, l0).T)


def doux(a, b, t):
    k = np.clip((t - a) / (b - a), 0.0, 1.0)
    return k * k * (3 - 2 * k)


def V(*c):
    return np.array(c, float)


HAUT, DROIT, FACE = V(0, 1, 0), V(1, 0, 0), V(0, 0, 1)

# ------------------------------------------------------------------ le personnage


class Perso:
    def __init__(self, chemin):
        d = open(chemin, 'rb').read()
        n = struct.unpack('<I', d[12:16])[0]
        j = json.loads(d[20:20 + n])
        binaire = d[28 + n:]

        def lire(i):
            a = j['accessors'][i]
            vue = j['bufferViews'][a['bufferView']]
            type_ = {5126: '<f4', 5123: '<u2', 5121: 'u1', 5125: '<u4', 5122: '<i2', 5120: 'i1'}[a['componentType']]
            taille = np.dtype(type_).itemsize
            nb = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
            pas = vue.get('byteStride', taille * nb)
            debut = vue.get('byteOffset', 0) + a.get('byteOffset', 0)
            brut = np.frombuffer(binaire, np.uint8, pas * (a['count'] - 1) + taille * nb, debut)
            idx = np.arange(a['count'])[:, None] * pas + np.arange(taille * nb)[None, :]
            return brut[idx].copy().view(type_).reshape(a['count'], nb)

        noeuds = j['nodes']
        peau = j['skins'][0]
        pere = {c: i for i, x in enumerate(noeuds) for c in x.get('children', [])}
        self.os = [noeuds[i]['name'] for i in peau['joints']]
        self.pere, self.repos = {}, {}
        for i in peau['joints']:
            x = noeuds[i]
            nom = x['name']
            p = pere.get(i)
            self.pere[nom] = noeuds[p]['name'] if p is not None and p in peau['joints'] else None
            self.repos[nom] = (V(*x.get('rotation', (0, 0, 0, 1))), V(*x.get('translation', (0, 0, 0))))
        self.ordre = []
        while len(self.ordre) < len(self.os):
            self.ordre += [o for o in self.os if o not in self.ordre and (self.pere[o] is None or self.pere[o] in self.ordre)]
        ibm = lire(peau['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        self.ibm = dict(zip(self.os, ibm))
        # les points du maillage, dans le repère de chaque os (pose de liaison)
        self.maillage = {}
        for maille in j['meshes']:
            for p in maille['primitives']:
                a = p['attributes']
                if 'JOINTS_0' not in a:
                    continue
                pos = lire(a['POSITION']).astype(float)
                ji, wi = lire(a['JOINTS_0']).astype(int), lire(a['WEIGHTS_0']).astype(float)
                fort = ji[np.arange(len(ji)), wi.argmax(axis=1)]
                self.maillage.setdefault(j['materials'][p['material']]['name'], []).append((pos, fort))
        self.q_monde_repos, self.p_monde_repos = {}, {}
        self.branches = {}
        self.placer(V(0, 0, 0), 0.0)
        for o in self.os:
            self.q_monde_repos[o], self.p_monde_repos[o] = self.q[o], self.p[o]

    def points(self, os_, matieres=None):
        """Les sommets surtout portés par cet os, dans son repère."""
        rang = self.os.index(os_)
        tout = []
        for nom, lots in self.maillage.items():
            if matieres and nom not in matieres:
                continue
            for pos, fort in lots:
                s = pos[fort == rang]
                if len(s):
                    tout.append(np.c_[s, np.ones(len(s))] @ self.ibm[os_].T)
        return np.concatenate(tout)[:, :3] if tout else np.zeros((0, 3))

    # ---- pose
    def placer(self, lieu, cap):
        self.lieu, self.cap = lieu, autour(HAUT, cap)
        self.local = {o: (q.copy(), p.copy()) for o, (q, p) in self.repos.items()}
        self.calculer()

    def branche(self, racine):
        if racine not in self.branches:
            dedans = {racine}
            for o in self.ordre:
                if self.pere[o] in dedans:
                    dedans.add(o)
            self.branches[racine] = [o for o in self.ordre if o in dedans]
        return self.branches[racine]

    def calculer(self, depuis=None):
        if depuis is None:
            self.q, self.p = {}, {}
        for o in (self.ordre if depuis is None else self.branche(depuis)):
            q, p = self.local[o]
            pq, pp = (self.q[self.pere[o]], self.p[self.pere[o]]) if self.pere[o] else (self.cap, self.lieu)
            self.q[o], self.p[o] = mul(pq, q), pp + tourne(pq, p)

    def orienter(self, o, q_monde):
        pq = self.q[self.pere[o]] if self.pere[o] else self.cap
        self.local[o] = (unite(mul(inv(pq), q_monde)), self.local[o][1])
        self.calculer(o)

    def tourner(self, o, axe, angle):
        """Tourne l'os autour d'un axe pris dans le repère du personnage (X sa gauche, Y le haut, Z devant)."""
        self.orienter(o, mul(autour(tourne(self.cap, np.asarray(axe, float)), angle), self.q[o]))

    def pt(self, os_, local):
        """Un point donné dans le repère de l'os, à sa place actuelle."""
        # le repère de liaison de l'os a la même orientation que son repère au repos
        return self.p[os_] + tourne(self.q[os_], local)

    def v(self, direction):
        return tourne(self.cap, np.asarray(direction, float))

    def buste(self, avant=0.0, cote=0.0, vrille=0.0):
        """Penche le buste (avant : vers l'avant ; cote : vers sa droite ; vrille : vers sa gauche)."""
        for o in ('Spine', 'Spine1', 'Spine2'):
            self.tourner(o, DROIT, avant / 3)
            self.tourner(o, FACE, cote / 3)
            self.tourner(o, HAUT, vrille / 3)

    def tete(self, baisse=0.0, incline=0.0, tourne_=0.0):
        """La tête : baissée, inclinée vers sa droite, tournée vers sa gauche."""
        for o, part in (('Neck', 0.4), ('Head', 0.6)):
            self.tourner(o, HAUT, tourne_ * part)
            self.tourner(o, DROIT, baisse * part)
            self.tourner(o, FACE, incline * part)

    def machoire(self, ouverture):
        droite = tourne(mul(self.q['Head'], inv(self.q_monde_repos['Head'])), DROIT)
        self.orienter('Jaw', mul(autour(droite, ouverture), self.q['Jaw']))

    def main(self, cote, poignet, doigts, paume, coude_vers, courbe=0.35, pouce=0.25, ecart=0.0):
        """Amène le poignet au point voulu (coude du côté indiqué), oriente la paume et replie les doigts."""
        s = 1.0 if cote == 'Left' else -1.0
        bras, avant, main = cote + 'Arm', cote + 'ForeArm', cote + 'Hand'
        l1 = np.linalg.norm(self.repos[avant][1])
        l2 = np.linalg.norm(self.repos[main][1])
        epaule = self.p[bras]
        vers = poignet - epaule
        d = np.clip(np.linalg.norm(vers), abs(l1 - l2) + 0.01, l1 + l2 - 0.004)
        axe = unite(vers)
        a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
        h = np.sqrt(max(0.0, l1 * l1 - a * a))
        pole = unite(coude_vers - axe * np.dot(coude_vers, axe))
        coude = epaule + axe * a + pole * h
        self.orienter(bras, mul(arc(self.p[avant] - self.p[bras], coude - epaule), self.q[bras]))
        # repère de la main au repos, dans le monde du personnage non tourné
        rm = self.p_monde_repos
        index, petit, majeur = cote + 'HandIndex1', cote + 'HandPinky1', cote + 'HandMiddle1'
        travers0 = rm[index] - rm[petit]
        devant0 = rm[majeur] - rm[main]
        n0 = np.cross(devant0, travers0)
        signe = 1.0 if np.dot(n0, V(-s, -1.0, 0.0)) > 0 else -1.0  # au repos, la paume regarde en bas et vers la cuisse
        doigts, paume = unite(doigts), unite(paume - unite(doigts) * np.dot(paume, unite(doigts)))
        travers = np.cross(paume, doigts) * signe
        fin = self.p[bras] + axe * d
        r = entre_reperes(rm[main] - rm[avant], travers0, poignet - self.p[avant], travers)
        self.orienter(avant, mul(r, self.q_monde_repos[avant]))
        r = entre_reperes(devant0, travers0, doigts, travers)
        self.orienter(main, mul(r, self.q_monde_repos[main]))
        plie = unite(np.cross(doigts, paume))  # tourner autour de cet axe amène les doigts vers la paume
        for k, doigt in enumerate(('Index', 'Middle', 'Ring', 'Pinky')):
            base = f'{cote}Hand{doigt}1'
            self.orienter(base, mul(autour(paume, signe * ecart * (k - 1.5)), self.q[base]))
            for joint, part in ((1, 0.7), (2, 1.0), (3, 0.9)):
                o = f'{cote}Hand{doigt}{joint}'
                if o in self.q:
                    self.orienter(o, mul(autour(plie, courbe * part * (1 + 0.12 * k)), self.q[o]))
        for joint in (1, 2, 3):
            o = f'{cote}HandThumb{joint}'
            if o in self.q:
                axe_p = unite(np.cross(self.p[f'{cote}HandThumb{min(joint + 1, 3)}'] - self.p[f'{cote}HandThumb{max(1, min(joint, 2))}'], paume))
                self.orienter(o, mul(autour(axe_p, pouce * 0.6), self.q[o]))
        return fin


def poser_main(perso, cote, contact, doigts, paume, coude, epaisseur=0.028, paume_long=0.075, **kw):
    """La paume posée en `contact` : doigts dans la direction donnée, paume tournée vers la surface."""
    doigts = unite(doigts)
    paume = unite(paume - doigts * np.dot(paume, doigts))
    return perso.main(cote, contact - doigts * paume_long - paume * epaisseur, doigts, paume, coude, **kw)


# ------------------------------------------------------------------ mesures sur les corps


def mesures(c):
    """Repères de contact : la bouche, les crocs, le devant de la poitrine, les flancs de la taille."""
    dents = c.points('Head', ('Dents',))
    bouche = dents.mean(axis=0) if len(dents) else V(0, 0.04, 0.09)
    poitrine = c.points('Spine2')
    milieu = poitrine[(np.abs(poitrine[:, 0]) < 0.07)]
    devant = np.percentile(milieu[:, 2], 97) if len(milieu) else 0.12
    taille = np.concatenate([c.points('Spine'), c.points('Spine1'), c.points('Hips')])
    flanc = np.percentile(np.abs(taille[np.abs(taille[:, 2]) < 0.07, 0]), 80) if len(taille) else 0.14
    return {'bouche': bouche, 'devant': float(devant), 'flanc': float(min(flanc, 0.19))}


# ------------------------------------------------------------------ les scènes

DUREE = 7.0

# `x`, `z`, `cap` : la victime ; le Comte vient d'un côté (`cote` = -1 : à gauche de l'écran).
SCENES = {
    'corvin': {'titre': 'Maître Corvin', 'cote': -1, 'cap': -0.42},
    'chasseur': {'titre': 'Le Chasseur', 'cote': -1, 'cap': -0.5},
    'dame': {'titre': 'La Dame', 'cote': 1, 'cap': 0.55},
    'noble': {'titre': 'Le Noble', 'cote': -1, 'cap': -0.3},
}


def victime(nom, c, s, t, m):
    """La pose de la victime à l'instant t."""
    cote = s['cote']  # le côté de l'écran d'où vient le Comte
    pris = doux(0.2, 1.4, t)
    mord = doux(4.5, 5.0, t)
    secousse = np.sin(t * 23.0) * 0.012 * doux(4.6, 4.9, t) * (1 - doux(6.2, 7.0, t))
    souffle = np.sin(t * 5.2)
    lieu = V(0, 0, 0)
    c.placer(lieu, s['cap'])
    # la tête part en arrière et se détourne : le cou s'offre du côté du Comte
    vers_comte = 1.0 if cote < 0 else -1.0  # +1 : le Comte est du côté de sa main droite
    arriere = {'corvin': 0.34, 'chasseur': 0.22, 'dame': 0.5, 'noble': 0.3}[nom]
    detourne = {'corvin': 0.5, 'chasseur': 0.32, 'dame': 0.22, 'noble': 0.3}[nom]
    penche = {'corvin': 0.28, 'chasseur': 0.2, 'dame': 0.32, 'noble': 0.2}[nom]
    recul = {'corvin': -0.08, 'chasseur': -0.12, 'dame': -0.2, 'noble': -0.3}[nom]
    c.buste(avant=recul * pris - 0.05 * mord + 0.008 * souffle, cote=vers_comte * (0.1 * pris + 0.05 * mord), vrille=vers_comte * 0.08 * pris)
    c.tete(baisse=-arriere * pris - 0.1 * mord + secousse, incline=-vers_comte * penche * pris, tourne_=vers_comte * detourne * pris + secousse)
    ouvre = {'corvin': 0.2, 'chasseur': 0.2, 'dame': 0.26, 'noble': 0.3}[nom]
    c.machoire(ouvre * pris + 0.08 * mord + 0.015 * souffle * pris)
    return pris, mord, secousse


def comte(c, s, t, cou, m, nom):
    """Le Comte : il se penche, la bouche ouverte vient au cou, puis il mord."""
    cote = s['cote']
    vient = doux(0.0, 1.6, t)
    mord = doux(4.5, 5.0, t)
    cap = -cote * {'corvin': 0.82, 'chasseur': 0.82, 'dame': 0.78, 'noble': 0.8}[nom]
    c.placer(V(0, 0, 0), cap)
    c.buste(avant=0.16 + 0.14 * vient + 0.07 * mord, cote=-cote * 0.06, vrille=-cote * 0.05)
    roule = {'corvin': 0.42, 'chasseur': 0.38, 'dame': 0.45, 'noble': 0.36}[nom]
    c.tete(baisse=-0.02 + 0.12 * mord, incline=-cote * roule * 0.7 * vient, tourne_=cote * 0.06)
    c.machoire(0.06 + 0.46 * vient - 0.3 * mord + 0.012 * np.sin(t * 6.0))
    # tout le corps se place pour que la bouche arrive au cou (les pieds sont hors champ)
    ecart = 0.28 * (1 - vient) + (0.085 - 0.012 * doux(1.6, 4.5, t)) * (1 - mord)
    loin = unite(V(cote * 0.75, 0.05, 0.85))
    cible = cou + loin * ecart
    delta = cible - c.pt('Head', m['bouche'])
    c.lieu = c.lieu + delta
    c.calculer()


def scene(nom, persos, mes, t):
    s = SCENES[nom]
    cote = s['cote']
    v, k = persos[nom], persos['comte']
    mv, mk = mes[nom], mes['comte']
    pris, mord, secousse = victime(nom, v, s, t, mv)
    droite_v = v.v(V(-1, 0, 0))
    vers = droite_v if cote < 0 else -droite_v  # du cou de la victime vers le Comte
    devant_v = v.v(FACE)
    cou = v.p['Neck'] * 0.45 + v.p['Head'] * 0.55 + unite(vers + devant_v * 0.35) * 0.058
    comte(k, s, t, cou, mk, nom)

    serre = doux(0.4, 1.5, t)
    poitrine = v.pt('Spine2', V(cote * 0.03, 0.1, mv['devant']))
    avant_k = k.v(FACE)
    # le bras du Comte : celui qui est côté caméra porte sur la victime
    pres, loin_ = ('Right', 'Left') if cote < 0 else ('Left', 'Right')

    if nom == 'dame':
        # à droite : le bras du fond enlace la taille, l'autre tient le bras ; sa main à elle sur sa poitrine
        taille = v.pt('Spine', V(-mv['flanc'] * 0.95, 0.03, 0.03))  # son flanc opposé au Comte
        poser_main(k, 'Right', taille + devant_v * 0.015, unite(V(-0.55, -0.1, -0.85)), unite(V(1.0, 0.1, -0.2)), V(0.3, -0.6, -1.0), courbe=0.45)
        bras_v = v.p['LeftArm'] * 0.35 + v.p['LeftForeArm'] * 0.65
        cible = bras_v + unite(V(0.4, 0.0, 1.0)) * 0.05
        poser_main(k, 'Left', cible, unite(V(-1.0, 0.25, -0.2)), unite(V(-0.2, 0.0, -1.0)), V(0.2, -1.0, 0.3), courbe=0.55, pouce=0.5)
        torse_k = k.pt('Spine2', V(-0.06, 0.08, mk['devant']))
        poser_main(v, 'Left', torse_k, unite(V(0.6, 0.75, -0.2)), unite(V(0.8, 0.0, -0.5)), V(0.2, -1.0, 0.4), courbe=0.18)
        v.main('Right', v.p['RightArm'] + V(-0.16, -0.46, 0.06), V(-0.15, -1.0, 0.2), V(0.3, 0.0, 1.0), V(-0.6, -0.2, -1.0), courbe=0.3)
    else:
        # la main griffue du Comte sur la poitrine, côté caméra
        main_k = poitrine + devant_v * 0.005 + V(0, -0.03 + 0.008 * secousse, 0)
        doigts = unite(HAUT * 0.75 + avant_k * 0.65)
        poser_main(k, pres, main_k, doigts, -devant_v, V(cote * 0.5, -0.8, 0.6), courbe=0.42, pouce=0.45, ecart=0.1)
        poignet_k = k.p[pres + 'Hand']
        coude_k = k.p[pres + 'ForeArm']
        sur_bras = poignet_k * 0.8 + coude_k * 0.2
        autre = k.pt('Spine2', V(0.0, -0.1, -0.05))
        k.main(loin_, v.pt('Spine2', V(-cote * 0.2, 0.0, -0.06)) if nom != 'noble' else autre + V(cote * 0.05, -0.3, 0.0),
               avant_k, -V(cote, 0, 0.3), V(0, -1.0, -0.6), courbe=0.5)
        long_bras = unite(poignet_k - coude_k)
        # le bras de la victime reste le long du corps (coude bas) : sinon l'épaule se déforme
        pres_du_poignet = poignet_k * 0.97 + coude_k * 0.03
        if nom == 'corvin':
            # sa main gantée agrippe le poignet du Comte
            poser_main(v, 'Left', pres_du_poignet + FACE * 0.045, unite(np.cross(long_bras, -FACE)), -FACE, V(0.45, -1.0, -0.15), epaisseur=0.02,
                       paume_long=0.06, courbe=0.95, pouce=0.8)
            v.main('Right', v.p['RightArm'] + v.v(V(-0.13, -0.47, 0.08)), v.v(V(0, -1, 0.3)), v.v(V(1, 0, 0)), v.v(V(-0.4, 0, -1)), courbe=0.6)
        elif nom == 'chasseur':
            # les deux mains sur l'avant-bras qui le cloue au mur
            poser_main(v, 'Left', pres_du_poignet + FACE * 0.05, unite(np.cross(long_bras, -FACE)), -FACE, V(0.45, -1.0, -0.15),
                       epaisseur=0.02, paume_long=0.06, courbe=0.95, pouce=0.8)
            poser_main(v, 'Right', poignet_k * 0.55 + coude_k * 0.45 + FACE * 0.05, unite(np.cross(long_bras, -FACE)), -FACE, V(-0.55, -1.0, 0.05),
                       epaisseur=0.02, paume_long=0.06, courbe=0.95, pouce=0.8)
        else:
            # le Noble : les mains levées, ouvertes, qui n'osent pas toucher
            monte = doux(0.2, 1.2, t)
            tremble = np.sin(t * 13.0) * 0.008
            for main, x, y, z in (('Left', 0.29, -0.14, 0.22), ('Right', -0.17, -0.19, 0.4)):
                repos_ = v.p[main + 'Arm'] + v.v(V(np.sign(x) * 0.12, -0.48, 0.08))
                haut = v.p['Neck'] + v.v(V(x, y + tremble, z))
                v.main(main, repos_ + (haut - repos_) * monte, unite(HAUT + v.v(V(np.sign(x) * 0.35, 0, 0.15))),
                       v.v(FACE), v.v(V(np.sign(x), -1.0, -0.2)), courbe=0.22, pouce=0.1, ecart=0.14)


DUREE_ENVOL = 4.5


def envol(c, t):
    """Le Comte, debout, avant de devenir chauve-souris (le geste de la vidéo fournie)."""
    joint = doux(0.1, 1.15, t)
    serre = doux(1.2, 2.1, t)
    leve = doux(1.7, 2.6, t)
    c.placer(V(0, 0, 0), 0.0)
    souffle = np.sin(t * 4.0) * 0.012
    c.buste(avant=0.05 * joint - 0.14 * leve + souffle)
    c.tete(baisse=0.2 * joint - 0.42 * leve)
    c.machoire(0.04 + 0.12 * leve)
    for main, s in (('Left', 1.0), ('Right', -1.0)):
        repos_ = c.p[main + 'Arm'] + V(s * 0.09, -0.5, 0.04)
        poitrine = V(s * (0.035 - 0.05 * serre), c.p['Neck'][1] - 0.27 + 0.02 * s * serre, 0.24 - 0.02 * serre)
        cible = repos_ + (poitrine - repos_) * joint + V(s * 0.05, 0.0, 0.1) * np.sin(np.pi * joint)
        doigts = V(0, -1.0, 0.1) * (1 - joint) + V(-s, 0.25, 0.2) * joint
        paume = V(-s, 0.0, 0.0) * (1 - joint) + V(-s * 0.3, -0.2 * s, -1.0) * joint
        c.main(main, cible, doigts, paume, V(s * (0.4 + 0.6 * joint), -1.0, -0.25), courbe=0.25 + 0.4 * serre, pouce=0.3)


def enregistrer(persos, acteurs, poser, images):
    """Les pistes de chaque os, image par image ; une piste immobile est réduite à une seule valeur."""
    pistes = {a: {o: {'q': [], 'p': []} for o in persos[a].os} for a in acteurs}
    for i in range(images):
        poser(i)
        for a in acteurs:
            c = persos[a]
            for o in c.os:
                q, p = c.local[o]
                if c.pere[o] is None:
                    # la racine emporte la place et le cap de l'acteur
                    p = c.lieu + tourne(c.cap, p)
                    q = mul(c.cap, q)
                pq = pistes[a][o]
                if pq['q'] and np.dot(pq['q'][-1], q) < 0:
                    q = -q
                pq['q'].append(q)
                pq['p'].append(p)
    return {a: {o: {k: (np.round(x[k], 5).tolist() if np.ptp(np.array(x[k]), axis=0).max() > 2e-5
                        else [np.round(x[k][0], 5).tolist()]) for k in ('q', 'p')} for o, x in d.items()}
            for a, d in pistes.items()}


def camera(nom, persos, t):
    """Plan à mi-corps, comme sur l'image ; la caméra avance lentement."""
    v, k = persos[nom], persos['comte']
    milieu = (v.p['Neck'] + k.p['Head']) / 2
    vise = V(milieu[0], v.p['Neck'][1] - 0.13, milieu[2])
    avance = doux(0.0, DUREE, t)
    lieu = vise + V(0.0, 0.05, 2.12 - 0.24 * avance)
    return lieu, vise


def calculer(dossier, ips):
    persos = {n: Perso(f'{dossier}/{n}.glb') for n in ('comte', 'corvin', 'chasseur', 'dame', 'noble')}
    mes = {n: mesures(p) for n, p in persos.items()}
    sortie = {'ips': ips, 'duree': DUREE, 'scenes': {}}
    images = int(round(DUREE * ips)) + 1
    for nom, s in SCENES.items():
        # la caméra est calée une fois sur la pose tenue
        scene(nom, persos, mes, 3.0)
        _, vise = camera(nom, persos, 0.0)
        data = {'titre': s['titre'], 'camera': {'vise': vise.round(4).tolist(), 'debut': (vise + V(0, 0.05, 2.12)).round(4).tolist(),
                                                'fin': (vise + V(0, 0.05, 1.88)).round(4).tolist(), 'fov': 30.0},
                'acteurs': {}}
        data['acteurs'] = enregistrer(persos, ('comte', nom), lambda i: scene(nom, persos, mes, i / ips), images)
        sortie['scenes'][nom] = data
    # la pose de référence de chaque squelette, pour qu'Unreal s'y retrouve
    sortie['repos'] = {a: {o: [q.round(5).tolist(), p.round(5).tolist()] for o, (q, p) in c.repos.items()} for a, c in persos.items()}
    n = int(round(DUREE_ENVOL * ips)) + 1
    sortie['envol'] = enregistrer(persos, ('comte',), lambda i: envol(persos['comte'], i / ips), n)
    return sortie


if __name__ == '__main__':
    ips = int(sys.argv[3]) if len(sys.argv) > 3 else 15
    json.dump(calculer(sys.argv[1], ips), open(sys.argv[2], 'w'), separators=(',', ':'), ensure_ascii=False)
    print('écrit', sys.argv[2])
