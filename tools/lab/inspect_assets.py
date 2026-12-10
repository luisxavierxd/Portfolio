# blender -b -P inspect_assets.py : imprime las dimensiones (m) de cada modelo descargado
import bpy, pathlib, mathutils
root = pathlib.Path(bpy.path.abspath("//")).parent if bpy.data.filepath else pathlib.Path(__file__).resolve().parents[3] / "lab-src" / "assets"
for d in sorted(root.iterdir()):
    g = next(d.glob("*.gltf"), None)
    if not g: continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(g))
    pts = [o.matrix_world @ mathutils.Vector(c) for o in bpy.context.scene.objects if o.type == "MESH" for c in o.bound_box]
    mn = mathutils.Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = mathutils.Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    print("DIM", d.name, tuple(round(v, 3) for v in (mx - mn)), "min", tuple(round(v, 3) for v in mn))
