"""Material del terreno (M_Terrain): pradera, roca en pendientes, nieve arriba.
Se reconstruye en sitio; lo usan todas las versiones del terreno. Los dos verdes del pasto son
casi iguales a propósito: vistos desde arriba, un contraste fuerte se lee como manchas."""
import unreal
L = unreal.EditorAssetLibrary
ME = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()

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
nz.set_editor_property("scale", 0.00004)   # broad, slow variation
nz.set_editor_property("levels", 4)
nz.set_editor_property("output_min", 0.0)
ME.connect_material_expressions(wp, "", nz, "Position")

grass_a = rgb(0.09, 0.19, 0.03, -900, -500)    # deep lush green
grass_b = rgb(0.13, 0.23, 0.035, -900, -400)   # close to grass_a: a hint of variation, not patches    # sunny yellow-green
grass = lerp(grass_a, grass_b, nz, -700, -450)
# --- rock: Poly Haven rock_face_03 (CC0), projected on three axes (no stretching on cliffs) ---
ROCK = "E:/Portfolio/lab-src/tex/rock"
def tex(name, normal=False):
    path = f"/Game/Lab/Textures/{name}"
    if not L.does_asset_exist(path):
        t = unreal.AssetImportTask()
        t.filename = f"{ROCK}/{name}.png"
        t.destination_path = "/Game/Lab/Textures"
        t.automated = True
        t.save = True
        at.import_asset_tasks([t])
    import time
    for _ in range(240):
        a = unreal.load_asset(path)
        if a:
            break
        time.sleep(0.5)
    if normal:
        a.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        a.set_editor_property("srgb", False)
        L.save_asset(path)
    return a
def world_aligned(func, texture, size_cm, x, y):
    f = node(unreal.MaterialExpressionMaterialFunctionCall, x, y)
    f.set_editor_property("material_function", unreal.load_asset(f"/Engine/Functions/Engine_MaterialFunctions01/Texturing/{func}"))
    to = node(unreal.MaterialExpressionTextureObject, x - 250, y)
    to.set_editor_property("texture", texture)
    ME.connect_material_expressions(to, "", f, "TextureObject")
    sz = node(unreal.MaterialExpressionConstant3Vector, x - 250, y + 120)
    sz.set_editor_property("constant", unreal.LinearColor(size_cm, size_cm, size_cm, 1))
    ME.connect_material_expressions(sz, "", f, "TextureSize")
    return f
# Anti-tiling: the same rock at two scales (18 m up close, 110 m far away) blended by distance,
# times a macro-noise brightness of a few hundred metres, so no two repeats look alike.
rock_near = world_aligned("WorldAlignedTexture", tex("T_Rock_D"), 1800.0, -1550, -450)
rock_far = world_aligned("WorldAlignedTexture", tex("T_Rock_D"), 11000.0, -1550, -250)
depth_px = node(unreal.MaterialExpressionPixelDepth, -1550, -50)
far_a = node(unreal.MaterialExpressionSmoothStep, -1350, -50)
far_a.set_editor_property("const_min", 3000.0)
far_a.set_editor_property("const_max", 40000.0)
ME.connect_material_expressions(depth_px, "", far_a, "Value")
rock_mix = node(unreal.MaterialExpressionLinearInterpolate, -1150, -350)
ME.connect_material_expressions(rock_near, "XYZ Texture", rock_mix, "A")
ME.connect_material_expressions(rock_far, "XYZ Texture", rock_mix, "B")
ME.connect_material_expressions(far_a, "", rock_mix, "Alpha")
macro = node(unreal.MaterialExpressionNoise, -1350, 100)
macro.set_editor_property("scale", 0.00003)
macro.set_editor_property("levels", 3)
macro.set_editor_property("output_min", 0.7)
macro.set_editor_property("output_max", 1.25)
ME.connect_material_expressions(wp, "", macro, "Position")
rock_tint = rgb(0.42, 0.40, 0.46, -1150, -120)          # darker, cool violet cast over the photo rock
tinted = node(unreal.MaterialExpressionMultiply, -1000, -300)
ME.connect_material_expressions(rock_mix, "", tinted, "A")
ME.connect_material_expressions(rock_tint, "", tinted, "B")
rock = node(unreal.MaterialExpressionMultiply, -950, -200)
ME.connect_material_expressions(tinted, "", rock, "A")
ME.connect_material_expressions(macro, "", rock, "B")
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
# rock relief: world-aligned normal where it's steep, flat elsewhere (grass/snow keep vertex normals)
rock_n = world_aligned("WorldAlignedNormal", tex("T_Rock_N", normal=True), 1800.0, -1150, 500)
flat_n = rgb(0, 0, 1, -800, 650)
rock_n_far = node(unreal.MaterialExpressionLinearInterpolate, -700, 500)
ME.connect_material_expressions(rock_n, "XYZ Texture", rock_n_far, "A")
ME.connect_material_expressions(flat_n, "", rock_n_far, "B")
ME.connect_material_expressions(far_a, "", rock_n_far, "Alpha")
nrm_l = lerp(rock_n_far, flat_n, slope, -400, 500)
ME.connect_material_property(nrm_l, "", unreal.MaterialProperty.MP_NORMAL)
ME.recompile_material(mat)
L.save_asset(MP)

