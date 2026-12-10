"""Terreno del exterior, generado en Blender y exportado para Unreal (malla Nanite):

    blender -b -P tools/ue/terrain_blender.py -- [--res 1024] [--seed 4]

Un campo de alturas de 8 x 8 km con la cámara en el origen mirando a +X:
  - cerca (< 150 m): pradera casi plana con ondulaciones suaves, donde va el follaje denso;
  - media distancia: lomas redondas que suben poco a poco;
  - fondo (> 1.5 km, en el arco frente a la cámara): cordillera con crestas (ridged multifractal).
Sale en ../lab-src/ue/terrain.fbx (unidades en metros; Unreal lo importa a cm).
"""
import bpy, sys, math, pathlib
from mathutils import noise, Vector

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(n, d): return ARGS[ARGS.index(n) + 1] if n in ARGS else d
RES = int(arg("--res", "1024"))
SEED = int(arg("--seed", "4"))
SIZE = 8000.0
OUT = pathlib.Path(__file__).resolve().parents[3] / "lab-src" / "ue"
OUT.mkdir(parents=True, exist_ok=True)

def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)

off = Vector((SEED * 13.7, SEED * 7.3, 0))
def height(x, y):
    r = math.hypot(x, y)
    ang = math.atan2(y, x)                       # 0 = straight ahead
    front = max(0.0, math.cos(ang)) ** 0.6       # mountains rise in front, gentler behind
    p = Vector((x, y, 0)) * 0.001 + off
    rolling = noise.fractal(p * 3.0, 0.6, 2.0, 4) * 6.0 * smooth(20, 200, r)
    hills = (noise.fractal(p * 2.2 + Vector((5, 1, 0)), 0.5, 2.0, 5) * 0.5 + 0.5) * 140.0 * smooth(70, 450, r)
    ridges = noise.ridged_multi_fractal(p * 0.7 + Vector((2, 9, 0)), 1.0, 2.1, 6, 1.0, 2.0) * 640.0
    mountains = ridges * smooth(650, 1700, r) * (0.3 + 0.7 * front)
    return rolling + hills + mountains

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=RES, y_subdivisions=RES, size=SIZE, location=(0, 0, 0))
obj = bpy.context.object
obj.name = "SM_Terrain"
me = obj.data
for v in me.vertices:
    v.co.z = height(v.co.x, v.co.y)
me.update()
bpy.ops.object.shade_smooth()
bpy.ops.export_scene.fbx(filepath=str(OUT / "terrain.fbx"), use_selection=True, apply_unit_scale=True,
                         global_scale=1.0, axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE")
print("DONE", OUT / "terrain.fbx", "center height", round(height(0, 0), 2))
