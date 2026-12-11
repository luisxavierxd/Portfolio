"""Terreno sin Nanite: se dibuja siempre con toda su geometría (8 M triángulos). Con 3000 árboles
Nanite compitiendo por el streaming, el terreno se quedaba en sus páginas más burdas en el
render (montañas en facetas de ~90 m). Para un render fijo, la 3060 lo dibuja sin problema."""
import unreal
PATH = globals().get("PATH", "/Game/Lab/Terrain/SM_Terrain_valley4")
m = unreal.load_asset(PATH)
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
ns = m.get_editor_property("nanite_settings")
ns.enabled = False
sms.set_nanite_settings(m, ns, apply_changes=True)
unreal.EditorAssetLibrary.save_asset(PATH)
print("terrain nanite", m.get_editor_property("nanite_settings").enabled, "LOD0 verts", sms.get_number_verts(m, 0))
