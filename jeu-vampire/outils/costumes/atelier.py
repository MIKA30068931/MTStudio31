"""L'atelier : lire un personnage .glb, tailler des vêtements sur son corps, les réécrire avec lui.
Repère des modèles : Y en haut, +Z devant, +X à gauche du personnage, en mètres, pose de repos."""
import json, struct, io
import numpy as np
from PIL import Image

TYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
LARGEUR = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


class Glb:
    def __init__(self, chemin):
        b = open(chemin, 'rb').read()
        n = struct.unpack('<I', b[12:16])[0]
        self.j = json.loads(b[20:20 + n])
        self.bin = bytearray(b[20 + n + 8:])

    def lire(self, i):
        a = self.j['accessors'][i]
        v = self.j['bufferViews'][a['bufferView']]
        k, t = LARGEUR[a['type']], TYPES[a['componentType']]
        taille = k * t().itemsize
        pas = v.get('byteStride') or taille
        debut = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        brut = np.frombuffer(bytes(self.bin[debut:debut + (a['count'] - 1) * pas + taille]), np.uint8)
        idx = np.arange(a['count'])[:, None] * pas + np.arange(taille)
        r = np.frombuffer(brut[idx].tobytes(), t).reshape(a['count'], k)
        if a.get('normalized'):
            r = r.astype(np.float32) / np.iinfo(t).max
        return r.copy()

    def ajouter_vue(self, octets, cible=None):
        while len(self.bin) % 4:
            self.bin.append(0)
        v = {'buffer': 0, 'byteOffset': len(self.bin), 'byteLength': len(octets)}
        if cible:
            v['target'] = cible
        self.bin.extend(octets)
        self.j['bufferViews'].append(v)
        return len(self.j['bufferViews']) - 1

    def ajouter(self, t, comp, genre, cible=34962, bornes=False):
        a = {'bufferView': self.ajouter_vue(t.tobytes(), cible), 'componentType': comp, 'count': len(t), 'type': genre}
        if bornes:
            a['min'], a['max'] = t.min(axis=0).tolist(), t.max(axis=0).tolist()
        self.j['accessors'].append(a)
        return len(self.j['accessors']) - 1

    def nettoyer(self):
        """Ne garde que les matières, textures et données encore utilisées."""
        j = self.j
        prims = [p for m in j['meshes'] for p in m['primitives']]

        def refaire(liste, utiles):
            rang = {ancien: i for i, ancien in enumerate(sorted(utiles))}
            return [liste[i] for i in sorted(utiles)], rang

        j['materials'], rm = refaire(j['materials'], {p['material'] for p in prims})
        for p in prims:
            p['material'] = rm[p['material']]
        liens = []
        for m in j['materials']:
            pbr = m.get('pbrMetallicRoughness', {})
            liens += [d[k] for d in (m, pbr) for k in list(d) if k.endswith('Texture')]
        j['textures'], rt = refaire(j.get('textures', []), {t['index'] for t in liens})
        for t in liens:
            t['index'] = rt[t['index']]
        source = lambda t: t['source'] if 'source' in t else t['extensions']['EXT_texture_webp']['source']
        j['images'], ri = refaire(j.get('images', []), {source(t) for t in j['textures']})
        for t in j['textures']:
            t['source'] = ri[source(t)]
        acces = {i for p in prims for i in list(p['attributes'].values()) + [p['indices']]}
        acces |= {s['inverseBindMatrices'] for s in j['skins']}
        acces |= {s[k] for an in j.get('animations', []) for s in an['samplers'] for k in ('input', 'output')}
        j['accessors'], ra = refaire(j['accessors'], acces)
        for p in prims:
            p['attributes'] = {k: ra[v] for k, v in p['attributes'].items()}
            p['indices'] = ra[p['indices']]
        for s in j['skins']:
            s['inverseBindMatrices'] = ra[s['inverseBindMatrices']]
        for an in j.get('animations', []):
            for s in an['samplers']:
                s['input'], s['output'] = ra[s['input']], ra[s['output']]
        vues = {a['bufferView'] for a in j['accessors']} | {i['bufferView'] for i in j['images']}
        anciennes, ancien_bin = j['bufferViews'], self.bin
        j['bufferViews'], self.bin, rv = [], bytearray(), {}
        for i in sorted(vues):
            v = dict(anciennes[i])
            while len(self.bin) % 4:
                self.bin.append(0)
            debut = v.get('byteOffset', 0)
            v['byteOffset'] = len(self.bin)
            self.bin.extend(ancien_bin[debut:debut + v['byteLength']])
            rv[i] = len(j['bufferViews'])
            j['bufferViews'].append(v)
        for a in j['accessors']:
            a['bufferView'] = rv[a['bufferView']]
        for i in j['images']:
            i['bufferView'] = rv[i['bufferView']]

    def ecrire(self, chemin):
        while len(self.bin) % 4:
            self.bin.append(0)
        self.j['buffers'] = [{'byteLength': len(self.bin)}]
        t = json.dumps(self.j, separators=(',', ':')).encode()
        t += b' ' * (-len(t) % 4)
        with open(chemin, 'wb') as f:
            f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(self.bin)))
            f.write(struct.pack('<I4s', len(t), b'JSON') + t)
            f.write(struct.pack('<I4s', len(self.bin), b'BIN\0') + bytes(self.bin))


