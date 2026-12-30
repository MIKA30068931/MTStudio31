"""Déformation lisse d'une tête : quelques points donnés, avec leur déplacement, entraînent tout le reste."""
import numpy as np


class Champ:
    def __init__(self, points, deplacements, lisse=0.0):
        self.p = np.asarray(points, np.float64)
        n, d = self.p.shape
        noyau = self._noyau(self.p)
        noyau[np.diag_indices(n)] += lisse
        affine = np.concatenate([np.ones((n, 1)), self.p], 1)
        a = np.block([[noyau, affine], [affine.T, np.zeros((d + 1, d + 1))]])
        b = np.concatenate([deplacements, np.zeros((d + 1, deplacements.shape[1]))])
        self.c = np.linalg.lstsq(a, b, rcond=None)[0]

    def _noyau(self, x):
        r = np.sqrt(((x[:, None, :] - self.p[None, :, :]) ** 2).sum(2))
        if self.p.shape[1] == 3:
            return -r  # ce signe rend le lissage stable
        return r * r * np.log(np.maximum(r, 1e-9))

    def __call__(self, x):
        x = np.asarray(x, np.float64)
        r = []
        for a in range(0, len(x), 4000):
            m = x[a:a + 4000]
            r.append(np.concatenate([self._noyau(m), np.ones((len(m), 1)), m], 1) @ self.c)
        return np.concatenate(r) if r else np.zeros((0, self.c.shape[1]))


def doux(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def deformer(v, forme):
    """Applique la forme enregistrée d'un visage (tetes/<nom>.npz) à des sommets du corps nu."""
    champ = Champ(forme['points'], forme['deplacements'], float(forme['lisse']))
    bas, haut = forme['cou']
    part = doux(bas, haut, v[:, 1]) * (1 - doux(0.11, 0.17, np.abs(v[:, 0])))
    r = v.copy()
    touche = part > 0
    r[touche] += champ(v[touche]) * part[touche, None]
    return r


def deformer_yeux(v, forme):
    """Chaque globe oculaire suit d'un bloc le déplacement de son centre."""
    r = v.copy()
    for cote in (v[:, 0] > 0, v[:, 0] <= 0):
        if cote.any():
            centre = v[cote].mean(0)[None, :]
            r[cote] += deformer(centre, forme) - centre
    return r
