"""Fase 2: comprime los pases de una estación para el sitio.
    python tools/lab/encode.py mesa
Lee ../lab-src/render/<station>/ y escribe assets/lab/<station>/:
  <station>-1920.webp, <station>-960.webp   imagen (escritorio / celular)
  <station>-depth.webp                       profundidad a 960 px, cerca = blanco, suavizada
  <station>.json                             esquinas de la hoja y metadatos del render
Presupuesto (plan, Fase 3): <= 400 KB escritorio, <= 150 KB celular."""
import sys, json, pathlib
import numpy as np, OpenEXR
from PIL import Image, ImageFilter
ROOT = pathlib.Path(__file__).resolve().parents[2]
st = sys.argv[1] if len(sys.argv) > 1 else "mesa"
src = ROOT.parent / "lab-src" / "render" / st
dst = ROOT / "assets" / "lab" / st
dst.mkdir(parents=True, exist_ok=True)

beauty = Image.open(src / "beauty_0001.png").convert("RGB")
for w, q in ((1920, 88), (960, 84)):
    im = beauty if beauty.width == w else beauty.resize((w, round(beauty.height * w / beauty.width)), Image.LANCZOS)
    im.save(dst / f"{st}-{w}.webp", "WEBP", quality=q, method=6)

with OpenEXR.File(str(src / "depth_0001.exr")) as f:
    ch = f.channels()
    key = next(k for k in ("V", "Y", "R", "RGB", "RGBA") if k in ch)
    z = np.asarray(ch[key].pixels, dtype=np.float32)
    if z.ndim == 3:
        z = z[..., 0]
z = np.clip(np.nan_to_num(z), 0, 1)
d = Image.fromarray((z * 255).astype(np.uint8), "L").resize((960, 540), Image.BILINEAR)
# Grow near edges a little, then soften: the shader samples depth beside each pixel,
# and a hard step tears the image at object silhouettes.
d = d.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2.5))
d.save(dst / f"{st}-depth.webp", "WEBP", quality=88, method=6)

meta = json.loads((src / "corners.json").read_text())
# Parallax focus: mean depth under the sheet, so the paper holds still and the DOM stays on it
mask_f = src / "mask_0001.png"
mask = np.asarray(Image.open(mask_f).convert("L"), dtype=np.float32) / 255 if mask_f.exists() else None
if mask is not None and mask.shape == z.shape:
    meta["focus"] = round(float((z * mask).sum() / max(mask.sum(), 1)), 4)
(dst / f"{st}.json").write_text(json.dumps(meta, separators=(",", ":")))
for f in sorted(dst.iterdir()):
    print(f"{f.name:22} {f.stat().st_size / 1024:7.1f} KB")
