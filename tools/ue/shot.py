"""Pone el nivel en la luz de una toma (shots.json): SHOT = "shore" | "aerial" antes de ejecutar."""
import unreal, json
SHOT = globals().get("SHOT", "shore")
cfg = json.loads(open("E:/Portfolio/repo/tools/ue/shots.json", encoding="utf-8").read())[SHOT]
A = {a.get_actor_label(): a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()}
A["Sun"].set_actor_rotation(unreal.Rotator(roll=0, pitch=cfg["sun"][0], yaw=cfg["sun"][1]), False)
pp = A["PP"]; s = pp.get_editor_property("settings"); s.auto_exposure_bias = cfg["exposure"]; pp.set_editor_property("settings", s)
c = A[cfg["camera"]]
print("SHOT", SHOT, c.get_actor_location().x, c.get_actor_location().y, c.get_actor_location().z, c.get_actor_rotation().pitch, c.get_actor_rotation().yaw)
