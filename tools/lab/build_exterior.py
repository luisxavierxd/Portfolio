"""Sobre mí · el exterior. Blender por línea de comandos:

    blender -b -P tools/lab/build_exterior.py -- [--samples N] [--res 1920x1080] [--preview]
                                                 [--rot DEG] [--seed N] [--count N]

Prado con montañas: el HDRI alps_field (Poly Haven, CC0) es el fondo y la luz; enfrente
de la cámara se esparce vegetación CC0 (pastos, dientes de león, celidonia, helecho) sobre
un piso que solo atrapa sombras, para que el primer plano tenga volumen y el parallax
por profundidad tenga capas: pasto cerca, montañas al fondo.
Sale en ../lab-src/render/exterior/: beauty_0001.png, depth_0001.exr (1 = cerca), meta.json.
tools/lab/encode.py exterior lo comprime para el sitio.
"""
import bpy, sys, json, math, random, pathlib, mathutils

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else default
SAMPLES = int(arg("--samples", "192"))
RES_X, RES_Y = (int(v) for v in arg("--res", "1920x1080").split("x"))
PREVIEW = "--preview" in ARGS
HDRI_ROT = float(arg("--rot", "200"))
HAIR = int(arg("--hair", "900000"))
SEED = int(arg("--seed", "7"))
COUNT = int(arg("--count", "700"))

LAB = pathlib.Path(__file__).resolve().parents[3] / "lab-src"
ASSETS = LAB / "assets"
OUT = LAB / "render" / "exterior"
OUT.mkdir(parents=True, exist_ok=True)
DEPTH_NEAR, DEPTH_FAR = 0.4, 40.0

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
random.seed(SEED)

# --- vegetation sources: every variant in each model becomes an instance source --
src_col = bpy.data.collections.new("sources")
scene.collection.children.link(src_col)
src_col.hide_render = True
src_col.hide_viewport = True
SOURCES = {}   # model -> [mesh objects]
# The carpet is procedural hair (below); the models are only the accents in it.
# The clumpy grass models and the fern read as dark weeds up close and are left out.
WEIGHTS = {"grass_bermuda_01": 2, "dandelion_01": 3, "celandine_01": 0.5}
for name in WEIGHTS:
    g = next((ASSETS / name).glob("*.gltf"))
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(g))
    new = [o for o in bpy.data.objects if o not in before]
    meshes = []
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        src_col.objects.link(o)
        if o.type == "MESH":
            mw = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = mw
            # center each variant on its own footprint so instances land where placed
            xs = [(mw @ mathutils.Vector(c)).x for c in o.bound_box]
            ys = [(mw @ mathutils.Vector(c)).y for c in o.bound_box]
            zs = [(mw @ mathutils.Vector(c)).z for c in o.bound_box]
            o["foot"] = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs))
            meshes.append(o)
    SOURCES[name] = meshes

pool = [(n, o) for n, objs in SOURCES.items() for o in objs]
weights = [WEIGHTS[n] / len(SOURCES[n]) for n, _ in pool]

# --- scatter in the camera's wedge, denser near the lens ------------------------
inst_col = bpy.data.collections.new("meadow")
scene.collection.children.link(inst_col)
for i in range(COUNT):
    d = 0.8 + (random.random() ** 1.8) * 16.0             # distance ahead
    half = 0.25 + d * 0.62                                 # wedge half-width (a bit wider than the FOV)
    x, y = random.uniform(-half, half), d
    n, src = random.choices(pool, weights)[0]
    o = bpy.data.objects.new(f"{n}_{i}", src.data)
    fx, fy, fz = src["foot"]
    s = random.uniform(0.75, 1.35) * (1.25 if n.startswith("grass") and d > 6 else 1.0)
    rot = random.uniform(0, math.tau)
    o.rotation_euler = (src.rotation_euler.x, src.rotation_euler.y, src.rotation_euler.z + rot)
    o.scale = tuple(v * s for v in src.scale)
    off = mathutils.Matrix.Rotation(rot, 4, "Z") @ mathutils.Vector((-fx * s, -fy * s, 0))
    o.location = (x + off.x, y + off.y, -fz * s)
    inst_col.objects.link(o)

# --- grass carpet: hair strands on a hidden emitter, thinning out with distance so
#     it hands over to the HDRI's own field around 25 m ---------------------------
bpy.ops.mesh.primitive_grid_add(x_subdivisions=120, y_subdivisions=160, size=1, location=(0, 45, 0))
patch = bpy.context.object
patch.scale = (140, 90, 1)
bpy.ops.object.transform_apply(scale=True)
vg = patch.vertex_groups.new(name="density")
for v in patch.data.vertices:
    w = patch.matrix_world @ v.co
    d = math.hypot(w.x, w.y)
    # full carpet up close, thinning and shortening out to the horizon (the HDRI was shot
    # higher than this camera, so the 3D grass has to reach the horizon itself)
    vg.add([v.index], max(0.25, min(1.0, 1 - (d - 8) / 70)), "REPLACE")
ps_mod = patch.modifiers.new("grass", "PARTICLE_SYSTEM")
ps = ps_mod.particle_system
ps.vertex_group_density = "density"
ps.vertex_group_length = "density"   # far blades also shrink, so the carpet has no silhouette at the handover
st = ps.settings
st.type = "HAIR"
st.count = HAIR

