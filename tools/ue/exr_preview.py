"""PNG desde un render EXR de Movie Render Queue (capa RGBA, luz lineal), con la curva de tono
ACES (aprox. Narkowicz) y sRGB, como se ve en el editor.
    python exr_preview.py in.exr out.png [ancho] [ev]"""
import sys, numpy as np, OpenEXR
from PIL import Image
ch = OpenEXR.File(sys.argv[1]).channels()
x = np.asarray(ch["RGBA"].pixels)[..., :3].astype(np.float32) * 2 ** float(sys.argv[4] if len(sys.argv) > 4 else 0)
a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
y = np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1)
y = np.where(y <= 0.0031308, 12.92 * y, 1.055 * np.power(y, 1 / 2.4) - 0.055)
im = Image.fromarray((y * 255).astype(np.uint8))
if len(sys.argv) > 3 and int(sys.argv[3]) > 0:
    w = int(sys.argv[3]); im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
im.save(sys.argv[2]); print("linear mean", float(x.mean()))
