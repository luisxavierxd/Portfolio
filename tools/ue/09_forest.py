"""Unreal 5.8 · exterior, paso 9: el bosque de lluvias de oro y las dos tomas.
Árboles (serbal Megaplants con hojas doradas) en anillo alrededor del lago, posados con rayos sobre
la malla de colisión (05c). Se descartan: agua o su orilla (15 m), pendientes fuertes, y el cono de
vista de la cámara de la orilla para que el lago quede despejado. Distancia mínima entre árboles
para que no se encimen; grupos por ruido para que haya claros.
Tomas (CineCameraActor):
  Station_Exterior  orilla oeste, a ras de pasto, mirando el lago (bosque a contraluz al fondo)
  Station_Aerial    alto, al suroeste, mirando hacia abajo al lago rodeado de bosque
"""
import unreal, json, math, random

COUNT = 3000
INNER_PAD = 1500.0        # cm from the waterline
OUTER = 105000.0          # cm from the lake centre: most of the valley floor
MIN_DIST = 1700.0         # cm between trunks: giant canopies just touching
SEED = 5
random.seed(SEED)

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
meta = json.loads(open("E:/Portfolio/lab-src/ue/valley.json", encoding="utf-8").read())
WATER = meta["water_z_m"] * 100
CAM = [v * 100 for v in meta["camera"]]
CAM[0] -= 8000            # 80 m back from the bank, inside the forest's edge: trees before the lake
SHOTS = json.loads(open("E:/Portfolio/repo/tools/ue/shots.json", encoding="utf-8").read())

for a in eas.get_all_level_actors():
    if a.get_actor_label().startswith("LluviaDeOro") or a.get_actor_label() == "Station_Aerial":
        eas.destroy_actor(a)
A = {a.get_actor_label(): a for a in eas.get_all_level_actors()}
ignore = [A[k] for k in ("Lake", "PCG_Shore", "PCG_Valley") if k in A]

def ground(x, y):
    h = unreal.SystemLibrary.line_trace_single_for_objects(
        world, unreal.Vector(x, y, 150000), unreal.Vector(x, y, -50000),
        [unreal.ObjectTypeQuery.ECC_WORLD_STATIC], True, ignore, unreal.DrawDebugTrace.NONE, True)
    if not h:
        return None
    t = h.to_tuple()
    return t[4], t[6]

def dry_around(x, y, r):
    for k in range(8):
        a = k * math.pi / 4
        g = ground(x + r * math.cos(a), y + r * math.sin(a))
        if g is None or g[0].z < WATER + 30:
            return False
    return True

def clump(x, y):   # cheap value noise: groves and clearings
    return (math.sin(x * 0.00011 + 1.3) * math.cos(y * 0.00013 - 0.7) + math.sin((x + y) * 0.00007)) * 0.5

placed = []
tries = 0
while len(placed) < COUNT and tries < COUNT * 25:
    tries += 1
    ang = random.uniform(0, math.tau)
    r = math.sqrt(random.uniform(20000 ** 2, OUTER ** 2))   # uniform over the area
    x, y = r * math.cos(ang), r * math.sin(ang)
    if clump(x, y) < -0.55:   # only a few clearings
        continue
    # keep the shore camera's view over the lake open, and its immediate surroundings clear
    dx, dy = x - CAM[0], y - CAM[1]
    if math.hypot(dx, dy) < 1800:
        continue
    # a window toward the lake, narrow near the camera so trees frame it on both sides
    if dx > 0 and abs(math.degrees(math.atan2(dy, dx))) < (9 if math.hypot(dx, dy) < 6000 else 15) and math.hypot(dx, dy) < 70000:
        continue
    if any((x - px) ** 2 + (y - py) ** 2 < MIN_DIST ** 2 for px, py, _ in placed):
        continue
    g = ground(x, y)
    if g is None:
        continue
    loc, nrm = g
    if nrm.z < 0.8 or loc.z < WATER + 60 or not dry_around(x, y, INNER_PAD):
        continue
    placed.append((x, y, loc))
# a few hand-placed framing trees for the shore shot: left and right, near and mid
for fx, fy in ((2600, -2300), (4200, 2900), (9000, -4200), (12000, 4800)):
    g = ground(CAM[0] + fx, CAM[1] + fy)
    if g:
        placed.append((CAM[0] + fx, CAM[1] + fy, g[0]))

for i, (x, y, loc) in enumerate(placed):
    var = random.choice("ABCD")   # the full-canopy variants
    sk = unreal.load_asset(f"/Game/Megaplant_Library/Tree_Rowan/Tree_Rowan_01/Tree_Rowan_01_{var}")
    a = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(loc.x, loc.y, loc.z - 20),
                                   unreal.Rotator(roll=0, pitch=0, yaw=random.uniform(0, 360)))
    a.set_actor_label(f"LluviaDeOro_{i + 1:03d}")
    s = random.uniform(2.8, 3.8)   # 25-35 m: fantasy giants
    a.set_actor_scale3d(unreal.Vector(s, s, s))
    a.skeletal_mesh_component.set_skeletal_mesh_asset(sk)
    a.set_folder_path("Forest")
print("trees", len(placed), "tries", tries)

def look_at(src, dst):
    d = unreal.Vector(dst[0] - src[0], dst[1] - src[1], dst[2] - src[2])
    yaw = math.degrees(math.atan2(d.y, d.x))
    pitch = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
    return unreal.Rotator(roll=0, pitch=pitch, yaw=yaw)

def setup_cam(cam, focal, focus_cm, fstop):
    cc = cam.get_cine_camera_component()
    fb = cc.get_editor_property("filmback")
    fb.sensor_width, fb.sensor_height = 36.0, 20.25
    cc.set_editor_property("filmback", fb)
    cc.set_editor_property("current_focal_length", focal)
    fs = cc.get_editor_property("focus_settings")
    fs.manual_focus_distance = focus_cm
    cc.set_editor_property("focus_settings", fs)
    cc.set_editor_property("current_aperture", fstop)

shore = A["Station_Exterior"]
g = ground(CAM[0], CAM[1])
shore.set_actor_location(unreal.Vector(CAM[0], CAM[1], g[0].z + 160), False, False)   # standing eye height
shore.set_actor_rotation(unreal.Rotator(roll=0, pitch=2, yaw=0), False)
setup_cam(shore, 24.0, 6000.0, 8.0)

src = (-62000.0, -40000.0, 42000.0)
aerial = eas.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(*src), look_at(src, (4000.0, 2000.0, 0.0)))
aerial.set_actor_label("Station_Aerial")
setup_cam(aerial, 30.0, 110000.0, 16.0)

# light per shot lives in shots.json (the render script applies it); leave the aerial one set
sun = A["Sun"]
sr = SHOTS["aerial"]["sun"]
sun.set_actor_rotation(unreal.Rotator(roll=0, pitch=sr[0], yaw=sr[1]), False)
fc = A["Fog"].component
fc.set_editor_property("fog_density", 0.006)
fc.set_editor_property("volumetric_fog_scattering_distribution", 0.8)
sun.light_component.set_editor_property("volumetric_scattering_intensity", 3.0)

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("cameras: shore", shore.get_actor_location(), "aerial", aerial.get_actor_location(), aerial.get_actor_rotation())
