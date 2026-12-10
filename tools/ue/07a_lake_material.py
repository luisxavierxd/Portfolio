"""Material del lago (M_Lake): Single Layer Water de Unreal — transparencia por absorción y
dispersión (orillas claras, fondo oscuro), refracción con las ondas y reflejos de Lumen.
Tres capas de ondas que se desplazan a distinta escala y velocidad. Se reconstruye en sitio."""
import unreal
L = unreal.EditorAssetLibrary
ME = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()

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
for i, (scale, speed) in enumerate(((1 / 2600.0, (0.010, 0.004)),     # broad slow swell
                                     (1 / 900.0, (0.030, 0.018)),      # mid ripples
                                     (1 / 300.0, (-0.026, 0.040)))):   # fast wind chop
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
add0 = X(unreal.MaterialExpressionAdd, -650, 100)
link(layers[0], "RGB", add0, "A"); link(layers[1], "RGB", add0, "B")
add = X(unreal.MaterialExpressionAdd, -600, 150)
link(add0, "", add, "A"); link(layers[2], "RGB", add, "B")
blend = X(unreal.MaterialExpressionNormalize, -450, 150)
link(add, "", blend, "")
# calmer ripples far away (they'd alias into noise): flatten toward (0,0,1) with distance
dist = X(unreal.MaterialExpressionPixelDepth, -800, 650)
far = X(unreal.MaterialExpressionSmoothStep, -600, 650)
far.set_editor_property("const_min", 3000.0); far.set_editor_property("const_max", 60000.0)
link(dist, "", far, "Value")
flatn = X(unreal.MaterialExpressionLinearInterpolate, -300, 300)
link(V(0, 0, 1, -550, 450), "", flatn, "B")
fl = X(unreal.MaterialExpressionMultiply, -450, 650); link(far, "", fl, "A"); link(C(0.7, -600, 800), "", fl, "B")
link(fl, "", flatn, "Alpha")
# ripples a bit stronger than the texture: scale XY before the final normalize
strong = X(unreal.MaterialExpressionMultiply, -380, 150)
link(blend, "", strong, "A"); link(V(1.6, 1.6, 1.0, -550, 250), "", strong, "B")
strongn = X(unreal.MaterialExpressionNormalize, -330, 200); link(strong, "", strongn, "")
link(strongn, "", flatn, "A")
ME.connect_material_property(flatn, "", unreal.MaterialProperty.MP_NORMAL)

# colour: dark teal at the centre, a touch lighter and greener toward the banks
fres = X(unreal.MaterialExpressionFresnel, -550, -350)
col = X(unreal.MaterialExpressionLinearInterpolate, -300, -300)
link(V(0.018, 0.045, 0.045, -550, -550), "", col, "A"); link(V(0.006, 0.016, 0.022, -550, -450), "", col, "B"); link(fres, "", col, "Alpha")
mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_SINGLE_LAYER_WATER)
mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
ME.connect_material_property(V(0.0, 0.0, 0.0, -300, -650), "", unreal.MaterialProperty.MP_BASE_COLOR)
slw = X(unreal.MaterialExpressionSingleLayerWaterMaterialOutput, 200, -300)
link(V(0.02, 0.06, 0.05, 0, -500), "", slw, "ScatteringCoefficients")     # faint green-teal glow
link(V(0.45, 0.12, 0.08, 0, -400), "", slw, "AbsorptionCoefficients")     # reds die first: clear shallows, dark teal depths
link(C(0.2, 0, -300), "", slw, "PhaseG")
link(C(1.0, 0, -200), "", slw, "ColorScaleBehindWater")
rough = X(unreal.MaterialExpressionLinearInterpolate, -300, 800)
link(C(0.04, -550, 900), "", rough, "A"); link(C(0.12, -550, 1000), "", rough, "B"); link(far, "", rough, "Alpha")
ME.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
ME.connect_material_property(C(0.5, -300, 1100), "", unreal.MaterialProperty.MP_SPECULAR)
ME.recompile_material(mat)
L.save_asset(MP)

