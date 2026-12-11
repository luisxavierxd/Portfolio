"""Versión simplificada (fallback de Nanite) densa para el terreno. Lumen (reflejos del lago,
iluminación indirecta), los campos de distancia y la neblina usan esa versión, no la de Nanite;
en automático quedaba en ~15 mil vértices y las montañas se veían en facetas en el agua."""
import unreal
PATH = globals().get("PATH", "/Game/Lab/Terrain/SM_Terrain_valley3")
m = unreal.load_asset(PATH)
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
ns = m.get_editor_property("nanite_settings")
ns.fallback_target = unreal.NaniteFallbackTarget.PERCENT_TRIANGLES
ns.fallback_percent_triangles = 0.25     # ~2M triangles of the 8M
sms.set_nanite_settings(m, ns, apply_changes=True)
unreal.EditorAssetLibrary.save_asset(PATH)
print("fallback verts", sms.get_number_verts(m, 0))
