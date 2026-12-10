"""Descarga los assets CC0 de Poly Haven que usan las escenas pre-renderizadas.
Van a ../lab-src/assets (fuera del repo: son fuentes pesadas, no se publican).

    python tools/lab/fetch_assets.py exterior
"""
import json, pathlib, urllib.request, sys
OUT = pathlib.Path(__file__).resolve().parents[3] / "lab-src" / "assets"
SETS = {
    # Sobre mí: prado con montañas (alps_field) y vegetación para el primer plano
    "exterior": {"hdri": {"alps_field": "8k", "champagne_castle_1": "8k"},
                 "models": {"grass_medium_01": "2k", "grass_medium_02": "2k", "grass_bermuda_01": "2k",
                            "dandelion_01": "2k", "celandine_01": "2k", "fern_02": "2k"}},
}

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "portfolio-lab-pipeline"})
    with urllib.request.urlopen(req) as r:
        return r.read()

def fetch_model(m, res):
    files = json.loads(get(f"https://api.polyhaven.com/files/{m}"))
    g = (files["gltf"].get(res) or files["gltf"][sorted(files["gltf"])[0]])["gltf"]
    d = OUT / m
    d.mkdir(parents=True, exist_ok=True)
    (d / pathlib.Path(g["url"]).name).write_bytes(get(g["url"]))
    for rel, inc in g.get("include", {}).items():
        f = d / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        if not f.exists():
            f.write_bytes(get(inc["url"]))

def fetch_hdri(h, res):
    f = OUT / "hdri" / f"{h}_{res}.hdr"
    if f.exists():
        return
    f.parent.mkdir(parents=True, exist_ok=True)
    files = json.loads(get(f"https://api.polyhaven.com/files/{h}"))
    f.write_bytes(get(files["hdri"][res]["hdr"]["url"]))

for name in sys.argv[1:] or ["exterior"]:
    s = SETS[name]
    for h, res in s.get("hdri", {}).items():
        fetch_hdri(h, res); print("hdri", h, res)
    for m, res in s.get("models", {}).items():
        fetch_model(m, res); print("model", m)
