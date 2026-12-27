"""Fusionne un personnage .glb (une vingtaine de morceaux et de textures) en un seul maillage animé.
    python fusionner.py <entree.glb> <sortie sans extension> <taille des textures>
Sort : .glb (maillage, squelette, animations), _c.webp (couleurs empilées), _d.webp (relief + rugosité ou découpe)."""
import io
import json
import struct
import sys

import numpy as np
from PIL import Image, ImageFilter

TYPES = {5120: "i1", 5121: "u1", 5122: "i2", 5123: "u2", 5125: "u4", 5126: "f4"}
NB = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
JETER = ("Phone", "Teeth", "Tongue", "Skin details")
JETER_LOIN = ("Sneaker laces", "Jeans topstitch", "gathered stitching", "Eyelashes", "Mouth")

entree, sortie, taille = sys.argv[1], sys.argv[2], int(sys.argv[3])
loin = taille < 1024
brut = open(entree, "rb").read()
n = struct.unpack("<I", brut[12:16])[0]
g = json.loads(brut[20:20 + n])
bin_ = brut[28 + n:]


def lire(i):
    a = g["accessors"][i]
    v, t, c = g["bufferViews"][a["bufferView"]], np.dtype("<" + TYPES[a["componentType"]]), NB[a["type"]]
    o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    pas = v.get("byteStride", t.itemsize * c)
    r = np.ndarray((a["count"], c), t, bin_, o, (pas, t.itemsize)).copy()
    return r / np.iinfo(t).max if a.get("normalized") else r


def image(ref):
    if not ref:
        return None
    v = g["bufferViews"][g["images"][g["textures"][ref["index"]]["source"]]["bufferView"]]
    o = v.get("byteOffset", 0)
    return Image.open(io.BytesIO(bin_[o:o + v["byteLength"]])).convert("RGBA").resize((taille, taille), Image.LANCZOS)


prims = [p for m in g["meshes"] for p in m["primitives"]]
nom = lambda p: g["materials"][p["material"]]["name"]
details = next((image(g["materials"][p["material"]]["pbrMetallicRoughness"].get("baseColorTexture")) for p in prims if nom(p) == "Skin details"), None)
couches, cles = [], {}


def couche(m):
    q = m["pbrMetallicRoughness"]
    refs = q.get("baseColorTexture"), m.get("normalTexture"), q.get("metallicRoughnessTexture")
    if not any(refs):
        return 255
    cle = json.dumps(refs)
    if cle in cles:
        return cles[cle]
    c, r, ru = (image(x) for x in refs)
    c = c or Image.new("RGBA", (taille, taille), "white")
    if m["name"] == "Skin" and details:
        c = Image.alpha_composite(c, details)
    a = np.asarray(c).astype(float)
    if m.get("alphaMode") in ("MASK", "BLEND"):      # découpe : la transparence va dans la texture de détail
        alpha = a[..., 3:]
        plein = alpha[..., 0] > 128
        fond = a[plein][:, :3].mean(0) if plein.any() else np.array([128.] * 3)
        rgb = np.where(alpha > 40, a[..., :3], fond)
        d = np.repeat(alpha, 3, 2)
    else:
        rgb = a[..., :3]
        d = np.full((taille, taille, 3), 128.)
        if r:
            d[..., :2] = np.asarray(r)[..., :2]
        elif m["name"] == "Skin":                    # grain de peau tiré de la photo
            l = Image.fromarray(rgb.mean(2).astype("uint8"))
            h = (np.asarray(l).astype(float) - np.asarray(l.filter(ImageFilter.GaussianBlur(taille / 170))).astype(float))
            gy, gx = np.gradient(np.clip(h, -14, 14))
            d[..., 0], d[..., 1] = np.clip(128 - gx * 9, 0, 255), np.clip(128 + gy * 9, 0, 255)
        d[..., 2] = np.asarray(ru)[..., 1] if ru else 255
    couches.append((rgb.astype("uint8"), d.astype("uint8")))
    cles[cle] = len(couches) - 1
    return cles[cle]


