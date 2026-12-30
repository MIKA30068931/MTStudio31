"""Les tissus et cuirs, fabriqués par le code : textures qui se répètent sans raccord."""
import numpy as np
from atelier import image_png

N = 512


def bruit(graine, lissage, n=N):
    """Bruit doux, périodique, centré sur 0, écart type 1."""
    r = np.random.default_rng(graine).standard_normal((n, n))
    f = np.fft.fftfreq(n)
    g = np.exp(-(f[None, :] ** 2 + f[:, None] ** 2) * (2 * np.pi * lissage) ** 2 / 2)
    x = np.fft.ifft2(np.fft.fft2(r) * g).real
    return (x - x.mean()) / x.std()


def relief(h, force):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * force
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * force
    n = np.stack([-dx, dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return image_png(n * 0.5 + 0.5)


def c(rvb):
    return np.array(rvb, float) / 255


def trame(fin=4):
    y, x = np.mgrid[0:N, 0:N]
    return (np.sin(x * 2 * np.pi / fin) + np.sin(y * 2 * np.pi / fin)) / 2


def etoffe(couleur, graine, grain=0.05, taches=0.05, fin=7, force=0.3):
    """Lin, laine, toile : un tissage et de légères irrégularités."""
    t = trame(fin)
    k = 1 + grain * t + grain * 0.7 * bruit(graine, 1.2) + taches * bruit(graine + 1, 24)
    return image_png(c(couleur) * k[..., None]), relief(t + 0.4 * bruit(graine, 1.5), force)


def cuir(couleur, graine, usure=0.13):
    gros, fin, plis = bruit(graine, 30), bruit(graine + 1, 2.2), bruit(graine + 2, 7)
    rides = np.exp(-(plis * 5) ** 2)
    k = 1 + usure * gros + 0.06 * fin - 0.22 * rides
    return image_png(c(couleur) * np.clip(k, 0.4, 1.6)[..., None]), relief(fin * 0.22 - rides * 0.8, 0.55)


def damas(fond, motif, graine, seuil=0.55, contraste=1.0):
    """Étoffe damassée : des rinceaux symétriques qui se répètent."""
    q = bruit(graine, 6, N // 4)
    q = np.concatenate([q, q[:, ::-1]], 1)
    q = np.concatenate([q, q[::-1]], 0)
    q = np.tile(q, (2, 2))
    m = np.clip((np.abs(q) - seuil) * 5, 0, 1) * np.clip((1.35 - np.abs(q)) * 5 + 0.35, 0.35, 1)
    base = c(fond) * (1 + 0.04 * trame(4) + 0.03 * bruit(graine + 1, 20))[..., None]
    img = base + (c(motif) - c(fond)) * (m * contraste)[..., None]
    return image_png(img), relief(m * 1.4 + 0.1 * trame(8), 0.5)


def tartan(graine=11):
    """Vert sombre et bleu nuit, filets jaune et noir."""
    vert, nuit, noir, jaune = c((44, 68, 46)), c((26, 38, 46)), c((16, 20, 18)), c((150, 132, 66))
    suite = [(vert, 96), (noir, 10), (vert, 14), (jaune, 5), (vert, 14), (noir, 10), (vert, 40), (nuit, 88), (noir, 14), (nuit, 14), (noir, 14), (nuit, 88), (vert, 105)]
    bande = np.concatenate([np.tile(k, (n, 1)) for k, n in suite])[:N]
    img = (bande[None, :, :] + bande[:, None, :]) / 2
    y, x = np.mgrid[0:N, 0:N]
    serge = np.sin((x + y) * 2 * np.pi / 6)
    img = img * (1 + 0.1 * serge + 0.05 * bruit(graine, 1.2))[..., None]
    return image_png(img), relief(serge, 0.5)


def broderie(fond, fil, graine=7):
    """Galon brodé : une liane de fil sur le tissu de l'habit."""
    y, x = np.mgrid[0:N, 0:N] / N
    liane = np.abs((x - 0.5) - 0.23 * np.sin(y * 2 * np.pi * 4))
    feuilles = np.abs((x - 0.5) + 0.23 * np.sin(y * 2 * np.pi * 4 + 1.3))
    m = np.clip((0.055 - liane) * 60, 0, 1) + np.clip((0.035 - feuilles) * 60, 0, 1) + np.clip((0.04 - np.abs(np.abs(x - 0.5) - 0.44)) * 60, 0, 1)
    points = np.clip((np.sin(y * 2 * np.pi * 16) * np.sin(x * 2 * np.pi * 8) - 0.55) * 4, 0, 1) * (liane > 0.1)
    m = np.clip(m + points, 0, 1)
    img = c(fond) * (1 + 0.04 * bruit(graine, 2))[..., None]
    img = img + (c(fil) - img) * (m * (0.85 + 0.15 * trame(6)))[..., None]
    return image_png(img), relief(m, 2.0)


def dentelle(couleur):
    y, x = np.mgrid[0:N, 0:N] / N
    trous = np.clip((np.sin(x * 2 * np.pi * 14) * np.sin(y * 2 * np.pi * 14) - 0.4) * 3, 0, 1)
    fleurs = np.clip(np.cos(x * 2 * np.pi * 4) * np.cos(y * 2 * np.pi * 4) * 2, 0, 1)
    img = c(couleur) * (1 - 0.3 * trous + 0.08 * fleurs)[..., None]
    return image_png(img), relief(fleurs - trous, 1.2)
