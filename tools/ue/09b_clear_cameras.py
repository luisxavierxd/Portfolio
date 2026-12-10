"""Quita los árboles cuya copa se mete en una cámara de las tomas (radio CLEAR en el plano,
proporcional a la escala del árbol). Correr después de 09_forest.py y cada vez que se mueva una cámara."""
import unreal, json, math
CLEAR = 1600.0   # cm, for a tree at scale 3.3 (canopy ~13 m radius)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
shots = {k: v for k, v in json.loads(open("E:/Portfolio/repo/tools/ue/shots.json", encoding="utf-8").read()).items() if not k.startswith("_")}
acts = eas.get_all_level_actors()
cams = [a for a in acts if a.get_actor_label() in [s["camera"] for s in shots.values()]]
removed = 0
for t in [a for a in acts if a.get_actor_label().startswith("LluviaDeOro")]:
    p, sc = t.get_actor_location(), t.get_actor_scale3d().x
    for c in cams:
        q = c.get_actor_location()
        if math.hypot(p.x - q.x, p.y - q.y) < CLEAR * sc / 3.3 and q.z < p.z + 3600 * sc / 3.3:
            eas.destroy_actor(t); removed += 1
            break
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("removed trees", removed)
