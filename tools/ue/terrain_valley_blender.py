"""Terreno "el valle escondido", en Blender, para Unreal:

    blender -b -P tools/ue/terrain_valley_blender.py -- [--res 2048] [--seed 7]

Un anillo de montañas (radio ~1.3–2.6 km) encierra un valle; en el centro, una cuenca para el
lago (radio ~320 m, 9 m de profundidad). El fondo del valle sube suave hacia las laderas, donde
irá el bosque de lluvias de oro. La cámara va en la orilla oeste, mirando al este sobre el lago.
Sale en ../lab-src/ue/terrain_valley.fbx (metros) y escribe la cota del agua en valley.json.
"""
import bpy, sys, math, json, pathlib
from mathutils import noise, Vector

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(n, d): return ARGS[ARGS.index(n) + 1] if n in ARGS else d
RES = int(arg("--res", "2048"))
SEED = int(arg("--seed", "7"))
SIZE = 7000.0
LAKE_R = 320.0
LAKE_DEPTH = 9.0
OUT = pathlib.Path(__file__).resolve().parents[3] / "lab-src" / "ue"
OUT.mkdir(parents=True, exist_ok=True)

def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)

off = Vector((SEED * 11.1, SEED * 5.7, 0))
def height(x, y):
    r = math.hypot(x, y)
    p = Vector((x, y, 0)) * 0.001 + off
    # wobble the ring so it isn't a perfect circle
    wob = noise.noise(Vector((math.cos(math.atan2(y, x)) * 2, math.sin(math.atan2(y, x)) * 2, SEED))) * 380
    rr = r + wob
    floor = noise.fractal(p * 4.0, 0.55, 2.0, 4) * 2.5 * smooth(LAKE_R + 30, LAKE_R + 200, r)
    slopes = smooth(LAKE_R + 80, 1400, rr) ** 1.6 * 160 + noise.fractal(p * 2.5 + Vector((3, 3, 0)), 0.5, 2.0, 5) * 25 * smooth(500, 1200, rr)
    ridge = noise.ridged_multi_fractal(p * 0.9 + Vector((7, 1, 0)), 1.0, 2.1, 6, 1.0, 2.0)
    ring = smooth(1100, 2000, rr) * (1 - smooth(2900, 3400, rr) * 0.35) * (ridge * 560 + 180)
    basin = -LAKE_DEPTH * (1 - smooth(LAKE_R * 0.55, LAKE_R, r))
    shore = -1.2 * (1 - smooth(LAKE_R, LAKE_R + 40, r))
    return floor + slopes + ring + basin + shore

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=RES, y_subdivisions=RES, size=SIZE, location=(0, 0, 0))
obj = bpy.context.object
obj.name = "SM_Valley"
for v in obj.data.vertices:
    v.co.z = height(v.co.x, v.co.y)
obj.data.update()
bpy.ops.object.shade_smooth()
bpy.ops.export_scene.fbx(filepath=str(OUT / "terrain_valley.fbx"), use_selection=True, apply_unit_scale=True,
                         axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE")
# measured in Unreal: the ground stays under -0.5 m out to ~420 m, so the water sits lower
meta = {"lake_radius_m": LAKE_R, "water_z_m": -1.1, "camera": [-385.0, 0, -0.55]}
(OUT / "valley.json").write_text(json.dumps(meta, indent=1))
print("DONE", meta)