class Maille:
    """Sommets, poids (une colonne par os) et triangles."""
    def __init__(self, v, w, f):
        self.v, self.w, self.f = np.asarray(v, np.float64), np.asarray(w, np.float64), np.asarray(f, np.int64)

    def copie(self):
        return Maille(self.v.copy(), self.w.copy(), self.f.copy())

    def compacter(self):
        utiles = np.unique(self.f)
        rang = np.full(len(self.v), -1)
        rang[utiles] = np.arange(len(utiles))
        return Maille(self.v[utiles], self.w[utiles], rang[self.f])

    def souder(self):
        """Confond les sommets de même position."""
        _, premiers, inverse = np.unique(np.round(self.v, 5), axis=0, return_index=True, return_inverse=True)
        f = inverse.ravel()[self.f]
        f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
        return Maille(self.v[premiers], self.w[premiers], f).compacter()

    def normales(self):
        n = np.zeros_like(self.v)
        a, b, c = self.v[self.f[:, 0]], self.v[self.f[:, 1]], self.v[self.f[:, 2]]
        face = np.cross(b - a, c - a)
        for k in range(3):
            np.add.at(n, self.f[:, k], face)
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

    def souder_normales(self):
        """Normales lisses même aux coutures (sommets dédoublés pour la texture)."""
        _, inverse = np.unique(np.round(self.v, 5), axis=0, return_inverse=True)
        inverse = inverse.ravel()
        n = np.zeros((inverse.max() + 1, 3))
        a, b, c = self.v[self.f[:, 0]], self.v[self.f[:, 1]], self.v[self.f[:, 2]]
        face = np.cross(b - a, c - a)
        for k in range(3):
            np.add.at(n, inverse[self.f[:, k]], face)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        return n[inverse]

    def couper(self, point, normale):
        """Garde le côté où (p - point)·normale <= 0, avec un bord net."""
        n = np.asarray(normale, float)
        n /= np.linalg.norm(n)
        d = (self.v - np.asarray(point, float)) @ n
        v, w, faces = list(self.v), list(self.w), []
        milieux = {}

        def entre(i, j):
            cle = (min(i, j), max(i, j))
            if cle not in milieux:
                t = d[i] / (d[i] - d[j])
                v.append(self.v[i] + (self.v[j] - self.v[i]) * t)
                w.append(self.w[i] + (self.w[j] - self.w[i]) * t)
                milieux[cle] = len(v) - 1
            return milieux[cle]

        dedans = d[self.f] <= 0
        for tri, garde in zip(self.f, dedans):
            if garde.all():
                faces.append(tri)
                continue
            if not garde.any():
                continue
            poly = []
            for k in range(3):
                i, j = tri[k], tri[(k + 1) % 3]
                if d[i] <= 0:
                    poly.append(i)
                if (d[i] <= 0) != (d[j] <= 0):
                    poly.append(entre(i, j))
            for k in range(1, len(poly) - 1):
                faces.append((poly[0], poly[k], poly[k + 1]))
        return Maille(v, w, np.array(faces).reshape(-1, 3)).compacter()

    def lisser(self, tours, force=0.55, bords=False):
        aretes = np.concatenate([self.f[:, [0, 1]], self.f[:, [1, 2]], self.f[:, [2, 0]]])
        aretes.sort(axis=1)
        uniques, compte = np.unique(aretes, axis=0, return_counts=True)
        fixes = np.zeros(len(self.v), bool)
        if not bords:
            fixes[uniques[compte == 1].ravel()] = True
        deg = np.zeros(len(self.v))
        np.add.at(deg, uniques[:, 0], 1)
        np.add.at(deg, uniques[:, 1], 1)
        for _ in range(tours):
            s = np.zeros_like(self.v)
            np.add.at(s, uniques[:, 0], self.v[uniques[:, 1]])
            np.add.at(s, uniques[:, 1], self.v[uniques[:, 0]])
            neuf = self.v + (s / np.maximum(deg, 1)[:, None] - self.v) * force
            self.v = np.where(fixes[:, None], self.v, neuf)
        return self


