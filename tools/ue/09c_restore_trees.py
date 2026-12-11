"""Restaura árboles del bosque quitados por error cerca de una cámara (09b_clear_cameras.py ya
no se usa: los árboles junto a las cámaras van a propósito). Repite la siembra de 09_forest.py
en seco, con la misma semilla e ignorando los árboles existentes, y vuelve a poner los que
deberían estar a menos de RADIUS de las cámaras y faltan."""
import unreal, json, math, random
RADIUS = 3000.0
src = open("E:/Portfolio/repo/tools/ue/09_forest.py", encoding="utf-8").read()
head = src.split("for a in eas.get_all_level_actors():\n    if a.get_actor_label().startswith(\"LluviaDeOro\")")[0]
exec(head)   # constants, seed, helpers' inputs (COUNT, SEED, CAM, WATER...), random.seed(SEED)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
acts = eas.get_all_level_actors()
A = {a.get_actor_label(): a for a in acts}
trees = [a for a in acts if a.get_actor_label().startswith("LluviaDeOro")]
ignore = [A[k] for k in ("Lake", "PCG_Shore", "PCG_Valley") if k in A] + trees
body = src.split("ignore = [A[k] for k in (\"Lake\", \"PCG_Shore\", \"PCG_Valley\") if k in A]\n")[1]
body = body.split("for i, (x, y, loc) in enumerate(placed):")[0]   # helpers + placement loop + framing trees
exec(body)
plan = []
for i, (x, y, loc) in enumerate(placed):
    var = random.choice("ABCD")
    yaw = random.uniform(0, 360)
    s = random.uniform(2.8, 3.8)
    plan.append((i, x, y, loc, var, yaw, s))
cams = [A[n] for n in ("Station_Exterior", "Station_Aerial")]
have = [t.get_actor_location() for t in trees]
added = 0
for i, x, y, loc, var, yaw, s in plan:
    if not any(math.hypot(x - c.get_actor_location().x, y - c.get_actor_location().y) < RADIUS for c in cams):
        continue
    if any(math.hypot(x - h.x, y - h.y) < 60 for h in have):
        continue
    sk = unreal.load_asset(f"/Game/Megaplant_Library/Tree_Rowan/Tree_Rowan_01/Tree_Rowan_01_{var}")
    a = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(loc.x, loc.y, loc.z - 20),
                                   unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_label(f"LluviaDeOro_{i + 1:03d}")
    a.set_actor_scale3d(unreal.Vector(s, s, s))
    a.skeletal_mesh_component.set_skeletal_mesh_asset(sk)
    a.set_folder_path("Forest")
    added += 1
    print("restored", a.get_actor_label(), round(x), round(y), var, round(s, 2))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("added", added)
