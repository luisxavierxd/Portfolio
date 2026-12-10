"""Mapa de normales de ondas para el lago, repetible (sin costuras), con Python + numpy:
    python tools/ue/water_normal.py <salida.png> [tam=1024]
Ruido espectral: muchas ondas de distinta longitud y dirección (más energía en las largas),
convertido a normales. Se usa dos veces en el material, desplazándose en direcciones distintas."""
import sys
import numpy as np
from PIL import Image

out = sys.argv[1]
N = int(sys.argv[2]) if len(sys.argv) > 2 else 1024
rng = np.random.default_rng(3)
kx = np.fft.fftfreq(N)[:, None] * N
ky = np.fft.fftfreq(N)[None, :] * N
k = np.hypot(kx, ky)
k[0, 0] = 1
spec = (rng.normal(size=(N, N)) + 1j * rng.normal(size=(N, N))) * k ** -1.6
spec[k < 2] = 0          # no tile-sized swell
spec[k > N / 6] = 0      # no sub-pixel noise
h = np.real(np.fft.ifft2(spec))
h /= np.abs(h).max()
gy, gx = np.gradient(h)
strength = N / 48.0
nx, ny, nz = -gx * strength, -gy * strength, np.ones_like(h)
l = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
n = np.stack([nx / l, ny / l, nz / l], -1)
Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8), "RGB").save(out)
print("ok", out)
