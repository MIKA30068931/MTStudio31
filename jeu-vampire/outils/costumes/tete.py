"""Les visages, d'après une image des personnages : la forme (proportions des traits) puis la peau.

Usage : python tete.py <image> <corps nus détaillés> <sortie> [noms]
Demande numpy, Pillow et mediapipe 0.10.21 (repérage des traits, sur la machine, sans rien envoyer).
Écrit <nom>.npz (la forme), <nom>_peau.webp, <nom>_relief.webp et <nom>_yeux.webp."""
import sys
import numpy as np
import mediapipe as mp
from PIL import Image, ImageDraw, ImageFilter

from atelier import Glb, Maille
from rendu import Vue, image_de, lire_texture
from forme import Champ, deformer, doux

# centre de chaque visage dans l'image, en fraction de la largeur et de la hauteur
CENTRES = {'comte': (0.128, 0.205), 'corvin': (0.314, 0.205), 'chasseur': (0.503, 0.205),
           'dame': (0.695, 0.232), 'noble': (0.885, 0.215)}
# clarté de la peau et part du front gardée (le chasseur a le front sous sa casquette)
REGLAGES = {'comte': {'clarte': 1.15, 'iris': (76, 42, 40)}, 'corvin': {'clarte': 1.1, 'iris': (86, 108, 124)},
            'chasseur': {'clarte': 1.1, 'iris': (84, 112, 128), 'front': 0.0}, 'dame': {'clarte': 1.06, 'iris': (80, 54, 36)},
            'noble': {'clarte': 1.08, 'iris': (90, 108, 120)}}
N = 2048

maillage = mp.solutions.face_mesh.FaceMesh(static_image_mode=True, max_num_faces=1, refine_landmarks=True,
                                           min_detection_confidence=0.2)


def contour(liens):
    """Les repères d'un contour fermé, dans l'ordre, à partir de ses arêtes."""
    suite = {}
    for a, b in liens:
        suite.setdefault(a, []).append(b)
        suite.setdefault(b, []).append(a)
    reste, boucle = set(suite), []
    n = next(iter(reste))
    while n is not None:
        boucle.append(n)
        reste.discard(n)
        n = next((m for m in suite[n] if m in reste), None)
    return boucle


F = mp.solutions.face_mesh
OVALE = contour(F.FACEMESH_FACE_OVAL)
OEIL_D, OEIL_G = contour(F.FACEMESH_RIGHT_EYE), contour(F.FACEMESH_LEFT_EYE)
TRAITS = sorted({i for liens in (F.FACEMESH_FACE_OVAL, F.FACEMESH_RIGHT_EYE, F.FACEMESH_LEFT_EYE, F.FACEMESH_LIPS,
                                 F.FACEMESH_LEFT_EYEBROW, F.FACEMESH_RIGHT_EYEBROW) for l in liens for i in l}
                | {1, 2, 4, 5, 6, 19, 94, 98, 327, 129, 358, 168, 197, 195, 152, 199, 175, 50, 280, 205, 425})


def reperes(image):
    """478 points (x, y, z) en pixels de l'image donnée."""
    k = max(1, round(1000 / image.width))
    g = image.resize((image.width * k, image.height * k), Image.LANCZOS)
    r = maillage.process(np.asarray(g))
    if not r.multi_face_landmarks:
        raise SystemExit('aucun visage repéré')
    return np.array([[p.x * image.width, p.y * image.height, p.z * image.width] for p in r.multi_face_landmarks[0].landmark])


def aligner(source, cible):
    """Similitude (échelle, rotation, décalage) qui pose les points source sur les points cible."""
    ms, mc = source.mean(0), cible.mean(0)
    u, d, vt = np.linalg.svd((cible - mc).T @ (source - ms) / len(source))
    signe = np.diag([1, 1, np.sign(np.linalg.det(u @ vt))])
    r = u @ signe @ vt
    s = np.trace(np.diag(d) @ signe) / ((source - ms) ** 2).sum(1).mean()
    return s, r, mc - s * r @ ms