st.use_advanced_hair = False
st.child_type = "INTERPOLATED"
st.rendered_child_count = 6
st.child_length = 1.0
st.child_length_threshold = 0.5
st.roughness_1 = 0.03
st.roughness_2 = 0.16
st.clump_factor = 0.25
st.roughness_endpoint = 0.06
st.kink = "NO"
st.factor_random = 0.012   # random velocity also lengthens hair: keep it to a slight lean
st.brownian_factor = 0.02
st.use_hair_bspline = True
st.render_step = 3
st.radius_scale = 0.012
st.root_radius = 1.0
st.tip_radius = 0.0
st.shape = 0.0
st.use_modifier_stack = True
# Blade length: in 3.6 the hair length is normal_factor x 4 (hair_length is only an alias)
st.normal_factor = 0.055   # -> 0.22 m
patch.show_instancer_for_render = False
gm = bpy.data.materials.new("grass")
gm.use_nodes = True
gn = gm.node_tree
bsdf = gn.nodes["Principled BSDF"]
hi = gn.nodes.new("ShaderNodeHairInfo")
ramp = gn.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (0.07, 0.14, 0.03, 1)
ramp.color_ramp.elements[1].color = (0.30, 0.38, 0.09, 1)   # up to the HDRI field's yellow-green
mix = gn.nodes.new("ShaderNodeMixRGB")
mix.blend_type = "MULTIPLY"
mix.inputs["Fac"].default_value = 0.4
gn.links.new(hi.outputs["Random"], ramp.inputs["Fac"])
gn.links.new(ramp.outputs["Color"], mix.inputs["Color1"])
gn.links.new(hi.outputs["Intercept"], mix.inputs["Color2"])   # darker at the root
gn.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.55
bsdf.inputs["Subsurface"].default_value = 0.0
gm.diffuse_color = (0.1, 0.2, 0.04, 1)
patch.data.materials.append(gm)
st.material = 1

# ground: catches the meadow's shadows, shows the HDRI everywhere else
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
ground = bpy.context.object
ground.is_shadow_catcher = True

# --- world: the HDRI as sky, mountains and sun ----------------------------------
world = bpy.data.worlds.new("alps")
scene.world = world
world.use_nodes = True
nt = world.node_tree
env = nt.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(str(ASSETS / "hdri" / "alps_field_8k.hdr"))
mapping = nt.nodes.new("ShaderNodeMapping")
coord = nt.nodes.new("ShaderNodeTexCoord")
mapping.inputs["Rotation"].default_value = (0, 0, math.radians(HDRI_ROT))
nt.links.new(coord.outputs["Generated"], mapping.inputs["Vector"])
nt.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
nt.links.new(env.outputs["Color"], nt.nodes["Background"].inputs["Color"])

# --- camera: low, in the grass, looking at the range ------------------------------
cam_d = bpy.data.cameras.new("exterior")
cam_d.lens = 26
cam = bpy.data.objects.new("exterior", cam_d)
scene.collection.objects.link(cam)
cam.location = (0, 0, 0.62)
cam.rotation_euler = (math.radians(88), 0, 0)   # looking +Y, barely up
scene.camera = cam
cam_d.dof.use_dof = True
cam_d.dof.focus_distance = 6.0
cam_d.dof.aperture_fstop = 8

# --- render + passes ----------------------------------------------------------------
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
for backend in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = backend
        prefs.get_devices()
        if any(d.type == backend for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == backend
            scene.cycles.device = "GPU"
            break
    except TypeError:
        continue
scene.cycles.samples = 32 if PREVIEW else SAMPLES
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = RES_X, RES_Y
scene.render.resolution_percentage = 50 if PREVIEW else 100
scene.view_settings.view_transform = "Filmic"
scene.view_settings.look = "Medium Contrast"
scene.view_layers[0].use_pass_z = True

scene.use_nodes = True
ct = scene.node_tree
for n in list(ct.nodes):
    ct.nodes.remove(n)
rl = ct.nodes.new("CompositorNodeRLayers")
comp = ct.nodes.new("CompositorNodeComposite")
ct.links.new(rl.outputs["Image"], comp.inputs["Image"])
def out(name, socket, exr=False):
    f = ct.nodes.new("CompositorNodeOutputFile")
    f.base_path = str(OUT)
    f.file_slots[0].path = name + "_"
    f.format.file_format = "OPEN_EXR" if exr else "PNG"
    if exr:
        f.format.color_depth = "16"
    else:
        f.format.color_mode = "RGB"
    ct.links.new(socket, f.inputs[0])
out("beauty", rl.outputs["Image"])
mr = ct.nodes.new("CompositorNodeMapRange")
mr.inputs["From Min"].default_value = DEPTH_NEAR
mr.inputs["From Max"].default_value = DEPTH_FAR
mr.inputs["To Min"].default_value = 1.0
mr.inputs["To Max"].default_value = 0.0
mr.use_clamp = True
ct.links.new(rl.outputs["Depth"], mr.inputs["Value"])
out("depth", mr.outputs[0], exr=True)

meta = {"station": "exterior", "image": [RES_X, RES_Y], "hdri": "alps_field", "hdri_rot": HDRI_ROT,
        "seed": SEED, "count": COUNT, "lens_mm": cam_d.lens, "depth_m": [DEPTH_NEAR, DEPTH_FAR]}
(OUT / "corners.json").write_text(json.dumps(meta, indent=1))
scene.frame_set(1)
bpy.ops.render.render(write_still=False)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "exterior.blend"))
print("DONE", OUT)
