"""Unreal 5.8 · render de una toma con Movie Render Queue. Antes de ejecutar:
    SHOT = "aerial" | "shore"      FRAMES = 1 (foto) o p. ej. 144 (loop de 6 s a 24 fps)
Aplica la luz de la toma (shots.json), arma una Level Sequence con la cámara de la toma
(Lab/Sequences/SEQ_<SHOT>) y renderiza en el editor (PIE) a EXR:
  - la imagen final (FinalImage)
  - la profundidad en metros (MovieRenderQueue_WorldDepth), para el parallax de la página
en E:/Portfolio/lab-src/render/ue/<SHOT>/. El render corre asíncrono: este script sólo lo lanza.
"""
import unreal, json

SHOT = globals().get("SHOT", "aerial")
FRAMES = int(globals().get("FRAMES", 1))
RES = globals().get("RES", (2560, 1440))
OUT = f"E:/Portfolio/lab-src/render/ue/{SHOT}{'_loop' if FRAMES > 1 else ''}"
MAP = "/Game/Lab/Maps/Exterior"

cfg = json.loads(open("E:/Portfolio/repo/tools/ue/shots.json", encoding="utf-8").read())[SHOT]
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
A = {a.get_actor_label(): a for a in eas.get_all_level_actors()}

# --- light of this shot, saved into the level (PIE renders the saved state) ---------------
A["Sun"].set_actor_rotation(unreal.Rotator(roll=0, pitch=cfg["sun"][0], yaw=cfg["sun"][1]), False)
pp = A["PP"]
s = pp.get_editor_property("settings")
s.auto_exposure_bias = cfg["exposure"]
pp.set_editor_property("settings", s)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()

# --- sequence: the shot's camera, FRAMES long -------------------------------------------
L = unreal.EditorAssetLibrary
seq_path = f"/Game/Lab/Sequences/SEQ_{SHOT}"
if L.does_asset_exist(seq_path):
    L.delete_asset(seq_path)
seq = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
    f"SEQ_{SHOT}", "/Game/Lab/Sequences", unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
seq.set_display_rate(unreal.FrameRate(24, 1))
seq.set_playback_start(0)
seq.set_playback_end(FRAMES)
cam = A[cfg["camera"]]
binding = seq.add_possessable(cam)
cut = seq.add_track(unreal.MovieSceneCameraCutTrack)
sec = cut.add_section()
sec.set_range(0, FRAMES)
sec.set_camera_binding_id(unreal.MovieSceneSequenceExtensions.get_portable_binding_id(seq, seq, binding))
L.save_asset(seq_path)

# --- queue ------------------------------------------------------------------------------
mq = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
queue = mq.get_queue()
queue.delete_all_jobs()
job = queue.allocate_new_job(unreal.MoviePipelineExecutorJob)
job.job_name = f"exterior_{SHOT}"
job.map = unreal.SoftObjectPath(MAP)
job.sequence = unreal.SoftObjectPath(seq_path)
c = job.get_configuration()

out = c.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
out.output_directory = unreal.DirectoryPath(OUT)
out.output_resolution = unreal.IntPoint(*RES)
out.file_name_format = "{render_pass}.{frame_number}"
out.override_existing_output = True

dp = c.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
depth = unreal.MoviePipelinePostProcessPass()
depth.enabled = True
depth.material = unreal.load_asset("/MovieRenderPipeline/Materials/MovieRenderQueue_WorldDepth")
dp.set_editor_property("additional_post_process_materials", [depth])

c.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_EXR)

aa = c.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
aa.spatial_sample_count = 1
aa.temporal_sample_count = 8
aa.override_anti_aliasing = True
aa.anti_aliasing_method = unreal.AntiAliasingMethod.AAM_NONE   # the 8 temporal samples do the AA
aa.engine_warm_up_count = 90        # let Lumen, virtual shadows and streaming settle
aa.render_warm_up_count = 32
aa.use_camera_cut_for_warm_up = False

cv = c.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting)
for k, v in (("r.ViewDistanceScale", 4.0), ("foliage.LODDistanceScale", 4.0), ("r.Nanite.MaxPixelsPerEdge", 0.5),
             ("r.Lumen.ScreenProbeGather.DownsampleFactor", 8), ("r.Shadow.Virtual.ResolutionLodBiasDirectional", -1.0),
             ("r.MotionBlurQuality", 0)):
    cv.add_or_update_console_variable(k, v)

mq.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
print("RENDERING", SHOT, FRAMES, "->", OUT)
