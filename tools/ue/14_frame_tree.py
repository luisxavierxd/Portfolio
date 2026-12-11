"""Árbol que enmarca la toma de la orilla, a tamaño real (escala 1, hojas de ~30 cm), en lugar
del gigante que envolvía la cámara (sus hojas medían >1 m y salían como láminas planas).
Se pone a la izquierda-adelante de la cámara, con la copa a la altura del lente, para que las
ramas entren por el borde del cuadro; el gigante cercano se oculta en el render."""
import unreal, math
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
acts = eas.get_all_level_actors()
A = {a.get_actor_label(): a for a in acts}
cam = A["Station_Exterior"]
c, yaw = cam.get_actor_location(), math.radians(cam.get_actor_rotation().yaw)
for a in acts:
    if a.get_actor_label().startswith("FrameTree"):
        eas.destroy_actor(a)
# giants within 15 m of the lens: hidden in the render (still visible in the editor)
for a in acts:
    if a.get_actor_label().startswith("LluviaDeOro"):
        p = a.get_actor_location()
        if math.hypot(p.x - c.x, p.y - c.y) < 1500:
            a.set_actor_hidden_in_game(True)
            print("hid", a.get_actor_label())
sk = unreal.load_asset("/Game/Megaplant_Library/Tree_Rowan/Tree_Rowan_01/Tree_Rowan_01_A")
b = sk.get_bounds()
height = b.box_extent.z * 2   # cm at scale 1
ign = [A[k] for k in ("Lake", "PCG_Shore", "PCG_Valley") if k in A]
placed = []
# (forward m, sideways m [+ = left], yaw) — two trees framing left and upper right
# final framing (tuned on the shot): forward m, sideways m (+ left), height offset from the lens cm
for fwd, side, rot, dz in ((4.0, 5.2, 30.0, -700), (5.0, -6.0, 200.0, -500)):
    x = c.x + math.cos(yaw) * fwd * 100 - math.sin(yaw) * side * 100
    y = c.y + math.sin(yaw) * fwd * 100 + math.cos(yaw) * side * 100
    # trunk base so the lower canopy sits around lens height: hang it below the camera if needed
    h = unreal.SystemLibrary.line_trace_single_for_objects(world, unreal.Vector(x, y, c.z + 5000), unreal.Vector(x, y, -50000),
        [unreal.ObjectTypeQuery.ECC_WORLD_STATIC], True, ign, unreal.DrawDebugTrace.NONE, True)
    gz = h.to_tuple()[4].z if h else c.z - height * 0.6
    z = c.z + dz
    t = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=rot))
    t.set_actor_label(f"FrameTree_{len(placed) + 1}")
    t.skeletal_mesh_component.set_skeletal_mesh_asset(sk)
    placed.append(t)
    print(t.get_actor_label(), "at", round(fwd, 1), round(side, 1), "base z", round(z), "ground", round(gz), "tree h", round(height))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
