"""Les nervures de la chapelle (blender/pieces.py) utilisaient la formule d'un arc brisé pour un arc surbaissé :
elles montaient à 7 m et perçaient le plancher de l'étage (deux murets dans la galerie et le salon de musique).
Ce script les rabaisse sous le plafond et écrit les seuls maillages corrigés dans unreal/export/voute.glb.
    python3 -I nervures.py
"""
import json, math, os, struct
import numpy as np

ICI = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'unreal', 'export')
NERVURES = (14.6, 17.6, 20.6, 23.6, 26.6)
brut = open(os.path.join(ICI, 'chateau_complet.glb'), 'rb').read()
taille = struct.unpack('<I', brut[12:16])[0]
g = json.loads(brut[20:20 + taille])
binaire = brut[20 + taille + 8:]
TYPES = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}
LARGEUR = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def lire(i):
    a = g['accessors'][i]
    v = g['bufferViews'][a['bufferView']]
    n, t = LARGEUR[a['type']], TYPES[a['componentType']]
    pas = v.get('byteStride') or n * t().itemsize
    debut = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    lignes = np.frombuffer(binaire, np.uint8, (a['count'] - 1) * pas + n * t().itemsize, debut)
    idx = np.arange(a['count'])[:, None] * pas + np.arange(n * t().itemsize)
    return np.frombuffer(lignes[idx].tobytes(), t).reshape(a['count'], n).copy()


def ancienne(u):
    """Le profil d'origine : arc_brise(8.6, 2.6)."""
    cx = (8.6 ** 2 - 2.6 ** 2) / (2 * 8.6)
    r = 8.6 - cx
    return math.sqrt(max(0.0, r * r - (abs(u) - cx) ** 2)) if abs(u) > 1e-3 else 2.6


def nouvelle(u):
    return 2.6 * math.sqrt(max(0.0, 1 - (u / 8.6) ** 2))


corriges = {}
for noeud in g['nodes']:
    if 'mesh' not in noeud:
        continue
    assert not any(k in noeud for k in ('matrix', 'translation', 'rotation', 'scale')), noeud
    prim = g['meshes'][noeud['mesh']]['primitives']
    assert len(prim) == 1
    p = prim[0]
    pos = lire(p['attributes']['POSITION'])
    ind = lire(p['indices']).ravel().astype(np.int64) if 'indices' in p else np.arange(len(pos))
    # morceaux d'un seul tenant (sommets confondus par leur position)
    _, commun = np.unique(np.round(pos, 4), axis=0, return_inverse=True)
    commun = commun.ravel()
    parent = np.arange(commun.max() + 1)

    def racine(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for tri in commun[ind].reshape(-1, 3):
        a = racine(tri[0])
        for b in tri[1:]:
            parent[racine(b)] = a
    morceau = np.array([racine(c) for c in commun])
    touches = []
    for m in np.unique(morceau):
        qui = np.flatnonzero(morceau == m)
        x0, x1, ymax = pos[qui, 0].min(), pos[qui, 0].max(), pos[qui, 1].max()
        if ymax > 5.05 and any(x0 > x - 0.2 and x1 < x + 0.2 for x in NERVURES) and np.abs(pos[qui, 2]).max() <= 8.75:
            touches.extend(qui)
    if not touches:
        continue
    avant = pos[touches, 1].max()
    for k in touches:
        x, y, z = pos[k]
        dedans = abs(y - (2.35 + ancienne(z))) < 0.03  # dessous de l'arc ; sinon dessus
        pos[k, 1] = 2.35 + nouvelle(z) if dedans else min(2.75 + nouvelle(z), 5.0)
    corriges[noeud['name']] = (p, pos.astype(np.float32))
    print(noeud['name'], len(touches), 'sommets, de', round(float(avant), 2), 'à', round(float(pos[touches, 1].max()), 2), 'm')

# ---------------------------------------------------------------- un glb avec les seuls maillages corrigés
sortie = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'materials': [], 'accessors': [], 'bufferViews': [], 'buffers': []}
donnees = bytearray()


def ecrire(tableau, comp, genre, cible, bornes=False):
    while len(donnees) % 4:
        donnees.append(0)
    brut_ = tableau.tobytes()
    sortie['bufferViews'].append({'buffer': 0, 'byteOffset': len(donnees), 'byteLength': len(brut_), 'target': cible})
    donnees.extend(brut_)
    acc = {'bufferView': len(sortie['bufferViews']) - 1, 'componentType': comp, 'count': len(tableau), 'type': genre}
    if bornes:
        acc['min'], acc['max'] = tableau.min(axis=0).tolist(), tableau.max(axis=0).tolist()
    sortie['accessors'].append(acc)
    return len(sortie['accessors']) - 1


