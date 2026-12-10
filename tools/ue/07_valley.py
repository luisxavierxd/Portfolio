"""Unreal 5.8 · exterior, paso 7: el valle escondido (lago, cámara, luz con rayos).
Requiere el terreno del valle (05b_terrain_swap.py con terrain_valley.fbx).
- Quita el follaje y los árboles del paisaje anterior (los siembra PCG en el paso 8).
- Lago: un plano a la cota del agua con un material de agua oscura y espejada (refleja el bosque
  con Lumen), un poco teñido de verde-azul.
- Cámara en la orilla oeste, a ras de agua, mirando al este por encima del lago.
- Luz: sol bajo detrás del bosque (contraluz) + neblina volumétrica con dispersión fuerte, para que
  se vean los haces de luz entre las copas.
"""
import unreal, json

L = unreal.EditorAssetLibrary
ME = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
meta = json.loads(open("E:/Portfolio/lab-src/ue/valley.json", encoding="utf-8").read())
WATER_Z = meta["water_z_m"] * 100
LAKE_R = meta["lake_radius_m"] * 100

# --- clear the previous landscape's foliage and trees -----------------------------------
for p in L.list_assets("/Game/Fab/", recursive=True) + L.list_assets("/Game/PN_MeadowFlowers/", recursive=True):
    if str(L.find_asset_data(p).asset_class_path.asset_name) == "FoliageType_InstancedStaticMesh":
        unreal.InstancedFoliageActor.remove_all_instances(world, unreal.load_asset(p.split(".")[0]))
for a in eas.get_all_level_actors():
    if a.get_actor_label().startswith(("LluviaDeOro", "Lake")):
        eas.destroy_actor(a)

# --- water material --------------------------------------------------------------------
MP = "/Game/Lab/Materials/M_Lake"
if L.does_asset_exist(MP):
    mat = unreal.load_asset(MP)
    ME.delete_all_material_expressions(mat)
else:
    mat = at.create_asset("M_Lake", "/Game/Lab/Materials", unreal.Material, unreal.MaterialFactoryNew())
col = ME.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -400, 0)
col.set_editor_property("constant", unreal.LinearColor(0.012, 0.035, 0.04, 1))
rough = ME.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 200)
rough.set_editor_property("r", 0.03)
spec = ME.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 300)
spec.set_editor_property("r", 1.0)
ME.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
ME.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
ME.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
ME.recompile_material(mat)
L.save_asset(MP)

plane = unreal.load_asset("/Engine/BasicShapes/Plane")
lake = eas.spawn_actor_from_object(plane, unreal.Vector(0, 0, WATER_Z))
lake.set_actor_label("Lake")
s = (LAKE_R * 2.3) / 100.0
lake.set_actor_scale3d(unreal.Vector(s, s, 1))
lake.static_mesh_component.set_material(0, mat)
lake.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)

# --- camera on the west shore ---------------------------------------------------------------
cx, cy, cz = (v * 100 for v in meta["camera"])
cam = next(a for a in eas.get_all_level_actors() if a.get_actor_label() == "Station_Exterior")
cam.set_actor_location(unreal.Vector(cx, cy, cz + 40), False, False)
cam.set_actor_rotation(unreal.Rotator(roll=0, pitch=4, yaw=0), False)

# --- light: low sun behind the forest, volumetric fog for the shafts ------------------------
A = {a.get_actor_label(): a for a in eas.get_all_level_actors()}
sun = A["Sun"]
sun.set_actor_rotation(unreal.Rotator(roll=0, pitch=-7, yaw=168), False)   # from the far (east) side, a little right
lc = sun.light_component
lc.set_editor_property("intensity", 10.0)
lc.set_light_color(unreal.LinearColor(1.0, 0.78, 0.52, 1))
lc.set_editor_property("volumetric_scattering_intensity", 4.0)
lc.set_editor_property("enable_light_shaft_bloom", True)
lc.set_editor_property("bloom_scale", 0.4)
fc = A["Fog"].component
fc.set_editor_property("fog_density", 0.004)
fc.set_editor_property("fog_height_falloff", 0.25)
fc.set_editor_property("enable_volumetric_fog", True)
fc.set_editor_property("volumetric_fog_scattering_distribution", 0.85)   # forward scatter: bright toward the sun
fc.set_editor_property("volumetric_fog_extinction_scale", 1.0)
fc.set_editor_property("volumetric_fog_distance", 25000.0)

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("valley set: water z", WATER_Z, "camera", (cx, cy, cz))
