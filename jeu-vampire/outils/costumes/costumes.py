"""Habille les cinq personnages d'après le rendu fourni par le joueur.
    python3 costumes.py <dossier des corps nus> <dossier des modèles du jeu> <dossier de sortie> [noms…]
Les corps nus viennent de `ara3d export` avec les réglages de personnages/*.json, sans vêtements."""
import io
import os
import sys
import numpy as np
from PIL import Image
from atelier import Glb, Maille, Corps, fondre, coque, rayons, nappe, boule, pave, image_png
from forme import deformer, deformer_yeux
import tissus

HAUT = np.array((0.0, 1.0, 0.0))


def lin(srgb):
    v = np.array(srgb, float) / 255
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def doux(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Matiere:
    def __init__(self, nom, texture=None, couleur=(1, 1, 1), rugosite=0.85, metal=0.0, tuile=0.25):
        self.nom, self.couleur, self.rugosite, self.metal, self.tuile = nom, couleur, rugosite, metal, tuile
        self.texture, self.relief = texture if texture else (None, None)


def unie(nom, srgb, rugosite=0.4, metal=0.0):
    return Matiere(nom, None, tuple(lin(srgb)), rugosite, metal)


class Habit:
    """Les pièces d'un costume, rangées par matière."""
    def __init__(self, corps):
        self.c = corps
        self.pieces = {}
        self.peaux = []  # morceaux de peau nue à rendre au personnage (indices dans corps.peau)
        self.nu = None  # bande de hauteur où la peau reste visible
        h = corps.joint['Hips']
        self.cx, self.cz = h[0], corps.joint['Spine1'][2]
        self.y = {n: corps.joint[n][1] for n in ('Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head')}
        self.genou, self.cheville = corps.joint['LeftLeg'][1], corps.joint['LeftFoot'][1]
        self.epaule = corps.joint['LeftArm']
        self.taille = self.y['Hips'] + 0.075  # ceinture

    # ------------------------------------------------------------ rangement
    def mettre(self, matiere, maille, axe=None, sens=True):
        """axe = (point, direction) autour duquel déplier la texture et orienter les faces."""
        if not len(maille.f):
            return maille
        p0, d = axe if axe else (np.array((self.cx, 0.0, self.cz)), HAUT)
        d = d / np.linalg.norm(d)
        if sens:
            rel = maille.v - p0
            radial = rel - np.outer(rel @ d, d)
            if (maille.normales() * radial).sum(axis=1).mean() < 0:
                maille = Maille(maille.v, maille.w, maille.f[:, ::-1])
        self.pieces.setdefault(matiere.nom, (matiere, []))[1].append((maille, p0, d))
        return maille

    # ------------------------------------------------------------ surfaces
    def point(self, surf, angles, hauteurs, ecart):
        """Points posés sur une surface, visés depuis l'axe du corps. angle 0 = devant, + = gauche."""
        o = np.stack([np.full(len(angles), self.cx), np.asarray(hauteurs, float), np.full(len(angles), self.cz)], 1)
        d = np.stack([np.sin(angles), np.zeros(len(angles)), np.cos(angles)], 1)
        t, f, uv = rayons(surf, o, d)
        manque = np.isnan(t)
        if manque.all():
            t[:] = 0.12
        elif manque.any():
            k = np.arange(len(t))
            t[manque] = np.interp(k[manque], k[~manque], t[~manque])
        p = o + d * (t + ecart)[:, None]
        w = self.c.poids(p)
        bons = ~np.isnan(rayons(surf, o, d)[0])
        tri = surf.f[f[bons]]
        u, v = uv[bons, 0:1], uv[bons, 1:2]
        w[bons] = surf.w[tri[:, 0]] * (1 - u - v) + surf.w[tri[:, 1]] * u + surf.w[tri[:, 2]] * v
        return p, w

    def ruban(self, matiere, surf, chemin, largeur, ecart=0.004, pas=14):
        """Bande posée le long d'un chemin de points (angle, hauteur)."""
        ch = np.array(chemin, float)
        longueurs = np.r_[0, np.cumsum(np.hypot(np.diff(ch[:, 0]) * 0.16, np.diff(ch[:, 1])))]
        s = np.linspace(0, longueurs[-1], max(pas, int(longueurs[-1] / 0.015)))
        a, h = np.interp(s, longueurs, ch[:, 0]), np.interp(s, longueurs, ch[:, 1])
        p, _ = self.point(surf, a, h, ecart)
        t = np.gradient(p, axis=0)
        dehors = np.stack([np.sin(a), np.zeros_like(a), np.cos(a)], 1)
        cote = np.cross(dehors, t)
        cote /= np.maximum(np.linalg.norm(cote, axis=1, keepdims=True), 1e-9)
        bords = []
        for s_ in (-0.5, 0.0, 0.5):
            q = p + cote * largeur * s_
            aq = np.arctan2(q[:, 0] - self.cx, q[:, 2] - self.cz)
            pq, wq = self.point(surf, aq, q[:, 1], ecart + (0.0015 if s_ == 0 else 0))
            bords.append((pq, wq))
        m = nappe([b[0] for b in bords], [b[1] for b in bords], ferme=False)
        return self.mettre(matiere, m)

    def boutons(self, matiere, surf, angles, hauteurs, rayon=0.011, ecart=0.004):
        p, w = self.point(surf, np.asarray(angles, float), hauteurs, ecart)
        for q, k in zip(p, w):
            self.mettre(matiere, boule(q, rayon, k, 8, (1, 1, 0.7)), sens=False)

    def bague(self, matiere, surf, a, b, t0, t1, ecart, evase=0.0, ondes=0, amplitude=0.0, n=32, epais=1):
        """Manchette ou revers autour d'un membre, entre les fractions t0 et t1 du segment a-b."""
        d = (b - a) / np.linalg.norm(b - a)
        u = np.cross(d, (0.0, 0.0, 1.0))
        u /= np.linalg.norm(u)
        v = np.cross(d, u)
        th = np.linspace(0, 2 * np.pi, n, endpoint=False)
        dirs = np.outer(np.cos(th), u) + np.outer(np.sin(th), v)
        anneaux, poids = [], []
        proche = self.proches(surf, a, b)
        for k, t in enumerate(np.linspace(t0, t1, 4)):
            o = a + (b - a) * t
            r, _, _ = rayons(proche, np.tile(o, (n, 1)), dirs)
            r = np.where(np.isnan(r), np.nanmedian(r) if not np.all(np.isnan(r)) else 0.05, r)
            r = np.maximum(r, np.median(r))
            f = k / 3
            r = r + ecart + evase * f + amplitude * f * np.sin(th * ondes)
            p = o + dirs * r[:, None]
            anneaux.append(p)
            poids.append(self.c.poids(p, proche))
        m = nappe(anneaux, poids)
        return self.mettre(matiere, m, (a, d))

    def proches(self, surf, a, b, rayon=0.17):
        """La part d'une surface proche d'un segment (un bras, une jambe)."""
        d = b - a
        t = np.clip(((surf.v - a) @ d) / (d @ d), -0.25, 1.25)
        dist = np.linalg.norm(surf.v - (a + np.outer(t, d)), axis=1)
        f = surf.f[(dist[surf.f] < rayon).all(axis=1)]
        return Maille(surf.v, surf.w, f).compacter()

    # ------------------------------------------------------------ parties du corps
    def buste(self, ecart, lissage=3, bras=True, poignet=0.94, cou=True, bas=None, carrure=0.97):
        c = self.c
        os_ = ['Hips', 'Spine*', 'Neck', 'LeftShoulder', 'RightShoulder']
        if bras:
            os_ += ['LeftArm', 'RightArm', 'LeftForeArm', 'RightForeArm', 'LeftHand', 'RightHand']
        m = c.parties(*os_)
        m = m.couper((0, self.taille - 0.03 if bas is None else bas, 0), (0, -1, 0))
        if cou:
            m = m.couper((0, self.y['Neck'] + 0.015, 0), (0, 1, 0))
        if bras:
            for cote in ('Left', 'Right'):
                a, b = c.joint[cote + 'ForeArm'], c.joint[cote + 'Hand']
                # seul ce qui est au-delà du coude peut être coupé par le plan du poignet
                m = self.couper_membre(m, a + (b - a) * poignet, b - a, a, b)
        else:
            m = self.emmanchures(m, carrure)
        return coque(m, ecart, lissage)

    def couper_membre(self, m, point, normale, a, b):
        d = (b - a) / np.linalg.norm(b - a)
        t = (m.v - a) @ d
        dist = np.linalg.norm(m.v - a - np.outer(t, d), axis=1)
        pres = ((dist < 0.16) & (t > 0))[m.f].all(axis=1)
        if not pres.any():
            return m
        membre = Maille(m.v, m.w, m.f[pres]).compacter().couper(point, normale)
        reste = Maille(m.v, m.w, m.f[~pres]).compacter()
        return fondre(reste, membre).souder()

    def emmanchures(self, m, carrure=0.97):
        x = abs(self.epaule[0]) * carrure
        for s in (1, -1):
            m = m.couper((self.cx + s * x, 0, 0), (s, 0, 0))
        return m

    def ouvrir(self, m, bas_v, demi_haut, bas_droit=0.0, demi_bas=0.0):
        """Ouvre le devant : en V au-dessus de bas_v, et une fente de demi_bas jusqu'en bas."""
        arriere = m.couper((0, 0, self.cz), (0, 0, 1))
        devant = m.couper((0, 0, self.cz), (0, 0, -1))
        haut = self.y['Neck'] + 0.02
        k = (demi_haut - demi_bas) / max(haut - bas_v, 0.01)
        morceaux = [arriere]
        for s in (1, -1):
            moitie = devant.couper((self.cx, 0, 0), (-s, 0, 0))
            dessous = moitie.couper((0, bas_v, 0), (0, 1, 0)).couper((self.cx + s * demi_bas, 0, 0), (-s, 0, 0)) if len(moitie.f) else moitie
            dessus = moitie.couper((0, bas_v, 0), (0, -1, 0)).couper((self.cx + s * demi_bas, bas_v, 0), (-s, k, 0))
            morceaux += [dessous, dessus]
        return fondre(*morceaux).souder()

    def jambes(self, ecart, bas, lissage=7, haut=None):
        m = self.c.parties('Hips', 'Spine', 'LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg', 'LeftFoot', 'RightFoot')
        m = m.couper((0, self.taille if haut is None else haut, 0), (0, 1, 0)).couper((0, bas, 0), (0, -1, 0))
        m = coque(m, ecart, lissage)
        # le devant du bassin reste plat : pas de relief d'anatomie sous l'étoffe
        x, y, z = (m.v - (self.cx, self.y['Hips'], 0)).T
        ventre = (np.abs(x) < 0.03) & (y > 0.04) & (y < 0.09) & (z > self.cz)
        if ventre.any():
            plafond = np.median(m.v[ventre, 2]) - 0.02 - 0.045 * doux(0.02, -0.12, y)
            zone = doux(0.1, 0.05, np.abs(x)) * doux(-0.2, -0.14, y) * doux(0.05, 0.0, y)
            m.v[:, 2] -= np.maximum(m.v[:, 2] - plafond, 0) * zone
        return m

    # ------------------------------------------------------------ jupes et basques
    def jupe(self, matiere, y0, y1, r1=None, ecart=0.02, ouverture=0.0, ouverture_bas=None, suivi=0.0,
             plis=0, ampli=0.0, secteur=None, galbe=1.0, n=96, rangs=18, surplus=0.0):
        """Du haut (y0) vers le bas (y1). r1 = rayon de l'ourlet (None : suit le corps)."""
        c = self.c
        base = c.parties('Hips', 'Spine*', 'LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg')
        ouv1 = ouverture if ouverture_bas is None else ouverture_bas
        fermee = ouverture == 0 and ouv1 == 0 and secteur is None
        anneaux, poids, precedent, r0 = [], [], None, None
        tronc = c.parties('Hips', 'Spine*')
        for i, t in enumerate(np.linspace(0, 1, rangs)):
            y = y0 + (y1 - y0) * t
            a = ouverture + (ouv1 - ouverture) * t
            if secteur:
                th = np.linspace(secteur[0], secteur[1], n)
            elif fermee:
                th = np.linspace(0, 2 * np.pi, n, endpoint=False)
            else:
                th = np.linspace(a, 2 * np.pi - a, n)
            complet = np.linspace(0, 2 * np.pi, 72, endpoint=False)
            o = np.tile((self.cx, max(y, self.genou + 0.02), self.cz), (72, 1))
            d = np.stack([np.sin(complet), np.zeros(72), np.cos(complet)], 1)
            rc, _, _ = rayons(base, o, d)
            rc = np.where(np.isnan(rc), 0.0, rc)
            rc = np.max([np.roll(rc, k) for k in range(-4, 5)], axis=0)
            rc = np.mean([np.roll(rc, k) for k in range(-4, 5)], axis=0) + ecart
            if precedent is not None:
                rc = np.maximum(rc, precedent * (0.995 if r1 is None else 1.0))
            precedent = rc
            r = np.interp(np.mod(th, 2 * np.pi), complet, rc, period=2 * np.pi)
            if r0 is None:
                r0 = r.copy()
            if r1 is not None:
                r = np.maximum(r, r0 + (r1 - r0) * t ** galbe)
            r = r + surplus
            if plis:
                r = r + ampli * t ** 0.6 * (np.sin(th * plis) + 0.25 * np.sin(th * plis * 2.3 + 1))
            p = np.stack([self.cx + r * np.sin(th), np.full(len(th), y), self.cz + r * np.cos(th)], 1)
            # poids : la taille suit le buste, le reste le bassin, puis (un peu) les cuisses
            w = np.zeros((len(th), len(c.os)))
            haut_ = doux(self.y['Hips'] + 0.02, self.taille + 0.05, y)
            w[:, c.i('Hips')] = 1 - haut_
            w[:, c.i('Spine')] = haut_
            if suivi:
                k = suivi * doux(self.y['Hips'], self.genou + 0.12, y)
                g = doux(-0.1, 0.1, p[:, 0] - self.cx)
                for os_, part in (('LeftUpLeg', g), ('RightUpLeg', 1 - g)):
                    w[:, c.i(os_)] += k * part
                w[:, c.i('Hips')] *= 1 - k
                w[:, c.i('Spine')] *= 1 - k
            anneaux.append(p)
            poids.append(w)
        m = nappe(anneaux, poids, ferme=fermee)
        return self.mettre(matiere, m)

    # ------------------------------------------------------------ chaussures
    def souliers(self, matiere, semelle, ecart=0.008, talon=0.022, bout=0.008):
        c = self.c
        for cote in ('Left', 'Right'):
            pied = c.parties(cote + 'Foot', cote + 'ToeBase', cote + 'Toe_End')
            v = pied.v[pied.v[:, 1] < self.cheville + 0.035]
            z0, z1 = v[:, 2].min() - ecart, v[:, 2].max() + bout
            anneaux, poids, plats = [], [], []
            th = np.linspace(0, 2 * np.pi, 24, endpoint=False)
            zs = np.linspace(z0, z1, 16)
            sections = []
            for z in zs:
                zc = np.clip(z, v[:, 2].min() + 0.012, v[:, 2].max() - 0.018)
                t = v[np.abs(v[:, 2] - zc) < 0.022]
                sections.append((t[:, 0].min(), t[:, 0].max(), t[:, 1].max()))
            s = np.array(sections)
            for k in range(3):
                s[1:-1, k] = (s[:-2, k] + 2 * s[1:-1, k] + s[2:, k]) / 4
            for i, (z, (x0, x1, h)) in enumerate(zip(zs, s)):
                bord = min(1.0, 0.35 + 3.0 * min(i, 15 - i) / 5)
                mx, rx, ry = (x0 + x1) / 2, ((x1 - x0) / 2 + ecart) * bord, (min(h, self.cheville + 0.02) + ecart) * (0.55 + 0.45 * bord)
                px = mx + rx * np.sign(np.cos(th)) * np.abs(np.cos(th)) ** 0.7
                py = np.maximum(ry / 2 + ry / 2 * np.sign(np.sin(th)) * np.abs(np.sin(th)) ** 0.8, 0.012)
                p = np.stack([px, py, np.full(len(th), z)], 1)
                anneaux.append(p)
                w = c.poids(p, pied)
                poids.append(w)
                q = p.copy()
                q[:, 1] = np.where(np.sin(th) > 0, 0.016 if i > 4 else talon, 0.0)
                q[:, 0] = mx + (px - mx) * 1.06
                plats.append(q)
            fin = lambda a, p_: [np.tile(a[0].mean(axis=0), (len(th), 1))] + a + [np.tile(a[-1].mean(axis=0), (len(th), 1))]
            self.mettre(matiere, nappe(fin(anneaux, 1), [poids[0]] + poids + [poids[-1]]), (np.array((s[:, :2].mean(), 0.04, 0)), np.array((0.0, 0, 1))))
            self.mettre(semelle, nappe(fin(plats, 1), [poids[0]] + poids + [poids[-1]]), (np.array((s[:, :2].mean(), 0.008, 0)), np.array((0.0, 0, 1))))

    def bottes(self, matiere, semelle, haut, revers=None, ecart=0.011):
        c = self.c
        for cote in ('Left', 'Right'):
            a, b = c.joint[cote + 'Leg'], c.joint[cote + 'Foot']
            m = c.parties(cote + 'Leg', cote + 'Foot').couper((0, haut, 0), (0, 1, 0)).couper((0, self.cheville - 0.02, 0), (0, -1, 0))
            m = coque(m, ecart, 4)
            self.mettre(matiere, m, (a, b - a))
            if revers:
                t = (a[1] - haut) / (a[1] - b[1])
                self.bague(revers, m, a, b, t - 0.01, t + 0.17, 0.006, evase=0.004, n=28)
        self.souliers(matiere, semelle)

    # ------------------------------------------------------------ accessoires
    def ceinture(self, matiere, surf, y, haut=0.05, ecart=0.008, boucle=None):
        a = np.linspace(-np.pi, np.pi, 73)
        anneaux, poids = [], []
        for dy, e in ((haut / 2, ecart - 0.004), (haut / 2 - 0.006, ecart + 0.003), (-haut / 2 + 0.006, ecart + 0.003), (-haut / 2, ecart - 0.004)):
            p, w = self.point(surf, a[:-1], np.full(72, y + dy), e)
            anneaux.append(p)
            poids.append(w)
        self.mettre(matiere, nappe(anneaux, poids))
        if boucle:
            p, w = self.point(surf, np.array([0.0]), [y], ecart + 0.008)
            for dx, dy, lx, ly in ((0, 0.028, 0.075, 0.011), (0, -0.028, 0.075, 0.011), (0.032, 0, 0.011, 0.06), (-0.032, 0, 0.011, 0.06), (0, 0, 0.008, 0.05)):
                self.mettre(boucle, pave(p[0] + (dx, dy, 0), (lx, ly, 0.012), w[0]), sens=False)

    def sacoche(self, matiere, fermoir, surf, angle, y, l=0.085, h=0.1, e=0.045):
        p, w = self.point(surf, np.array([angle]), [y], e * 0.55)
        dehors = np.array((np.sin(angle), 0, np.cos(angle)))
        travers = np.array((np.cos(angle), 0, -np.sin(angle)))
        self.mettre(matiere, pave(p[0], (l, h, e), w[0], 0.3, travers, HAUT), (p[0], HAUT), sens=False)
        self.mettre(matiere, pave(p[0] + HAUT * h * 0.3 + dehors * e * 0.35, (l * 1.08, h * 0.45, e * 0.5), w[0], 0.4, travers, HAUT), (p[0], HAUT), sens=False)
        self.mettre(fermoir, boule(p[0] + HAUT * h * 0.1 + dehors * e * 0.62, 0.008, w[0]), sens=False)

    def col(self, matiere, haut=0.055, ecart=0.012, ouvert=0.45, evase=0.012):
        """Col montant autour du cou."""
        cou = self.c.parties('Neck', 'Spine2', 'Head', 'LeftShoulder', 'RightShoulder')
        y0 = self.y['Neck'] - 0.005
        centre = self.c.joint['Neck']
        th = np.linspace(ouvert, 2 * np.pi - ouvert, 48)
        anneaux, poids = [], []
        for k in range(4):
            f = k / 3
            o = np.tile((centre[0], y0 + haut * 0.6, centre[2] + 0.012), (len(th), 1))
            d = np.stack([np.sin(th), np.zeros(len(th)), np.cos(th)], 1)
            r, _, _ = rayons(cou, o, d)
            r = np.where(np.isnan(r) | (r > 0.1), 0.065, r)
            p = o + d * (r + ecart + evase * f)[:, None]
            p[:, 1] = y0 + haut * f * (0.85 + 0.15 * (1 - np.cos(th)) / 2)
            anneaux.append(p)
            poids.append(self.c.poids(p, cou))
        self.mettre(matiere, nappe(anneaux, poids, ferme=False), (centre, HAUT))

    def jabot(self, matiere, surf, longueur=0.14, largeur=0.085, ecart=0.012, plis=5, ride=1.0):
        y0 = self.y['Neck'] - 0.01
        anneaux, poids = [], []
        for i, t in enumerate(np.linspace(0, 1, 9)):
            y = y0 - longueur * t
            demi = largeur / 2 * (0.45 + 0.75 * np.sin(np.pi * min(t * 0.85 + 0.12, 1)))
            x = np.linspace(-demi, demi, 25)
            p, w = self.point(surf, np.arctan2(x, 0.11), np.full(25, y), ecart)
            p[:, 2] += 0.012 * np.sin(np.pi * t) + ride * (0.008 * np.abs(np.sin(x / demi * np.pi * plis / 2)) + 0.004 * np.sin(t * 19))
            anneaux.append(p)
            poids.append(w)
        self.mettre(matiere, nappe(anneaux, poids, ferme=False))
        p, w = self.point(surf, np.array([0.0]), [y0 + 0.005], ecart + 0.012)
        self.mettre(matiere, boule(p[0], 0.019, w[0], 10, (1.3, 0.9, 0.7)), sens=False)


# ================================================================ les personnages
def tissu(nom, fabrique, **kw):
    return Matiere(nom, fabrique, **kw)


OR = unie('Or', (170, 135, 66), 0.35, 0.9)
LAITON = unie('Laiton', (128, 104, 64), 0.42, 0.85)
ARGENT = unie('Argent vieilli', (130, 128, 122), 0.38, 0.9)
SEMELLE = unie('Semelle', (26, 20, 16), 0.8)


def comte(h):
    brocart = tissu('Brocart noir', tissus.damas((27, 27, 31), (50, 49, 56), 3), rugosite=0.72, tuile=0.3)
    gilet = tissu('Gilet damasse', tissus.damas((22, 22, 25), (44, 42, 46), 9, 0.45), rugosite=0.65, tuile=0.16)
    satin = tissu('Satin noir', tissus.etoffe((17, 16, 19), 4, 0.015, 0.03, 9, 0.12), rugosite=0.52, tuile=0.3)
    toile = tissu('Toile noire', tissus.etoffe((24, 23, 25), 5), rugosite=0.85, tuile=0.12)
    cuir = tissu('Cuir noir', tissus.cuir((34, 27, 23), 6), rugosite=0.5, tuile=0.3)
    chemise = h.buste(0.006, 2)
    h.mettre(satin, h.emmanchures(chemise.couper((0, 0, h.cz), (0, 0, -1)), 0.58))
    h.mettre(toile, h.jambes(0.008, h.cheville + 0.02))
    veste = h.buste(0.014, 4, bras=False, cou=False, bas=h.taille - 0.07, carrure=0.62).couper((0, h.y['Neck'] - 0.035, 0), (0, 1, 0))
    veste = h.ouvrir(veste, h.y['Neck'] - 0.17, 0.05)
    h.mettre(gilet, veste)
    ys = np.linspace(h.y['Neck'] - 0.2, h.taille - 0.04, 6)
    h.boutons(ARGENT, veste, np.zeros(6), ys, 0.008)
    habit = h.buste(0.021, 5, poignet=0.95)
    habit = h.ouvrir(habit, h.y['Spine1'] - 0.02, 0.085, demi_bas=0.042)
    h.mettre(brocart, habit)
    h.jupe(brocart, h.taille, h.genou - 0.2, r1=0.33, ecart=0.04, ouverture=0.27, ouverture_bas=0.5, suivi=0.82, plis=9, ampli=0.008, galbe=1.15)
    for s in (1, -1):  # revers, pattes de poche, boutons
        h.ruban(satin, habit, [(s * 0.3, h.y['Spine1'] - 0.02), (s * 0.55, h.y['Spine2'] + 0.09), (s * 0.5, h.y['Neck'] - 0.02)], 0.062, 0.006)
        h.ruban(satin, habit, [(s * 0.55, h.taille - 0.005), (s * 1.25, h.taille - 0.015)], 0.035, 0.006)
        h.boutons(ARGENT, habit, [s * 0.4] * 3, [h.y['Spine1'] - 0.05, h.y['Spine1'] - 0.13, h.taille + 0.01], 0.012, 0.008)
        cote = 'Left' if s > 0 else 'Right'
        a, b = h.c.joint[cote + 'ForeArm'], h.c.joint[cote + 'Hand']
        h.bague(satin, habit, a, b, 0.72, 0.96, 0.008, evase=0.006)
    h.col(brocart, 0.075, 0.024, 0.7, 0.02)
    h.col(satin, 0.05, 0.006, 0.02, 0.0)  # la lavallière, nouée haut
    h.jabot(satin, veste, 0.13, 0.062, 0.016, 3, 0.45)
    h.bottes(cuir, SEMELLE, h.genou - 0.07, revers=cuir)


def corvin(h):
    bordeaux = tissu('Laine bordeaux', tissus.etoffe((76, 28, 33), 21, 0.07, 0.08), tuile=0.14)
    brun = tissu('Toile brune', tissus.etoffe((48, 41, 34), 22), tuile=0.14)
    cuirasse = tissu('Cuir fauve', tissus.cuir((82, 50, 33), 23), rugosite=0.48, tuile=0.45)
    sangle = tissu('Cuir sombre', tissus.cuir((50, 32, 24), 24), rugosite=0.55, tuile=0.3)
    botte = tissu('Cuir de botte', tissus.cuir((62, 43, 31), 25, 0.2), rugosite=0.62, tuile=0.35)
    tunique = h.buste(0.012, 3, poignet=0.96)
    h.mettre(bordeaux, tunique)
    h.jupe(bordeaux, h.taille, h.y['Hips'] - 0.28, ecart=0.028, ouverture=0.06, ouverture_bas=0.22, suivi=0.75, plis=13, ampli=0.006)
    h.mettre(brun, h.jambes(0.012, h.cheville + 0.02))
    plastron = h.buste(0.026, 7, bras=False, cou=False, bas=h.taille - 0.01).couper((0, h.y['Neck'] - 0.045, 0), (0, 1, 0))
    h.mettre(cuirasse, plastron)
    hauts = np.linspace(h.taille + 0.07, h.y['Neck'] - 0.17, 6)
    for y in hauts:
        h.ruban(sangle, plastron, [(-0.42, y), (0.42, y)], 0.024, 0.005)
        h.boutons(LAITON, plastron, [-0.13, 0.13], [y, y], 0.011, 0.009)
    h.ruban(sangle, plastron, [(0.0, h.taille + 0.03), (0.0, h.y['Neck'] - 0.06)], 0.012, 0.009)
    for s in (1, -1):
        h.ruban(sangle, plastron, [(s * 1.0, h.y['Neck'] - 0.055), (s * 0.5, h.y['Spine2'] + 0.06), (-s * 0.45, h.y['Spine1'] + 0.01)], 0.035, 0.011)
        h.boutons(LAITON, plastron, np.full(6, s * 0.72), hauts, 0.007)
    for cote, s in (('Left', 1), ('Right', -1)):  # brassards et mitaines
        a, b = h.c.joint[cote + 'ForeArm'], h.c.joint[cote + 'Hand']
        d = b - a
        avant = h.c.parties(cote + 'ForeArm', cote + 'Hand')
        avant = avant.couper(a + d * 0.32, -d).couper(a + d * 0.98, d)
        brassard = coque(avant, 0.022, 4)
        h.mettre(cuirasse, brassard, (a, d))
        for t in (0.42, 0.66, 0.9):
            h.bague(sangle, brassard, a, b, t - 0.035, t + 0.035, 0.004)
        main = h.c.parties(cote + 'Hand', cote + 'HandThumb1', cote + 'HandIndex1', cote + 'HandMiddle1', cote + 'HandRing1', cote + 'HandPinky1')
        main = coque(main.couper(a + d * 0.94, -d), 0.0035, 0)
        h.mettre(sangle, main, (a, d))
    # l'épaulière, à gauche : trois lames qui se recouvrent
    j = h.c.joint['LeftArm']
    coude = h.c.joint['LeftForeArm']
    zone = h.c.parties('LeftShoulder', 'LeftArm', 'Spine2')
    for k, (e, debut, fin) in enumerate(((0.052, -0.09, 0.06), (0.044, 0.02, 0.13), (0.036, 0.09, 0.2))):
        d = (coude - j) / np.linalg.norm(coude - j)
        lame = zone.couper(j + d * debut, -d).couper(j + d * fin, d)
        lame = lame.couper((j[0] - 0.075 + k * 0.03, 0, 0), (-1, 0, 0))
        h.mettre(cuirasse, coque(lame, e, 6, plancher=e * 0.9), (j, d))
    h.col(bordeaux, 0.04, 0.016, 0.25, 0.004)
    base = fondre(plastron, h.jambes(0.03, h.genou))
    h.ceinture(sangle, base, h.taille + 0.0, 0.06, 0.012, LAITON)
    h.ceinture(sangle, base, h.taille - 0.085, 0.032, 0.02)
    h.ruban(sangle, base, [(0.3, h.taille - 0.02), (0.34, h.taille - 0.22)], 0.04, 0.035)
    h.sacoche(sangle, LAITON, base, 0.85, h.taille - 0.11, 0.1, 0.11)
    h.sacoche(cuirasse, LAITON, base, -1.45, h.taille - 0.1, 0.08, 0.09)
    h.bottes(botte, SEMELLE, h.genou - 0.04, revers=botte, ecart=0.022)


def chasseur(h):
    lin_ = tissu('Lin ecru', tissus.etoffe((186, 176, 154), 31, 0.07, 0.07, 6), tuile=0.14)
    cuir_ = tissu('Cuir de gilet', tissus.cuir((70, 44, 30), 32, 0.18), rugosite=0.52, tuile=0.35)
    sangle = tissu('Cuir de ceinture', tissus.cuir((56, 37, 25), 33), rugosite=0.5, tuile=0.3)
    ecossais = tissu('Tartan', tissus.tartan(), rugosite=0.9, tuile=0.2)
    laine = tissu('Chaussette', tissus.etoffe((45, 48, 38), 34, 0.14, 0.05, 9, 1.6), tuile=0.1)
    botte = tissu('Cuir de botte', tissus.cuir((66, 45, 31), 35, 0.2), rugosite=0.65, tuile=0.35)
    chemise = h.ouvrir(h.buste(0.021, 4, poignet=0.95), h.y['Neck'] - 0.13, 0.045)
    h.mettre(lin_, chemise)
    h.col(lin_, 0.04, 0.012, 0.42, 0.01)
    for i in range(4):  # le laçage
        y = h.y['Neck'] - 0.125 + i * 0.026
        for s in (1, -1):
            h.ruban(sangle, chemise, [(-0.17 * s, y), (0.17 * s, y + 0.022)], 0.006, 0.008)
    for cote in ('Left', 'Right'):
        a, b = h.c.joint[cote + 'ForeArm'], h.c.joint[cote + 'Hand']
        h.bague(lin_, chemise, a, b, 0.84, 0.97, 0.008)
    gilet = h.buste(0.027, 6, bras=False, cou=False, bas=h.taille - 0.03).couper((0, h.y['Neck'] - 0.04, 0), (0, 1, 0))
    gilet = h.ouvrir(gilet, h.y['Neck'] - 0.26, 0.095, demi_bas=0.006)
    h.mettre(cuir_, gilet)
    for s in (1, -1):
        h.ruban(sangle, gilet, [(s * 0.08, h.taille), (s * 0.08, h.y['Neck'] - 0.27), (s * 0.55, h.y['Neck'] - 0.15), (s * 0.72, h.y['Neck'] - 0.05)], 0.016, 0.004)
        h.ruban(sangle, gilet, [(s * 0.45, h.y['Spine']), (s * 1.0, h.y['Spine'])], 0.016, 0.006)
    ys = np.linspace(h.y['Neck'] - 0.3, h.taille + 0.05, 4)
    h.boutons(LAITON, gilet, np.full(4, 0.16), ys, 0.009, 0.007)
    ourlet = h.genou + 0.035
    h.nu = (h.genou - 0.1, h.genou + 0.12)
    h.jupe(ecossais, h.taille, ourlet, r1=0.25, ecart=0.03, suivi=0.85, plis=26, ampli=0.007, galbe=0.9)
    base = fondre(gilet, h.jambes(0.05, h.genou + 0.1))
    h.ceinture(sangle, base, h.taille, 0.065, 0.012, LAITON)
    h.ruban(sangle, base, [(-1.7, h.taille - 0.035), (0.0, h.taille - 0.13), (1.7, h.taille - 0.035)], 0.026, 0.022)
    # le sporran
    p, w = h.point(base, np.array([0.0]), [h.taille - 0.2], 0.085)
    h.mettre(cuir_, pave(p[0], (0.15, 0.16, 0.055), w[0], 0.55), (p[0], HAUT), sens=False)
    h.mettre(sangle, pave(p[0] + (0, 0.055, 0.02), (0.16, 0.075, 0.035), w[0], 0.5), (p[0], HAUT), sens=False)
    for dx in (-0.038, 0, 0.038):
        h.mettre(LAITON, boule(p[0] + (dx, 0.028, 0.042), 0.007, w[0]), sens=False)
    h.sacoche(sangle, LAITON, base, 1.15, h.taille - 0.06, 0.07, 0.085, 0.035)
    h.sacoche(sangle, LAITON, base, -1.2, h.taille - 0.06, 0.07, 0.085, 0.035)
    for cote in ('Left', 'Right'):  # chaussettes à revers
        a, b = h.c.joint[cote + 'Leg'], h.c.joint[cote + 'Foot']
        bas_ = h.c.parties(cote + 'Leg').couper((0, h.genou - 0.07, 0), (0, 1, 0)).couper((0, h.genou - 0.24, 0), (0, -1, 0))
        bas_ = coque(bas_, 0.009, 2)
        h.mettre(laine, bas_, (a, b - a))
        h.bague(laine, bas_, a, b, 0.13, 0.27, 0.006, ondes=14, amplitude=0.0015)
        h.bague(sangle, bas_, a, b, 0.3, 0.335, 0.004)
    h.bottes(botte, SEMELLE, h.genou - 0.21, revers=botte, ecart=0.016)


def dame(h):
    soie = tissu('Robe', tissus.damas((196, 196, 196), (232, 232, 232), 41, 0.5), couleur=tuple(lin((94, 12, 22)) / lin((205, 205, 205))), rugosite=0.5, tuile=0.3)
    galon = tissu('Robe galon', tissus.broderie((132, 132, 132), (228, 228, 228), 42), couleur=tuple(lin((80, 10, 20)) / lin((170, 170, 170))), rugosite=0.55, tuile=0.09)
    blanc = tissu('Dentelle', tissus.dentelle((205, 188, 166)), rugosite=0.9, tuile=0.12)
    sombre = tissu('Dentelle sombre', tissus.dentelle((205, 205, 205)), couleur=tuple(lin((62, 10, 18)) / lin((205, 205, 205))), rugosite=0.8, tuile=0.12)
    soulier = unie('Soulier', (58, 16, 20), 0.35)
    y_col = h.y['Neck'] - 0.15
    # la peau du décolleté, que l'ancienne robe avait fait disparaître
    v, _, _, f = h.c.peau
    zone = (v[:, 1] > y_col - 0.08) & (v[:, 1] < h.y['Neck'] + 0.035) & (np.abs(v[:, 0] - h.cx) < 0.125)
    h.peaux.append(f[zone[f].all(axis=1)])
    corsage = h.buste(0.010, 5, bras=False, cou=False, bas=h.taille - 0.05, carrure=1.12)
    corsage = corsage.couper((0, h.y['Neck'] - 0.028, 0), (0, 1, 0))
    # décolleté carré : on ôte le haut du devant sur la largeur du cou
    devant = corsage.couper((0, 0, h.cz), (0, 0, -1))
    arriere = corsage.couper((0, 0, h.cz), (0, 0, 1)).couper((0, y_col + 0.06, 0), (0, 1, 0))
    demi = 0.095
    centre = devant.couper((h.cx + demi, 0, 0), (1, 0, 0)).couper((h.cx - demi, 0, 0), (-1, 0, 0)).couper((0, y_col, 0), (0, 1, 0))
    cotes = [devant.couper((h.cx + s * demi, 0, 0), (-s, 0, 0)) for s in (1, -1)]
    corsage = fondre(arriere, centre, *cotes).souder()
    h.mettre(soie, corsage)
    carre = h.c.parties('Spine2', 'LeftShoulder', 'RightShoulder', 'LeftArm', 'RightArm')
    carre = carre.couper((0, h.y['Neck'] - 0.03, 0), (0, 1, 0)).couper((0, h.y['Neck'] - 0.16, 0), (0, -1, 0))
    for s in (1, -1):
        h.mettre(soie, coque(carre.couper((h.cx + s * 0.11, 0, 0), (-s, 0, 0)).couper((h.cx + s * 0.2, 0, 0), (s, 0, 0)), 0.012, 1))
    for cote, s in (('Left', 1), ('Right', -1)):  # manches aux coudes, engageantes de dentelle
        a, coude, main = h.c.joint[cote + 'Arm'], h.c.joint[cote + 'ForeArm'], h.c.joint[cote + 'Hand']
        d = coude - a
        m = h.c.parties(cote + 'Shoulder', cote + 'Arm', cote + 'ForeArm')
        m = m.couper((h.cx + s * (abs(a[0] - h.cx) - 0.065), 0, 0), (-s, 0, 0))
        m = h.couper_membre(m, coude + (main - coude) * 0.04, main - coude, coude, main)
        manche = coque(m, 0.014, 3)
        h.mettre(soie, manche, (a, d))
        h.bague(sombre, manche, a, coude, 0.88, 1.0, 0.004, evase=0.018, ondes=11, amplitude=0.006)
        h.bague(blanc, manche, coude, main, 0.0, 0.2, 0.01, evase=0.022, ondes=13, amplitude=0.008)
    # la robe : ample jusqu'au sol, qui suit le bassin d'un bloc
    h.jupe(soie, h.taille, 0.015, r1=0.56, ecart=0.02, plis=22, ampli=0.016, galbe=0.62, n=176, rangs=26)
    h.jupe(galon, h.taille - 0.01, 0.02, r1=0.562, ecart=0.022, plis=22, ampli=0.016, galbe=0.62, secteur=(0.27, 0.40), n=10, rangs=26, surplus=0.008)
    h.jupe(galon, h.taille - 0.01, 0.02, r1=0.562, ecart=0.022, plis=22, ampli=0.016, galbe=0.62, secteur=(-0.40, -0.27), n=10, rangs=26, surplus=0.008)
    for y0, y1, r0_, r1_ in ((0.19, 0.155, 0.0, 0.0), (0.075, 0.02, 0.0, 0.0)):  # volants brodés au bas
        t0, t1 = (h.taille - y0) / (h.taille - 0.015), (h.taille - y1) / (h.taille - 0.015)
        anneaux, poids = [], []
        for t in (t0, t1):
            th = np.linspace(0, 2 * np.pi, 176, endpoint=False)
            base_r = 0.15
            r = base_r + (0.56 - base_r) * t ** 0.62 + 0.016 * t ** 0.6 * (np.sin(th * 22) + 0.25 * np.sin(th * 50.6 + 1)) + 0.008
            y = h.taille + (0.015 - h.taille) * t
            anneaux.append(np.stack([h.cx + r * np.sin(th), np.full(176, y), h.cz + r * np.cos(th)], 1))
            poids.append(h.c.rigide(anneaux[-1], 'Hips'))
        h.mettre(galon, nappe(anneaux, poids))
    base = fondre(corsage)
    h.ruban(galon, base, [(-1.2, h.taille + 0.035), (0.0, h.taille - 0.045), (1.2, h.taille + 0.035)], 0.028, 0.006)
    a = np.arcsin(min(demi / 0.14, 0.9))
    h.ruban(galon, base, [(-a, y_col + 0.085), (-a, y_col - 0.008), (a, y_col - 0.008), (a, y_col + 0.085)], 0.022, 0.005)
    h.ruban(galon, base, [(0.0, h.taille - 0.03), (0.0, y_col - 0.02)], 0.05, 0.003)
    for i, y in enumerate(np.linspace(h.taille + 0.01, y_col - 0.035, 6)):
        for s in (1, -1):
            h.ruban(sombre, base, [(-0.16 * s, y), (0.16 * s, y + 0.028)], 0.005, 0.008)
    h.boutons(sombre, base, [0.0], [y_col - 0.02], 0.016, 0.006)
    h.souliers(soulier, soulier, 0.006, 0.014, 0.004)
    nacre = unie('Nacre', (232, 222, 208), 0.22, 0.15)
    peau = Maille(h.c.peau[0], h.c.peau[2], h.c.peau[3])
    angles = np.linspace(-1.15, 1.15, 34)
    creux = h.y['Neck'] - 0.01 - 0.075 * np.cos(angles * np.pi / 2.3) ** 2
    h.boutons(nacre, peau, angles, creux, 0.0055, 0.004)
    # la couronne tressée
    cheveux = h.c.cheveux
    sommet = cheveux[:, 1].max()
    anneau = cheveux[np.abs(cheveux[:, 1] - (sommet - 0.045)) < 0.012]
    centre = (anneau.min(axis=0) + anneau.max(axis=0)) / 2
    rx, rz = (anneau.max(axis=0) - anneau.min(axis=0))[[0, 2]] / 2 * 0.86
    meche = unie('Tresse', (44, 27, 19), 0.55)
    w = h.c.rigide(np.zeros((1, 3)), 'Head')[0]
    for i, t in enumerate(np.linspace(0, 2 * np.pi, 58, endpoint=False)):
        dehors = np.array((np.sin(t), 0, np.cos(t)))
        p = np.array((centre[0] + rx * np.sin(t), sommet - 0.028 + 0.012 * np.cos(t), centre[2] + rz * np.cos(t)))
        cote = 1 if i % 2 else -1
        h.mettre(meche, boule(p + dehors * 0.004 * cote + HAUT * 0.006 * cote, 0.014, w, 8, (1.0, 0.8, 1.0)), sens=False)


def noble(h):
    vert = tissu('Habit', tissus.etoffe((198, 198, 198), 51, 0.07, 0.07), couleur=tuple(lin((38, 74, 48)) / lin((198, 198, 198))), tuile=0.16)
    galon = tissu('Galon or', tissus.broderie((34, 38, 32), (158, 130, 62), 52), rugosite=0.55, metal=0.25, tuile=0.075)
    ivoire = tissu('Gilet ivoire', tissus.damas((214, 204, 180), (196, 180, 140), 53, 0.45), rugosite=0.6, tuile=0.14)
    culotte = tissu('Drap creme', tissus.etoffe((206, 198, 180), 54, 0.05, 0.04), tuile=0.14)
    blanc = tissu('Soie blanche', tissus.etoffe((232, 228, 216), 55, 0.04, 0.05), rugosite=0.55, tuile=0.15)
    dentelle = tissu('Dentelle', tissus.dentelle((228, 222, 208)), rugosite=0.9, tuile=0.1)
    noir = tissu('Cuir verni', tissus.cuir((22, 19, 19), 56, 0.06), rugosite=0.25, tuile=0.3)
    chemise = h.buste(0.006, 2)
    h.mettre(blanc, h.emmanchures(chemise.couper((0, 0, h.cz), (0, 0, -1)), 0.58))
    h.mettre(culotte, h.jambes(0.009, h.cheville + 0.004))
    gilet = h.buste(0.014, 4, bras=False, cou=False, bas=h.taille - 0.1, carrure=0.62).couper((0, h.y['Neck'] - 0.03, 0), (0, 1, 0))
    gilet = h.ouvrir(gilet, h.y['Neck'] - 0.16, 0.045)
    h.mettre(ivoire, gilet)
    h.boutons(OR, gilet, np.zeros(7), np.linspace(h.y['Neck'] - 0.19, h.taille - 0.07, 8)[:7], 0.008)
    habit = h.ouvrir(h.buste(0.023, 5, poignet=0.93), h.taille + 0.02, 0.095, demi_bas=0.05)
    h.mettre(vert, habit)
    h.jupe(vert, h.taille, h.genou - 0.04, r1=0.27, ecart=0.04, ouverture=0.34, ouverture_bas=0.5, suivi=0.82, plis=7, ampli=0.009)
    for s in (1, -1):
        h.ruban(galon, habit, [(s * 0.36, h.taille), (s * 0.45, h.y['Spine1'] + 0.05), (s * 0.66, h.y['Spine2'] + 0.1), (s * 0.55, h.y['Neck'] - 0.015)], 0.042, 0.006)
        h.ruban(galon, habit, [(s * 0.6, h.taille - 0.005), (s * 1.3, h.taille - 0.015)], 0.04, 0.008)
        h.boutons(OR, habit, np.full(5, s * 0.55), np.linspace(h.y['Neck'] - 0.2, h.taille + 0.02, 6)[:5], 0.012, 0.009)
        cote = 'Left' if s > 0 else 'Right'
        a, b = h.c.joint[cote + 'ForeArm'], h.c.joint[cote + 'Hand']
        h.bague(vert, habit, a, b, 0.7, 0.93, 0.012, evase=0.006)
        h.bague(galon, habit, a, b, 0.8, 0.9, 0.022)
        h.bague(dentelle, chemise, a, b, 0.92, 1.05, 0.012, evase=0.012, ondes=12, amplitude=0.005)
    h.col(galon, 0.055, 0.026, 0.75, 0.01)
    h.col(blanc, 0.055, 0.008, 0.02, 0.0)
    h.jabot(blanc, gilet, 0.15, 0.09, 0.014, 6)
    h.souliers(noir, SEMELLE, 0.015, 0.026)


PERSOS = {
    # nom : (tailleur, matières gardées du modèle d'origine)
    'comte': (comte, ('Skin', 'Mouth', 'Skin details', 'Eyes', 'Hair')),
    'corvin': (corvin, ('Skin', 'Skin details', 'Eyes', 'Hair', 'Beard')),
    'chasseur': (chasseur, ('Skin', 'Skin details', 'Eyes', 'Eyebrows', 'Eyelashes', 'Hair', 'Beard', 'Cap', 'Cap underbrim')),
    'dame': (dame, ('Skin', 'Skin details', 'Eyes', 'Eyebrows', 'Hair', 'Petites pièces')),
    'noble': (noble, ('Skin', 'Skin details', 'Eyes', 'Eyebrows', 'Hair')),
}


# ================================================================ écriture
def liaison(g):
    """Passage du repère des sommets à celui du monde en pose de repos (une réduction et un décalage)."""
    j = g.j
    parent = {c: i for i, n in enumerate(j['nodes']) for c in n.get('children', [])}

    def locale(n):
        if 'matrix' in n:
            return np.array(n['matrix']).reshape(4, 4).T
        x, y, z, w = n.get('rotation', (0, 0, 0, 1))
        m = np.eye(4)
        m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                              [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                              [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * n.get('scale', (1, 1, 1))
        m[:3, 3] = n.get('translation', (0, 0, 0))
        return m

    def monde(i):
        return locale(j['nodes'][i]) if i not in parent else monde(parent[i]) @ locale(j['nodes'][i])

    peau = j['skins'][0]
    return monde(peau['joints'][0]) @ g.lire(peau['inverseBindMatrices'])[0].reshape(4, 4).T


def decouvrir_le_moins(g, j, cible, tris, Q, habit, portee=0.07):
    """Ne laisse de la peau que ce qui peut se voir : la tête, le cou, les avant-bras, les mains et, pour le
    chasseur, les genoux. Le reste est sous les habits et les traversait quand le personnage bouge."""
    cou, coude = habit.y['Neck'], abs(habit.epaule[0] - habit.cx) + 0.07
    a, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    centres = tris.mean(axis=1)

    def couvert(o, d):
        pres = np.flatnonzero((np.abs(centres - o) < portee + 0.08).all(axis=1))
        o = o - d * 0.006
        h = np.cross(d, e2[pres])
        det = (e1[pres] * h).sum(axis=1)
        ok = np.abs(det) > 1e-12
        inv = 1.0 / np.where(ok, det, 1)
        s = o - a[pres]
        u = (s * h).sum(axis=1) * inv
        q = np.cross(s, e1[pres])
        w = (q @ d) * inv
        t = (e2[pres] * q).sum(axis=1) * inv
        return (ok & (u >= -0.02) & (w >= -0.02) & (u + w <= 1.02) & (t > 0) & (t < portee)).any()

    for p in j['meshes'][cible['mesh']]['primitives']:
        if j['materials'][p['material']]['name'] not in ('Skin', 'Peau') or 'indices' not in p:
            continue
        v = g.lire(p['attributes']['POSITION']) * Q[0, 0] + Q[:3, 3]
        f = g.lire(p['indices']).reshape(-1, 3).astype(np.uint32)
        nrm = Maille(v, v[:, :1], f).souder_normales()
        milieux, nm = v[f].mean(axis=1), nrm[f].mean(axis=1)
        nm /= np.maximum(np.linalg.norm(nm, axis=1, keepdims=True), 1e-12)
        x, y = np.abs(milieux[:, 0] - habit.cx), milieux[:, 1]
        visible = (y > cou - 0.04) | ((x > coude) & (y > habit.y['Hips'] - 0.25))
        if j['materials'][p['material']]['name'] == 'Peau':  # la peau détaillée a des épaules qui perceraient
            visible &= ~((x > 0.085) & (x <= coude) & (y < cou + 0.02))
        decollete = np.zeros(len(f), bool)
        for patch in habit.peaux:  # la peau du décolleté, là où la robe ne la couvre pas
            coins = habit.c.peau[0][patch.ravel()]
            decollete |= ((milieux > coins.min(axis=0) - 0.008) & (milieux < coins.max(axis=0) + 0.008)).all(axis=1)
        visible |= decollete
        if habit.nu:
            visible |= (y > habit.nu[0]) & (y < habit.nu[1])
        garde_ = []
        for k in np.flatnonzero(visible):
            tri = f[k]
            # sous une manche ou des gants : le milieu et deux coins couverts
            if y[k] < cou - 0.01 and (x[k] > coude or decollete[k]) and couvert(milieux[k], nm[k]) \
                    and sum(couvert(v[i], nrm[i]) for i in tri) >= 2:
                continue
            garde_.append(tri)
        p['indices'] = g.ajouter(np.array(garde_, np.uint32).reshape(-1), 5125, 'SCALAR', 34963)


def blanchir(g, prims):
    """Des couleurs de sommets blanches partout où il n'y en a pas : sans elles, Unreal garde à la réimportation
    celles de l'ancien modèle, qui teintent les habits."""
    for p in prims:
        if 'COLOR_0' in p['attributes']:
            continue
        n = g.j['accessors'][p['attributes']['POSITION']]['count']
        i = g.ajouter(np.ones((n, 3), np.float32), 5126, 'VEC3')
        p['attributes']['COLOR_0'] = i


# ce que la tête détaillée remplace dans le modèle du jeu (la barbe, elle, reste)
REMPLACEES = ('Skin', 'Mouth', 'Skin details', 'Eyes', 'Eyebrows', 'Eyelashes', 'Hair')
# la teinte des cheveux vus sur l'image, quand celle du personnage s'en écarte
CHEVEUX = {'comte': (20, 17, 18), 'dame': (50, 32, 22)}
BARBES = {'corvin': (158, 154, 148), 'chasseur': (126, 62, 30)}


def meches(im):
    """Des mèches dans une texture de cheveux unie (les cheveux y sont verticaux)."""
    h, l = im.shape[:2]
    alea = np.random.default_rng(7)
    fils = lambda pas: np.interp(np.arange(l), np.arange(0, l + pas, pas), alea.random(len(range(0, l + pas, pas))))
    onde = (6 * np.sin(np.arange(h) / 55.0)).astype(int)
    colonnes = (np.arange(l)[None, :] + onde[:, None]) % l
    force = (0.45 * fils(2) + 0.35 * fils(5) + 0.2 * fils(19))[colonnes]
    lum = im[..., :3] @ [0.3, 0.59, 0.11]
    rgb = im[..., :3] * (0.25 + 2.6 * force[..., None] ** 2.2) * (lum > -1)[..., None]
    pointes = np.clip((np.arange(h) / h - 0.55) / 0.45, 0, 1)[:, None]
    alpha = im[..., 3] * np.where(force < 0.34 * pointes + 0.02, 0, 1)
    return np.dstack([np.clip(rgb, 0, 1), alpha])


def fente_des_levres(v, peau, repere, x0):
    """La hauteur, à la distance x0 du milieu, où un regard droit s'enfonce le plus entre les deux lèvres."""
    ys = np.linspace(repere - 0.009, repere + 0.003, 121)
    fond = np.full(len(ys), -1e9)
    q = v[:, 0] - x0
    coupes = peau[(q[peau] > 0).any(axis=1) & (q[peau] <= 0).any(axis=1)]
    coupes = coupes[(np.abs(v[coupes, 1] - repere) < 0.03).any(axis=1)]
    for t in coupes:
        bouts = [v[t[a]] + (v[t[b]] - v[t[a]]) * (q[t[a]] / (q[t[a]] - q[t[b]]))
                 for a, b in ((0, 1), (1, 2), (2, 0)) if (q[t[a]] > 0) != (q[t[b]] > 0)]
        (y0, z0), (y1, z1) = bouts[0][1:], bouts[1][1:]
        entre = (ys - y0) * (ys - y1) <= 0
        if y1 != y0:
            fond[entre] = np.maximum(fond[entre], z0 + (z1 - z0) * (ys[entre] - y0) / (y1 - y0))
    return float(np.median(ys[fond < fond.min() + 0.001]))


def bouche_mobile(v, w, peau, bouche, machoire):
    """Rattache la lèvre du bas et le plancher de la bouche à la mâchoire : le corps détaillé les confie au crâne,
    la bouche ne pouvait pas s'ouvrir. Rend la hauteur de la fente des lèvres."""
    ib = np.unique(bouche[:, 0])
    milieu = ib[np.abs(v[ib, 0]) < 0.004]
    repere = v[milieu, 1].max() + 0.002
    abscisses = (0.001, 0.007, 0.013, 0.019)
    hauteurs = [(fente_des_levres(v, peau, repere, x0) + fente_des_levres(v, peau, repere, -x0)) / 2 for x0 in abscisses]
    fente = hauteurs[0]
    seuil = np.interp(np.abs(v[:, 0]), abscisses, hauteurs)  # la fente, qui s'arque d'une commissure à l'autre
    # les sommets confondus (coutures de texture) ne font qu'un
    _, un = np.unique(np.round(v, 5), axis=0, return_inverse=True)
    un = un.reshape(-1)
    aretes = np.concatenate([peau[:, [0, 1]], peau[:, [1, 2]], peau[:, [2, 0]]])
    a, b = un[aretes[:, 0]], un[aretes[:, 1]]

    def gagner(large, haut):
        """Les sommets reliés au menton sans passer au-dessus de `haut` ni par les commissures."""
        permis = np.zeros(un.max() + 1, bool)
        permis[un[(np.abs(v[:, 0]) < large) & (v[:, 1] < haut) & (v[:, 1] > fente - 0.035) & (v[:, 2] > v[milieu, 2].max() - 0.045)]] = True
        vus = np.zeros_like(permis)
        vus[un[(w[:, machoire] > 0.6) & (v[:, 1] < fente - 0.018)]] = True
        vus &= permis
        while True:
            neuf = np.zeros_like(vus)
            neuf[b[vus[a]]] = True
            neuf[a[vus[b]]] = True
            neuf &= permis & ~vus
            if not neuf.any():
                return vus[un]
            vus |= neuf

    x = np.abs(v[:, 0])
    voulu = np.zeros(len(v))
    centre = gagner(0.022, seuil)
    voulu[centre] = np.interp(x[centre], (0.012, 0.022), (1.0, 0.5))
    coins = gagner(0.033, seuil - 0.003) & ~centre
    voulu[coins] = np.interp(x[coins], (0.018, 0.033), (0.6, 0.0))
    dedans = ib[v[ib, 1] < seuil[ib] - 0.0008]
    voulu[dedans] = np.maximum(voulu[dedans], np.interp(x[dedans], (0.012, 0.03), (1.0, 0.3)) * doux(v[milieu, 2].max() - 0.08, v[milieu, 2].max() - 0.03, v[dedans, 2]))
    change = voulu > w[:, machoire]
    autres = w[change].copy()
    autres[:, machoire] = 0
    autres *= ((1 - voulu[change]) / np.maximum(autres.sum(axis=1), 1e-9))[:, None]
    autres[:, machoire] = voulu[change]
    w[change] = autres
    # les lèvres ne se touchaient pas tout à fait : on voyait les dents par la fente, bouche fermée
    devant = v[:, 2] > v[milieu, 2].max() - 0.02
    ecarts = []
    for x0, h in zip(abscisses, hauteurs):
        tranche = devant & (np.abs(x - x0) < 0.003) & (np.abs(v[:, 1] - h) < 0.004)
        dessus, dessous = tranche & ~centre & (v[:, 1] > h), tranche & centre
        ecarts.append(float(np.clip(v[dessus, 1].min() - v[dessous, 1].max() + 0.0004, 0.0, 0.004)) if dessus.any() and dessous.any() else 0.0)
    monte = np.interp(x, abscisses, ecarts) * np.interp(x, (0.019, 0.024), (1.0, 0.0))
    v[centre, 1] += (monte * doux(seuil - 0.008, seuil - 0.001, v[:, 1]))[centre]
    return fente


def barbe_mobile(g, p, Q, fente, machoire, n_os):
    """Le bas de la barbe suit la mâchoire, pour que la bouche s'ouvre aussi à travers elle."""
    a = p['attributes']
    pos = g.lire(a['POSITION']) * Q[0, 0] + Q[:3, 3]
    ji, wi = g.lire(a['JOINTS_0']).astype(int), g.lire(a['WEIGHTS_0']).astype(float)
    if wi.max() > 1.5:
        wi = wi / 255 if wi.max() <= 255 else wi / 65535
    w = np.zeros((len(pos), n_os))
    np.add.at(w, (np.arange(len(pos))[:, None], ji), wi)
    w /= np.maximum(w.sum(axis=1, keepdims=True), 1e-9)
    t = 0.92 * (1 - doux(fente - 0.007, fente + 0.002, pos[:, 1])) * np.interp(np.abs(pos[:, 0]), (0.03, 0.065), (1.0, 0.15))
    w *= (1 - t)[:, None]
    w[:, machoire] += t
    quatre = np.argsort(-w, axis=1)[:, :4]
    wq = np.take_along_axis(w, quatre, axis=1)
    wq /= wq.sum(axis=1, keepdims=True)
    a['JOINTS_0'] = g.ajouter(np.where(wq > 0, quatre, 0).astype(np.uint8), 5121, 'VEC4')
    a['WEIGHTS_0'] = g.ajouter(wq.astype(np.float32), 5126, 'VEC4')


def interieur_bouche(v, faces, fente, jaw):
    """Les triangles de peau qui tapissent le dedans de la bouche : près de la fente, derrière les lèvres,
    et soit tournés vers le creux, soit étirés quand la mâchoire descend."""
    t = v[faces]
    c = t.mean(axis=1)
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    pres = (np.abs(v[:, 0]) < 0.004) & (v[:, 1] > fente) & (v[:, 1] < fente + 0.008)
    z = v[pres, 2].max()
    creux = np.array((0.0, fente + 0.003, z - 0.028))
    vers = creux - c
    cos = (n * vers).sum(axis=1) / np.maximum(np.linalg.norm(n, axis=1) * np.linalg.norm(vers, axis=1), 1e-12)
    etire = np.ptp(jaw[faces], axis=1) > 0.2
    levres = z - 0.0045 - 0.015 * (np.abs(c[:, 0]) / 0.025) ** 2  # la peau des lèvres reste dehors
    return ((np.abs(c[:, 0]) < 0.027) & (c[:, 1] > fente - 0.008) & (c[:, 1] < fente + 0.015)
            & (c[:, 2] < levres) & (c[:, 2] > z - 0.055) & ((cos > 0.25) | etire))


def dents(v, fente, crocs):
    """Deux rangées de dents derrière les lèvres (et les crocs du Comte) : (sommets, triangles, sur la mâchoire)."""
    def devant(x, y0, y1):
        sel = (np.abs(v[:, 0] - x) < 0.004) & (v[:, 1] > y0) & (v[:, 1] < y1)
        return v[sel, 2].max()

    z = devant(0.0, fente, fente + 0.008)
    pts, faces, bas = [], [], []

    def ruban(y0, y1, recul, sur_machoire, n=13, demi=0.021):
        d = len(pts)
        for k in range(n):
            t = k / (n - 1) * 2 - 1
            x, zz = t * demi, z - recul - 0.014 * t * t
            creux = 0.0007 * (k % 2)  # un léger feston sépare les dents
            pts.extend([(x, y0 + (creux if not sur_machoire else 0), zz), (x, y1 - (creux if sur_machoire else 0), zz)])
            bas.extend([sur_machoire, sur_machoire])
        for k in range(n - 1):
            a = d + 2 * k
            faces.extend([(a, a + 2, a + 3), (a, a + 3, a + 1)])

    ruban(fente - 0.0048, fente + 0.004, 0.0108, False, demi=0.019)
    ruban(fente - 0.011, fente - 0.0022, 0.0128, True, demi=0.017)
    if crocs:
        for cote in (-1, 1):
            cx, cz, d, n = cote * 0.0112, z - 0.0108, len(pts), 8
            for k in range(n):
                ang = 2 * np.pi * k / n
                pts.append((cx + 0.0024 * np.cos(ang), fente + 0.0015, cz + 0.0022 * np.sin(ang)))
            pts.append((cx - cote * 0.0004, fente - 0.0103, cz + 0.0014))
            bas.extend([False] * (n + 1))
            faces.extend([(d + k, d + (k + 1) % n, d + n) for k in range(n)])
    return np.array(pts, np.float64), np.array(faces, int), np.array(bas, bool)


def greffer_tete(g, j, cible, dossiers, habit, nom, recaler, texture, rang):
    """La peau, les yeux, les cils, la bouche et les cheveux viennent du corps détaillé, à la forme du visage."""
    nus, tetes = dossiers
    h = Glb(f'{nus}/{nom}_nu.glb')
    prims = {h.j['materials'][p['material']]['name']: p for m in h.j['meshes'] for p in m['primitives']}
    mats = {m['name']: m for m in h.j['materials']}
    os_ = [h.j['nodes'][i]['name'] for i in h.j['skins'][0]['joints']]
    colonne = np.array([habit.c.os.index(n) for n in os_])
    a = prims['Skin']['attributes']
    v0, uv = h.lire(a['POSITION']), h.lire(a['TEXCOORD_0'])
    ji, wi = h.lire(a['JOINTS_0']).astype(int), h.lire(a['WEIGHTS_0']).astype(float)
    w = np.zeros((len(v0), len(habit.c.os)))
    np.add.at(w, (np.arange(len(v0))[:, None], colonne[ji]), wi)
    forme = dict(np.load(f'{tetes}/{nom}.npz'))
    v = deformer(v0, forme)
    iy = np.unique(h.lire(prims['Eyes']['indices'])[:, 0].astype(int))
    v[iy] = deformer_yeux(v0[iy], forme)
    machoire, crane = habit.c.os.index('Jaw'), habit.c.os.index('Head')
    fente = bouche_mobile(v, w, h.lire(prims['Skin']['indices']).reshape(-1, 3).astype(int),
                          h.lire(prims['Mouth']['indices']).reshape(-1, 3).astype(int), machoire)

    def image(chemin):
        b = io.BytesIO()
        Image.open(chemin).convert('RGB').save(b, 'JPEG', quality=93)
        return b.getvalue()

    def image_nue(materiau):
        t = h.j['textures'][materiau['pbrMetallicRoughness']['baseColorTexture']['index']]
        s = t['source'] if 'source' in t else t['extensions']['EXT_texture_webp']['source']
        vue = h.j['bufferViews'][h.j['images'][s]['bufferView']]
        debut = vue.get('byteOffset', 0)
        im = Image.open(io.BytesIO(bytes(h.bin[debut:debut + vue['byteLength']]))).convert('RGBA')
        b = io.BytesIO()
        im.save(b, 'PNG', optimize=True)
        return b.getvalue()

    def matiere(nom_, tex, rugosite, facteur=(1, 1, 1, 1), relief=None, **autre):
        pbr = {'baseColorFactor': [float(x) for x in facteur], 'metallicFactor': 0.0, 'roughnessFactor': rugosite}
        if tex:
            pbr['baseColorTexture'] = texture(tex, f'{nom}_{nom_}', 'image/jpeg' if tex[:2] == b'\xff\xd8' else 'image/png')
        m = {'name': nom_, 'pbrMetallicRoughness': pbr, **autre}
        if relief:
            m['normalTexture'] = texture(relief, f'{nom}_{nom_}_relief', 'image/jpeg')
        j['materials'].append(m)
        return len(j['materials']) - 1

    def poser(origine, matiere_, sous=None, faces=None):
        f = h.lire(prims[origine]['indices']).reshape(-1, 3).astype(int) if faces is None else faces
        if sous is not None:  # sous la casquette, seuls les cheveux des côtés et de la nuque dépassent
            f = f[(v[f, 1] < sous).all(axis=1)]
        utiles, f = np.unique(f, return_inverse=True)
        f = f.reshape(-1, 3)
        p, poids = v[utiles], w[utiles]
        normales = Maille(p, poids, f).souder_normales()
        quatre = np.argsort(-poids, axis=1)[:, :4]
        wq = np.take_along_axis(poids, quatre, axis=1)
        wq = wq / np.maximum(wq.sum(axis=1, keepdims=True), 1e-9)
        attributs = {'POSITION': g.ajouter(recaler(p, poids), 5126, 'VEC3', bornes=True),
                     'NORMAL': g.ajouter(normales.astype(np.float32), 5126, 'VEC3'),
                     'TEXCOORD_0': g.ajouter(uv[utiles].astype(np.float32), 5126, 'VEC2'),
                     'JOINTS_0': g.ajouter(np.where(wq > 0, rang[quatre], 0).astype(np.uint8), 5121, 'VEC4'),
                     'WEIGHTS_0': g.ajouter(wq.astype(np.float32), 5126, 'VEC4')}
        indices = g.ajouter(f.reshape(-1).astype(np.uint32), 5125, 'SCALAR', 34963)
        j['meshes'][cible['mesh']]['primitives'].append({'attributes': attributs, 'indices': indices, 'material': matiere_})

    peau = h.lire(prims['Skin']['indices']).reshape(-1, 3).astype(int)
    dedans = interieur_bouche(v, peau, fente, w[:, machoire])  # le palais prenait la peau peinte des lèvres, étirée
    poser('Skin', matiere('Peau', image(f'{tetes}/{nom}_peau.webp'), 0.55, relief=image(f'{tetes}/{nom}_relief.webp')), faces=peau[~dedans])
    poser('Eyes', matiere('Iris', image(f'{tetes}/{nom}_yeux.webp'), 0.18))
    fond = matiere('Bouche', None, 0.6, (0.06, 0.012, 0.014, 1), doubleSided=True)
    poser('Mouth', fond)
    poser('Skin', fond, faces=peau[dedans])
    poser('Eyelashes', matiere('Cils', image_nue(mats['Eyelashes']), 0.7, alphaMode='BLEND', doubleSided=True))
    teinte = mats['Hair']['pbrMetallicRoughness'].get('baseColorFactor', (1, 1, 1, 1))
    cheveux = image_nue(mats['Hair'])
    if nom in CHEVEUX:  # la texture est ramenée à la teinte voulue
        im = np.asarray(Image.open(io.BytesIO(cheveux)), np.float64) / 255
        if nom == 'comte':  # noirs et unis, ses cheveux avaient l'air d'une capuche : des mèches
            im = meches(im)
        lum = im[..., :3] @ [0.3, 0.59, 0.11]
        lum = lum / max(np.average(lum, weights=im[..., 3] + 1e-6), 1e-3)
        im = np.dstack([np.clip(np.array(CHEVEUX[nom]) / 255 * lum[..., None] ** 1.3, 0, 1), im[..., 3]])
        cheveux, teinte = image_png(im), (1, 1, 1, 1)
    bord = v[iy, 1].mean() + 0.028 if nom == 'chasseur' else None
    poser('Hair', matiere('Cheveux', cheveux, 0.62, teinte, alphaMode='MASK', alphaCutoff=0.25, doubleSided=True), bord)

    p, f, bas = dents(v, fente, nom == 'comte')
    poids = np.zeros((len(p), len(habit.c.os)))
    poids[~bas, crane] = 1
    poids[bas, machoire] = 1
    quatre = np.argsort(-poids, axis=1)[:, :4]
    wq = np.take_along_axis(poids, quatre, axis=1)
    attributs = {'POSITION': g.ajouter(recaler(p, poids), 5126, 'VEC3', bornes=True),
                 'NORMAL': g.ajouter(Maille(p, poids, f).souder_normales().astype(np.float32), 5126, 'VEC3'),
                 'TEXCOORD_0': g.ajouter(np.zeros((len(p), 2), np.float32), 5126, 'VEC2'),
                 'JOINTS_0': g.ajouter(np.where(wq > 0, rang[quatre], 0).astype(np.uint8), 5121, 'VEC4'),
                 'WEIGHTS_0': g.ajouter(wq.astype(np.float32), 5126, 'VEC4')}
    j['meshes'][cible['mesh']]['primitives'].append({'attributes': attributs, 'indices': g.ajouter(f.reshape(-1).astype(np.uint32), 5125, 'SCALAR', 34963),
                                                    'material': matiere('Dents', None, 0.32, (0.55, 0.48, 0.38, 1), doubleSided=True)})
    return fente


def exporter(habit, origine, sortie, garde, nom, tete=None):
    g = Glb(origine)
    j = g.j
    ordre = [j['nodes'][i]['name'] for i in j['skins'][0]['joints']]
    rang = np.array([ordre.index(n) for n in habit.c.os])
    noeuds = [n for n in j['nodes'] if 'mesh' in n and 'skin' in n]
    for n in noeuds:
        prim = j['meshes'][n['mesh']]['primitives']
        remplacees = REMPLACEES
        prim[:] = [p for p in prim if j['materials'][p['material']]['name'] in garde
                   and not (tete and j['materials'][p['material']]['name'] in remplacees)]
    cible = max(noeuds, key=lambda n: len(j['meshes'][n['mesh']]['primitives']))
    if nom == 'dame':  # de l'ancienne tenue, seuls le collier et les boucles d'oreilles restent
        Q0 = liaison(g)
        for p in j['meshes'][cible['mesh']]['primitives']:
            if j['materials'][p['material']]['name'] == 'Petites pièces':
                y = g.lire(p['attributes']['POSITION'])[:, 1] * Q0[1, 1] + Q0[1, 3]
                tri = g.lire(p['indices']).reshape(-1, 3).astype(np.uint32)
                tri = tri[(y[tri] > habit.y['Neck'] - 0.14).all(axis=1)]
                p['indices'] = g.ajouter(tri.reshape(-1), 5125, 'SCALAR', 34963)
    j.setdefault('textures', [])
    j.setdefault('images', [])
    j.setdefault('samplers', [])
    j['samplers'].append({'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497})
    echantillon = len(j['samplers']) - 1

    def texture(octets, nom_, genre='image/png'):
        j['images'].append({'mimeType': genre, 'bufferView': g.ajouter_vue(octets), 'name': nom_})
        j['textures'].append({'source': len(j['images']) - 1, 'sampler': echantillon})
        return {'index': len(j['textures']) - 1}

    # les modèles optimisés rangent leurs sommets dans un repère réduit : on y ramène les costumes
    Q = liaison(g)
    # le squelette du jeu est chaussé, donc un peu plus haut que le corps nu : chaque sommet suit ses os
    ibm = g.lire(j['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
    repos = {n: np.linalg.inv(m @ np.linalg.inv(Q))[:3, 3] for n, m in zip(ordre, ibm)}
    ecart = np.array([repos[n] - habit.c.joint[n] for n in habit.c.os])

    def recaler(v, w):
        d = (w / np.maximum(w.sum(axis=1, keepdims=True), 1e-9)) @ ecart
        d[:, 1] *= np.clip(v[:, 1] / habit.cheville, 0, 1)  # les semelles restent au sol
        return ((v + d - Q[:3, 3]) / Q[0, 0]).astype(np.float32)
    triangles = 0
    etoffes = []
    for nom_m, (mat, lots) in habit.pieces.items():
        pbr = {'baseColorFactor': [float(min(v, 1)) for v in mat.couleur] + [1.0], 'metallicFactor': mat.metal, 'roughnessFactor': mat.rugosite}
        m = {'name': nom_m, 'doubleSided': True, 'pbrMetallicRoughness': pbr}
        if mat.texture:
            pbr['baseColorTexture'] = texture(mat.texture, f'{nom}_{nom_m}')
            m['normalTexture'] = texture(mat.relief, f'{nom}_{nom_m}_n')
        j['materials'].append(m)
        pos, nor, uvs, poids = [], [], [], []
        for maille, p0, d in lots:
            nrm = maille.normales()
            tri = maille.f
            v = maille.v[tri]  # (triangles, 3, xyz)
            u_ = np.cross(d, (0.0, 0.0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0))
            u_ /= np.linalg.norm(u_)
            w_ = np.cross(d, u_)
            rel = v - p0
            # angle mesuré depuis le dos : le raccord de la texture se trouve derrière
            th = np.arctan2(rel @ w_, rel @ u_)
            etale = th.max(axis=1) - th.min(axis=1) > np.pi
            th[etale] = np.where(th[etale] < 0, th[etale] + 2 * np.pi, th[etale])
            radial = rel - (rel @ d)[..., None] * d
            r_ref = max(float(np.median(np.linalg.norm(radial, axis=2))), 0.03)
            tours = max(1, round(2 * np.pi * r_ref / mat.tuile))
            uv = np.stack([th / (2 * np.pi) * tours, -(rel @ d) / mat.tuile], 2)
            pos.append(v.reshape(-1, 3))
            nor.append(nrm[tri].reshape(-1, 3))
            uvs.append(uv.reshape(-1, 2))
            poids.append(maille.w[tri].reshape(-1, maille.w.shape[1]))
            triangles += len(tri)
        w = np.concatenate(poids)
        pos = recaler(np.concatenate(pos), w)
        etoffes.append(pos * Q[0, 0] + Q[:3, 3])
        quatre = np.argsort(-w, axis=1)[:, :4]
        wq = np.take_along_axis(w, quatre, axis=1)
        wq = wq / wq.sum(axis=1, keepdims=True)
        ji = np.where(wq > 0, rang[quatre], 0).astype(np.uint8)
        nor = np.concatenate(nor).astype(np.float32)
        uvs = np.concatenate(uvs).astype(np.float32)
        # les sommets identiques ne sont écrits qu'une fois
        cle = np.round(np.concatenate([pos, nor, uvs, ji, wq], axis=1), 4)
        _, un, rang_s = np.unique(cle, axis=0, return_index=True, return_inverse=True)
        attributs = {'POSITION': g.ajouter(pos[un], 5126, 'VEC3', bornes=True),
                     'NORMAL': g.ajouter(nor[un], 5126, 'VEC3'),
                     'TEXCOORD_0': g.ajouter(uvs[un], 5126, 'VEC2'),
                     'JOINTS_0': g.ajouter(ji[un], 5121, 'VEC4'),
                     'WEIGHTS_0': g.ajouter(wq[un].astype(np.float32), 5126, 'VEC4')}
        indices = g.ajouter(rang_s.ravel().astype(np.uint32), 5125, 'SCALAR', 34963)
        j['meshes'][cible['mesh']]['primitives'].append({'attributes': attributs, 'indices': indices, 'material': len(j['materials']) - 1})
    if tete:
        fente = greffer_tete(g, j, cible, tete, habit, nom, recaler, texture, rang)
        fente += ecart[habit.c.os.index('Head'), 1]  # à la hauteur du modèle chaussé
        for p in j['meshes'][cible['mesh']]['primitives']:
            if j['materials'][p['material']]['name'] == 'Beard':
                barbe_mobile(g, p, Q, fente, ordre.index('Jaw'), len(ordre))
    decouvrir_le_moins(g, j, cible, np.concatenate(etoffes).reshape(-1, 3, 3), Q, habit)
    for f in [] if tete else habit.peaux:
        v, uv, w, _ = habit.c.peau
        coins = f.ravel()
        normales = Maille(v, w, habit.c.peau[3]).normales()
        quatre = np.argsort(-w[coins], axis=1)[:, :4]
        wq = np.take_along_axis(w[coins], quatre, axis=1)
        attributs = {'POSITION': g.ajouter(recaler(v[coins], w[coins]), 5126, 'VEC3', bornes=True),
                     'NORMAL': g.ajouter(normales[coins].astype(np.float32), 5126, 'VEC3'),
                     'TEXCOORD_0': g.ajouter(uv[coins].astype(np.float32), 5126, 'VEC2'),
                     'JOINTS_0': g.ajouter(np.where(wq > 0, rang[quatre], 0).astype(np.uint8), 5121, 'VEC4'),
                     'WEIGHTS_0': g.ajouter((wq / wq.sum(axis=1, keepdims=True)).astype(np.float32), 5126, 'VEC4')}
        peau = next(i for i, m in enumerate(j['materials']) if m['name'] == 'Skin')
        indices = g.ajouter(np.arange(len(coins), dtype=np.uint32), 5125, 'SCALAR', 34963)
        j['meshes'][cible['mesh']]['primitives'].append({'attributes': attributs, 'indices': indices, 'material': peau})
    for m in j['materials']:
        if nom == 'chasseur' and m['name'] in ('Cap', 'Cap underbrim'):
            m.setdefault('pbrMetallicRoughness', {}).pop('baseColorTexture', None)
            m['pbrMetallicRoughness']['baseColorFactor'] = [float(v) for v in lin((62, 60, 46))] + [1.0]
            m['pbrMetallicRoughness']['roughnessFactor'] = 0.85
        if m['name'] == 'Beard' and nom in BARBES:
            m['name'] = 'Barbe'
            m['pbrMetallicRoughness']['baseColorFactor'] = [float(v) for v in lin(BARBES[nom])] + [1.0]
    blanchir(g, j['meshes'][cible['mesh']]['primitives'])
    g.nettoyer()
    g.ecrire(sortie)
    return triangles


if __name__ == '__main__':
    nus, hauts, jeu, sortie, *noms = sys.argv[1:]
    tetes = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tetes')
    for nom in noms or PERSOS:
        tailleur, garde = PERSOS[nom]
        habit = Habit(Corps(f'{nus}/{nom}_nu.glb'))
        tailleur(habit)
        n = exporter(habit, f'{jeu}/{nom}.glb', f'{sortie}/{nom}.glb', garde, nom, (hauts, tetes))
        print(nom, n, 'triangles de costume,', len(habit.pieces), 'matières', flush=True)
