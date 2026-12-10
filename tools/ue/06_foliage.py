"""Unreal 5.8 · exterior, paso 6: follaje en todo el paisaje (sustituye al prado plano del paso 3).
Cada instancia se posa con una traza sobre el terreno (tools/ue/05_world.py) y se descarta en
pendientes de roca o arriba de la línea de nieve:
  - cerca (< 70 m): pasto Wild Grass denso y flores en grupos;
  - lomas (70 – 450 m): pasto alto Rough Meadow y flores, más ralos;
  - colinas (80 – 1300 m): ~40 lluvias de oro dispersas, más grandes hacia el fondo.
La cámara de la estación queda a 95 cm sobre el terreno, mirando a la cordillera (+X)."""
import unreal, random, math

SEED = 21
random.seed(SEED)
L = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
VIEW_YAW = 0.0
SNOW_Z = 50000.0

def foliage_types(root, must=""):
    out = []
    for p in L.list_assets(root, recursive=True):
        if str(L.find_asset_data(p).asset_class_path.asset_name) == "FoliageType_InstancedStaticMesh" and must in p:
            out.append(unreal.load_asset(p.split(".")[0]))
    return out

short = foliage_types("/Game/Fab/", "Wild_Grass")
tall = foliage_types("/Game/Fab/", "Rough_Meadow_Grass")
flowers = foliage_types("/Game/PN_MeadowFlowers/", "flower")
for ft in short + tall + flowers:
    unreal.InstancedFoliageActor.remove_all_instances(world, ft)
for a in eas.get_all_level_actors():
    if a.get_actor_label().startswith("LluviaDeOro"):
        eas.destroy_actor(a)

def ground(x, y, strict=True):
    h = unreal.SystemLibrary.line_trace_single_for_objects(
        world, unreal.Vector(x, y, 200000), unreal.Vector(x, y, -50000),
        [unreal.ObjectTypeQuery.ECC_WORLD_STATIC], True, [], unreal.DrawDebugTrace.NONE, True)
    if not h:
        return None
    t = h.to_tuple()
    loc, nrm = t[4], t[6]
    if strict and (nrm.z < 0.82 or loc.z > SNOW_Z):
        return None
    return loc

def arc(n, near, far, power, half_angle=70):
    pts = []
    yaw0 = math.radians(VIEW_YAW)
    while len(pts) < n:
        d = near + (random.random() ** power) * (far - near)
        a = yaw0 + math.radians(random.uniform(-half_angle, half_angle))
        pts.append((d * math.cos(a), d * math.sin(a)))
    return pts

def place(types, pts, smin, smax, clump=0):
    buckets = {i: [] for i in range(len(types))}
    for x, y in pts:
        k = 1 + (clump and random.random() < 0.6) * 2
        for _ in range(k):
            dx, dy = (random.gauss(0, clump), random.gauss(0, clump)) if clump else (0, 0)
            g = ground(x + dx, y + dy)
            if g is None:
                continue
            s = random.uniform(smin, smax)
            buckets[random.randrange(len(types))].append(
                unreal.Transform(g, unreal.Rotator(0, 0, random.uniform(0, 360)), unreal.Vector(s, s, s)))
    n = 0
    for i, ts in buckets.items():
        if ts:
            unreal.InstancedFoliageActor.add_instances(world, types[i], ts)
            n += len(ts)
    return n

print("near grass", place(short, arc(9000, 40, 7000, 1.6), 0.9, 1.5))
print("near flowers", place(flowers, arc(900, 80, 3000, 1.3), 0.7, 1.1, clump=45))
# the tall Megascans grass reads as a black band at mid distance: the hills get the short
# grass scaled up, with the tall one only as a sparse accent
print("hill grass", place(short, arc(12000, 6000, 45000, 1.3), 1.4, 2.4))
print("hill accents", place(tall, arc(1200, 9000, 45000, 1.2), 0.5, 0.8))
print("hill flowers", 0)   # far flower leaves read as a dark band; colour there comes from the trees

# golden-shower trees over the hills; the two nearest frame the view
gold_vars = "ABCDEFG"
spots = [(1500, -950), (2600, 1300)] + arc(38, 8000, 130000, 1.1, half_angle=60)
placed = 0
for i, (x, y) in enumerate(spots):
    g = ground(x, y, strict=i >= 2)   # the two framing trees go in regardless of slope
    if g is None:
        continue
    var = ("A", "C")[i] if i < 2 else random.choice(gold_vars)   # framing trees: the full-canopy variants
    sk = unreal.load_asset(f"/Game/Megaplant_Library/Tree_Rowan/Tree_Rowan_01/Tree_Rowan_01_{var}")
    a = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, g, unreal.Rotator(roll=0, pitch=0, yaw=random.uniform(0, 360)))
    a.set_actor_label(f"LluviaDeOro_{i + 1}")
    s = 1.0 if i < 2 else random.uniform(1.0, 1.6)
    a.set_actor_scale3d(unreal.Vector(s, s, s))
    a.skeletal_mesh_component.set_skeletal_mesh_asset(sk)
    placed += 1
print("trees", placed)

# station camera, 95 cm above the ground at the origin
g0 = ground(0, 0) or unreal.Vector(0, 0, 0)
cam = next(a for a in eas.get_all_level_actors() if a.get_actor_label() == "Station_Exterior")
cam.set_actor_location(unreal.Vector(0, 0, g0.z + 95), False, False)
cam.set_actor_rotation(unreal.Rotator(roll=0, pitch=3, yaw=VIEW_YAW), False)
print("camera z", g0.z + 95)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