def fondre(*mailles):
    v, w, f, n = [], [], [], 0
    for m in mailles:
        if m is None or not len(m.f):
            continue
        v.append(m.v)
        w.append(m.w)
        f.append(m.f + n)
        n += len(m.v)
    return Maille(np.concatenate(v), np.concatenate(w), np.concatenate(f))


class Corps:
    """Le corps nu : surface de référence pour tailler et répartir les poids."""
    def __init__(self, chemin):
        g = Glb(chemin)
        peau = g.j['skins'][0]
        self.os = [g.j['nodes'][i]['name'] for i in peau['joints']]
        ibm = g.lire(peau['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        self.joint = {n: np.linalg.inv(m)[:3, 3] for n, m in zip(self.os, ibm)}
        v = w = None
        faces = []
        for mesh in g.j['meshes']:
            for p in mesh['primitives']:
                if g.j['materials'][p['material']]['name'] not in ('Skin', 'Briefs'):
                    continue
                if v is None:
                    v = g.lire(p['attributes']['POSITION'])
                    ji = g.lire(p['attributes']['JOINTS_0']).astype(int)
                    wi = g.lire(p['attributes']['WEIGHTS_0']).astype(float)
                    w = np.zeros((len(v), len(self.os)))
                    np.add.at(w, (np.arange(len(v))[:, None], ji), wi)
                faces.append(g.lire(p['indices']).reshape(-1, 3).astype(int))
        self.maille = Maille(v, w, np.concatenate(faces)).compacter().souder()
        for mesh in g.j['meshes']:
            for p in mesh['primitives']:
                nom = g.j['materials'][p['material']]['name']
                if nom == 'Skin':
                    self.peau = (v, g.lire(p['attributes']['TEXCOORD_0']), w, g.lire(p['indices']).reshape(-1, 3).astype(int))
                elif nom == 'Hair':
                    self.cheveux = g.lire(p['attributes']['POSITION'])[np.unique(g.lire(p['indices']))]
        self.n = self.maille.normales()
        self.principal = np.array(self.os)[self.maille.w.argmax(axis=1)]
        self.haut = self.maille.v[:, 1].max()

    def i(self, nom):
        return self.os.index(nom)

    def parties(self, *noms):
        """Les triangles dont au moins deux sommets suivent surtout l'un de ces os (préfixes)."""
        oui = np.array([any(p == n or (n.endswith('*') and p.startswith(n[:-1])) for n in noms) for p in self.principal])
        f = self.maille.f[oui[self.maille.f].sum(axis=1) >= 2]
        return Maille(self.maille.v, self.maille.w, f).compacter()

    def poids(self, points, parmi=None, k=8):
        """Poids d'un point quelconque : moyenne des sommets du corps les plus proches."""
        src_v, src_w = (self.maille.v, self.maille.w) if parmi is None else (parmi.v, parmi.w)
        res = np.zeros((len(points), len(self.os)))
        for a in range(0, len(points), 400):
            p = points[a:a + 400]
            d = ((p[:, None, :] - src_v[None, :, :]) ** 2).sum(axis=2)
            proches = np.argpartition(d, k, axis=1)[:, :k]
            dk = np.take_along_axis(d, proches, axis=1)
            c = 1.0 / (dk + 1e-6)
            c /= c.sum(axis=1, keepdims=True)
            res[a:a + 400] = (src_w[proches] * c[:, :, None]).sum(axis=1)
        return res

    def rigide(self, maille_v, os_):
        w = np.zeros((len(maille_v), len(self.os)))
        w[:, self.i(os_)] = 1
        return w


def coque(maille, epaisseur, lissage=2, plancher=None):
    """Écarte la surface du corps : un vêtement ajusté. Le lissage efface les détails d'anatomie."""
    m = maille.copie()
    n0, v0 = m.normales(), m.v.copy()
    e = epaisseur(v0) if callable(epaisseur) else np.full(len(v0), float(epaisseur))
    m.v = v0 + n0 * e[:, None]
    if lissage:
        m.lisser(lissage)
        d = ((m.v - v0) * n0).sum(axis=1)
        mini = e * 0.85 if plancher is None else np.minimum(e, plancher)
        m.v += n0 * np.maximum(mini - d, 0)[:, None]
    return m


def rayons(maille, origines, directions):
    """Pour chaque rayon, le point le plus éloigné touché : (distance ou nan, triangle, u, v)."""
    a = maille.v[maille.f[:, 0]]
    e1, e2 = maille.v[maille.f[:, 1]] - a, maille.v[maille.f[:, 2]] - a
    res_t = np.full(len(origines), np.nan)
    res_f = np.zeros(len(origines), int)
    res_uv = np.zeros((len(origines), 2))
    for i, (o, d) in enumerate(zip(origines, directions)):
        p = np.cross(d, e2)
        det = (e1 * p).sum(axis=1)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
        s = o - a
        u = (s * p).sum(axis=1) * inv
        q = np.cross(s, e1)
        v = (q @ d) * inv
        t = (e2 * q).sum(axis=1) * inv
        ok &= (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 0)
        if ok.any():
            k = np.flatnonzero(ok)[np.argmax(t[ok])]
            res_t[i], res_f[i], res_uv[i] = t[k], k, (u[k], v[k])
    return res_t, res_f, res_uv


def nappe(anneaux, poids, ferme=True):
    """Relie des anneaux de points (tous de même taille) en une surface."""
    n = len(anneaux[0])
    v = np.concatenate(anneaux)
    f = []
    for r in range(len(anneaux) - 1):
        for k in range(n if ferme else n - 1):
            a, b = r * n + k, r * n + (k + 1) % n
            c, d = a + n, b + n
            f += [(a, c, b), (b, c, d)]
    return Maille(v, np.concatenate(poids), f)


def boule(centre, rayon, poids, n=8, ecrase=(1, 1, 1)):
    pts = []
    for i in range(n + 1):
        phi = np.pi * i / n
        for k in range(n):
            th = 2 * np.pi * k / n
            pts.append([np.sin(phi) * np.cos(th), np.cos(phi), np.sin(phi) * np.sin(th)])
    pts = np.array(pts) * rayon * np.array(ecrase) + centre
    anneaux = [pts[i * n:(i + 1) * n] for i in range(n + 1)]
    return nappe(anneaux, [np.tile(poids, (n, 1))] * (n + 1))


def pave(centre, taille, poids, arrondi=0.35, x=(1, 0, 0), y=(0, 1, 0)):
    """Pavé aux bords adoucis, orienté par les axes x et y."""
    x = np.array(x, float) / np.linalg.norm(x)
    y = np.array(y, float)
    y = y - x * (x @ y)
    y /= np.linalg.norm(y)
    z = np.cross(x, y)
    n = 16
    anneaux = []
    for j, (h, r) in enumerate(((-0.5, 0.0), (-0.5, 1 - arrondi * 0.5), (-0.5 + arrondi * 0.3, 1.0), (0.5 - arrondi * 0.3, 1.0), (0.5, 1 - arrondi * 0.5), (0.5, 0.0))):
        pts = []
        for k in range(n):
            th = 2 * np.pi * (k + 0.5) / n
            c, s = np.cos(th), np.sin(th)
            px = np.sign(c) * abs(c) ** arrondi
            py = np.sign(s) * abs(s) ** arrondi
            pts.append(np.array(centre) + x * px * r * taille[0] / 2 + y * py * r * taille[1] / 2 + z * h * taille[2])
        anneaux.append(np.array(pts))
    return nappe(anneaux, [np.tile(poids, (n, 1))] * len(anneaux))


def image_png(tableau):
    b = io.BytesIO()
    Image.fromarray((np.clip(tableau, 0, 1) * 255 + 0.5).astype(np.uint8)).save(b, 'PNG', optimize=True)
    return b.getvalue()
