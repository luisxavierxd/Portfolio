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
NAME = arg("--name", "terrain_valley")   # e.g. terrain_valley_col for the collision proxy
SIZE = 7000.0
LAKE_R = 320.0
LAKE_DEPTH = 9.0
OUT = pathlib.Path(__file__).resolve().parents[3] / "lab-src" / "ue"
OUT.mkdir(parents=True, exist_ok=True)

def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)

off = Vector((SEED * 11.1, SEED * 5.7, 0))
WATER_Z = -0.6

def lake_r(ang):
    """Irregular shoreline: low-frequency noise around the rim, plus one long bay to the north-east
    and a shallower cove to the south, so the lake never reads as a circle."""
    c, s_ = math.cos(ang), math.sin(ang)
    wob = noise.fractal(Vector((c * 1.6 + 3, s_ * 1.6 + 3, SEED)), 0.55, 2.0, 4) * 0.28
    bay = 0.55 * math.exp(-((math.atan2(math.sin(ang - 0.7), math.cos(ang - 0.7))) / 0.32) ** 2)
    cove = 0.22 * math.exp(-((math.atan2(math.sin(ang + 1.9), math.cos(ang + 1.9))) / 0.25) ** 2)
    return LAKE_R * (1 + wob + bay + cove)

def height(x, y):
    r = math.hypot(x, y)
    R = lake_r(math.atan2(y, x))
    p = Vector((x, y, 0)) * 0.001 + off
    # wobble the ring so it isn't a perfect circle
    wob = noise.noise(Vector((math.cos(math.atan2(y, x)) * 2, math.sin(math.atan2(y, x)) * 2, SEED))) * 380
    rr = r + wob
    floor = noise.fractal(p * 4.0, 0.55, 2.0, 4) * 2.5 * smooth(R + 30, R + 200, r)
    slopes = smooth(R + 80, 1400, rr) ** 1.6 * 160 + noise.fractal(p * 2.5 + Vector((3, 3, 0)), 0.5, 2.0, 5) * 25 * smooth(500, 1200, rr)
    # 9 octaves: detail down to a few metres. With 6 the finest crease was ~27 m apart and the
    # faces between creases were flat planes, which reads as low-poly from any distance.
    ridge = noise.ridged_multi_fractal(p * 0.9 + Vector((7, 1, 0)), 1.0, 2.1, 9, 1.0, 2.0)
    mount = smooth(1100, 2000, rr)
    ring = mount * (1 - smooth(2900, 3400, rr) * 0.35) * (ridge * 560 + 180)
    # fine erosion-like breakup on the range only (gullies, ledges), 8-60 m wavelengths
    ring += mount * (noise.fractal(p * 18.0 + Vector((1, 7, 0)), 0.6, 2.2, 5) * 9.0
                     + abs(noise.noise(p * 45.0)) * 3.5)
    # a clean step through the waterline: bed at -LAKE_DEPTH, bank rising to +0.4 m within 25 m
    basin = -LAKE_DEPTH * (1 - smooth(R * 0.55, R, r))
    shore = -1.6 * (1 - smooth(R - 5, R + 25, r)) + 0.4 * smooth(R, R + 25, r)
    z = floor + slopes + ring + basin + shore
    # outside the lake no ground may dip under the water: no stray puddles in the meadow
    if r > R + 30:
        z = max(z, WATER_Z + 0.3 + 0.5 * smooth(R + 30, R + 120, r))
    return z

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=RES, y_subdivisions=RES, size=SIZE, location=(0, 0, 0))
obj = bpy.context.object
obj.name = "SM_Valley"
for v in obj.data.vertices:
    v.co.z = height(v.co.x, v.co.y)
obj.data.update()
bpy.ops.object.shade_smooth()
bpy.ops.export_scene.fbx(filepath=str(OUT / f"{NAME}.fbx"), use_selection=True, apply_unit_scale=True,
                         axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE")
# camera: on the west bank, 18 m back from where the ground clears the water by 35 cm
cr = LAKE_R * 0.5
while height(-cr, 0) < WATER_Z + 0.35:
    cr += 1.0
cam_x = -(cr + 18)
meta = {"lake_radius_m": LAKE_R, "water_z_m": WATER_Z, "camera": [cam_x, 0, height(cam_x, 0)],
        "lake_extent_m": max(lake_r(a / 50 * math.tau) for a in range(50)) + 60}
if NAME == "terrain_valley":
    (OUT / "valley.json").write_text(json.dumps(meta, indent=1))
print("DONE", meta)
