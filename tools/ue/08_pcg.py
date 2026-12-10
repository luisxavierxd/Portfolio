"""Unreal 5.8 · exterior, paso 8: el valle se siembra con PCG (generación procedural), no a mano.
Crea un grafo por capa y lo ejecuta en un volumen PCG:
  World Ray Hit (superficie = el terreno) -> Surface Sampler -> densidad por pendiente
  -> ruido espacial (claros y manchas) -> filtro -> rotación/escala aleatorias -> mallas con pesos.
Capas: pasto+flores densos en la orilla de la cámara; pasto en todo el valle hasta las laderas.
Si cambias el terreno, basta con volver a ejecutar: PCG vuelve a sembrar encima.
El lago no tiene colisión: lo que cae bajo el agua queda oculto por el agua opaca."""
import unreal, json

L = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
meta = json.loads(open("E:/Portfolio/lab-src/ue/valley.json", encoding="utf-8").read())

def meshes(root, must, cls="StaticMesh"):
    return [unreal.load_asset(p.split(".")[0]) for p in L.list_assets(root, recursive=True)
            if must in p and str(L.find_asset_data(p).asset_class_path.asset_name) == cls]

def add(graph, cls):
    r = graph.add_node_of_type(cls)
    return r if isinstance(r, tuple) else (r, r.get_settings())

WATER_Z = meta["water_z_m"] * 100

def build_graph(name, entries, density, scale, slope_min=0.55, noise_floor=0.35, extent=50.0):
    path = f"/Game/Lab/PCG/{name}"
    if L.does_asset_exist(path):
        g = unreal.load_asset(path)       # in use by a volume: rebuild its nodes in place
        for n in list(g.get_editor_property("nodes")):
            g.remove_node(n)
    else:
        g = at.create_asset(name, "/Game/Lab/PCG", unreal.PCGGraph, unreal.PCGGraphFactory())
    inp = g.get_input_node()
    out = g.get_output_node()
    ray, _ = add(g, unreal.PCGWorldRayHitSettings)
    ss_n, ss = add(g, unreal.PCGSurfaceSamplerSettings)
    ss.set_editor_property("points_per_squared_meter", density)
    ss.set_editor_property("looseness", 1.0)
    # one point per cell at most, and the cell can't be smaller than the point extents (50 cm by
    # default = 1 point/m2): shrink them for dense grass
    ss.set_editor_property("point_extents", unreal.Vector(extent, extent, extent))
    n2d_n, n2d = add(g, unreal.PCGNormalToDensitySettings)
    nz_n, nz = add(g, unreal.PCGDensityNoiseSettings)
    nz.set_editor_property("noise_min", noise_floor)
    nz.set_editor_property("noise_max", 1.0)
    df_n, df = add(g, unreal.PCGDensityFilterSettings)
    df.set_editor_property("lower_bound", slope_min)
    df.set_editor_property("upper_bound", 1.0)
    tp_n, tp = add(g, unreal.PCGTransformPointsSettings)
    tp.set_editor_property("rotation_min", unreal.Rotator(0, 0, 0))
    tp.set_editor_property("rotation_max", unreal.Rotator(roll=0, pitch=0, yaw=360))
    tp.set_editor_property("scale_min", unreal.Vector(scale[0], scale[0], scale[0]))
    tp.set_editor_property("scale_max", unreal.Vector(scale[1], scale[1], scale[1]))
    tp.set_editor_property("uniform_scale", True)
    # nothing below the waterline (+25 cm of bare shore): the lake is opaque but grass rooted
    # in the shallows pokes through its surface
    wf_n, wf = add(g, unreal.PCGAttributeFilteringRangeSettings)
    sel = unreal.PCGAttributePropertyInputSelector()
    sel.import_text("PCGBegin($Position.Z)PCGEnd")
    wf.set_editor_property("target_attribute", sel)
    lo = wf.get_editor_property("min_threshold")
    lo.import_text(f"(bInclusive=True,bUseConstantThreshold=True,AttributeTypes=(Type=Double,DoubleValue={WATER_Z + 25:.1f}))")
    wf.set_editor_property("min_threshold", lo)
    hi = wf.get_editor_property("max_threshold")
    hi.import_text("(bInclusive=True,bUseConstantThreshold=True,AttributeTypes=(Type=Double,DoubleValue=10000000.0))")
    wf.set_editor_property("max_threshold", hi)
    sm_n, sm = add(g, unreal.PCGStaticMeshSpawnerSettings)
    sel = sm.get_editor_property("mesh_selector_parameters")
    ents = []
    for mesh, w in entries:
        e = unreal.PCGMeshSelectorWeightedEntry()
        d = e.get_editor_property("descriptor")
        d.set_editor_property("static_mesh", mesh)
        e.set_editor_property("descriptor", d)
        e.set_editor_property("weight", w)
        ents.append(e)
    sel.set_editor_property("mesh_entries", ents)
    g.add_edge(inp, "In", ss_n, "Bounding Shape")
    g.add_edge(ray, "Out", ss_n, "Surface")
    g.add_edge(ss_n, "Out", n2d_n, "In")
    g.add_edge(n2d_n, "Out", nz_n, "In")
    g.add_edge(nz_n, "Out", df_n, "In")
    g.add_edge(df_n, "Out", tp_n, "In")
    g.add_edge(tp_n, "Out", wf_n, "In")
    g.add_edge(wf_n, "InsideFilter", sm_n, "In")
    g.add_edge(sm_n, "Out", out, "Out")
    L.save_asset(path)
    return g

