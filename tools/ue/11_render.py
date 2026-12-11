"""Unreal 5.8 · prepara el render de las tomas para hacerlo FUERA del editor.

Dentro del editor (Python remoto):  exec este archivo  -> crea por toma de shots.json
  /Game/Lab/Sequences/SEQ_<toma>   cámara de la toma + el sol fijo en la rotación de esa toma
  /Game/Lab/Render/CFG_<toma>      Movie Render Queue: imagen final + profundidad (EXR),
                                   8 muestras temporales, calentamiento para Lumen/sombras
Luego, con el editor CERRADO (el render en el editor duplica el mundo y se queda sin memoria):
  tools/ue/render.ps1 aerial      (o shore) — lanza UnrealEditor-Cmd -game con esa secuencia
Salida: E:/Portfolio/lab-src/render/ue/<toma>/FinalImage.0000.exr y ...WorldDepth...
FRAMES = 1 para foto fija; p. ej. 144 para un loop de 6 s a 24 fps (sale en <toma>_loop).
"""
import unreal, json

FRAMES = int(globals().get("FRAMES", 1))
RES = globals().get("RES", (2560, 1440))
EXPOSURE = 10.75          # level exposure, between the two shots' values

L = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
A = {a.get_actor_label(): a for a in eas.get_all_level_actors()}
shots = {k: v for k, v in json.loads(open("E:/Portfolio/repo/tools/ue/shots.json", encoding="utf-8").read()).items() if not k.startswith("_")}

pp = A["PP"]
s = pp.get_editor_property("settings")
s.auto_exposure_bias = EXPOSURE
s.override_auto_exposure_apply_physical_camera_exposure = False   # physical exposure, as in the viewport
pp.set_editor_property("settings", s)
# Exposure is physical (f-stop/ISO/shutter): give the cine cameras the editor viewport's camera
# values (f/4, ISO 100, 1/60) so the render matches what was approved in the editor.
for cfg_ in shots.values():
    cc = A[cfg_["camera"]].get_cine_camera_component()
    fstop = cfg_.get("fstop", 4.0)
    cc.set_editor_property("current_aperture", fstop)
    pst = cc.get_editor_property("post_process_settings")
    # same exposure at any f-stop: ISO grows with the square of the f-number (f/4 @ ISO 100 = reference)
    pst.override_camera_iso = True; pst.camera_iso = 100.0 * (fstop / 4.0) ** 2
    # nothing closer than near_clip_cm is drawn: twigs the editor's simplified tree didn't show
    # optional per-shot near clip; without it the render's global one applies (render.ps1 -NearClip)
    cc.set_editor_property("override_custom_near_clipping_plane", "near_clip_cm" in cfg_)
    if "near_clip_cm" in cfg_:
        cc.set_editor_property("custom_near_clipping_plane", float(cfg_["near_clip_cm"]))
    pst.override_camera_shutter_speed = True; pst.camera_shutter_speed = 60.0
    cc.set_editor_property("post_process_settings", pst)
A["Sun"].root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()

def fresh(path, name, folder, cls, factory):
    """New asset; if one exists and can't be deleted (still loaded), clear and reuse it."""
    if L.does_asset_exist(path) and not L.delete_asset(path):
        a = unreal.load_asset(path)
        if isinstance(a, unreal.LevelSequence):
            for b in a.get_bindings():
                b.remove()
            for t in a.get_tracks():
                a.remove_track(t)
        return a
    return at.create_asset(name, folder, cls, factory)

for shot, cfg in shots.items():
    tag = shot + ("_loop" if FRAMES > 1 else "")
    # --- sequence -------------------------------------------------------------------
    seq = fresh(f"/Game/Lab/Sequences/SEQ_{tag}", f"SEQ_{tag}", "/Game/Lab/Sequences",
                unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    seq.set_display_rate(unreal.FrameRate(24, 1))
    seq.set_playback_start(0)
    seq.set_playback_end(FRAMES)
    cam_b = seq.add_possessable(A[cfg["camera"]])
    cut = seq.add_track(unreal.MovieSceneCameraCutTrack).add_section()
    cut.set_range(0, FRAMES)
    cut.set_camera_binding_id(unreal.MovieSceneSequenceExtensions.get_portable_binding_id(seq, seq, cam_b))
    # the sun, held at this shot's rotation for the whole sequence
    sun = A["Sun"]
    sun_b = seq.add_possessable(sun)
    tr = sun_b.add_track(unreal.MovieScene3DTransformTrack).add_section()
    tr.set_range(0, FRAMES)
    loc = sun.get_actor_location()
    vals = [loc.x, loc.y, loc.z, 0.0, cfg["sun"][0], cfg["sun"][1], 1.0, 1.0, 1.0]   # loc, roll/pitch/yaw, scale
    for ch, v in zip(tr.get_all_channels(), vals):
        ch.set_default(v)
    L.save_asset(seq.get_path_name())

    # --- render config ------------------------------------------------------------------
    c = fresh(f"/Game/Lab/Render/CFG_{tag}", f"CFG_{tag}", "/Game/Lab/Render",
              unreal.MoviePipelinePrimaryConfig, unreal.MoviePipelinePrimaryConfigFactory())
    out = c.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
    out.output_directory = unreal.DirectoryPath(f"E:/Portfolio/lab-src/render/ue/{tag}")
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
    # samples in space, not in time: with temporal samples the wind moved the leaves between
    # them and each leaf came out as a semi-transparent ghost
    aa.spatial_sample_count = 8
    aa.temporal_sample_count = 1
    aa.override_anti_aliasing = True
    aa.anti_aliasing_method = unreal.AntiAliasingMethod.AAM_NONE   # the 8 jittered spatial samples do the AA
    aa.engine_warm_up_count = 400       # Nanite streams the fine detail in over real frames
    aa.render_warm_up_count = 32
    aa.use_camera_cut_for_warm_up = False
    # wait for every streaming system (Nanite pages, textures, virtual textures) before each frame:
    # without it the 36 s render caught the terrain at its coarse root pages (faceted mountains)
    go = c.find_or_add_setting_by_class(unreal.MoviePipelineGameOverrideSetting)
    go.flush_streaming_managers = True
    go.flush_grass_streaming = True
    cv = c.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting)
    for k, v in (("r.ViewDistanceScale", 4.0), ("foliage.LODDistanceScale", 4.0), ("r.Nanite.MaxPixelsPerEdge", 0.5),
                 ("r.Shadow.Virtual.ResolutionLodBiasDirectional", -1.0), ("r.MotionBlurQuality", 0),
                 ("r.VolumetricFog.GridPixelSize", 4), ("r.VolumetricFog.GridSizeZ", 128)):   # smooth fog, no blocks
        cv.add_or_update_console_variable(k, v)
    pe = unreal.MoviePipelinePostProcessPass  # noqa (keeps the import used if depth is removed)
    L.save_asset(c.get_path_name())
    print("PREPARED", tag)
