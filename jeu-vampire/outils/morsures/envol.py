"""Les éléments de la transformation : deux formes de volutes (unreal/export/envol.glb) et son bruit (envol.wav).

    python3 envol.py"""
import json
import os
import struct
import wave
import numpy as np

ICI = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'unreal', 'export')


def ruban(tours, rayon, bas, haut, largeur, phase, segments=180):
    """Un ruban qui monte en spirale autour du Comte (repère glb, mètres, Y vers le haut)."""
    u = np.linspace(0, 1, segments + 1)
    a = phase + u * tours * 2 * np.pi
    r = rayon * (1 + 0.22 * np.sin(u * 7.3 + phase))
    y = bas + (haut - bas) * u + 0.07 * np.sin(a * 1.3)
    milieu = np.stack([r * np.cos(a), y, r * np.sin(a)], 1)
    demi = largeur / 2 * np.sin(np.pi * np.clip(u, 0.01, 0.99)) ** 0.6
    penche = 0.5 * np.sin(a * 0.7 + phase)
    travers = np.stack([np.cos(a) * np.sin(penche), np.cos(penche), np.sin(a) * np.sin(penche)], 1)
    pos = np.stack([milieu - travers * demi[:, None], milieu + travers * demi[:, None]], 1).reshape(-1, 3)
    uv = np.stack([np.repeat(u, 2), np.tile([0.0, 1.0], segments + 1)], 1)
    nor = np.repeat(np.stack([np.cos(a), np.zeros_like(a), np.sin(a)], 1), 2, 0)
    i = np.arange(segments) * 2
    tri = np.stack([i, i + 1, i + 2, i + 1, i + 3, i + 2], 1).reshape(-1)
    return pos.astype('<f4'), nor.astype('<f4'), uv.astype('<f4'), tri.astype('<u4')


def ecrire_glb(chemin, mailles):
    j = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(mailles)))}],
         'nodes': [], 'meshes': [], 'accessors': [], 'bufferViews': [], 'materials': [{'name': 'volute', 'doubleSided': True}]}
    blob = bytearray()

    def acces(a, genre, type_, bornes=False):
        j['bufferViews'].append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes})
        blob.extend(a.tobytes())
        x = {'bufferView': len(j['bufferViews']) - 1, 'componentType': genre, 'count': len(a), 'type': type_}
        if bornes:
            x['min'], x['max'] = a.min(0).tolist(), a.max(0).tolist()
        j['accessors'].append(x)
        return len(j['accessors']) - 1

    for k, (nom, (pos, nor, uv, tri)) in enumerate(mailles.items()):
        j['meshes'].append({'name': nom, 'primitives': [{'material': 0, 'indices': acces(tri, 5125, 'SCALAR'), 'attributes': {
            'POSITION': acces(pos, 5126, 'VEC3', True), 'NORMAL': acces(nor, 5126, 'VEC3'), 'TEXCOORD_0': acces(uv, 5126, 'VEC2')}}]})
        j['nodes'].append({'name': nom, 'mesh': k})
    j['buffers'] = [{'byteLength': len(blob)}]
    texte = json.dumps(j, separators=(',', ':')).encode()
    texte += b' ' * (-len(texte) % 4)
    blob.extend(b'\0' * (-len(blob) % 4))
    with open(chemin, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(texte) + len(blob)))
        f.write(struct.pack('<I4s', len(texte), b'JSON') + texte)
        f.write(struct.pack('<I4s', len(blob), b'BIN\0') + blob)


def bruit_filtre(x, coupure, hz):
    """Passe-bas à un pôle, dont la coupure peut varier au cours du temps."""
    a = np.exp(-2 * np.pi * np.broadcast_to(coupure, x.shape) / hz)
    y, m = np.empty_like(x), 0.0
    for i in range(len(x)):
        m = x[i] + a[i] * (m - x[i])
        y[i] = m
    return y