def volume(label, graph, center, half):
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == label:
            eas.destroy_actor(a)
    v = eas.spawn_actor_from_class(unreal.PCGVolume, unreal.Vector(*center))
    v.set_actor_label(label)
    v.set_actor_enable_collision(False)   # or World Ray Hit lands on the volume's own brush
    v.set_actor_scale3d(unreal.Vector(half[0] / 100.0, half[1] / 100.0, half[2] / 100.0))   # brush is 200 cm
    c = v.get_component_by_class(unreal.PCGComponent)
    c.set_graph(graph)
    try:
        c.set_editor_property("is_partitioned", half[0] > 50000)   # big volumes generate per grid cell
    except Exception:
        pass
    c.generate(True)
    return v

clumps = meshes("/Game/Fab/", "Grass_Clumps") + meshes("/Game/Fab/", "Tundra_Grass")   # dense base
wild = meshes("/Game/Fab/", "Wild_Grass")                                                # loose blades on top
tall = meshes("/Game/Fab/", "Rough_Meadow_Grass")
flowers = meshes("/Game/PN_MeadowFlowers/", "flower")
print("meshes", len(clumps), len(wild), len(tall), len(flowers))

near = build_graph("PCG_ShoreMeadow", [(m, 8) for m in clumps] + [(m, 2) for m in wild] + [(m, 0.3) for m in flowers],
                   10.0, (0.6, 1.1), slope_min=0.35, noise_floor=0.7, extent=12.0)   # knee-high: the lake stays visible
valley = build_graph("PCG_ValleyGrass", [(m, 8) for m in clumps] + [(m, 0.6) for m in tall] + [(m, 0.05) for m in flowers],
                     0.22, (2.2, 3.6), slope_min=0.45, noise_floor=0.45, extent=60.0)   # ~2M points over 3 km: more and PCG silently gives up

cx, cy = meta["camera"][0] * 100, meta["camera"][1] * 100
volume("PCG_Shore", near, (cx - 2000, cy, 0), (9000, 9000, 20000))          # ~180 m square around the camera's shore
volume("PCG_Valley", valley, (0, 0, 10000), (150000, 150000, 60000))        # the whole valley floor and lower slopes
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("pcg done")
