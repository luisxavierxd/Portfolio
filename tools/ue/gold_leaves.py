"""Recolorea la textura de hojas del serbal (Megaplants) a lluvia de oro (Cassia fistula).
Se corre fuera de Unreal con Python + Pillow + numpy:
    python tools/ue/gold_leaves.py <entrada.tga> <salida.png>
Conserva el detalle (luminancia) y el canal alfa (recorte de hoja); solo cambia el tono:
las hojas y los racimos pasan a amarillo dorado con algo de variación hacia el ámbar."""
import sys
import numpy as np
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert("RGBA")
a = np.asarray(im).astype(np.float32) / 255.0
rgb, alpha = a[..., :3], a[..., 3:]
lum = (rgb * np.array([0.2126, 0.7152, 0.0722])).sum(-1, keepdims=True)
r, g, b = rgb[..., 0:1], rgb[..., 1:2], rgb[..., 2:3]
# only leaves (green-dominant) and berries (red-dominant) change; bark and stems keep their colour
leaf = np.clip((g - np.maximum(r, b)) * 12, 0, 1)
berry = np.clip((r - np.maximum(g, b) * 1.25) * 8, 0, 1)
mask = np.maximum(leaf, berry)
lum = np.clip((lum - lum[mask[..., 0] > 0.5].mean()) * 1.1 + 0.84, 0, 1)   # re-centre: gold reads bright
gold = np.array([1.00, 0.90, 0.28])    # Cassia fistula: lemon gold, not mustard
amber = np.array([1.00, 0.74, 0.14])
# a little per-texel variation from the original green/red balance, so the canopy isn't flat
v = np.clip((rgb[..., 0:1] - rgb[..., 1:2]) * 2.5 + 0.5, 0, 1)
tint = gold * (1 - v) + amber * v
out = np.clip(lum * tint * 1.08, 0, 1) * mask + rgb * (1 - mask)
Image.fromarray((np.concatenate([out, alpha], -1) * 255).astype(np.uint8), "RGBA").save(dst)
print("ok", dst)
