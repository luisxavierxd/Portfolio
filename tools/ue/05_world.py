"""Unreal 5.8 · exterior, paso 5: el mundo 3D (sustituye al HDRI).
- Importa ../lab-src/ue/terrain.fbx (tools/ue/terrain_blender.py) como malla Nanite.
- M_Terrain: material pictórico, no fotográfico: pradera verde intensa, roca lila grisácea
  en las pendientes, nieve arriba; variación por ruido para que no se vea plano.
- Cielo físico: SkyAtmosphere + nubes volumétricas + sol bajo de hora dorada + SkyLight en
  tiempo real + neblina con volumen; gradación cálida y un poco más saturada (fantasía suave).
"""
import unreal

L = unreal.EditorAssetLibrary
ME = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
FBX = "E:/Portfolio/lab-src/ue/terrain.fbx"

# --- terrain mesh ------------------------------------------------------------------
if L.does_asset_exist("/Game/Lab/Terrain/SM_Terrain") and globals().get("REIMPORT"):
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == "Terrain":
            eas.destroy_actor(a)
    L.delete_asset("/Game/Lab/Terrain/SM_Terrain")
if not L.does_asset_exist("/Game/Lab/Terrain/SM_Terrain"):
    t = unreal.AssetImportTask()
    t.filename = FBX
    t.destination_path = "/Game/Lab/Terrain"
    t.destination_name = "SM_Terrain"
    t.automated = True
    t.save = True
    t.replace_existing = True
    at.import_asset_tasks([t])
# Interchange imports asynchronously in 5.8: wait for the asset before touching it
import time
for _ in range(240):
    mesh = unreal.load_asset("/Game/Lab/Terrain/SM_Terrain")
    if mesh:
        break
    time.sleep(0.5)  # wait for the async import
ns = mesh.get_editor_property("nanite_settings")
ns.enabled = True
mesh.set_editor_property("nanite_settings", ns)
bs = mesh.get_editor_property("body_setup")
if bs:
    bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
L.save_asset(mesh.get_path_name())

# --- painterly terrain material -----------------------------------------------------
MP = "/Game/Lab/Materials/M_Terrain"
if L.does_asset_exist(MP):
    mat = unreal.load_asset(MP)          # referenced by the terrain: rebuild in place
    ME.delete_all_material_expressions(mat)
else:
    mat = at.create_asset("M_Terrain", "/Game/Lab/Materials", unreal.Material, unreal.MaterialFactoryNew())
def node(cls, x, y):
    return ME.create_material_expression(mat, cls, x, y)
def rgb(r, g, b, x, y):
    n = node(unreal.MaterialExpressionConstant3Vector, x, y)
    n.set_editor_property("constant", unreal.LinearColor(r, g, b, 1))
    return n
def const(v, x, y):
    n = node(unreal.MaterialExpressionConstant, x, y)
    n.set_editor_property("r", v)
    return n
def lerp(a, b, alpha, x, y):
    n = node(unreal.MaterialExpressionLinearInterpolate, x, y)
    ME.connect_material_expressions(a, "", n, "A")
    ME.connect_material_expressions(b, "", n, "B")
    ME.connect_material_expressions(alpha, "", n, "Alpha")
    return n

wp = node(unreal.MaterialExpressionWorldPosition, -1400, 0)
nrm = node(unreal.MaterialExpressionVertexNormalWS, -1400, 300)
up = node(unreal.MaterialExpressionComponentMask, -1200, 300)
up.set_editor_property("r", False); up.set_editor_property("g", False); up.set_editor_property("b", True)
ME.connect_material_expressions(nrm, "", up, "")
hz = node(unreal.MaterialExpressionComponentMask, -1200, 0)
hz.set_editor_property("r", False); hz.set_editor_property("g", False); hz.set_editor_property("b", True)
ME.connect_material_expressions(wp, "", hz, "")

# variation noise over the meadow (large patches of lighter, yellower grass)
nz = node(unreal.MaterialExpressionNoise, -1200, -300)
nz.set_editor_property("scale", 0.00012)
nz.set_editor_property("levels", 4)
nz.set_editor_property("output_min", 0.0)
ME.connect_material_expressions(wp, "", nz, "Position")

