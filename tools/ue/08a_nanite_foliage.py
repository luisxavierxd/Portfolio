"""Activa Nanite en las mallas de pasto y flores (Fab y Project Nature): el valle lleva cientos de
miles de matas de 5–20 mil triángulos, imposible sin Nanite. Preserve Area mantiene el volumen
de las matas cuando se simplifican a lo lejos."""
import unreal
L = unreal.EditorAssetLibrary
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
n = 0
for root in ("/Game/Fab/Megascans/Plants/", "/Game/PN_MeadowFlowers/"):
    for p in L.list_assets(root, recursive=True):
        if str(L.find_asset_data(p).asset_class_path.asset_name) != "StaticMesh":
            continue
        m = unreal.load_asset(p.split(".")[0])
        ns = m.get_editor_property("nanite_settings")
        if ns.enabled:
            continue
        ns.enabled = True
        ns.shape_preservation = unreal.NaniteShapePreservation.PRESERVE_AREA
        sms.set_nanite_settings(m, ns, apply_changes=True)
        L.save_asset(m.get_path_name())
        n += 1
print("nanite on", n)
