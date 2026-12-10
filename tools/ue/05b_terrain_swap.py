"""Unreal 5.8 · reemplaza el terreno por una versión nueva de terrain.fbx sin borrar la anterior
(borrar un asset referenciado deja el paquete corrupto). Importa como SM_Terrain_<VER>, activa
Nanite con el subsistema (eso sí reconstruye la malla), colisión compleja, M_Terrain, y cambia la
malla del actor "Terrain". Uso: VER = "valley1"; FBX = "E:/.../terrain_valley.fbx" antes de ejecutar."""
import unreal, time
VER = globals().get("VER", "v2")
FBX = globals().get("FBX", "E:/Portfolio/lab-src/ue/terrain.fbx")
L = unreal.EditorAssetLibrary
name = f"SM_Terrain_{VER}"
path = f"/Game/Lab/Terrain/{name}"
if not L.does_asset_exist(path):
    t = unreal.AssetImportTask()
    t.filename = FBX
    t.destination_path = "/Game/Lab/Terrain"
    t.destination_name = name
    t.automated = True
    t.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
mesh = None
for _ in range(600):
    mesh = unreal.load_asset(path)
    if mesh:
        break
    time.sleep(0.5)
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
ns = mesh.get_editor_property("nanite_settings")
ns.enabled = True
ns.keep_percent_triangles = 1.0
# Collision is built from the Nanite fallback: keep it full resolution, or traces (PCG
# included) land on a coarse surface up to half a metre off the rendered one and bury the grass.
ns.fallback_percent_triangles = 1.0
ns.fallback_relative_error = 0.0
sms.set_nanite_settings(mesh, ns, apply_changes=True)
# The first build (Nanite just enabled) still bakes collision from an automatic, coarse fallback:
# metres off on a 7 km terrain. A second build with the fallback pinned to 100 % fixes it.
ns = mesh.get_editor_property("nanite_settings")
ns.fallback_percent_triangles = 1.0
ns.fallback_relative_error = 0.0
sms.set_nanite_settings(mesh, ns, apply_changes=True)
bs = mesh.get_editor_property("body_setup")
bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
mesh.set_material(0, unreal.load_asset("/Game/Lab/Materials/M_Terrain"))
L.save_asset(path)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
terr = next(a for a in eas.get_all_level_actors() if a.get_actor_label() == "Terrain")
terr.static_mesh_component.set_static_mesh(mesh)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("terrain", name, "verts", sms.get_number_verts(mesh, 0), "nanite", mesh.get_editor_property("nanite_settings").enabled)
