"""Sólo los árboles que la toma ve se dibujan en el render (los demás: hidden in game; en el editor
siguen visibles). Con 3000 serbales animados el búfer de skinning de Unreal se llena y descarta
árboles al azar en cada render, a veces el que envuelve la cámara. SHOT = "shore" antes de ejecutar.
Margen: medio FOV + 25° en horizontal; siempre se quedan los que están a menos de 60 m."""
import unreal, json, math
SHOT = globals().get("SHOT", "shore")
cfg = json.loads(open("E:/Portfolio/repo/tools/ue/shots.json", encoding="utf-8").read())[SHOT]
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
acts = eas.get_all_level_actors()
cam = next(a for a in acts if a.get_actor_label() == cfg["camera"])
cc = cam.get_cine_camera_component()
hfov = math.degrees(2 * math.atan(cc.filmback.sensor_width / (2 * cc.current_focal_length)))
c, yaw = cam.get_actor_location(), cam.get_actor_rotation().yaw
keep = hide = 0
for t in acts:
    if not t.get_actor_label().startswith("LluviaDeOro"):
        continue
    p = t.get_actor_location()
    dx, dy = p.x - c.x, p.y - c.y
    off = abs((math.degrees(math.atan2(dy, dx)) - yaw + 180) % 360 - 180)
    visible = math.hypot(dx, dy) < 6000 or off < hfov / 2 + 25
    t.set_actor_hidden_in_game(not visible)
    keep += visible; hide += not visible
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("hfov", round(hfov, 1), "kept", keep, "hidden", hide)
