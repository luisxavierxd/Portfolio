"""Unreal 5.8 · exterior, paso 3: el prado. Esparce los tipos de follaje de los packs de Fab
(pastos Megascans, flores de Project Nature) en la cuña que ve la cámara, más densos cerca
de la lente, y planta tres lluvias de oro (serbal Megaplants con MI_LluviaDeOro_Foliage)
enmarcando el valle. Determinista (semilla fija); vuelve a correrlo para rehacer el prado."""
import unreal, random, math

SEED = 11
VIEW_YAW = 135.0   # station looks at the Drakensberg peaks of champagne_castle_1 (no buildings)
GRASS = 6500
FLOWERS = 900
random.seed(SEED)
L = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

def foliage_types(root, must=""):
    out = []
    for p in L.list_assets(root, recursive=True):
        d = L.find_asset_data(p)
        if str(d.asset_class_path.asset_name) == "FoliageType_InstancedStaticMesh" and must in p:
            out.append(unreal.load_asset(p.split(".")[0]))
    return out

short = foliage_types("/Game/Fab/", "Wild_Grass")          # 11-41 cm clumps
tall = foliage_types("/Game/Fab/", "Rough_Meadow_Grass")   # up to 1.7 m: far only, halved
grass = short + tall
flowers = foliage_types("/Game/PN_MeadowFlowers/", "flower")
print("types", len(grass), len(flowers))

# clear previous meadow
for a in eas.get_all_level_actors():
    if isinstance(a, unreal.InstancedFoliageActor):
        for ft in grass + flowers:
            unreal.InstancedFoliageActor.remove_all_instances(world, ft) if hasattr(unreal.InstancedFoliageActor, "remove_all_instances") else None
    if a.get_actor_label().startswith("LluviaDeOro"):
        eas.destroy_actor(a)

def wedge(n, near, far, power, spread=1.15):   # wider than the 24 mm FOV so no edge shows
    pts = []
    for _ in range(n):
        x = near + (random.random() ** power) * (far - near)
        half = 60 + x * spread
        pts.append((x, random.uniform(-half, half)))
    return pts

_c, _s = math.cos(math.radians(VIEW_YAW)), math.sin(math.radians(VIEW_YAW))
def turn(x, y):
    """wedge coordinates (x ahead, y aside) -> world, facing VIEW_YAW"""
    return x * _c - y * _s, x * _s + y * _c

def place(types, pts, smin, smax, clump=0):
    buckets = {i: [] for i in range(len(types))}
    for x, y in pts:
        i = random.randrange(len(types))
        k = 1 + (clump and random.random() < 0.6)
        for _ in range(k):
            dx, dy = (random.gauss(0, clump), random.gauss(0, clump)) if clump else (0, 0)
            s = random.uniform(smin, smax)
            wx, wy = turn(x + dx, y + dy)
            t = unreal.Transform(unreal.Vector(wx, wy, 0), unreal.Rotator(0, 0, random.uniform(0, 360)), unreal.Vector(s, s, s))
            buckets[i].append(t)
    for i, ts in buckets.items():
        if ts:
            unreal.InstancedFoliageActor.add_instances(world, types[i], ts)

place(short, wedge(GRASS, 40, 3200, 1.7), 0.9, 1.5)
place(tall, wedge(GRASS // 6, 900, 4500, 1.2), 0.4, 0.65)
place(flowers, wedge(FLOWERS, 80, 2600, 1.6), 0.7, 1.1, clump=40)

# three golden-shower trees framing the valley (left near, right mid, left far)
gold = unreal.load_asset("/Game/Lab/Materials/MI_LluviaDeOro_Foliage")
for i, (x, y, var, yaw) in enumerate([(1500, -900, "A", 20), (2400, 1250, "C", 140), (3600, -2100, "E", 260)]):
    sk = unreal.load_asset(f"/Game/Megaplant_Library/Tree_Rowan/Tree_Rowan_01/Tree_Rowan_01_{var}")
    wx, wy = turn(x, y)
    a = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(wx, wy, 0), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_label(f"LluviaDeOro_{i + 1}")
    c = a.skeletal_mesh_component
    c.set_skeletal_mesh_asset(sk)
    c.set_material(1, gold)

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("meadow done")