lots, indices, base = [], [], 0
for p in prims:
    if any(j in nom(p) for j in JETER + (JETER_LOIN if loin else ())):
        continue
    m = g["materials"][p["material"]]
    q, at = m["pbrMetallicRoughness"], p["attributes"]
    vus, inv = np.unique(lire(p["indices"]).ravel().astype(int), return_inverse=True)
    N = len(vus)
    f = np.array(q.get("baseColorFactor", [1] * 4))
    drapeau = 1 if m["name"] in ("Skin", "Mouth") else 2 if m.get("alphaMode") in ("MASK", "BLEND") else 3 if m["name"] == "Eyes" else 0
    if drapeau == 2 and m["name"] in ("Hair", "Beard"):
        drapeau = 4
    mat = np.array([couche(m), q.get("roughnessFactor", 1) * 255, q.get("metallicFactor", 1) * 255, drapeau]).round().astype("u1")
    po = lire(at["WEIGHTS_0"])[vus].astype(float)
    po = np.round(po / po.sum(1, keepdims=True) * 255)
    po[np.arange(N), po.argmax(1)] += 255 - po.sum(1)
    lots.append(dict(POSITION=lire(at["POSITION"])[vus].astype("f4"), NORMAL=np.c_[np.round(lire(at["NORMAL"])[vus] * 127), np.zeros(N)].astype("i1"),
                     TEXCOORD_0=lire(at["TEXCOORD_0"])[vus].astype("f4"), JOINTS_0=lire(at["JOINTS_0"])[vus].astype("u1"), WEIGHTS_0=po.astype("u1"),
                     COLOR_0=np.tile((np.r_[f[:3], 1] * 65535).astype("u2"), (N, 1)), _MAT=np.tile(mat, (N, 1))))
    indices.append(inv + base)
    base += N

# ------------------------------------------------ réécriture
blob, vues, acc = bytearray(), [], []


def ecrire(a, genre, norme=False, bornes=False, pas=None, cible=None):
    while len(blob) % 4:
        blob.append(0)
    v = dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes)
    if pas:
        v["byteStride"] = pas
    if cible:
        v["target"] = cible
    blob.extend(a.tobytes())
    vues.append(v)
    x = dict(bufferView=len(vues) - 1, componentType={"i1": 5120, "u1": 5121, "u2": 5123, "u4": 5125, "f4": 5126}[a.dtype.str[1:]], count=len(a), type=genre)
    if norme:
        x["normalized"] = True
    if bornes:
        x["min"], x["max"] = a.reshape(len(a), -1).min(0).tolist(), a.reshape(len(a), -1).max(0).tolist()
    acc.append(x)
    return len(acc) - 1


tout = {k: np.concatenate([l[k] for l in lots]) for k in lots[0]}
attributs = {}
for k, a in tout.items():
    genre = {"POSITION": "VEC3", "NORMAL": "VEC3", "TEXCOORD_0": "VEC2"}.get(k, "VEC4")
    attributs[k] = ecrire(a, genre, k in ("NORMAL", "WEIGHTS_0", "COLOR_0"), k == "POSITION", 4 if k == "NORMAL" else None, 34962)
tri = ecrire(np.concatenate(indices).astype("u4"), "SCALAR", cible=34963)
peau = dict(g["skins"][0])
peau["inverseBindMatrices"] = ecrire(lire(peau["inverseBindMatrices"]).astype("f4"), "MAT4")
memo, clips = {}, []


def piste(i):
    if i not in memo:
        a = g["accessors"][i]
        memo[i] = ecrire(lire(i).astype("f4"), a["type"], bornes=a["type"] == "SCALAR")
    return memo[i]


for a in g["animations"]:
    sam, can = [], []
    for c in a["channels"]:
        s = a["samplers"][c["sampler"]]
        if c["target"]["path"] == "scale" or (loin and "Hand" in g["nodes"][c["target"]["node"]]["name"][:-1] and g["nodes"][c["target"]["node"]]["name"][-1].isdigit()):
            continue
        sam.append(dict(input=piste(s["input"]), output=piste(s["output"]), interpolation=s.get("interpolation", "LINEAR")))
        can.append(dict(sampler=len(sam) - 1, target=c["target"]))
    clips.append(dict(name=a["name"], samplers=sam, channels=can))
noeuds = [dict(x) for x in g["nodes"]]
for x in noeuds:
    if "mesh" in x:
        x["mesh"] = 0
doc = dict(asset=dict(version="2.0"), scene=0, scenes=g["scenes"], nodes=noeuds, skins=[peau], animations=clips, accessors=acc, bufferViews=vues,
           buffers=[dict(byteLength=len(blob))], materials=[dict(name="perso", doubleSided=True)],
           meshes=[dict(name="corps", primitives=[dict(attributes=attributs, indices=tri, material=0)])])
j = json.dumps(doc, separators=(",", ":")).encode()
j += b" " * (-len(j) % 4)
blob += b"\0" * (-len(blob) % 4)
with open(sortie + ".glb", "wb") as f:
    f.write(struct.pack("<4sIIII", b"glTF", 2, 28 + len(j) + len(blob), len(j), 0x4E4F534A)[:20] + j + struct.pack("<II", len(blob), 0x004E4942) + blob)
for k, (suffixe, q) in enumerate((("_c", 84), ("_d", 80))):
    Image.fromarray(np.concatenate([c[k] for c in couches])).save(sortie + suffixe + ".webp", quality=q, method=6)
print(sortie.split("/")[-1], len(couches), "couches", sum(map(len, indices)) // 3, "triangles", base, "sommets",
      sorted(((len(i) // 3, nom(p)) for i, p in zip(indices, [p for p in prims if not any(j in nom(p) for j in JETER + (JETER_LOIN if loin else ()))])), reverse=True)[:4])
