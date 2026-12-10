"""Unreal 5.8 · exterior, paso 1: assets propios del proyecto.
Corre dentro del editor (Python remoto o Tools > Execute Python Script).
- Importa el HDRI alps_field (Poly Haven, CC0) como cubemap para el HDRI Backdrop.
- Crea MI_LluviaDeOro_Foliage: el follaje del serbal (Megaplants) teñido como una
  lluvia de oro (Cassia fistula): hojas y racimos amarillo dorado, translucidez cálida."""
import unreal

HDR = "E:/Portfolio/lab-src/assets/hdri/alps_field_8k.hdr"
DEST = "/Game/Lab"
at = unreal.AssetToolsHelpers.get_asset_tools()
L = unreal.EditorAssetLibrary
M = unreal.MaterialEditingLibrary

if not L.does_asset_exist(f"{DEST}/HDRI/alps_field_8k"):
    t = unreal.AssetImportTask()
    t.filename = HDR
    t.destination_path = f"{DEST}/HDRI"
    t.automated = True
    t.save = True
    at.import_asset_tasks([t])
cube = unreal.load_asset(f"{DEST}/HDRI/alps_field_8k")
print("HDRI", type(cube).__name__)

src = "/Game/Megaplant_Library/Tree_Rowan/Materials/MI_Rowan_02_Foliage"
dst = f"{DEST}/Materials/MI_LluviaDeOro_Foliage"
if not L.does_asset_exist(dst):
    L.duplicate_asset(src, dst)
mi = unreal.load_asset(dst)
for sw in ("Tint BaseColor", "Split Base Color Controls", "Tint Translucency", "Split Translucency Controls"):
    M.set_material_instance_static_switch_parameter_value(mi, sw, True)
gold = unreal.LinearColor(1.0, 0.72, 0.05, 1.0)        # Cassia fistula yellow
M.set_material_instance_vector_parameter_value(mi, "BaseColor Tint Leaves", gold)
M.set_material_instance_vector_parameter_value(mi, "BaseColor Tint Seeds", unreal.LinearColor(1.0, 0.82, 0.12, 1.0))
M.set_material_instance_vector_parameter_value(mi, "BaseColor Tint Leaf Backside", unreal.LinearColor(0.95, 0.70, 0.10, 1.0))
M.set_material_instance_vector_parameter_value(mi, "Translucency Tint Leaves", unreal.LinearColor(1.0, 0.80, 0.25, 1.0))
# A tint over the green leaf texture only reaches lime, so the leaves get their own texture:
# tools/ue/gold_leaves.py recolours the exported atlas (leaves and berries only, bark kept).
GOLD_TEX = "E:/Portfolio/lab-src/tex/T_LluviaDeOro_Foliage_CA.png"
if not L.does_asset_exist(f"{DEST}/Textures/T_LluviaDeOro_Foliage_CA"):
    t = unreal.AssetImportTask()
    t.filename = GOLD_TEX
    t.destination_path = f"{DEST}/Textures"
    t.automated = True
    t.save = True
    at.import_asset_tasks([t])
gtex = unreal.load_asset(f"{DEST}/Textures/T_LluviaDeOro_Foliage_CA")
# match the Megaplant texture: the master samples it as a virtual texture (a plain one renders black)
gtex.set_editor_property("virtual_texture_streaming", True)
gtex.set_editor_property("compression_no_alpha", True)
L.save_asset(gtex.get_path_name())
M.set_material_instance_texture_parameter_value(mi, "Base Color", gtex)
M.set_material_instance_static_switch_parameter_value(mi, "Seasons", False)
M.update_material_instance(mi)
L.save_asset(dst)
# The canopy is drawn by the Nanite assembly's twig meshes, which use the Megaplant's own
# foliage instance directly (an override on the tree actor never reaches them): give that
# project copy the golden texture too.
orig = unreal.load_asset(src)
M.set_material_instance_texture_parameter_value(orig, "Base Color", unreal.load_asset(f"{DEST}/Textures/T_LluviaDeOro_Foliage_CA"))
M.update_material_instance(orig)
L.save_asset(src)
print("MI", dst)
