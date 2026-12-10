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

