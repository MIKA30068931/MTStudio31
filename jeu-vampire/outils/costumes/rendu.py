"""Un petit rendu de face, sans perspective, pour repérer les traits d'une tête : chaque pixel connaît
son point en trois dimensions."""
import io
import numpy as np
from PIL import Image


def image_de(g, materiau):
    """La texture de couleur d'une matière (flottants 0..1, RGBA), ou sa couleur unie."""
    pbr = materiau.get('pbrMetallicRoughness', {})
    facteur = np.array(pbr.get('baseColorFactor', [1, 1, 1, 1]), np.float64)
    srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - 0.055)
    teinte = np.append(srgb(facteur[:3]), facteur[3])
    lien = pbr.get('baseColorTexture')
    if not lien:
        return np.full((4, 4, 4), teinte)
    t = g.j['textures'][lien['index']]
    s = t['source'] if 'source' in t else t['extensions']['EXT_texture_webp']['source']
    v = g.j['bufferViews'][g.j['images'][s]['bufferView']]
    debut = v.get('byteOffset', 0)
    im = Image.open(io.BytesIO(bytes(g.bin[debut:debut + v['byteLength']]))).convert('RGBA')
    return np.asarray(im, np.float64) / 255 * teinte


def lire_texture(texture, uv):
    h, l = texture.shape[:2]
    x = (uv[:, 0] % 1.0) * l - 0.5
    y = (uv[:, 1] % 1.0) * h - 0.5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    a, b = x0 % l, (x0 + 1) % l
    c, d = y0 % h, (y0 + 1) % h
    haut = texture[c, a] * (1 - fx) + texture[c, b] * fx
    bas = texture[d, a] * (1 - fx) + texture[d, b] * fx
    return haut * (1 - fy) + bas * fy


class Vue:
    """Vue de face d'un carré de côté `cote` (mètres) centré sur (cx, cy) ; le visage regarde +Z."""
    def __init__(self, cx, cy, cote, pixels=768, fond=0.16):
        self.n, self.s = pixels, pixels / cote
        self.x0, self.y1 = cx - cote / 2, cy + cote / 2
        self.image = np.full((pixels, pixels, 3), fond)
        self.z = np.full((pixels, pixels), -np.inf)

    def pixel(self, p):
        return np.stack([(p[:, 0] - self.x0) * self.s, (self.y1 - p[:, 1]) * self.s], 1)

    def monde(self, xy):
        """Les coordonnées (x, y, z) en mètres des pixels donnés."""
        ij = np.clip(xy.astype(int), 0, self.n - 1)
        z = self.z[ij[:, 1], ij[:, 0]]
        return np.stack([self.x0 + xy[:, 0] / self.s, self.y1 - xy[:, 1] / self.s, z], 1)

    def dessiner(self, v, normales, uv, faces, texture, melange=False):
        p = self.pixel(v)
        lum = np.array([0.25, 0.35, 0.9])
        lum /= np.linalg.norm(lum)
        for f in faces:
            a, b, c = p[f]
            det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(det) < 1e-12:
                continue
            xmin, xmax = max(int(min(a[0], b[0], c[0])), 0), min(int(max(a[0], b[0], c[0])) + 1, self.n - 1)
            ymin, ymax = max(int(min(a[1], b[1], c[1])), 0), min(int(max(a[1], b[1], c[1])) + 1, self.n - 1)
            if xmin > xmax or ymin > ymax:
                continue
            gx, gy = np.meshgrid(np.arange(xmin, xmax + 1) + 0.5, np.arange(ymin, ymax + 1) + 0.5)
            u = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / det
            w = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / det
            t = 1 - u - w
            dedans = (u >= -1e-6) & (w >= -1e-6) & (t >= -1e-6)
            if not dedans.any():
                continue
            l = np.stack([u[dedans], w[dedans], t[dedans]], 1)
            z = l @ v[f, 2]
            iy, ix = (gy[dedans] - 0.5).astype(int), (gx[dedans] - 0.5).astype(int)
            devant = z > self.z[iy, ix] - (0.002 if melange else 0)
            if not devant.any():
                continue
            l, z, iy, ix = l[devant], z[devant], iy[devant], ix[devant]
            couleur = lire_texture(texture, l @ uv[f])
            n = l @ normales[f]
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            ombre = 0.45 + 0.6 * np.clip(n @ lum, 0, 1)
            rgb = np.clip(couleur[:, :3] * ombre[:, None], 0, 1)
            if melange:
                alpha = couleur[:, 3:4]
                self.image[iy, ix] = self.image[iy, ix] * (1 - alpha) + rgb * alpha
            else:
                plein = couleur[:, 3] > 0.5
                self.image[iy[plein], ix[plein]] = rgb[plein]
                self.z[iy[plein], ix[plein]] = z[plein]

    def enregistrer(self, chemin):
        Image.fromarray((np.clip(self.image, 0, 1) * 255 + 0.5).astype(np.uint8)).save(chemin)
