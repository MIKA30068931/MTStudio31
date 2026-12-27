import json, os, sys, urllib.request
base = sys.argv[1]
UA = {"User-Agent": "generic-client"}
def get(u):
    assert u.startswith(("https://api.polyhaven.com/", "https://dl.polyhaven.org/")), u
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90).read()
for i in sys.argv[2:]:
    d = os.path.realpath(os.path.join(base, i))
    assert d.startswith(os.path.realpath(base))
    g = json.loads(get(f"https://api.polyhaven.com/files/{i}"))["gltf"]["1k"]["gltf"]
    fichiers = {"model.gltf": g["url"], **{k: v["url"] for k, v in g.get("include", {}).items()}}
    for nom, url in fichiers.items():
        f = os.path.realpath(os.path.join(d, nom))
        assert f.startswith(d + os.sep), nom
        os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, "wb").write(get(url))
    print(i, "ok", sum(os.path.getsize(os.path.join(r, x)) for r, _, fs in os.walk(d) for x in fs) // 1024, "Ko")
