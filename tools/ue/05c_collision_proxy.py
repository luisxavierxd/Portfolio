"""Colisión del terreno con una malla aparte (terrain_valley_col.fbx, 1024², sin Nanite).
Las mallas Nanite sacan su colisión de una versión simplificada que queda metros arriba o abajo
del suelo visible, y PCG (que siembra con rayos) deja pasto flotando o enterrado. Esta malla es
invisible, sólo colisiona; al terreno visible se le quita la colisión."""
import unreal, time
L = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
VER = globals().get("VER", "")
path = f"/Game/Lab/Terrain/SM_TerrainCollision{VER}"
if not L.does_asset_exist(path):
    t = unreal.AssetImportTask()
    t.filename = "E:/Portfolio/lab-src/ue/terrain_valley_col.fbx"
    t.destination_path = "/Game/Lab/Terrain"
    t.destination_name = f"SM_TerrainCollision{VER}"
    t.automated = True
    t.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
for _ in range(600):
    m = unreal.load_asset(path)
    if m:
        break
    time.sleep(0.5)
ns = m.get_editor_property("nanite_settings")
if ns.enabled:
    ns.enabled = False
    unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).set_nanite_settings(m, ns, apply_changes=True)
m.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
L.save_asset(path)
for a in eas.get_all_level_actors():
    if a.get_actor_label() == "TerrainCollision":
        eas.destroy_actor(a)
col = eas.spawn_actor_from_object(m, unreal.Vector(0, 0, 0))
col.set_actor_label("TerrainCollision")
c = col.static_mesh_component
# not hidden (PCG's ray hits skip hidden components): visible, but drawn in no pass at all
c.set_editor_property("render_in_main_pass", False)
c.set_editor_property("render_in_depth_pass", False)
c.set_editor_property("visible_in_ray_tracing", False)
c.set_editor_property("affect_distance_field_lighting", False)
c.set_editor_property("cast_shadow", False)
c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
terr = next(a for a in eas.get_all_level_actors() if a.get_actor_label() == "Terrain")
terr.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("collision proxy ready")
