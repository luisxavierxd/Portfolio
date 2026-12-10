"""Unreal 5.8 · exterior, paso 4: elige el cielo. Importa los HDRI que falten y fija el del
HDRI Backdrop y su giro. Uso desde fuera: definir HDRI y YAW antes de ejecutar, p. ej.
    HDRI = "champagne_castle_1_8k"; YAW = 120
"""
import unreal
HDRI = globals().get("HDRI", "champagne_castle_1_8k")
YAW = float(globals().get("YAW", 0))
SRC = r"E:\Portfolio\lab-src\assets\hdri"
L = unreal.EditorAssetLibrary
dst = f"/Game/Lab/HDRI/{HDRI}"
if not L.does_asset_exist(dst):
    t = unreal.AssetImportTask()
    t.filename = f"{SRC}\{HDRI}.hdr"
    t.destination_path = "/Game/Lab/HDRI"
    t.automated = True
    t.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
bd = next(a for a in eas.get_all_level_actors() if a.get_actor_label().startswith("HDRI_"))
bd.set_editor_property("Cubemap", unreal.load_asset(dst))
bd.set_actor_label(f"HDRI_{HDRI}")
bd.set_actor_rotation(unreal.Rotator(0, 0, YAW), False)
print("sky", HDRI, YAW)