for i, (nom, (p, pos)) in enumerate(corriges.items()):
    attributs = {'POSITION': ecrire(pos, 5126, 'VEC3', 34962, bornes=True)}
    for cle, idx in p['attributes'].items():
        if cle != 'POSITION':
            a = g['accessors'][idx]
            attributs[cle] = ecrire(lire(idx), a['componentType'], a['type'], 34962)
    ind = lire(p['indices']) if 'indices' in p else np.arange(len(pos), dtype=np.uint32)[:, None]
    # normales recalculées pour les sommets déplacés (triangles indépendants : une normale par face)
    if 'NORMAL' in p['attributes']:
        nrm = lire(p['attributes']['NORMAL'])
        tris = ind.ravel().reshape(-1, 3).astype(np.int64)
        ancien = lire(p['attributes']['POSITION'])
        bouge = np.any(np.abs(ancien - pos) > 1e-4, axis=1)
        for t in tris[np.any(bouge[tris], axis=1)]:
            face = np.cross(pos[t[1]] - pos[t[0]], pos[t[2]] - pos[t[0]])
            longueur = np.linalg.norm(face)
            if longueur > 1e-9:
                face /= longueur
                for k in t:
                    nrm[k] = face if np.dot(face, nrm[k]) >= 0 else -face
        sortie['accessors'][attributs['NORMAL']] = sortie['accessors'][ecrire(nrm.astype(np.float32), 5126, 'VEC3', 34962)]
    # sommets identiques mis en commun, pour alléger le fichier
    cles = list(attributs)
    tables = [np.frombuffer(bytes(donnees), TYPES[sortie['accessors'][attributs[c]]['componentType']], sortie['accessors'][attributs[c]]['count'] * LARGEUR[sortie['accessors'][attributs[c]]['type']],
                            sortie['bufferViews'][sortie['accessors'][attributs[c]]['bufferView']]['byteOffset']).reshape(len(pos), -1).copy() for c in cles]
    del donnees[sortie['bufferViews'][sortie['accessors'][min(attributs.values())]['bufferView']]['byteOffset']:]
    del sortie['bufferViews'][min(sortie['accessors'][a]['bufferView'] for a in attributs.values()):]
    del sortie['accessors'][min(attributs.values()):]
    tout = np.hstack([t.astype(np.float64) for t in tables])
    _, premiers, inverse = np.unique(tout, axis=0, return_index=True, return_inverse=True)
    attributs = {c: ecrire(t[premiers], 5126, {2: 'VEC2', 3: 'VEC3', 4: 'VEC4'}[t.shape[1]], 34962, bornes=c == 'POSITION') for c, t in zip(cles, tables)}
    ind = inverse.ravel()[ind.ravel()]
    sortie['materials'].append(g['materials'][p['material']])
    sortie['meshes'].append({'primitives': [{'attributes': attributs, 'indices': ecrire(ind.astype(np.uint32), 5125, 'SCALAR', 34963), 'material': i}]})
    sortie['nodes'].append({'name': nom + '_voute', 'mesh': i})
    sortie['meshes'][-1]['name'] = nom + '_voute'
    sortie['scenes'][0]['nodes'].append(i)

for m in sortie['materials']:
    for cle in list(m):
        if cle.endswith('Texture') or cle == 'extensions':
            del m[cle]
    m.get('pbrMetallicRoughness', {}).pop('baseColorTexture', None)
while len(donnees) % 4:
    donnees.append(0)
sortie['buffers'] = [{'byteLength': len(donnees)}]
entete = json.dumps(sortie, separators=(',', ':')).encode()
entete += b' ' * (-len(entete) % 4)
with open(os.path.join(ICI, 'voute.glb'), 'wb') as f:
    f.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(entete) + 8 + len(donnees)))
    f.write(struct.pack('<I4s', len(entete), b'JSON') + entete)
    f.write(struct.pack('<I4s', len(donnees), b'BIN\0') + donnees)
print('voute.glb :', list(corriges), os.path.getsize(os.path.join(ICI, 'voute.glb')), 'octets')