def son(chemin, hz=32000, duree=4.6):
    g = np.random.default_rng(7)
    t = np.arange(int(hz * duree)) / hz
    porte = lambda a, b, c, d: np.clip((t - a) / (b - a), 0, 1) * np.clip((d - t) / (d - c), 0, 1)
    # le souffle des volutes, de plus en plus aigu
    souffle = bruit_filtre(g.standard_normal(len(t)), 250 + 2600 * np.clip((t - 0.5) / 2.2, 0, 1) ** 2, hz)
    souffle = (souffle - bruit_filtre(souffle, 180, hz)) * porte(0.4, 2.7, 2.75, 3.4) * (1 + 0.35 * np.sin(2 * np.pi * (3 + 2 * t) * t)) * 0.9
    grave = (np.sin(2 * np.pi * 55 * t) + 0.6 * np.sin(2 * np.pi * 82.6 * t) + 0.3 * np.sin(2 * np.pi * 110.8 * t)) * porte(0.0, 1.8, 2.8, 4.4) * 0.22
    # l'éclatement, puis les battements d'ailes qui s'éloignent
    coup = bruit_filtre(g.standard_normal(len(t)), 900, hz) * np.exp(-np.maximum(t - 2.72, 0) * 7) * (t >= 2.72) * 2.4
    ailes = bruit_filtre(g.standard_normal(len(t)), 1300, hz) * np.clip(np.sin(2 * np.pi * 8.5 * (t - 2.8)), 0, 1) ** 4 * porte(2.8, 2.95, 3.1, 4.55) * 1.6
    cris = np.zeros_like(t)
    for debut, f0 in ((2.82, 5200), (3.02, 4600), (3.35, 5600), (3.71, 4900)):
        d = t - debut
        dedans = (d >= 0) & (d < 0.09)
        cris[dedans] += np.sin(2 * np.pi * (f0 * d[dedans] - 9000 * d[dedans] ** 2)) * np.sin(np.pi * d[dedans] / 0.09) * 0.12
    x = souffle + grave + coup + ailes + cris
    x *= 0.85 / np.abs(x).max()
    with wave.open(chemin, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(hz)
        w.writeframes((x * 32767).astype('<i2').tobytes())


def son_morsure(chemin, hz=32000, duree=7.0):
    """Le cœur de la victime qui s'emballe, la morsure à 4,75 s, puis le cœur qui ralentit."""
    g = np.random.default_rng(11)
    t = np.arange(int(hz * duree)) / hz
    x = np.zeros_like(t)

    def battement(quand, fort):
        for retard, part in ((0.0, 1.0), (0.17, 0.65)):
            d = t - quand - retard
            dedans = (d >= 0) & (d < 0.16)
            x[dedans] += np.sin(2 * np.pi * (62 * d[dedans] - 90 * d[dedans] ** 2)) * np.exp(-d[dedans] * 24) * fort * part

    quand = 0.3
    while quand < 6.4:
        battement(quand, 0.45 + 0.55 * min(quand / 4.7, 1.0) if quand < 4.75 else max(0.0, 1.0 - (quand - 4.75) / 1.8))
        quand += 1.05 - 0.55 * min(quand / 4.7, 1.0) if quand < 4.75 else 0.55 + 0.4 * (quand - 4.75)
    d = t - 4.75
    croc = bruit_filtre(g.standard_normal(len(t)), 3200, hz) * np.exp(-np.maximum(d, 0) * 28) * (d >= 0) * 1.7
    sourd = np.sin(2 * np.pi * (95 * d - 60 * d ** 2)) * np.exp(-np.maximum(d, 0) * 6) * (d >= 0) * 0.8
    souffle = bruit_filtre(g.standard_normal(len(t)), 700, hz) * np.clip((t - 0.2) / 1.4, 0, 1) * np.clip((6.9 - t) / 0.8, 0, 1) * 0.16 * (1 + np.sin(2 * np.pi * 0.8 * t))
    x += croc + sourd + souffle
    x *= 0.85 / np.abs(x).max()
    with wave.open(chemin, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(hz)
        w.writeframes((x * 32767).astype('<i2').tobytes())


if __name__ == '__main__':
    ecrire_glb(os.path.join(ICI, 'envol.glb'), {'volute_a': ruban(2.3, 0.46, 0.25, 1.75, 0.13, 0.0),
                                                'volute_b': ruban(3.1, 0.37, 0.1, 1.95, 0.08, 2.1)})
    son(os.path.join(ICI, 'envol.wav'))
    son_morsure(os.path.join(ICI, 'morsure.wav'))
    print('écrit envol.glb, envol.wav et morsure.wav')