class Tete:
    def __init__(self, chemin):
        g = self.g = Glb(chemin)
        j = g.j
        self.prims = {j['materials'][p['material']]['name']: p for m in j['meshes'] for p in m['primitives']}
        self.mat = {m['name']: m for m in j['materials']}
        a = self.prims['Skin']['attributes']
        self.v, self.uv = g.lire(a['POSITION']), g.lire(a['TEXCOORD_0'])
        self.haut = self.v[self.faces('Skin')[:, 0], 1].max()
        nom = g.j['skins'][0]['joints']
        ibm = g.lire(j['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        self.joint = {j['nodes'][n]['name']: np.linalg.inv(m)[:3, 3] for n, m in zip(nom, ibm)}

    def faces(self, nom):
        return self.g.lire(self.prims[nom]['indices']).reshape(-1, 3).astype(int)

    def faces_hautes(self, nom, v=None):
        f = self.faces(nom)
        return f[((self.v if v is None else v)[f, 1] > self.haut - 0.32).all(1)]

    def photographier(self, v):
        """La vue de face de la tête, telle qu'elle est, pour y repérer les traits."""
        vue = Vue(0, self.haut - 0.13, 0.34)
        for nom in ('Skin', 'Mouth', 'Eyes', 'Skin details', 'Eyebrows', 'Eyelashes'):
            if nom not in self.prims:
                continue
            f = self.faces_hautes(nom)
            normales = Maille(v, v[:, :1], f).souder_normales()
            vue.dessiner(v, normales, self.uv, f, image_de(self.g, self.mat[nom]), melange=nom == 'Skin details')
        return vue

    def traits(self, v):
        vue = self.photographier(v)
        im = Image.fromarray((np.clip(vue.image, 0, 1) * 255).astype(np.uint8))
        p = reperes(im)
        m = vue.monde(p[:, :2])
        # au bord du visage, un pixel peut tomber à côté de la tête : la profondeur vient alors du repérage
        secours = m[:, 2].copy()
        sur = np.isfinite(secours)
        k = np.polyfit(p[sur, 2], secours[sur], 1)
        m[:, 2] = np.where(sur & (np.abs(secours - np.polyval(k, p[:, 2])) < 0.02), secours, np.polyval(k, p[:, 2]))
        return m


def forme_du_visage(tete, photo):
    """Déplacements qui donnent à la tête les proportions du visage de la photo."""
    modele = tete.traits(tete.v)
    q = photo * [1, -1, -1]  # y vers le haut, z vers l'appareil
    s, r, t = aligner(q[TRAITS], modele[TRAITS])
    cible = q @ (s * r).T + t
    ecart = cible - modele
    ecart[:, 2] *= 0.35  # la profondeur devinée sur une seule image est la moins sûre
    ecart[:, :2] *= 0.95
    cou = tete.joint['Head'][1]
    y_menton, haut = modele[152, 1], tete.haut
    milieu = modele[TRAITS].mean(0)
    # ce qui ne doit pas bouger : crâne, oreilles, nuque, base du cou
    fixes = []
    for a in np.linspace(0, 2 * np.pi, 12, endpoint=False):
        fixes.append((0.11 * np.cos(a), milieu[1] + 0.13 * np.sin(a), milieu[2] - 0.10))
    fixes += [(0, haut, milieu[2] - 0.08), (0, haut - 0.015, milieu[2] - 0.03), (0, cou, milieu[2] - 0.14),
              (0.05, y_menton - 0.09, milieu[2] - 0.05), (-0.05, y_menton - 0.09, milieu[2] - 0.05)]
    points = np.concatenate([modele[TRAITS], np.array(fixes)])
    depl = np.concatenate([ecart[TRAITS], np.zeros((len(fixes), 3))])
    forme = {'points': points, 'deplacements': depl, 'lisse': 0.004, 'cou': np.array([cou - 0.07, cou - 0.005])}
    print('  déplacement moyen %.1f mm, maximal %.1f mm' % (np.linalg.norm(ecart[TRAITS], axis=1).mean() * 1000,
                                                           np.linalg.norm(ecart[TRAITS], axis=1).max() * 1000))
    return forme, (s, r, t)


def texels(uv, faces, v, normales, taille):
    """Pour chaque pixel de texture couvert par ces triangles : sa position et sa normale."""
    pos = np.zeros((taille, taille, 3))
    nor = np.zeros((taille, taille, 3))
    ok = np.zeros((taille, taille), bool)
    p = uv * taille
    for f in faces:
        a, b, c = p[f]
        det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(det) < 1e-9:
            continue
        lo, hi = np.floor(np.minimum(np.minimum(a, b), c)).astype(int), np.ceil(np.maximum(np.maximum(a, b), c)).astype(int)
        lo, hi = np.maximum(lo, 0), np.minimum(hi, taille - 1)
        gx, gy = np.meshgrid(np.arange(lo[0], hi[0] + 1) + 0.5, np.arange(lo[1], hi[1] + 1) + 0.5)
        u = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / det
        w = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / det
        t = 1 - u - w
        d = (u >= -0.02) & (w >= -0.02) & (t >= -0.02)
        if not d.any():
            continue
        l = np.stack([u[d], w[d], t[d]], 1)
        iy, ix = (gy[d] - 0.5).astype(int), (gx[d] - 0.5).astype(int)
        pos[iy, ix], nor[iy, ix], ok[iy, ix] = l @ v[f], l @ normales[f], True
    return pos, nor, ok


def flou(a, rayon):
    """Flou gaussien d'un tableau (h, l) ou (h, l, c) de flottants."""
    if a.ndim == 3:
        return np.stack([flou(a[..., i], rayon) for i in range(a.shape[2])], 2)
    h, l = a.shape
    m = int(3 * rayon) + 1
    b = np.pad(a, m, mode='edge')
    fy, fx = np.fft.fftfreq(b.shape[0]), np.fft.rfftfreq(b.shape[1])
    g = np.exp(-2 * (np.pi * rayon) ** 2 * (fy[:, None] ** 2 + fx[None, :] ** 2))
    return np.fft.irfft2(np.fft.rfft2(b) * g, b.shape)[m:m + h, m:m + l]


def polygone(taille, points, grossir=1.0):
    im = Image.new('L', taille)
    c = points.mean(0)
    ImageDraw.Draw(im).polygon([tuple((p - c) * grossir + c) for p in points], fill=255)
    return im


def peindre(tete, forme, alignement, photo_reperes, image, nom):
    """La texture de peau : le visage de la photo, raccordé à la peau du corps mise à sa teinte."""
    reglage = REGLAGES[nom]
    v = deformer(tete.v, forme)
    faces = tete.faces('Skin')
    normales = Maille(v, v[:, :1], faces).souder_normales()
    pos, nor, ok = texels(tete.uv, faces, v, normales, N)

    base = np.asarray(Image.fromarray((image_de(tete.g, tete.mat['Skin'])[..., :3] * 255).astype(np.uint8))
                      .resize((N, N), Image.BICUBIC), np.float64) / 255

    # la photo, agrandie et un peu accentuée, et le masque du visage
    k = 6
    grande = image.resize((image.width * k, image.height * k), Image.LANCZOS).filter(
        ImageFilter.UnsharpMask(radius=k * 0.9, percent=70, threshold=1))
    photo = np.asarray(grande, np.float64) / 255
    pts = photo_reperes[:, :2] * k
    largeur = np.ptp(pts[:, 0])
    masque = np.asarray(polygone(grande.size, pts[OVALE], 0.89), np.float64) / 255
    if 'front' in reglage:
        sourcils = pts[[70, 63, 105, 66, 107, 336, 296, 334, 293, 300], 1].min()
        masque[:int(sourcils - reglage['front'] * largeur)] = 0
    yeux = Image.new('L', grande.size)
    for o in (OEIL_D, OEIL_G):
        ImageDraw.Draw(yeux).polygon([tuple(p) for p in pts[o]], fill=255)
    yeux = np.asarray(yeux.filter(ImageFilter.GaussianBlur(1.5)), np.float64) / 255
    plein = masque.copy()
    masque = flou(masque, largeur * 0.05)

    # la peau seule (sans yeux, bouche, sourcils ni barbe) donne la teinte
    teinte_zone = Image.new('L', grande.size)
    d = ImageDraw.Draw(teinte_zone)
    for i in (50, 280, 205, 425, 151, 9, 117, 346, 4, 101, 330):
        x, y = pts[i]
        d.ellipse([x - largeur * 0.035, y - largeur * 0.035, x + largeur * 0.035, y + largeur * 0.035], fill=255)
    zone = (np.asarray(teinte_zone) > 0) & (plein > 0.5)
    teinte = np.median(photo[zone], 0)

    # l'éclairage de la photo (un côté dans l'ombre) est en partie retiré
    gris = photo @ [0.3, 0.59, 0.11]
    basse = flou(gris * plein, largeur * 0.16) / np.maximum(flou(plein, largeur * 0.16), 1e-4)
    moyenne = (gris * plein).sum() / plein.sum()
    photo = np.clip(photo * np.clip(moyenne / np.maximum(basse, 0.03), 0.6, 1.7)[..., None] ** 0.8, 0, 1)

    # projection des points de la peau dans la photo
    s, r, t = alignement
    def projeter(p):
        q = (p - t) @ r / s
        return q[:, :2] * [1, -1]
    # ce qu'il reste d'écart sur les traits est rattrapé dans le plan de l'image
    modele = tete_traits_deformes(tete, forme)
    vus = projeter(modele[TRAITS])
    reste = Champ(vus / photo_reperes[:, 0].std(), photo_reperes[TRAITS, :2] - vus, 0.002)

    tete_ = ok & (pos[..., 1] > forme['cou'][0])
    p, n = pos[tete_], nor[tete_]
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)

    def lire(points, normales_):
        xy = projeter(points)
        xy = (xy + reste(xy / photo_reperes[:, 0].std())) * k
        face = (normales_ @ r)[:, 2]  # vers l'appareil
        uv = xy / [grande.width, grande.height]
        dedans = ((uv > 0) & (uv < 1)).all(1)
        m = lire_texture(masque[..., None], uv)[:, 0] * dedans
        o = lire_texture(yeux[..., None], uv)[:, 0]
        devant = doux(-0.04, -0.01, points[:, 2] - modele[234, 2])
        return lire_texture(photo, uv), m * (1 - o) * doux(0.32, 0.78, face) * devant

    miroir = np.array([-1.0, 1, 1])
    c1, w1 = lire(p, n)
    c2, w2 = lire(p * miroir, n * miroir)
    w2 = w2 * (1 - w1) * 0.9  # le côté mal vu reprend le côté bien vu
    couleur = (c1 * w1[:, None] + c2 * w2[:, None]) / np.maximum(w1 + w2, 1e-6)[:, None]
    poids = np.clip(w1 + w2, 0, 1)

    # toute la peau du corps prend la teinte du visage, avec son grain
    cible = np.clip(teinte * reglage['clarte'], 0, 0.93)
    moy_base = np.median(base[tete_][poids > 0.6], 0)
    detail = base / np.maximum(flou(base, 9), 0.02)
    lisse = flou(base, 9)
    peau = np.clip((lisse / moy_base) ** 0.45 * cible * detail ** 1.1, 0, 1)
    pix = peau[tete_]
    couleur = np.clip(couleur * reglage['clarte'] * detail[tete_] ** 0.6, 0, 1)
    peau[tete_] = pix * (1 - poids[:, None]) + couleur * poids[:, None]
    # les bords des îlots de texture débordent un peu, pour que les coutures ne se voient pas
    plein_t = ok.astype(np.float64)
    autour = flou(peau * plein_t[..., None], 3) / np.maximum(flou(plein_t, 3), 1e-4)[..., None]
    peau = np.where(ok[..., None], peau, np.clip(autour, 0, 1))

    # relief : les creux (rides, pores) sont les points plus sombres que leur voisinage
    lum = peau @ [0.3, 0.59, 0.11]
    hauteur = flou(lum, 1.0) - flou(lum, 7)
    dy, dx = np.gradient(hauteur)
    nrm = np.stack([-dx * 9, -dy * 9, np.ones_like(dx)], 2)
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    return peau, nrm * 0.5 + 0.5


def tete_traits_deformes(tete, forme):
    if not hasattr(tete, '_traits'):
        tete._traits = tete.traits(tete.v)
    return deformer(tete._traits, {**forme, 'cou': np.array([-10, -9])})


def teinter_yeux(tete, couleur):
    """L'iris prend la couleur vue sur l'image (trop petit sur la photo pour y être relevé)."""
    tex = image_de(tete.g, tete.mat['Eyes'])[..., :3]
    h, l = tex.shape[:2]
    y, x = np.mgrid[0:h, 0:l] + 0.5
    part = np.zeros((h, l))
    for cu, cv in ((0.294, 0.697), (0.706, 0.297)):  # les deux iris dans la texture
        part = np.maximum(part, 1 - doux(0.104, 0.114, np.hypot(x / l - cu, y / h - cv)))
    lum = tex @ [0.3, 0.59, 0.11]
    teint = np.clip(np.array(couleur) / 255 * (lum / np.median(lum[part > 0.9]))[..., None], 0, 1)
    r = tex * (1 - part[..., None]) + teint * part[..., None]
    return np.where(part[..., None] < 0.1, r * [0.86, 0.82, 0.8], r)  # le blanc de l'œil, moins éclatant


if __name__ == '__main__':
    fichier, nus, sortie, *noms = sys.argv[1:]
    entiere = Image.open(fichier).convert('RGB')
    W, H = entiere.size
    for nom in noms or CENTRES:
        print(nom, flush=True)
        cx, cy, ray = CENTRES[nom][0] * W, CENTRES[nom][1] * H, 0.036 * W
        image = entiere.crop((int(cx - ray), int(cy - ray * 1.2), int(cx + ray), int(cy + ray * 1.2)))
        photo = reperes(image)
        tete = Tete(f'{nus}/{nom}_nu.glb')
        forme, alignement = forme_du_visage(tete, photo)
        peau, relief = peindre(tete, forme, alignement, photo, image, nom)
        yeux = teinter_yeux(tete, REGLAGES[nom]['iris'])
        np.savez_compressed(f'{sortie}/{nom}.npz', **forme)
        for suffixe, tableau, q in (('peau', peau, 92), ('relief', relief, 90), ('yeux', yeux, 92)):
            Image.fromarray((np.clip(tableau, 0, 1) * 255 + 0.5).astype(np.uint8)).save(
                f'{sortie}/{nom}_{suffixe}.webp', quality=q, method=6)