grass_a = rgb(0.06, 0.22, 0.03, -900, -500)    # deep lush green
grass_b = rgb(0.24, 0.36, 0.05, -900, -400)    # sunny yellow-green
grass = lerp(grass_a, grass_b, nz, -700, -450)
rock = rgb(0.10, 0.095, 0.12, -900, -200)      # dark violet-grey rock (reads light in sun)
snow = rgb(0.95, 0.93, 0.98, -900, -100)

slope = node(unreal.MaterialExpressionSmoothStep, -900, 300)   # 1 on flat ground
ME.connect_material_expressions(up, "", slope, "Value")
slope.set_editor_property("const_min", 0.72)
slope.set_editor_property("const_max", 0.86)
land = lerp(rock, grass, slope, -500, -300)

snowline = node(unreal.MaterialExpressionSmoothStep, -900, 100)   # cm: snow from ~330 m up
ME.connect_material_expressions(hz, "", snowline, "Value")
snowline.set_editor_property("const_min", 52000.0)
snowline.set_editor_property("const_max", 60000.0)
snow_flat = node(unreal.MaterialExpressionMultiply, -700, 150)
ME.connect_material_expressions(snowline, "", snow_flat, "A")
ME.connect_material_expressions(slope, "", snow_flat, "B")
base = lerp(land, snow, snow_flat, -300, -200)
ME.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
ME.connect_material_property(const(0.92, -300, 100), "", unreal.MaterialProperty.MP_ROUGHNESS)
ME.recompile_material(mat)
L.save_asset(MP)
mesh.set_material(0, mat)
L.save_asset(mesh.get_path_name())

# --- replace the HDRI with a physical sky --------------------------------------------
for a in eas.get_all_level_actors():
    lab = a.get_actor_label()
    if lab.startswith(("HDRI_", "Sun", "Sky", "Clouds", "Fog", "Terrain", "PP")):
        eas.destroy_actor(a)

terr = eas.spawn_actor_from_object(mesh, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
terr.set_actor_label("Terrain")

sun = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 1000), unreal.Rotator(roll=0, pitch=-5, yaw=32))   # low, front-right: backlit meadow, glowing canopies
sun.set_actor_label("Sun")
lc = sun.light_component
lc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
lc.set_editor_property("intensity", 9.0)
lc.set_editor_property("atmosphere_sun_light", True)
lc.set_editor_property("light_color", unreal.Color(255, 226, 180, 255))
lc.set_editor_property("enable_light_shaft_bloom", True)

sky = eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
sky.set_actor_label("SkyAtmosphere")
sl = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 500))
sl.set_actor_label("SkyLight")
slc = sl.light_component
slc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
slc.set_editor_property("real_time_capture", True)
clouds = eas.spawn_actor_from_class(unreal.VolumetricCloud, unreal.Vector(0, 0, 0))
clouds.set_actor_label("Clouds")
fog = eas.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))
fog.set_actor_label("Fog")
fc = fog.component
fc.set_editor_property("fog_density", 0.0035)
fc.set_editor_property("fog_height_falloff", 0.08)
fc.set_editor_property("enable_volumetric_fog", True)
fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.55, 0.62, 0.78, 1))

ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
ppv.set_actor_label("PP")
ppv.set_editor_property("unbound", True)
s = ppv.get_editor_property("settings")
s.override_auto_exposure_method = True
s.auto_exposure_method = unreal.AutoExposureMethod.AEM_MANUAL
s.override_auto_exposure_bias = True
s.auto_exposure_bias = 11.0
s.override_color_saturation = True
s.color_saturation = unreal.Vector4(1.12, 1.12, 1.12, 1.0)
s.override_color_gain = True
s.color_gain = unreal.Vector4(1.04, 1.0, 0.94, 1.0)          # warm
s.override_bloom_intensity = True
s.bloom_intensity = 0.9
s.override_white_temp = True
s.white_temp = 5600.0
ppv.set_editor_property("settings", s)

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("world done")
