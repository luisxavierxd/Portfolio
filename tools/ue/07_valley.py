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

# --- water material: deep teal, two panning ripple layers, roughness that grows with distance ---
NORMAL_PNG = "E:/Portfolio/lab-src/tex/T_LakeRipples_N.png"   # tools/ue/water_normal.py
if not L.does_asset_exist("/Game/Lab/Textures/T_LakeRipples_N"):
    t = unreal.AssetImportTask()
    t.filename = NORMAL_PNG
    t.destination_path = "/Game/Lab/Textures"
    t.automated = True
    t.save = True
    at.import_asset_tasks([t])
import time
for _ in range(120):
    ntex = unreal.load_asset("/Game/Lab/Textures/T_LakeRipples_N")
    if ntex:
        break
    time.sleep(0.5)
ntex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
ntex.set_editor_property("srgb", False)
L.save_asset(ntex.get_path_name())

MP = "/Game/Lab/Materials/M_Lake"
if L.does_asset_exist(MP):
    mat = unreal.load_asset(MP)
    ME.delete_all_material_expressions(mat)
else:
    mat = at.create_asset("M_Lake", "/Game/Lab/Materials", unreal.Material, unreal.MaterialFactoryNew())
def X(cls, x, y):
    return ME.create_material_expression(mat, cls, x, y)
def C(v, x, y):
    n = X(unreal.MaterialExpressionConstant, x, y); n.set_editor_property("r", v); return n
def V(r, g, b, x, y):
    n = X(unreal.MaterialExpressionConstant3Vector, x, y); n.set_editor_property("constant", unreal.LinearColor(r, g, b, 1)); return n
def link(a, ap, b, bp):
    ME.connect_material_expressions(a, ap, b, bp)

# world-space UVs so the ripples keep their size whatever the plane's scale
wp = X(unreal.MaterialExpressionWorldPosition, -1600, 0)
xy = X(unreal.MaterialExpressionComponentMask, -1400, 0)
xy.set_editor_property("r", True); xy.set_editor_property("g", True); xy.set_editor_property("b", False)
link(wp, "", xy, "")
layers = []
for i, (scale, speed) in enumerate(((1 / 900.0, (0.012, 0.007)), (1 / 340.0, (-0.009, 0.015)))):
    uv = X(unreal.MaterialExpressionMultiply, -1200, i * 300)
    link(xy, "", uv, "A"); link(C(scale, -1400, 200 + i * 300), "", uv, "B")
    pan = X(unreal.MaterialExpressionPanner, -1000, i * 300)
    pan.set_editor_property("speed_x", speed[0]); pan.set_editor_property("speed_y", speed[1])
    link(uv, "", pan, "Coordinate")
    smp = X(unreal.MaterialExpressionTextureSample, -800, i * 300)
    smp.set_editor_property("texture", ntex)
    smp.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    link(pan, "", smp, "UVs")
    layers.append(smp)
add = X(unreal.MaterialExpressionAdd, -600, 150)
link(layers[0], "RGB", add, "A"); link(layers[1], "RGB", add, "B")
blend = X(unreal.MaterialExpressionNormalize, -450, 150)
link(add, "", blend, "")
# calmer ripples far away (they'd alias into noise): flatten toward (0,0,1) with distance
dist = X(unreal.MaterialExpressionPixelDepth, -800, 650)
far = X(unreal.MaterialExpressionSmoothStep, -600, 650)
far.set_editor_property("const_min", 3000.0); far.set_editor_property("const_max", 60000.0)
link(dist, "", far, "Value")
flatn = X(unreal.MaterialExpressionLinearInterpolate, -300, 300)
link(blend, "", flatn, "A"); link(V(0, 0, 1, -550, 450), "", flatn, "B")
fl = X(unreal.MaterialExpressionMultiply, -450, 650); link(far, "", fl, "A"); link(C(0.7, -600, 800), "", fl, "B")
link(fl, "", flatn, "Alpha")
ME.connect_material_property(flatn, "", unreal.MaterialProperty.MP_NORMAL)

# colour: dark teal at the centre, a touch lighter and greener toward the banks
fres = X(unreal.MaterialExpressionFresnel, -550, -350)
col = X(unreal.MaterialExpressionLinearInterpolate, -300, -300)
link(V(0.018, 0.045, 0.045, -550, -550), "", col, "A"); link(V(0.006, 0.016, 0.022, -550, -450), "", col, "B"); link(fres, "", col, "Alpha")
ME.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
rough = X(unreal.MaterialExpressionLinearInterpolate, -300, 800)
link(C(0.06, -550, 900), "", rough, "A"); link(C(0.16, -550, 1000), "", rough, "B"); link(far, "", rough, "Alpha")
ME.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
ME.connect_material_property(C(0.5, -300, 1100), "", unreal.MaterialProperty.MP_SPECULAR)
ME.recompile_material(mat)
L.save_asset(MP)

plane = unreal.load_asset("/Engine/BasicShapes/Plane")
lake = eas.spawn_actor_from_object(plane, unreal.Vector(0, 0, WATER_Z))
lake.set_actor_label("Lake")
s = (meta.get("lake_extent_m", LAKE_R / 100) * 100 * 2.2) / 100.0   # covers the bay too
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
