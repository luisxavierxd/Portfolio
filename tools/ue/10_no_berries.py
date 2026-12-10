"""Quita los frutos de las lluvias de oro. En el serbal de Megaplants los frutos son ramitas aparte
(Tree_Rowan_Twig_Berries_0N, estáticas y esqueléticas) que el ensamble del árbol instancia. Se
consolidan sobre las ramitas de solo hojas equivalentes (Twig_0N): cada referencia pasa a la de
hojas y las de frutos se borran. Afecta sólo la copia del pack dentro del proyecto."""
import unreal
L = unreal.EditorAssetLibrary
base = "/Game/Megaplant_Library/Tree_Rowan/Instances/"
done = 0
for prefix in ("SKM_Tree_Rowan_Twig", "Tree_Rowan_Twig"):
    for i in range(1, 7):
        keep = unreal.load_asset(f"{base}{prefix}_{i:02d}")
        drop = unreal.load_asset(f"{base}{prefix}_Berries_{i:02d}")
        if keep and drop:
            ok = L.consolidate_assets(keep, [drop])
            done += int(bool(ok))
            print(prefix, i, "->", ok)
L.save_directory("/Game/Megaplant_Library/Tree_Rowan/", only_if_is_dirty=True, recursive=True)
print("consolidated", done)
