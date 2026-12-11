"""La cornisa de la toma aérea: una losa de roca plana bajo la cámara, abajo a la derecha del
cuadro, para que se lea como mirar el valle desde un saliente de la montaña. La cámara queda a
la altura de los ojos de alguien parado en la losa (1.6 m). Material: la misma roca proyectada
en tres ejes que usa el terreno (M_RockLedge)."""
import unreal, math
L = unreal.EditorAssetLibrary
ME = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
A = {a.get_actor_label(): a for a in eas.get_all_level_actors()}

# --- material ---------------------------------------------------------------------------
MP = "/Game/Lab/Materials/M_RockLedge"
if L.does_asset_exist(MP):
    mat = unreal.load_asset(MP); ME.delete_all_material_expressions(mat)
else:
    mat = at.create_asset("M_RockLedge", "/Game/Lab/Materials", unreal.Material, unreal.MaterialFactoryNew())
def wat(func, tex, x, y):
    f = ME.create_material_expression(mat, unreal.MaterialExpressionMaterialFunctionCall, x, y)
    f.set_editor_property("material_function", unreal.load_asset(f"/Engine/Functions/Engine_MaterialFunctions01/Texturing/{func}"))
    to = ME.create_material_expression(mat, unreal.MaterialExpressionTextureObject, x - 250, y)
    to.set_editor_property("texture", unreal.load_asset(f"/Game/Lab/Textures/{tex}"))
    ME.connect_material_expressions(to, "", f, "TextureObject")
    sz = ME.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, x - 250, y + 120)
    sz.set_editor_property("constant", unreal.LinearColor(400, 400, 400, 1))
    ME.connect_material_expressions(sz, "", f, "TextureSize")
    return f
d = wat("WorldAlignedTexture", "T_Rock_D", -400, 0)
tint = ME.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -400, 200)
tint.set_editor_property("constant", unreal.LinearColor(0.42, 0.40, 0.46, 1))
mul = ME.create_material_expression(mat, unreal.MaterialExpressionMultiply, -150, 50)
ME.connect_material_expressions(d, "XYZ Texture", mul, "A"); ME.connect_material_expressions(tint, "", mul, "B")
ME.connect_material_property(mul, "", unreal.MaterialProperty.MP_BASE_COLOR)
n = wat("WorldAlignedNormal", "T_Rock_N", -400, 400)
ME.connect_material_property(n, "XYZ Texture", unreal.MaterialProperty.MP_NORMAL)
r = ME.create_material_expression(mat, unreal.MaterialExpressionConstant, -150, 300); r.set_editor_property("r", 0.85)
ME.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
ME.recompile_material(mat)
L.save_asset(MP)

# --- slab ---------------------------------------------------------------------------------
for a in eas.get_all_level_actors():
    if a.get_actor_label() == "Ledge":
        eas.destroy_actor(a)
cam = A["Station_Aerial"]
c, rot = cam.get_actor_location(), cam.get_actor_rotation()
yaw = math.radians(rot.yaw)
fwd = (math.cos(yaw), math.sin(yaw))
right = (-math.sin(yaw), math.cos(yaw))
def ground(x, y):
    ign = [A[k] for k in ("Lake", "PCG_Shore", "PCG_Valley") if k in A]
    h = unreal.SystemLibrary.line_trace_single_for_objects(world, unreal.Vector(x, y, c.z + 5000), unreal.Vector(x, y, c.z - 5000),
        [unreal.ObjectTypeQuery.ECC_WORLD_STATIC], True, ign, unreal.DrawDebugTrace.NONE, True)
    return h.to_tuple()[4].z if h else c.z - 200
g = max(ground(c.x, c.y), ground(c.x + fwd[0] * 220 + right[0] * 260, c.y + fwd[1] * 220 + right[1] * 260))
top = g + 90                                       # slab top stands clear of the grass
cube = unreal.load_asset("/Engine/BasicShapes/Cube")   # 100 cm, pivot at centre
cx, cy = c.x + fwd[0] * 220 + right[0] * 260, c.y + fwd[1] * 220 + right[1] * 260   # bottom-right of frame
slab = eas.spawn_actor_from_object(cube, unreal.Vector(cx, cy, top - 150), unreal.Rotator(roll=1.5, pitch=-2.0, yaw=rot.yaw + 8))
slab.set_actor_label("Ledge")
slab.set_actor_scale3d(unreal.Vector(4.0, 3.0, 3.0))    # 4 x 3 m, 3 m thick (reaches into the slope)
slab.static_mesh_component.set_material(0, mat)
slab.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)   # or PCG grows grass on it
cam.set_actor_location(unreal.Vector(c.x, c.y, top + 160), False, False)
# clear the PCG grass right around the lookout (it stood in front of the lens); re-run after PCG
CLEAR = 900.0
gone = 0
for vol in ("PCG_Valley", "PCG_Shore"):
    if vol not in A:
        continue
    for ism in A[vol].get_components_by_class(unreal.InstancedStaticMeshComponent):
        kill = [i for i in range(ism.get_instance_count())
                if math.hypot(ism.get_instance_transform(i, True).translation.x - c.x,
                              ism.get_instance_transform(i, True).translation.y - c.y) < CLEAR]
        if kill:
            ism.remove_instances(kill)
            gone += len(kill)
print("grass cleared", gone)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("ledge top", round(top), "camera z", round(top + 160), "was", round(c.z))
