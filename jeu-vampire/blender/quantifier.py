"""Allège un GLB fait de maillages fixes : positions sur 16 bits (KHR_mesh_quantization, lu nativement par Three.js)."""
import json
import struct

import numpy as np

TAILLES = {5120: "b", 5121: "B", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
NB = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def quantifier(chemin):
    d = open(chemin, "rb").read()
    n = struct.unpack("<I", d[12:16])[0]
    j, bin_ = json.loads(d[20:20 + n]), d[28 + n:]

    def lire(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        nb = NB[a["type"]]
        assert "byteStride" not in v or v["byteStride"] == nb * np.dtype(TAILLES[a["componentType"]]).itemsize
        return np.frombuffer(bin_, TAILLES[a["componentType"]], a["count"] * nb,
                             v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, nb)

    acc, vues, blocs, pos = [], [], [], 0

    def ecrire(t, ct, genre, cible, **plus):
        nonlocal pos
        octets = t.tobytes()
        vues.append({"buffer": 0, "byteOffset": pos, "byteLength": len(octets), "target": cible,
                     **({"byteStride": 8} if genre == "VEC3" else {})})
        octets += b"\0" * (-len(octets) % 4)
        blocs.append(octets)
        pos += len(octets)
        acc.append({"bufferView": len(vues) - 1, "componentType": ct, "count": plus.pop("count", len(t)), "type": genre, **plus})
        return len(acc) - 1

    for q in j["nodes"]:
        if "mesh" not in q:
            continue
        assert not {"rotation", "scale", "matrix", "children"} & q.keys(), q
        ps = j["meshes"][q["mesh"]]["primitives"]
        P = [lire(p["attributes"]["POSITION"]) for p in ps]
        lo, hi = np.min([p.min(0) for p in P], 0), np.max([p.max(0) for p in P], 0)
        c, e = (lo + hi) / 2, float((hi - lo).max() / 2)
        for p, v in zip(ps, P):
            i = lire(p["indices"])[:, 0]
            # sommets dans l'ordre où les triangles les rencontrent : bien plus facile à compresser
            uns, premier = np.unique(i, return_index=True)
            ordre = uns[np.argsort(premier)]
            nouveau = np.empty(len(v), "u4")
            nouveau[ordre] = np.arange(len(ordre))
            s = np.round((v[ordre] - c) / e * 32767).astype("<i2")
            s4 = np.zeros((len(s), 4), "<i2")
            s4[:, :3] = s
            p["attributes"] = {"POSITION": ecrire(s4, 5122, "VEC3", 34962, normalized=True, min=s.min(0).tolist(), max=s.max(0).tolist())}
            i = nouveau[i]
            court = len(ordre) < 65535
            p["indices"] = ecrire(i.astype("<u2" if court else "<u4"), 5123 if court else 5125, "SCALAR", 34963)
        t = np.array(q.get("translation", [0, 0, 0])) + c
        q["translation"], q["scale"] = [float(x) for x in t], [e] * 3
    j["accessors"], j["bufferViews"], j["buffers"] = acc, vues, [{"byteLength": pos}]
    for cle in ("extensionsUsed", "extensionsRequired"):
        j[cle] = sorted({*j.get(cle, []), "KHR_mesh_quantization"})
    js = json.dumps(j, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    corps = b"".join(blocs)
    open(chemin, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(corps)) + struct.pack("<I4s", len(js), b"JSON") + js +
                             struct.pack("<I4s", len(corps), b"BIN\0") + corps)
