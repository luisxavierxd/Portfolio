"""Unreal 5.8 · exterior, paso 2: el nivel. Mapa vacío con HDRI Backdrop (cielo, montañas
y luz del alps_field), un sol direccional para sombras nítidas del follaje, viento y la
cámara de la estación, a ras de pasto mirando a la cordillera. Idempotente: recrea el mapa."""
import unreal, math

MAP = "/Game/Lab/Maps/Exterior"
HDRI_YAW = 0.0          # turns the backdrop: which part of the range sits behind the meadow
SUN = (-1.0, 0.0)       # placeholder until matched to the HDRI's sun (pitch, yaw set below)

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if unreal.EditorAssetLibrary.does_asset_exist(MAP):
    les.load_level(MAP)
    for a in eas.get_all_level_actors():
        eas.destroy_actor(a)
else:
    les.new_level(MAP)

def spawn(cls, loc=(0, 0, 0), rot=(0, 0, 0), label=None):
    a = eas.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(*rot))
    if label:
        a.set_actor_label(label)
    return a

bd_cls = unreal.EditorAssetLibrary.load_blueprint_class("/HDRIBackdrop/Blueprints/HDRIBackdrop")
bd = spawn(bd_cls, label="HDRI_alps_field")
bd.set_editor_property("Cubemap", unreal.load_asset("/Game/Lab/HDRI/champagne_castle_1_8k"))   # 04_sky.py imports it
bd.set_actor_rotation(unreal.Rotator(0, 0, HDRI_YAW), False)

sun = spawn(unreal.DirectionalLight, (0, 0, 500), (0, -35, 140), "Sun")
lc = sun.get_component_by_class(unreal.DirectionalLightComponent)
lc.set_editor_property("intensity", 6.0)
lc.set_editor_property("light_color", unreal.Color(255, 244, 228, 255))

spawn(unreal.WindDirectionalSource, (0, 0, 300), (0, 0, 30), "Wind")

cam = spawn(unreal.CineCameraActor, (0, 0, 95), (0, 2, 0), "Station_Exterior")
cam.set_actor_rotation(unreal.Rotator(roll=0, pitch=2, yaw=135), False)   # see 03_meadow.VIEW_YAW
cc = cam.get_cine_camera_component()
fb = cc.get_editor_property("filmback")
fb.sensor_width = 36.0
fb.sensor_height = 20.25
cc.set_editor_property("filmback", fb)
cc.set_editor_property("current_focal_length", 24.0)
fs = cc.get_editor_property("focus_settings")
fs.manual_focus_distance = 600.0
cc.set_editor_property("focus_settings", fs)
cc.set_editor_property("current_aperture", 8.0)

ppv = spawn(unreal.PostProcessVolume, label="PP")
ppv.set_editor_property("unbound", True)
s = ppv.get_editor_property("settings")
s.override_auto_exposure_method = True
s.auto_exposure_method = unreal.AutoExposureMethod.AEM_MANUAL
s.override_auto_exposure_bias = True
s.auto_exposure_bias = 10.0
ppv.set_editor_property("settings", s)

les.save_current_level()
print("BD props:", [p for p in ("Cubemap", "Intensity", "Size", "ProjectionCenter", "LightingDistanceFactor", "UseCameraProjection") if True])
for p in ("Intensity", "Size", "ProjectionCenter", "LightingDistanceFactor", "UseCameraProjection"):
    try:
        print(" ", p, bd.get_editor_property(p))
    except Exception as e:
        print(" ", p, "n/a")
